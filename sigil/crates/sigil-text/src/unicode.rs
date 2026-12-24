//! What Unicode says of a text before any font is involved: where a line
//! may break, where one cluster ends and the next starts, how a character
//! stands in a vertical column, and whether one is white space or ends its
//! line. Positions are byte offsets into the text.

use std::ops::Range;

use icu_properties::{CodePointMapData, CodePointSetData};
use icu_properties::props::{DefaultIgnorableCodePoint, EmojiPresentation, GeneralCategory, GeneralCategoryGroup, LineBreak, Script, VerticalOrientation};
use icu_properties::script::ScriptWithExtensions;
use icu_segmenter::options::{LineBreakOptions, WordBreakInvariantOptions};
use icu_segmenter::{GraphemeClusterSegmenter, LineSegmenter, WordSegmenter};

/// Every place in `text` a line may end, in order: the byte offset just
/// past the last character the line would hold. The end of the text is the
/// last, and the start is never one, so an empty text has none.
///
/// The places are those of the Unicode line breaking algorithm at its
/// strictest, so a small kana starts no line, and the scripts written
/// without spaces between words (Thai, Lao, Khmer, Myanmar) break between
/// the words of a dictionary.
pub(crate) fn line_breaks(text: &str) -> impl Iterator<Item = usize> + '_ {
    // The segmenter reports the start of the text first, which is no place
    // a line can end.
    LineSegmenter::new_dictionary(LineBreakOptions::default()).segment_str(text).skip(1)
}

/// The byte offsets between the grapheme clusters of `text`, in order:
/// the first is 0 and the last is the length of the text, and the clusters
/// are the ranges between neighbours. An empty text answers with 0 alone.
///
/// A cluster is what a reader takes for one character: a base and its
/// combining marks, a Hangul syllable, a pair of regional indicators, or
/// an emoji joined by zero-width joiners.
pub(crate) fn grapheme_boundaries(text: &str) -> impl Iterator<Item = usize> + '_ {
    GraphemeClusterSegmenter::new().segment_str(text)
}

/// The words of `text` and what stands between them, in order, each by its
/// bytes. A script written without spaces is not parted into its words.
pub(crate) fn words(text: &str) -> impl Iterator<Item = Range<usize>> + '_ {
    let mut from = 0;
    let ends = WordSegmenter::new_for_non_complex_scripts(WordBreakInvariantOptions::default()).segment_str(text).skip(1);
    ends.map(move |end| std::mem::replace(&mut from, end)..end)
}

/// How a character stands in a vertical column.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Orientation {
    /// Upright, shaped top to bottom.
    Upright,
    /// Turned a quarter clockwise, shaped as a horizontal line would be.
    Sideways,
}

/// How a character stands in a vertical column when nothing overrides it.
///
/// Only the characters whose vertical orientation is rotated lie sideways.
/// Those that are transformed, rotated or upright (brackets, the prolonged
/// sound mark, the ideographic comma) stand upright: a face shaping top to
/// bottom substitutes the vertical forms that turn or move them.
pub(crate) fn orientation(character: char) -> Orientation {
    match CodePointMapData::<VerticalOrientation>::new().get(character) {
        VerticalOrientation::Rotated => Orientation::Sideways,
        _ => Orientation::Upright,
    }
}

/// Whether a character is one of those Chinese and Japanese are written in,
/// which stand side by side with no spaces between words: Han characters,
/// kana and bopomofo, and the marks and full-width forms among them. Korean
/// parts its words with spaces, and its letters are none of these.
pub(crate) fn is_ideographic(character: char) -> bool {
    matches!(
        character,
        '\u{2E80}'..='\u{312F}'
            | '\u{3190}'..='\u{31FF}'
            | '\u{3220}'..='\u{325F}'
            | '\u{3280}'..='\u{9FFF}'
            | '\u{F900}'..='\u{FAFF}'
            | '\u{FE30}'..='\u{FE4F}'
            | '\u{FF01}'..='\u{FF9F}'
            | '\u{FFE0}'..='\u{FFE6}'
            | '\u{1AFF0}'..='\u{1B16F}'
            | '\u{20000}'..='\u{3FFFD}'
    )
}

/// Whether a character is one of the two sets of kana, the mark that lengthens
/// one among them, or a kana of half the width.
pub(crate) fn is_kana(character: char) -> bool {
    matches!(
        character,
        '\u{3041}'..='\u{309F}'
            | '\u{30A1}'..='\u{30FF}'
            | '\u{31F0}'..='\u{31FF}'
            | '\u{FF66}'..='\u{FF9F}'
            | '\u{1AFF0}'..='\u{1B16F}'
    )
}

/// Whether a character is a mark that parts or encloses text: one of Unicode's
/// categories of punctuation.
pub(crate) fn is_punctuation(character: char) -> bool {
    GeneralCategoryGroup::Punctuation.contains(CodePointMapData::<GeneralCategory>::new().get(character))
}

/// Whether a mark of emphasis is set beside a character: beside none that is
/// blank or a control, and beside no punctuation but the marks that stand for a
/// word, such as an ampersand or a per cent sign.
pub(crate) fn is_emphasized(character: char) -> bool {
    use GeneralCategory as Category;
    match CodePointMapData::<GeneralCategory>::new().get(character) {
        Category::Unassigned | Category::Control | Category::Format => false,
        own if GeneralCategoryGroup::Separator.contains(own) => false,
        own if GeneralCategoryGroup::Punctuation.contains(own) => matches!(
            character,
            '#' | '%' | '&' | '@' | '\u{A7}' | '\u{B6}'
                | '\u{609}' | '\u{60A}' | '\u{66A}'
                | '\u{2030}' | '\u{2031}' | '\u{204A}' | '\u{204B}' | '\u{2053}'
                | '\u{303D}'
                | '\u{FE5F}' | '\u{FE60}' | '\u{FE6A}' | '\u{FE6B}'
                | '\u{FF03}' | '\u{FF05}' | '\u{FF06}' | '\u{FF20}'
        ),
        _ => true,
    }
}

/// Whether a character shows nothing and takes no room where a face has no
/// glyph for it, as a joiner does.
pub(crate) fn is_ignorable(character: char) -> bool {
    CodePointSetData::new::<DefaultIgnorableCodePoint>().contains(character)
}

/// Whether a character is of a script whose letters join, so that room
/// between two would part them, by the CSS list of cursive scripts. The marks
/// and the digits such a script has of its own are of it.
pub(crate) fn is_cursive(character: char) -> bool {
    const CURSIVE: [Script; 7] = [
        Script::Arabic,
        Script::HanifiRohingya,
        Script::Mandaic,
        Script::Mongolian,
        Script::Nko,
        Script::PhagsPa,
        Script::Syriac,
    ];
    let scripts = ScriptWithExtensions::new();
    // No character below them is of any.
    character >= '\u{300}' && CURSIVE.into_iter().any(|script| scripts.has_script(character, script))
}

/// Whether a character is white space that separates words: the space
/// separators, the line and paragraph separators, the controls tab through
/// carriage return, the information separators U+001C to U+001F, and next
/// line. The no-break spaces (U+00A0, U+2007, U+202F) are not, because
/// they hold two words together.
pub(crate) fn is_white_space(character: char) -> bool {
    match character {
        '\t'..='\r' | '\u{1C}'..='\u{1F}' | '\u{85}' => true,
        '\u{A0}' | '\u{2007}' | '\u{202F}' => false,
        _ => matches!(
            CodePointMapData::<GeneralCategory>::new().get(character),
            GeneralCategory::SpaceSeparator | GeneralCategory::LineSeparator | GeneralCategory::ParagraphSeparator
        ),
    }
}

/// Whether a character is an emoji where nothing says how it is shown.
pub(crate) fn is_emoji(character: char) -> bool {
    CodePointSetData::new::<EmojiPresentation>().contains(character)
}

/// Whether a character keeps a box beside it on its line: one that holds the
/// characters on both sides of it together, but for the no-break space, beside
/// which a line may break where a box stands.
pub(crate) fn joins_a_box(character: char) -> bool {
    character != '\u{A0}'
        && matches!(
            CodePointMapData::<LineBreak>::new().get(character),
            LineBreak::Glue | LineBreak::WordJoiner | LineBreak::ZWJ
        )
}

/// Whether a character forces a line to end after itself: a line-break
/// class that breaks unconditionally, which is the vertical tab, form feed,
/// line and paragraph separators (class BK), carriage return, line feed and
/// next line.
pub(crate) fn is_hard_line_break(character: char) -> bool {
    matches!(
        CodePointMapData::<LineBreak>::new().get(character),
        LineBreak::MandatoryBreak | LineBreak::CarriageReturn | LineBreak::LineFeed | LineBreak::NextLine
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_line_breaks_after_a_space_between_ideographs_and_at_the_end_of_the_text() {
        let table: [(&str, &[usize]); 9] = [
            ("one two\nthree", &[4, 8, 13]),
            ("word", &[4]),
            ("", &[]),
            // A carriage return and line feed together are one break.
            ("a\r\nb", &[3, 4]),
            ("中文字", &[3, 6, 9]),
            // Not at a no-break space, and right after a soft hyphen.
            ("a\u{A0}b c", &[5, 6]),
            ("co\u{AD}op", &[4, 6]),
            // A small kana starts no line.
            ("\u{3068}\u{3063}\u{3066}", &[6, 9]),
            // Five words with no spaces between them: ภาษา ไทย ง่าย นิด เดียว.
            ("ภาษาไทยง่ายนิดเดียว", &[12, 21, 33, 42, 57]),
        ];
        for (text, breaks) in table {
            assert_eq!(line_breaks(text).collect::<Vec<_>>(), breaks, "{text:?}");
        }
    }

    #[test]
    fn grapheme_clusters_are_what_a_reader_calls_characters() {
        assert_eq!(grapheme_boundaries("e\u{0301}x").collect::<Vec<_>>(), [0, 3, 4]);
        assert_eq!(grapheme_boundaries("\u{1F1EF}\u{1F1F5}").collect::<Vec<_>>(), [0, 8]);
        assert_eq!(grapheme_boundaries("").collect::<Vec<_>>(), [0]);
        let family = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}";
        assert_eq!(grapheme_boundaries(family).collect::<Vec<_>>(), [0, family.len()]);
    }

    #[test]
    fn each_character_says_whether_a_column_stands_it_upright_or_turns_it() {
        // The ideographic comma, the prolonged sound mark and the corner
        // bracket stand upright for the face's vertical form to turn.
        for character in ['中', '\u{3001}', '\u{30FC}', '\u{300C}'] {
            assert_eq!(orientation(character), Orientation::Upright, "{character}");
        }
        for character in ['a', '('] {
            assert_eq!(orientation(character), Orientation::Sideways, "{character}");
        }
    }

    #[test]
    fn chinese_and_japanese_are_written_in_their_own_characters_and_korean_is_not() {
        for character in ['中', 'あ', 'ア', 'ㄅ', '々', '\u{30FC}', '。', '「', '\u{3000}', '（', '𠮷'] {
            assert!(is_ideographic(character), "{character}");
        }
        for character in ['a', '(', '한', 'ㄱ', ' ', '\u{2014}', '\u{1F642}', '\u{FFFC}'] {
            assert!(!is_ideographic(character), "{character}");
        }
    }

    #[test]
    fn a_script_whose_letters_join_has_its_marks_and_digits_too() {
        // Two letters, one that lengthens a join, a mark and a digit.
        for character in ['\u{628}', '\u{712}', '\u{640}', '\u{64B}', '\u{660}'] {
            assert!(is_cursive(character), "{character:?}");
        }
        for character in ['a', ' ', '1', '\u{5D0}', '中', '\u{301}'] {
            assert!(!is_cursive(character), "{character:?}");
        }
    }

    #[test]
    fn white_space_excludes_the_no_break_spaces() {
        for character in [' ', '\t', '\n', '\u{3000}'] {
            assert!(is_white_space(character), "{character:?}");
        }
        for character in ['\u{A0}', '\u{2007}', '\u{202F}', 'a'] {
            assert!(!is_white_space(character), "{character:?}");
        }
    }

    #[test]
    fn every_character_that_must_end_its_line_says_so_and_no_other_does() {
        for character in ['\n', '\r', '\u{85}', '\u{2028}', '\u{2029}', '\u{B}', '\u{C}'] {
            assert!(is_hard_line_break(character), "{character:?}");
        }
        for character in [' ', '\t', 'a'] {
            assert!(!is_hard_line_break(character), "{character:?}");
        }
    }
}
