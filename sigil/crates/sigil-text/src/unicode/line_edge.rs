//! The characters whose line-break class forbids them to open a line, and
//! those whose class forbids them to close one.
//!
//! These are listings of a class over the whole of Unicode, not where a
//! given text breaks: the line breaking algorithm already resolves these
//! classes against their neighbours. A convention that forbids more than
//! the algorithm does (keeping Japanese punctuation off a line's start)
//! narrows a listing to what it means.

use std::ops::RangeInclusive;

use icu_properties::CodePointMapData;
use icu_properties::props::LineBreak;

/// Every character whose line-break class may not open a line, ascending:
/// closing punctuation and parentheses, nonstarters, the small kana and
/// other conditional Japanese starters, exclamation and question marks,
/// and infix numeric separators.
pub fn line_start_prohibited() -> impl Iterator<Item = char> {
    characters_of(&[
        LineBreak::ClosePunctuation,
        LineBreak::CloseParenthesis,
        LineBreak::Nonstarter,
        LineBreak::ConditionalJapaneseStarter,
        LineBreak::Exclamation,
        LineBreak::InfixNumeric,
    ])
}

/// Every character whose line-break class may not close a line, ascending:
/// the opening punctuation.
pub fn line_end_prohibited() -> impl Iterator<Item = char> {
    characters_of(&[LineBreak::OpenPunctuation])
}

// Every character in one of `classes`, ascending. The ranges of each class
// are read from the property data, so a character Unicode adds to a class
// is listed without an edit here.
fn characters_of(classes: &[LineBreak]) -> impl Iterator<Item = char> + use<> {
    let map = CodePointMapData::<LineBreak>::new();
    let mut ranges: Vec<RangeInclusive<u32>> = classes
        .iter()
        .flat_map(|&class| map.iter_ranges_for_value(class))
        .collect();
    ranges.sort_unstable_by_key(|range| *range.start());
    ranges.into_iter().flatten().filter_map(char::from_u32)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_letter_may_open_and_close_a_line() {
        assert!(!line_start_prohibited().any(|character| character == 'a'));
        assert!(!line_end_prohibited().any(|character| character == 'a'));
    }
}
