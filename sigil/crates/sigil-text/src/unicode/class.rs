//! The small questions asked of one character: whether it is white space
//! that ends a word, whether it forces a line to end, whether it takes the
//! face of the text around it, whether it is a letter, and the few single
//! characters the engine treats specially by name.

use icu_properties::props::{GeneralCategory, GeneralCategoryGroup, LineBreak, WhiteSpace};
use icu_properties::{CodePointMapData, CodePointSetData};

/// The character tab, whose glue advances to the next tab stop instead of
/// being measured.
pub const TAB: char = '\t';

/// The soft hyphen: a place a word may be broken, drawn as a hyphen only
/// when a line ends there.
pub const SOFT_HYPHEN: char = '\u{00AD}';

/// The object replacement character, which stands in the text for an
/// object placed inline, such as an image.
pub const OBJECT_REPLACEMENT: char = '\u{FFFC}';

/// Whether a character is white space that separates words: the space
/// separators, the line and paragraph separators, the controls tab through
/// carriage return, the information separators U+001C to U+001F, and next
/// line. The no-break spaces (U+00A0, U+2007, U+202F) are not, because
/// they hold two words together.
pub fn is_white_space(character: char) -> bool {
    match character {
        '\t'..='\r' | '\u{1C}'..='\u{1F}' | '\u{85}' => true,
        '\u{A0}' | '\u{2007}' | '\u{202F}' => false,
        _ => matches!(
            CodePointMapData::<GeneralCategory>::new().get(character),
            GeneralCategory::SpaceSeparator | GeneralCategory::LineSeparator | GeneralCategory::ParagraphSeparator
        ),
    }
}

/// Whether a character forces a line to end after itself: a line-break
/// class that breaks unconditionally, which is the vertical tab, form feed,
/// line and paragraph separators (class BK), carriage return, line feed and
/// next line.
///
/// It is a question about the character. Whether a given place in a text is
/// a mandatory break is [`LineBreak::mandatory`](super::LineBreak), which
/// also sees that a carriage return and line feed together are one break.
pub fn is_hard_line_break(character: char) -> bool {
    matches!(
        CodePointMapData::<LineBreak>::new().get(character),
        LineBreak::MandatoryBreak | LineBreak::CarriageReturn | LineBreak::LineFeed | LineBreak::NextLine
    )
}

/// Whether a character never causes a change of face and is drawn in the
/// face of the text it sits in: the joiners, the variation selectors
/// U+FE00 to U+FE0F, white space (the Unicode property, no-break spaces
/// included), every mark, controls and format characters.
pub fn inherits_face(character: char) -> bool {
    if matches!(character, '\u{200C}' | '\u{200D}' | '\u{FE00}'..='\u{FE0F}') {
        return true;
    }
    if CodePointSetData::new::<WhiteSpace>().contains(character) {
        return true;
    }
    let category = CodePointMapData::<GeneralCategory>::new().get(character);
    GeneralCategoryGroup::Mark.contains(category)
        || matches!(category, GeneralCategory::Control | GeneralCategory::Format)
}

/// Whether a character is a letter (general category L): every script's
/// letters, including those of scripts that have no case.
pub fn is_letter(character: char) -> bool {
    GeneralCategoryGroup::Letter.contains(CodePointMapData::<GeneralCategory>::new().get(character))
}

/// Whether a character is an upper-case letter (general category Lu). A
/// title-case letter is not: a digraph whose first half alone is a capital
/// is a letter of its own.
pub fn is_upper_case(character: char) -> bool {
    CodePointMapData::<GeneralCategory>::new().get(character) == GeneralCategory::UppercaseLetter
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_no_break_space_holds_words_together_but_takes_the_face_around_it() {
        assert!(!is_white_space('\u{A0}'));
        assert!(inherits_face('\u{A0}'));
    }

    #[test]
    fn the_named_characters_are_the_ones_their_names_say() {
        assert_eq!(TAB as u32, 0x09);
        assert!(inherits_face(SOFT_HYPHEN));
        assert!(!inherits_face(OBJECT_REPLACEMENT));
    }
}
