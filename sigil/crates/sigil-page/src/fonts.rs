//! The engine's fonts, shared by every page on a thread, and the font
//! files a page is drawn with.
//!
//! A page is set in the fonts installed on the machine, which the engine
//! finds by its own search. Pages made on one thread share one engine-side
//! set, made when the first of them is and released after the last is
//! dropped, so the same text on two pages is set in the same faces and
//! paints as pictures that compare equal.

use std::cell::RefCell;
use std::collections::HashMap;
use std::rc::{Rc, Weak};

use sigil_core::Result;
use sigil_picture::Font;
use sigil_picture::peniko::Blob;

use crate::RETENTION;
use crate::engine::{self, Engine};

thread_local! {
    static SHARED: RefCell<Weak<RefCell<Mirror>>> = const { RefCell::new(Weak::new()) };
}

/// The engine's fonts, and what this side keeps to draw what the engine
/// sets in them.
#[derive(Debug)]
pub(crate) struct Mirror {
    fonts: Rc<engine::Fonts>,
    /// Copies of the files the engine drew with.
    found: Found,
}

impl Mirror {
    /// The engine's fonts on this thread, made if no page holds them.
    pub(crate) fn shared(engine: Engine) -> Result<Rc<RefCell<Self>>> {
        if let Some(mirror) = SHARED.with_borrow(Weak::upgrade) {
            return Ok(mirror);
        }
        let mirror = Rc::new(RefCell::new(Self {
            fonts: Rc::new(engine.create_fonts()?),
            found: Found::default(),
        }));
        SHARED.set(Rc::downgrade(&mirror));
        Ok(mirror)
    }

    /// The engine's fonts, for a page to be made with.
    pub(crate) fn fonts(&self) -> Rc<engine::Fonts> {
        Rc::clone(&self.fonts)
    }

    /// Marks the start of one paint, by any page on this thread, and
    /// forgets copies of files not drawn with lately.
    pub(crate) fn begin(&mut self) {
        self.found.begin();
    }

    /// The face a glyph run is set in: its file is copied the first time
    /// its identity is seen, and kept.
    pub(crate) fn font(&mut self, identity: u64, file: &[u8], index: u32) -> Font {
        Font::new(self.found.get(identity, file), index)
    }
}

/// Copies of the font files the engine drew with, by the engine's identity
/// for them, each with the paint it was last drawn with. The engine can
/// give the same file a new identity once nothing holds it, so a copy not
/// drawn with for [`RETENTION`] paints is dropped.
#[derive(Debug, Default)]
struct Found {
    copies: HashMap<u64, (Blob<u8>, u64)>,
    paint: u64,
}

impl Found {
    fn begin(&mut self) {
        self.paint += 1;
        let paint = self.paint;
        self.copies.retain(|_, (_, last)| paint - *last <= RETENTION);
    }

    /// The copy of `file`, made the first time `identity` is seen.
    fn get(&mut self, identity: u64, file: &[u8]) -> Blob<u8> {
        let paint = self.paint;
        let (copy, last) = self.copies.entry(identity).or_insert_with(|| (Blob::from(file.to_vec()), paint));
        *last = paint;
        copy.clone()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_font_file_is_kept_while_it_is_drawn_with_and_dropped_after_the_retention() {
        let identity = 3;
        let mut found = Found::default();
        found.begin();
        let first = found.get(identity, b"face");
        for _ in 0..=RETENTION * 2 {
            found.begin();
            assert_eq!(found.get(identity, b"other").id(), first.id(), "kept while drawn with");
        }
        for _ in 0..RETENTION {
            found.begin();
        }
        assert_eq!(found.copies.len(), 1, "kept through the retention");
        found.begin();
        assert!(found.copies.is_empty(), "dropped once the retention has passed");
        assert_ne!(found.get(identity, b"face").id(), first.id());
    }
}
