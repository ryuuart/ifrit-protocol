use std::fmt;

use parley::fontique::SourceCache;
use parley::{FontContext, LayoutContext};

use crate::installed::installed;
use crate::paragraph::Ink;
use crate::registered::Registered;
use crate::shaped::Store;

/// Whether this crate's Parley tries the file registered last in a family
/// before the others.
pub(crate) const LATEST_FIRST: bool = true;

/// The fonts installed on this machine and those an author has registered, the
/// scratch space setting reuses, and the texts already shaped in them.
///
/// Text names a family, and it is one registered here with [`Fonts::register`]
/// or [`Fonts::register_file`], or else the machine's own search finds it, the
/// same face in every process.
///
/// A text set in these faces is shaped once and kept, so setting it again,
/// at another width, in another flow or with another alignment, shapes
/// nothing; only its lines are broken and read again. What names a kept
/// text is what shaping reads: its text, style and spans, the characters
/// kept from its lines' edges, the table of the room between kinds of
/// characters, the boxes in its lines, its rubies, which way it reads and
/// whether it is set in columns. A text a [`ShapedParagraph`](crate::ShapedParagraph)
/// holds is kept; of the rest, those set most recently, up to a budget each
/// weighs against by its text's length, which is brought back to it as
/// another text is shaped. All go when a font is registered. Two collections
/// share nothing.
pub struct Fonts {
    pub(crate) context: FontContext,
    pub(crate) scratch: LayoutContext<Ink>,
    pub(crate) kept: Store,
    pub(crate) registered: Vec<Registered>,
}

impl Fonts {
    /// A search of the fonts installed on this machine.
    pub fn new() -> Self {
        Self {
            context: FontContext {
                collection: installed(),
                source_cache: SourceCache::default(),
            },
            scratch: LayoutContext::new(),
            kept: Store::default(),
            registered: Vec::new(),
        }
    }

    /// The name of every family text can be set in, sorted.
    pub fn families(&mut self) -> Vec<String> {
        let mut names: Vec<String> =
            self.context.collection.family_names().map(str::to_owned).collect();
        names.sort();
        names.dedup();
        names
    }

    /// Whether a family of exactly this name is installed or registered.
    pub fn has(&mut self, family: &str) -> bool {
        self.context.collection.family_id(family).is_some()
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_collection_goes_to_another_thread() {
        fn sendable<T: Send>() {}
        sendable::<Fonts>();
    }

    /// The family each run of `text` set in `family` is drawn in, no glyph
    /// of it being the one for a missing character.
    #[cfg(target_os = "macos")]
    fn drawn_in(family: &str, text: &str) -> Vec<String> {
        use skrifa::string::StringId;
        use skrifa::{FontRef, MetadataProvider};

        use crate::{Paragraph, Style};

        let style = Style { family: family.into(), ..Style::default() };
        let layout = Paragraph::new(text, style).layout(&mut Fonts::new());
        let drawn = |run: &crate::Run| {
            assert!(run.glyphs.glyphs.iter().all(|glyph| glyph.id != 0), "{text:?} in {family}");
            let font = &run.glyphs.font;
            let font = FontRef::from_index(font.data.as_ref(), font.index).expect("a font");
            font.localized_strings(StringId::FAMILY_NAME).english_or_first().expect("a name").chars().collect()
        };
        layout.runs.iter().map(drawn).collect()
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn an_emoji_is_drawn_where_its_selector_asks_for_one() {
        const EMOJI: &str = "Apple Color Emoji";
        for text in ["\u{2764}\u{FE0F}", "\u{26A1}\u{FE0F}", "©\u{FE0F}", "1\u{FE0F}\u{20E3}"] {
            for family in ["Menlo", "Arial Unicode MS", "sans-serif"] {
                assert_eq!(drawn_in(family, text), [EMOJI], "{text:?} in {family}");
            }
        }
        // With none a family that has the character draws it, and so it does
        // where the selector asks for text or follows a mere digit.
        for text in ["\u{2764}", "\u{26A1}", "\u{2764}\u{FE0E}", "\u{26A1}\u{FE0E}", "1\u{FE0F}"] {
            assert_eq!(drawn_in("Menlo", text), ["Menlo"], "{text:?}");
        }
        // A family of colour emoji that is named first is kept, but for the
        // character asked for as text.
        assert_eq!(drawn_in("'Apple Color Emoji', Menlo", "\u{2764}\u{FE0F}"), [EMOJI]);
        assert_eq!(drawn_in("'Apple Color Emoji', Menlo", "\u{2764}"), [EMOJI]);
        assert_eq!(drawn_in("'Apple Color Emoji', Menlo", "\u{2764}\u{FE0E}"), ["Menlo"]);
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_sign_no_named_family_has_is_drawn_in_one_that_has_it() {
        for family in ["sans-serif", "serif", crate::testing::SANS] {
            for text in ["\u{2764}", "\u{2600}", "\u{2708}", "\u{2713}", "\u{2764}\u{FE0E}", "\u{301C}"] {
                assert_ne!(drawn_in(family, text), ["Apple Color Emoji"], "{text:?} in {family}");
            }
            // No face has this one as text.
            assert_eq!(drawn_in(family, "\u{1F600}\u{FE0E}"), ["Apple Color Emoji"]);
        }
        // The letters beside it stay in the family that is named.
        let drawn = drawn_in("Helvetica", "a\u{2764}b");
        assert_eq!([&drawn[0], &drawn[2]], ["Helvetica", "Helvetica"]);
    }
}
