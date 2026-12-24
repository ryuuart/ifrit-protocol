//! Whether a character that is both text and an emoji is shown as one or the
//! other, where its author has not said it with a presentation selector.
//!
//! The font library reads the selectors, so what a style says is written into
//! the text that is set as the selector it stands for.

use std::ops::RangeInclusive;

use icu_properties::CodePointSetData;
use icu_properties::props::{Emoji, EmojiModifier, EmojiPresentation, RegionalIndicator};

use crate::rewriting::Written;
use crate::settings::stretches;
use crate::{Paragraph, Partial};

const TEXT: char = '\u{FE0E}';
const EMOJI: char = '\u{FE0F}';
const JOINER: char = '\u{200D}';
const KEYCAP: char = '\u{20E3}';
/// What spells the country of a flag after it, and ends that.
const TAGS: RangeInclusive<char> = '\u{E0020}'..='\u{E007F}';

/// How characters are shown that are both text and an emoji. The names are
/// those of the CSS `font-variant-emoji` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum FontVariantEmoji {
    /// As the first family that has the character draws it.
    #[default]
    Normal,
    Text,
    Emoji,
    /// Each as Unicode has it by default.
    Unicode,
}

impl FontVariantEmoji {
    /// The selector `character` is set with.
    fn selector(self, character: char) -> Option<char> {
        let emoji = match self {
            Self::Normal => return None,
            Self::Text => false,
            Self::Emoji => true,
            Self::Unicode => CodePointSetData::new::<EmojiPresentation>().contains(character),
        };
        Some(if emoji { EMOJI } else { TEXT })
    }
}

/// Whether `character` is one of its own that a selector is for: an emoji, and
/// not a part of one that is written with several.
fn takes_a_selector(before: Option<char>, character: char, after: Option<char>) -> bool {
    let modifier = |character| CodePointSetData::new::<EmojiModifier>().contains(character);
    let goes_on = |after| matches!(after, TEXT | EMOJI | JOINER | KEYCAP) || TAGS.contains(&after) || modifier(after);
    // An ASCII digit is an emoji only with the keycap round it.
    !character.is_ascii()
        && CodePointSetData::new::<Emoji>().contains(character)
        && !CodePointSetData::new::<RegionalIndicator>().contains(character)
        && !modifier(character)
        && before != Some(JOINER)
        && !after.is_some_and(goes_on)
}

impl Paragraph {
    /// `written` with a selector after each character that the style of the
    /// text it stands for has shown one way or the other.
    pub(crate) fn with_selectors(&self, written: &Written) -> Written {
        let whole = self.style.font_variant_emoji;
        let stated = stretches(
            &self.spans,
            self.text.len(),
            whole,
            |partial| partial.font_variant_emoji.is_some(),
            |stated, _, partial: &Partial| *stated = partial.font_variant_emoji.unwrap_or(*stated),
        );
        let mut selectors = Vec::new();
        let mut before = None;
        let mut characters = written.text().char_indices().peekable();
        while let Some((here, character)) = characters.next() {
            let after = characters.peek().map(|(_, after)| *after);
            if takes_a_selector(before, character, after) {
                let at = written.authored(here, self.text.len());
                let next = stated.partition_point(|(range, _)| range.end <= at);
                let shown = stated.get(next).filter(|(range, _)| range.contains(&at)).map_or(whole, |(_, shown)| *shown);
                if let Some(selector) = shown.selector(character) {
                    selectors.push((here + character.len_utf8(), selector));
                }
            }
            before = Some(character);
        }
        written.with(&selectors)
    }

    /// Whether a character of the text may be shown one way or the other by
    /// what a style says.
    pub(crate) fn has_selectors(&self) -> bool {
        let states = |shown: FontVariantEmoji| shown != FontVariantEmoji::Normal;
        (states(self.style.font_variant_emoji)
            || self.spans.iter().any(|span| span.style.font_variant_emoji.is_some_and(states)))
            && !self.text.is_ascii()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::fonts;
    use crate::{Span, Style, WhiteSpaceCollapse};

    fn paragraph(text: &str, font_variant_emoji: FontVariantEmoji) -> Paragraph {
        Paragraph::new(text, Style { font_variant_emoji, ..Style::default() })
    }

    fn written(paragraph: &Paragraph) -> String {
        paragraph.rewritten().map_or(paragraph.text.clone(), |own| own.paragraph.text)
    }

    #[test]
    fn a_character_that_is_both_is_set_with_the_selector_its_style_stands_for() {
        // A heart is text by default, and a watch an emoji.
        let text = "a❤⌚1";
        for (shown, set) in [
            (FontVariantEmoji::Normal, "a❤⌚1"),
            (FontVariantEmoji::Text, "a❤\u{FE0E}⌚\u{FE0E}1"),
            (FontVariantEmoji::Emoji, "a❤\u{FE0F}⌚\u{FE0F}1"),
            (FontVariantEmoji::Unicode, "a❤\u{FE0E}⌚\u{FE0F}1"),
        ] {
            let own = paragraph(text, shown);
            assert_eq!(written(&own), set, "{shown:?}");
            assert_eq!(written(&paragraph(set, shown)), set, "{shown:?}");
        }
        // What the author says stands, and an emoji written with several
        // characters is one already.
        for whole in ["❤\u{FE0F}", "1\u{20E3}", "\u{1F44D}\u{1F3FD}", "\u{1F1EF}\u{1F1F5}", "\u{1F468}\u{200D}\u{1F469}"] {
            assert_eq!(written(&paragraph(whole, FontVariantEmoji::Text)), whole, "{whole:?}");
        }
    }

    #[test]
    fn a_flag_whose_country_is_spelled_in_tags_stays_whole() {
        for country in ["gbeng", "gbsct", "gbwls"] {
            let tags = country.chars().map(|letter| char::from_u32(0xE0000 + letter as u32).unwrap());
            let flag: String = std::iter::once('\u{1F3F4}').chain(tags).chain(['\u{E007F}']).collect();
            let glyphs = |shown| {
                let layout = paragraph(&flag, shown).layout(&mut fonts());
                layout.runs.iter().flat_map(|run| &run.glyphs.glyphs).map(|glyph| glyph.id).collect::<Vec<_>>()
            };
            for shown in [FontVariantEmoji::Text, FontVariantEmoji::Emoji, FontVariantEmoji::Unicode] {
                assert_eq!(written(&paragraph(&flag, shown)), flag, "{country} {shown:?}");
                assert_eq!(glyphs(shown), glyphs(FontVariantEmoji::Normal), "{country} {shown:?}");
            }
        }
        // A black flag by itself is shown as it is asked to be.
        assert_eq!(written(&paragraph("\u{1F3F4}a", FontVariantEmoji::Text)), "\u{1F3F4}\u{FE0E}a");
    }

    #[test]
    fn what_a_layout_says_of_it_is_said_of_the_text_as_it_was_written() {
        let shown = Partial { font_variant_emoji: Some(FontVariantEmoji::Emoji), ..Partial::default() };
        let own = Paragraph { spans: vec![Span { range: 5..8, style: shown }], ..paragraph(" ❤ ❤ b", FontVariantEmoji::Text) };
        assert_eq!(written(&own), " ❤\u{FE0E} ❤\u{FE0F} b");
        let layout = own.layout(&mut fonts());
        let mut bytes: Vec<usize> = layout.glyphs().iter().map(|glyph| glyph.text).collect();
        bytes.dedup();
        assert_eq!((bytes, layout.lines[0].text.clone()), (vec![0, 1, 4, 5, 8, 9], 0..10));
        assert_eq!((layout.clusters(), layout.words()), (6, 3));
        // With its white space run together as well.
        let mut own = own;
        own.style.white_space_collapse = WhiteSpaceCollapse::Collapse;
        assert_eq!(written(&own), "❤\u{FE0E} ❤\u{FE0F} b");
        assert_eq!(own.layout(&mut fonts()).glyphs()[0].text, 1);
    }

    /// The families named here are those a Mac has.
    #[cfg(target_os = "macos")]
    #[test]
    fn a_family_of_emoji_draws_it_only_where_it_is_to_be_one() {
        let mut fonts = fonts();
        let drawn_in = |family: &str, shown, fonts: &mut crate::Fonts| {
            let own = Paragraph::new("❤", Style { family: family.into(), font_variant_emoji: shown, ..Style::default() });
            own.layout(fonts).runs[0].glyphs.font.clone()
        };
        let one = |family: &str, fonts: &mut crate::Fonts| drawn_in(family, FontVariantEmoji::Normal, fonts);
        let (emoji, text) = (one("Apple Color Emoji", &mut fonts), one("Menlo", &mut fonts));
        assert_ne!(emoji, text);
        for (shown, font) in [(FontVariantEmoji::Emoji, &emoji), (FontVariantEmoji::Text, &text), (FontVariantEmoji::Unicode, &text)] {
            for family in ["'Apple Color Emoji', Menlo", "Menlo, 'Apple Color Emoji'"] {
                assert_eq!(&drawn_in(family, shown, &mut fonts), font, "{shown:?} in {family}");
            }
        }
    }
}
