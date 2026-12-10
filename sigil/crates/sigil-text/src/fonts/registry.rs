//! The collection of faces text is set in, and every cache that keys on a
//! face.

use std::fmt;

use fontique::{Blob, Collection, CollectionOptions, FamilyId, GenericFamily, SourceCache};
use sigil_core::{Error, Result};

use crate::fonts::FontSources;
use crate::fonts::face::FaceTable;
use crate::fonts::fallback::FallbackMemo;
use crate::fonts::language::LanguageMemo;
use crate::fonts::matching::MatchMemo;
use crate::shape::{ShapeCache, Shaper};

/// The faces text is set in, with everything kept about them.
///
/// A collection starts empty or with the machine's installed fonts. Text
/// that must look the same on every machine is set from an empty collection
/// with its faces registered from bytes; what a machine has installed is
/// then never consulted.
///
/// It owns every cache that keys on a face: the faces matched to a style,
/// the face each character falls back to, the shaper's plans and the
/// shaped segments. None of it is locked; one collection serves one thread
/// at a time.
pub struct Fonts {
    pub(crate) collection: Collection,
    pub(crate) source_cache: SourceCache,
    sources: FontSources,
    /// Every registered family, once, in the order first registered: the
    /// last places fallback looks.
    pub(crate) registered: Vec<FamilyId>,
    default: Option<FamilyId>,
    pub(crate) faces: FaceTable,
    pub(crate) matched: MatchMemo,
    pub(crate) fallback: FallbackMemo,
    /// What fontique and harfrust call each language text was set in.
    pub(crate) languages: LanguageMemo,
    pub(crate) shaper: Shaper,
    pub(crate) shapes: ShapeCache,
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
            collection: Collection::new(CollectionOptions {
                shared: false,
                system_fonts,
            }),
            source_cache: SourceCache::default(),
            sources: FontSources::new(system_fonts),
            registered: Vec::new(),
            default: None,
            faces: FaceTable::default(),
            matched: MatchMemo::default(),
            fallback: FallbackMemo::default(),
            languages: LanguageMemo::default(),
            shaper: Shaper::default(),
            shapes: ShapeCache::default(),
        }
    }

    /// Adds every face in a font file and returns the family names it
    /// brought, each once, in the order the file lists them.
    pub fn register(&mut self, bytes: Vec<u8>) -> Result<Vec<String>> {
        let file = Blob::from(bytes);
        let registered = self.collection.register_fonts(file.clone(), None);
        let mut names = Vec::new();
        for (family, _) in registered {
            if !self.registered.contains(&family) {
                self.registered.push(family);
            }
            if let Some(name) = self.collection.family_name(family)
                && !names.iter().any(|known| known == name)
            {
                names.push(name.to_owned());
            }
        }
        if names.is_empty() {
            return Err(Error::new("the bytes hold no font face that can be read"));
        }
        self.sources.add_file(file);
        self.forget_choices();
        Ok(names)
    }

    /// Makes `family` the default, which a style names with
    /// [`Family::Default`](crate::style::Family::Default), and what every
    /// generic family name resolves to: `serif`, `sans-serif`, `monospace`
    /// and the rest.
    pub fn set_default(&mut self, family: &str) -> Result<()> {
        let id = self
            .collection
            .family_id(family)
            .ok_or_else(|| Error::new(format!("no font family named '{family}' is registered")))?;
        for generic in GENERIC_FAMILIES {
            self.collection.set_generic_families(generic, std::iter::once(id));
        }
        self.default = Some(id);
        self.sources.set_default_family(family);
        self.forget_choices();
        Ok(())
    }

    /// Every family name in the collection, sorted.
    pub fn families(&mut self) -> Vec<String> {
        let mut names: Vec<String> = self.collection.family_names().map(str::to_owned).collect();
        names.sort();
        names
    }

    /// What the collection holds, now and as it grows, for a holder that
    /// keeps faces of its own.
    pub fn sources(&self) -> &FontSources {
        &self.sources
    }

    /// A number no other collection in this process has.
    pub fn identity(&self) -> u64 {
        self.sources.identity()
    }

    /// A number that grows each time a face is registered, the default
    /// family is named or the fallback resolver is set or cleared: each can
    /// change the face a character resolves to, so text shaped at an
    /// earlier revision is shaped again.
    pub fn revision(&self) -> u64 {
        self.sources.revision() + self.fallback.resolver_changes
    }

    /// The family [`Family::Default`](crate::style::Family::Default) names:
    /// the one [`Fonts::set_default`] named, else the machine's sans-serif
    /// when its fonts are found, else the first family registered.
    pub(crate) fn default_family(&mut self) -> Option<FamilyId> {
        if self.default.is_some() {
            return self.default;
        }
        if self.sources.system()
            && let Some(id) = self.collection.generic_families(GenericFamily::SansSerif).next()
        {
            return Some(id);
        }
        self.registered.first().copied()
    }

    /// Drops what was chosen against the faces as they were: which face a
    /// style matched and which face each character fell back to. Faces
    /// already made keep their ids, so shaped segments stay good.
    fn forget_choices(&mut self) {
        self.matched.clear();
        self.fallback.clear();
    }

    /// Drops every cache: faces made, matches, fallbacks, plans and shaped
    /// segments. Registered faces and the default stay. Segments already
    /// handed out own what they hold and stay good; the next request makes
    /// everything again.
    pub fn purge(&mut self) {
        self.forget_choices();
        self.faces.clear();
        self.shaper.clear();
        self.shapes.clear();
    }
}

impl Default for Fonts {
    fn default() -> Self {
        Self::new()
    }
}

impl fmt::Debug for Fonts {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Fonts")
            .field("sources", &self.sources)
            .field("registered", &self.registered.len())
            .finish_non_exhaustive()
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
    use crate::testing;

    #[test]
    fn sources_show_what_the_collection_holds_as_it_grows() {
        let mut fonts = Fonts::new();
        let sources = fonts.sources().clone();
        assert!(!sources.system());
        assert!(Fonts::system().sources().system());
        assert_ne!(Fonts::new().identity(), fonts.identity());
        assert_eq!((fonts.revision(), sources.files().len()), (0, 0));

        let bytes = testing::SANS.to_vec();
        let address = bytes.as_ptr();
        let names = fonts.register(bytes).unwrap();
        assert_eq!(names, [testing::SANS_FAMILY]);
        assert!(fonts.register(b"not a font".to_vec()).is_err());
        assert!(fonts.set_default("Nowhere").is_err());
        assert_eq!(fonts.revision(), 1);
        fonts.set_default(&names[0]).unwrap();

        assert_eq!(sources.identity(), fonts.identity());
        assert_eq!(sources.revision(), 2);
        assert_eq!(sources.default_family().as_deref(), Some(testing::SANS_FAMILY));
        let files = sources.files();
        assert_eq!(files.len(), 1);
        assert_eq!(files[0].1.data().as_ptr(), address, "the registered bytes, not a copy");
    }

    #[test]
    fn a_collection_goes_to_another_thread() {
        fn sendable<T: Send>() {}
        sendable::<Fonts>();
        sendable::<FontSources>();
        sendable::<crate::fonts::Face>();
    }
}
