//! Fonts an author hands in, from a file or from bytes, beside those the
//! machine has.

use std::fmt;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use parley::fontique::{Blob, Collection, CollectionOptions, FontInfoOverride};
use skrifa::raw::FileRef;
use skrifa::{FontRef, MetadataProvider};

use crate::Fonts;
use crate::shaped::Store;

/// Why a font an author handed in is not registered. `path` is the file it is
/// in, where it is in one.
#[derive(Debug)]
pub enum FontError {
    /// The file could not be read.
    File { path: PathBuf, error: std::io::Error },
    /// What was handed in is no font, or a face in it cannot be read or drawn.
    Face { path: Option<PathBuf>, problem: &'static str },
    /// No name to find it by: the one its author gave, `given`, is blank, or
    /// they gave none and the font states none.
    Family { path: Option<PathBuf>, given: Option<String> },
}

impl fmt::Display for FontError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let handed_in = |path: &Option<PathBuf>| match path {
            Some(path) => format!("the font file '{}'", path.display()),
            None => "the font given as bytes".to_owned(),
        };
        match self {
            Self::File { path, error } => write!(f, "the font file '{}' cannot be read: {error}", path.display()),
            Self::Face { path, problem } => write!(f, "{} {problem}", handed_in(path)),
            Self::Family { path, given: Some(given) } => write!(
                f,
                "{} is given the family '{given}', which is no name: give it one to be found by, or none for the one it states",
                handed_in(path)
            ),
            Self::Family { path, given: None } => {
                write!(f, "{} is registered under no family: it states none, so give it a name", handed_in(path))
            }
        }
    }
}

impl std::error::Error for FontError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::File { error, .. } => Some(error),
            Self::Face { .. } | Self::Family { .. } => None,
        }
    }
}

/// A font that is registered: the bytes and the family it was given, which
/// identify it, and the families it is found under.
pub(crate) struct Registered {
    bytes: Blob<u8>,
    given: Option<String>,
    families: Vec<String>,
}

impl Fonts {
    /// Registers the faces in `path`, a TrueType or OpenType file or a
    /// collection of them, as [`Fonts::register`] does.
    pub fn register_file(&mut self, path: impl AsRef<Path>, family: Option<&str>) -> Result<Vec<String>, FontError> {
        let path = path.as_ref();
        let bytes = std::fs::read(path).map_err(|error| FontError::File { path: path.to_owned(), error })?;
        self.take(bytes, family, Some(path))
    }

    /// Registers every face in `bytes`, those of a TrueType or OpenType file
    /// or a collection of them, under `family`, or under the family each
    /// states where it is `None`, and answers the names they are found by.
    ///
    /// They are found as any other family is, by `Style::family`,
    /// [`Fonts::families`] and [`Fonts::has`], and shaped, matched and made up
    /// from as those are. Fonts registered under one family are one family,
    /// whose faces are told apart by the width, the style and the weight each
    /// states. Of two that state the same, the one registered last is used. A
    /// family the machine has of the same name is not seen for as long.
    ///
    /// The bytes and the family given identify a font: registering the same
    /// again changes nothing. It stays until these `Fonts` are dropped, and a
    /// layout set in it holds it for as long as that lives. A new font lets go of every text
    /// kept shaped, any of which may name it, and [`Fonts::revision`] says so.
    pub fn register(&mut self, bytes: Vec<u8>, family: Option<&str>) -> Result<Vec<String>, FontError> {
        self.take(bytes, family, None)
    }

    /// A number that is another once a font has been registered: what was set
    /// in these fonts before may now be set in other faces.
    pub fn revision(&self) -> u64 {
        self.registered.len() as u64
    }

    fn take(&mut self, bytes: Vec<u8>, family: Option<&str>, path: Option<&Path>) -> Result<Vec<String>, FontError> {
        let same = |font: &&Registered| font.given.as_deref() == family && font.bytes.as_ref() == bytes;
        if let Some(font) = self.registered.iter().find(same) {
            return Ok(font.families.clone());
        }
        let path = || path.map(Path::to_owned);
        if let Some(blank) = family.filter(|family| family.trim().is_empty()) {
            return Err(FontError::Family { path: path(), given: Some(blank.to_owned()) });
        }
        // 1. Every face is one that can be set and drawn.
        if let Some(problem) = problem(&bytes) {
            return Err(FontError::Face { path: path(), problem });
        }
        // 2. The families they go into hold no other face but an author's.
        let bytes = Blob::new(Arc::new(bytes));
        let named = FontInfoOverride { family_name: family, ..FontInfoOverride::default() };
        for name in names(bytes.clone(), named) {
            self.let_go_of_the_machines(&name);
        }
        // 3. The collection finds them from now on.
        let taken = self.context.collection.register_fonts(bytes.clone(), Some(named));
        let mut families: Vec<String> =
            taken.iter().filter_map(|(id, _)| self.context.collection.family_name(*id).map(str::to_owned)).collect();
        if families.is_empty() {
            return Err(FontError::Family { path: path(), given: None });
        }
        families.sort();
        // 4. No text is known to have been shaped in them, so whoever holds
        //    one shaped asks for it again.
        self.kept = Store::default();
        self.registered.push(Registered { bytes, given: family.map(str::to_owned), families: families.clone() });
        Ok(families)
    }

    /// Takes the faces of the machine's own out of the family of this name, where
    /// the collection was given them as it is given an author's.
    fn let_go_of_the_machines(&mut self, name: &str) {
        let collection = &mut self.context.collection;
        let Some(id) = collection.family_id(name) else {
            return;
        };
        let known = collection.family_name(id).unwrap_or(name);
        if self.registered.iter().any(|font| font.families.iter().any(|family| family == known)) {
            return;
        }
        for face in collection.family(id).iter().flat_map(|family| family.fonts()) {
            collection.unregister_font(id, face.width(), face.style(), face.weight());
        }
    }
}

/// The families the faces in `bytes` are of once they are registered as `named`
/// says.
fn names(bytes: Blob<u8>, named: FontInfoOverride<'_>) -> Vec<String> {
    let mut alone = Collection::new(CollectionOptions { shared: false, system_fonts: false });
    alone.register_fonts(bytes, Some(named));
    alone.family_names().map(str::to_owned).collect()
}

/// What is wrong with `bytes` as a font, if anything is.
fn problem(bytes: &[u8]) -> Option<&'static str> {
    if bytes.starts_with(b"wOFF") || bytes.starts_with(b"wOF2") {
        return Some("is packed for the web, as WOFF: hand in the TrueType or OpenType font it was made from");
    }
    let Ok(file) = FileRef::new(bytes) else {
        return Some("is not a TrueType or OpenType font");
    };
    let is_whole = |face: Result<FontRef<'_>, _>| face.is_ok_and(|face| has_its_tables(&face, bytes.len()) && is_drawn(&face));
    (!file.fonts().all(is_whole)).then_some("holds a face that cannot be read: it is cut short, or of a kind that cannot be drawn")
}

/// Whether the file, which is `length` bytes long, holds all that it says the
/// face has.
fn has_its_tables(face: &FontRef<'_>, length: usize) -> bool {
    face.table_directory().table_records().iter().all(|table| {
        (table.offset() as usize).checked_add(table.length() as usize).is_some_and(|end| end <= length)
    })
}

/// Whether a face has characters, room for each and something to draw them by.
fn is_drawn(face: &FontRef<'_>) -> bool {
    use skrifa::instance::{LocationRef, Size};
    use skrifa::raw::TableProvider;

    face.name().is_ok()
        && face.charmap().has_map()
        && face.glyph_metrics(Size::unscaled(), LocationRef::default()).glyph_count() > 0
        && face.hmtx().is_ok()
        && (face.outline_glyphs().format().is_some() || !face.bitmap_strikes().is_empty())
}

#[cfg(test)]
mod tests {
    use std::error::Error;

    use super::*;
    use crate::testing::{SANS, fonts};
    use crate::{FontStyle, Layout, Paragraph, ShapedParagraph, Style};

    /// Where the file of an instrument face is.
    fn face(name: &str) -> PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../assets/fonts").join(name)
    }

    fn paragraph(text: &str, family: &str) -> Paragraph {
        Paragraph::new(text, Style { family: family.into(), size: 10.0, ..Style::default() })
    }

    /// The bytes of the face the first run of `layout` is drawn in.
    fn drawn_in(layout: &Layout) -> &[u8] {
        layout.runs[0].glyphs.font.data.as_ref()
    }

    #[test]
    fn a_font_from_a_file_is_found_by_the_name_its_author_gives_it() {
        let mut fonts = Fonts::new();
        assert!(!fonts.has("Carried Along"));
        let named = fonts.register_file(face("Sans.ttf"), Some("Carried Along")).unwrap();
        assert_eq!(named, ["Carried Along"]);
        assert!(fonts.has("Carried Along") && fonts.families().contains(&named[0]));
        for family in ["Carried Along", "'Carried Along', serif", "carried along"] {
            let layout = paragraph("nn ffi", family).layout(&mut fonts);
            // Two letters of six, a space of three and a ligature of fifteen.
            assert_eq!((layout.width, layout.glyphs().len()), (30.0, 4), "{family}");
            assert_eq!(drawn_in(&layout), std::fs::read(face("Sans.ttf")).unwrap());
        }
    }

    #[test]
    fn a_font_from_bytes_is_found_by_the_family_it_states() {
        let mut fonts = Fonts::new();
        let bytes = std::fs::read(face("Variable.ttf")).unwrap();
        assert_eq!(fonts.register(bytes.clone(), None).unwrap(), ["Sigil Instrument Variable"]);
        // Its axes answer the weight as those of an installed one do.
        let mut own = paragraph("nn", "Sigil Instrument Variable");
        own.style.weight = 900.0;
        let layout = own.layout(&mut fonts);
        assert_eq!((layout.width, drawn_in(&layout)), (16.0, &bytes[..]));
        assert_eq!(layout.runs[0].glyphs.embolden, 0.0);
    }

    #[test]
    fn fonts_registered_under_one_name_are_one_family_and_the_last_of_two_alike_is_used() {
        let mut fonts = Fonts::new();
        let mut advance = |file: &str| {
            fonts.register_file(face(file), Some("Shared")).unwrap();
            let layout = paragraph("n", "Shared").layout(&mut fonts);
            drawn_in(&layout) == std::fs::read(face(file)).unwrap()
        };
        assert!(advance("Sans.ttf"));
        assert!(advance("Optical.ttf"));
        // One that is registered already is no newer for being named again.
        assert!(!advance("Sans.ttf"));
        assert_eq!(fonts.revision(), 2);
        // It stands before a family the machine has of the same name.
        fonts.register_file(face("Optical.ttf"), Some(SANS)).unwrap();
        let layout = paragraph("n", SANS).layout(&mut fonts);
        assert_eq!(drawn_in(&layout), std::fs::read(face("Optical.ttf")).unwrap());
    }

    /// Several files of each hold faces of one width, style and weight.
    #[cfg(target_os = "macos")]
    #[test]
    fn a_family_stands_alone_whatever_the_machine_has_of_its_name() {
        let sans = std::fs::read(face("Sans.ttf")).unwrap();
        let named = |fonts: &mut Fonts, name: &str| {
            for (weight, font_style) in [(400.0, FontStyle::Normal), (700.0, FontStyle::Normal), (400.0, FontStyle::Italic)] {
                let own = Paragraph::new("n", Style { family: name.into(), weight, font_style, ..Style::default() });
                let layout = own.layout(fonts);
                assert!(drawn_in(&layout) == sans, "{name} {weight} {font_style:?}");
                assert_eq!(layout.runs[0].glyphs.embolden != 0.0, weight == 700.0);
                assert_eq!(layout.runs[0].glyphs.glyph_transform.is_some(), font_style == FontStyle::Italic);
            }
        };
        for name in ["Hoefler Text", "hoefler text", "Georgia"] {
            let mut fonts = Fonts::new();
            fonts.register_file(face("Sans.ttf"), Some(name)).unwrap();
            named(&mut fonts, name);
            // A second joins the first.
            fonts.register_file(face("Oblique.ttf"), Some(name)).unwrap();
            let family = fonts.context.collection.family_by_name(name).unwrap();
            assert_eq!(family.fonts().len(), 2, "{name}");
        }
        // So does a font that states the name itself.
        let mut fonts = Fonts::new();
        let file = fonts.context.collection.family_by_name("Hoefler Text").unwrap().fonts()[0].load(None).unwrap();
        fonts.register(file.as_ref().to_vec(), None).unwrap();
        let own = |face: &parley::fontique::FontInfo| face.load(None).unwrap().as_ref() == file.as_ref();
        assert!(fonts.context.collection.family_by_name("Hoefler Text").unwrap().fonts().iter().all(own));
    }

    #[test]
    fn a_text_set_before_its_font_was_registered_is_set_in_it_afterwards() {
        let mut fonts = fonts();
        let own = paragraph("nn", "'Not Here Yet', 'Sigil Instrument Han Sans'");
        let mut held = ShapedParagraph::new(own.clone());
        let before = held.layout(None, &mut fonts);
        assert_eq!(own.layout(&mut fonts), before);
        fonts.register_file(face("Sans.ttf"), Some("Not Here Yet")).unwrap();
        for after in [own.layout(&mut fonts), held.layout(None, &mut fonts)] {
            assert_eq!(drawn_in(&after), std::fs::read(face("Sans.ttf")).unwrap());
            assert_eq!(after.width, 12.0);
        }
        // What was set before holds the face it was set in.
        assert_ne!(drawn_in(&before), std::fs::read(face("Sans.ttf")).unwrap());
    }

    #[test]
    fn what_cannot_be_read_is_refused_by_the_name_of_its_file() {
        let mut fonts = Fonts::new();
        let refused = fonts.register_file("nowhere/at-all.ttf", None).unwrap_err();
        assert!(refused.to_string().starts_with("the font file 'nowhere/at-all.ttf' cannot be read: "), "{refused}");
        assert!(refused.source().is_some());
        let refused = fonts.register_file(face("install.py"), Some("Script")).unwrap_err();
        assert!(refused.to_string().ends_with("install.py' is not a TrueType or OpenType font"), "{refused}");
        let whole = std::fs::read(face("Sans.ttf")).unwrap();
        for cut in [0, 3, 200, whole.len() / 2, whole.len() - 600] {
            let refused = fonts.register(whole[..cut].to_vec(), Some("Cut")).unwrap_err();
            assert!(matches!(refused, FontError::Face { path: None, .. }), "{cut}: {refused}");
        }
        let refused = fonts.register([b"wOF2", &whole[..]].concat(), None).unwrap_err();
        assert!(refused.to_string().contains("packed for the web"), "{refused}");
        for blank in ["", " "] {
            let refused = fonts.register(whole.clone(), Some(blank)).unwrap_err().to_string();
            assert!(refused.starts_with(&format!("the font given as bytes is given the family '{blank}', which is no name")), "{refused}");
        }
        // Nothing of it stays.
        assert!(!fonts.has("Cut") && !fonts.has("Script"));
        assert_eq!(fonts.revision(), 0);
    }
}
