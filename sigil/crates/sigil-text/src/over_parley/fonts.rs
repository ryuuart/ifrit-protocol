use std::fmt;

use parley::fontique::{Blob, Collection, CollectionOptions, GenericFamily, SourceCache};
use parley::{FontContext, LayoutContext};
use sigil_core::{Color, Error, Result};

use crate::over_parley::FontSources;
use crate::over_parley::shaped::Store;

/// The faces text is set in, the scratch space setting reuses, and the
/// texts already shaped in them.
///
/// A collection starts empty or with the machine's installed fonts. Text
/// that must look the same on every machine is set from an empty collection
/// with its faces registered from bytes; what a machine has installed is
/// then never consulted.
///
/// [`Fonts::sources`] hands out what the collection holds, as files and
/// names, to a holder that keeps faces of its own; a file registered
/// afterwards is seen through it too.
///
/// A text set in these faces is shaped once and kept, so setting it again,
/// at another width, in another flow or with another alignment, shapes
/// nothing; only its lines are broken and read again. What names a kept
/// text is what shaping reads: its text, style and spans, and whether it is
/// set in columns. The texts kept are those set most recently, up to a
/// budget each weighs against by its text's length. Registering a face or
/// setting the default family forgets them all, since either can change
/// the face a text resolves to. Two collections share nothing.
pub struct Fonts {
    pub(crate) context: FontContext,
    pub(crate) scratch: LayoutContext<Color>,
    pub(crate) kept: Store,
    sources: FontSources,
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
            kept: Store::default(),
            sources: FontSources::new(system_fonts),
        }
    }

    /// Adds every face in a font file and returns the family names it
    /// brought, each once, in the order the file lists them.
    pub fn register(&mut self, bytes: Vec<u8>) -> Result<Vec<String>> {
        let file = Blob::from(bytes);
        let registered = self.context.collection.register_fonts(file.clone(), None);
        let mut names = Vec::new();
        for (family, _) in registered {
            if let Some(name) = self.context.collection.family_name(family)
                && !names.iter().any(|known| known == name)
            {
                names.push(name.to_owned());
            }
        }
        if names.is_empty() {
            return Err(Error::new("the bytes hold no font face that can be read"));
        }
        self.sources.add_file(file);
        self.kept.empty();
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
        self.sources.set_default_family(family);
        self.kept.empty();
        Ok(())
    }

    /// Every family name in the collection, sorted.
    pub fn families(&mut self) -> Vec<String> {
        let mut names: Vec<String> =
            self.context.collection.family_names().map(str::to_owned).collect();
        names.sort();
        names
    }

    /// What the collection holds, now and as it grows, for a holder that
    /// keeps faces of its own.
    pub fn sources(&self) -> FontSources {
        self.sources.clone()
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

#[cfg(test)]
mod tests {
    use super::*;

    const SANS: &[u8] = include_bytes!("../../../../assets/fonts/Sans.ttf");

    #[test]
    fn sources_show_what_the_collection_holds_as_it_grows() {
        let mut fonts = Fonts::new();
        let sources = fonts.sources();
        let shared = sources.clone();
        assert!(!sources.system());
        assert!(Fonts::system().sources().system());
        assert_ne!(Fonts::new().sources().identity(), sources.identity());
        assert_eq!((sources.revision(), sources.files().len()), (0, 0));

        let bytes = SANS.to_vec();
        let address = bytes.as_ptr();
        let names = fonts.register(bytes).unwrap();
        assert!(fonts.register(b"not a font".to_vec()).is_err());
        assert!(fonts.set_default("Nowhere").is_err());
        assert_eq!(sources.revision(), 1);
        fonts.set_default(&names[0]).unwrap();

        assert_eq!(shared.identity(), sources.identity());
        assert_eq!(shared.revision(), 2);
        assert_eq!(shared.default_family().as_deref(), Some(names[0].as_str()));
        let files = shared.files();
        assert_eq!(files.len(), 1);
        let (identity, file) = &files[0];
        assert_eq!(*identity, file.id());
        assert_eq!(identity >> 63, 0);
        assert_eq!(file.data().as_ptr(), address, "the registered bytes, not a copy");
    }

    #[test]
    fn a_collection_goes_to_another_thread() {
        fn sendable<T: Send>() {}
        sendable::<Fonts>();
        sendable::<FontSources>();
    }
}
