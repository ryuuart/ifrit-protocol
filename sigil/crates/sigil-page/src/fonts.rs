//! The engine's copy of a font collection, shared by every page set in it.
//!
//! The engine keeps faces of its own, so a collection's files are sent to
//! it as bytes. Pages made from the same `Fonts` on one thread share one
//! engine-side set, made when the first of them is and released after the
//! last is dropped; it is found again through the collection's identity.

use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::{Rc, Weak};

use sigil_core::{Error, Result};
use sigil_picture::Font;
use sigil_picture::peniko::Blob;
use sigil_text::FontSources;

use crate::engine::{self, Engine};

/// The top bit of a font's identity, set for a file the engine found
/// itself and clear for one the collection registered.
const FOUND: u64 = 1 << 63;

thread_local! {
    static MIRRORS: RefCell<HashMap<u64, Weak<RefCell<Mirror>>>> = RefCell::new(HashMap::new());
}

/// One collection as the engine holds it, and what this side keeps to draw
/// what the engine sets in it.
#[derive(Debug)]
pub(crate) struct Mirror {
    fonts: Rc<engine::Fonts>,
    /// The collection's revision when it was last sent.
    revision: Option<u64>,
    /// The default family last sent.
    default_family: Option<String>,
    /// The files sent, by identity: the collection's own blobs.
    registered: HashMap<u64, Blob<u8>>,
    /// How many of the collection's files have been sent.
    sent: usize,
    /// Copies of files the engine found itself, by its identity for them.
    found: HashMap<u64, Blob<u8>>,
}

impl Mirror {
    /// The engine's copy of `sources` on this thread, made if there is none.
    pub(crate) fn shared(engine: Engine, sources: &FontSources) -> Result<Rc<RefCell<Self>>> {
        let identity = sources.identity();
        if let Some(mirror) = MIRRORS.with_borrow(|mirrors| mirrors.get(&identity).and_then(Weak::upgrade)) {
            return Ok(mirror);
        }
        let mirror = Rc::new(RefCell::new(Self {
            fonts: Rc::new(engine.create_fonts(sources.system())?),
            revision: None,
            default_family: None,
            registered: HashMap::new(),
            sent: 0,
            found: HashMap::new(),
        }));
        MIRRORS.with_borrow_mut(|mirrors| {
            mirrors.retain(|_, mirror| mirror.strong_count() > 0);
            mirrors.insert(identity, Rc::downgrade(&mirror));
        });
        Ok(mirror)
    }

    /// The engine's fonts, for a page to be made with.
    pub(crate) fn fonts(&self) -> Rc<engine::Fonts> {
        Rc::clone(&self.fonts)
    }

    /// Sends what the collection gained since it was last sent: its new
    /// files, then its default family.
    pub(crate) fn sync(&mut self, sources: &FontSources) -> Result<()> {
        let revision = sources.revision();
        if self.revision == Some(revision) {
            return Ok(());
        }
        for (identity, file) in sources.files().into_iter().skip(self.sent) {
            self.fonts.register(identity, file.data())?;
            self.registered.insert(identity, file);
            self.sent += 1;
        }
        let default_family = sources.default_family();
        if default_family != self.default_family {
            if let Some(family) = &default_family {
                self.fonts.set_default(family)?;
            }
            self.default_family = default_family;
        }
        self.revision = Some(revision);
        Ok(())
    }

    /// The face a glyph run is set in. A registered file is the
    /// collection's own blob; a file the engine found is copied the first
    /// time it is seen and kept.
    pub(crate) fn font(&mut self, identity: u64, file: &[u8], index: u32) -> Result<Font> {
        let blob = if identity & FOUND == 0 {
            self.registered.get(&identity).cloned().ok_or_else(|| {
                Error::new(format!(
                    "the page engine drew with font {identity}, which was never registered with it"
                ))
            })?
        } else {
            self.found.entry(identity).or_insert_with(|| Blob::from(file.to_vec())).clone()
        };
        Ok(Font::new(blob, index))
    }
}
