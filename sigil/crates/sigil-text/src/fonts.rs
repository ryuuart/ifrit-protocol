use std::fmt;

use parley::fontique::{Blob, Collection, CollectionOptions, GenericFamily, SourceCache};
use parley::{FontContext, LayoutContext};
use sigil_core::{Color, Error, Result};

/// The faces text is set in, and the scratch space setting reuses.
///
/// A collection starts empty or with the machine's installed fonts. Text
/// that must look the same on every machine is set from an empty collection
/// with its faces registered from bytes; what a machine has installed is
/// then never consulted.
///
/// Cloning the font context out of a collection shares the faces, so a face
/// registered afterwards is seen by every holder.
pub struct Fonts {
    pub(crate) context: FontContext,
    pub(crate) scratch: LayoutContext<Color>,
}

impl Fonts {
    /// A collection holding only what is registered into it.
    pub fn new() -> Self {
        Self::with(false)
    }

    /// A collection that also finds the fonts installed on this machine.
    pub fn system() -> Self {
        Self::with(true)
    }

    fn with(system_fonts: bool) -> Self {
        Self {
            context: FontContext {
                collection: Collection::new(CollectionOptions {
                    shared: true,
                    system_fonts,
                }),
                source_cache: SourceCache::default(),
            },
            scratch: LayoutContext::new(),
        }
    }

    /// Adds every face in a font file and returns the family names it
    /// brought, each once, in the order the file lists them.
    pub fn register(&mut self, bytes: Vec<u8>) -> Result<Vec<String>> {
        let registered = self.context.collection.register_fonts(Blob::from(bytes), None);
        let mut names = Vec::new();
        for (family, _) in registered {
            if let Some(name) = self.context.collection.family_name(family) {
                if !names.iter().any(|known| known == name) {
                    names.push(name.to_owned());
                }
            }
        }
        if names.is_empty() {
            return Err(Error::new("the bytes hold no font face that can be read"));
        }
        Ok(names)
    }

    /// Makes `family` what every generic family name resolves to: `serif`,
    /// `sans-serif`, `monospace` and the rest. A collection with no system
    /// fonts has nothing behind those names until this is called.
    pub fn set_default(&mut self, family: &str) -> Result<()> {
        let id = self
            .context
            .collection
            .family_id(family)
            .ok_or_else(|| Error::new(format!("no font family named '{family}' is registered")))?;
        for generic in GENERIC_FAMILIES {
            self.context.collection.set_generic_families(generic, std::iter::once(id));
        }
        Ok(())
    }

    /// Every family name in the collection, sorted.
    pub fn families(&mut self) -> Vec<String> {
        let mut names: Vec<String> =
            self.context.collection.family_names().map(str::to_owned).collect();
        names.sort();
        names
    }

    /// The font context another Parley consumer sets text with. It shares
    /// this collection's faces.
    pub fn context(&self) -> FontContext {
        self.context.clone()
    }
}

impl Default for Fonts {
    fn default() -> Self {
        Self::new()
    }
}

impl fmt::Debug for Fonts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Fonts").finish_non_exhaustive()
    }
}

const GENERIC_FAMILIES: [GenericFamily; 13] = [
    GenericFamily::Serif,
    GenericFamily::SansSerif,
    GenericFamily::Monospace,
    GenericFamily::Cursive,
    GenericFamily::Fantasy,
    GenericFamily::SystemUi,
    GenericFamily::UiSerif,
    GenericFamily::UiSansSerif,
    GenericFamily::UiMonospace,
    GenericFamily::UiRounded,
    GenericFamily::Emoji,
    GenericFamily::Math,
    GenericFamily::FangSong,
];
