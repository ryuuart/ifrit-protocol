//! Direction: the embedding level of each part of a text under the
//! Unicode bidirectional algorithm, and the order in which the items of a
//! line are seen once their levels are known. An even level reads left to
//! right, an odd one right to left.
//!
//! The algorithm reads its character classes from ICU's property data.

use std::ops::Range;

use icu_properties::CodePointMapData;
use icu_properties::props::BidiClass;
use unicode_bidi::{BidiInfo, Level};

/// The direction a paragraph asks to be read in.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum BaseDirection {
    /// The first character with a strong direction decides; left to right
    /// when there is none.
    #[default]
    Auto,
    /// The first character with a strong direction decides; right to left
    /// when there is none.
    AutoRightToLeft,
    /// Left to right, whatever the text.
    LeftToRight,
    /// Right to left, whatever the text.
    RightToLeft,
}

/// Whether a character can force a stretch of text to read right to left:
/// its bidirectional class is right-to-left, Arabic letter, or one of the
/// right-to-left embedding, override and isolate controls. A text with
/// none of these under a left-to-right or automatic base reads left to
/// right throughout.
pub fn forces_right_to_left(character: char) -> bool {
    // Nothing below the Hebrew block is right to left, and most text is
    // there, so it answers without a lookup.
    if character < '\u{0590}' {
        return false;
    }
    matches!(
        CodePointMapData::<BidiClass>::new().get(character),
        BidiClass::RightToLeft
            | BidiClass::ArabicLetter
            | BidiClass::RightToLeftEmbedding
            | BidiClass::RightToLeftOverride
            | BidiClass::RightToLeftIsolate
    )
}

/// The embedding levels of a text, one for each byte.
///
/// A text whose every byte is at one level says so without holding a level
/// for each byte, and that is the answer for any text read left to right.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Levels {
    /// Every byte of a text of `length` bytes is at `level`.
    Uniform {
        /// The level of the whole text.
        level: Level,
        /// The length of the text in bytes.
        length: usize,
    },
    /// The level of each byte, a character's level repeated for each of its
    /// bytes.
    Mixed(Vec<Level>),
}

impl Levels {
    /// The level of the character at a byte offset.
    ///
    /// # Panics
    ///
    /// When the levels are mixed and `offset` is past the text.
    pub fn at(&self, offset: usize) -> Level {
        match self {
            Levels::Uniform { level, .. } => *level,
            Levels::Mixed(levels) => levels[offset],
        }
    }

    /// The maximal stretches at one level, in order, covering the text
    /// without gaps. An empty text has none.
    pub fn runs(&self) -> impl Iterator<Item = (Range<usize>, Level)> + '_ {
        let (uniform, mixed) = match self {
            Levels::Uniform { level, length } => ((*length > 0).then_some((0..*length, *level)), &[][..]),
            Levels::Mixed(levels) => (None, levels.as_slice()),
        };
        let mut start = 0;
        let mixed = std::iter::from_fn(move || {
            let level = *mixed.get(start)?;
            let length = mixed[start..].iter().take_while(|&&next| next == level).count();
            let run = start..start + length;
            start += length;
            Some((run, level))
        });
        uniform.into_iter().chain(mixed)
    }
}

/// The embedding levels of `text` read in the direction `base` asks for.
///
/// Each paragraph of the text (a paragraph separator, a line feed, or a
/// carriage return alone or before a line feed ends one) is resolved on
/// its own, and the white space before a segment
/// separator or at a paragraph's end takes the paragraph's level. A text
/// with no character that [forces right to left](forces_right_to_left) is
/// uniform at level 0 without the algorithm being run under a
/// left-to-right or automatic base, and under
/// [`AutoRightToLeft`](BaseDirection::AutoRightToLeft) when each of its
/// paragraphs has a character with a strong direction.
pub fn levels(text: &str, base: BaseDirection) -> Levels {
    let uniform = |level| Levels::Uniform {
        level,
        length: text.len(),
    };
    let paragraph_level = match base {
        BaseDirection::Auto | BaseDirection::AutoRightToLeft => None,
        BaseDirection::LeftToRight => Some(Level::ltr()),
        BaseDirection::RightToLeft => Some(Level::rtl()),
    };
    if text.is_empty() {
        return uniform(Level::ltr());
    }
    let left_to_right_throughout = match base {
        BaseDirection::Auto | BaseDirection::LeftToRight => !text.chars().any(forces_right_to_left),
        BaseDirection::AutoRightToLeft => {
            !text.chars().any(forces_right_to_left) && every_paragraph_has_a_strong_character(text)
        }
        BaseDirection::RightToLeft => false,
    };
    if left_to_right_throughout {
        return uniform(Level::ltr());
    }

    let data = CodePointMapData::<BidiClass>::new();
    let info = BidiInfo::new_with_data_source(&data, text, paragraph_level);
    // Lines are not yet known, so each paragraph is taken as one line for
    // the rule that returns trailing white space to the paragraph's level.
    let mut levels = match info.paragraphs.as_slice() {
        [paragraph] => info.reordered_levels(paragraph, paragraph.range.clone()),
        paragraphs => {
            let mut levels = info.levels.clone();
            for paragraph in paragraphs {
                let range = paragraph.range.clone();
                levels[range.clone()].copy_from_slice(&info.reordered_levels(paragraph, range.clone())[range]);
            }
            levels
        }
    };
    for paragraph in &info.paragraphs {
        let range = paragraph.range.clone();
        // A line feed after a carriage return ends the paragraph the
        // carriage return ended, so it takes the carriage return's level,
        // where the algorithm would make it a paragraph of its own.
        if follows_carriage_return(text, &range) {
            levels[range.start] = levels[range.start - 1];
            continue;
        }
        // The algorithm falls back to left to right for a paragraph with
        // no strong character; under a base that falls back to right to
        // left, such a paragraph is resolved again on its own at level 1.
        if base == BaseDirection::AutoRightToLeft && !every_paragraph_has_a_strong_character(&text[range.clone()]) {
            let alone = BidiInfo::new_with_data_source(&data, &text[range.clone()], Some(Level::rtl()));
            let resolved = alone.reordered_levels(&alone.paragraphs[0], 0..range.len());
            levels[range].copy_from_slice(&resolved);
        }
    }
    match levels.first() {
        Some(&first) if levels.iter().all(|&level| level == first) => uniform(first),
        _ => Levels::Mixed(levels),
    }
}

/// Whether `range` of `text` is a paragraph made of a line feed alone
/// right after a carriage return.
fn follows_carriage_return(text: &str, range: &Range<usize>) -> bool {
    &text[range.clone()] == "\n" && text[..range.start].ends_with('\r')
}

/// Whether each paragraph of `text` has a character whose direction is
/// strong (left to right, right to left or Arabic letter) outside any
/// isolate, which is what decides an automatic paragraph's direction. A
/// carriage return and line feed together end one paragraph.
fn every_paragraph_has_a_strong_character(text: &str) -> bool {
    let data = CodePointMapData::<BidiClass>::new();
    let mut isolates = 0usize;
    let mut strong = false;
    let mut paragraph_open = false;
    let mut previous = None;
    for character in text.chars() {
        let after_carriage_return = previous == Some('\r');
        previous = Some(character);
        if character == '\n' && after_carriage_return {
            continue;
        }
        paragraph_open = true;
        match data.get(character) {
            BidiClass::LeftToRightIsolate | BidiClass::RightToLeftIsolate | BidiClass::FirstStrongIsolate => {
                isolates += 1;
            }
            BidiClass::PopDirectionalIsolate => isolates = isolates.saturating_sub(1),
            BidiClass::LeftToRight | BidiClass::RightToLeft | BidiClass::ArabicLetter if isolates == 0 => {
                strong = true;
            }
            BidiClass::ParagraphSeparator => {
                if !strong {
                    return false;
                }
                (isolates, strong, paragraph_open) = (0, false, false);
            }
            _ => {}
        }
    }
    strong || !paragraph_open
}

/// The order in which a line's items are seen, given the level of each in
/// logical order: the index of the item at each visual position, left to
/// right.
pub fn visual_order(levels: &[Level]) -> VisualOrder {
    // Reordering reverses only stretches at odd levels, so a line with none
    // is seen in the order it was written.
    if levels.iter().all(|level| level.is_ltr()) {
        VisualOrder::Logical(0..levels.len())
    } else {
        VisualOrder::Reordered(BidiInfo::reorder_visual(levels).into_iter())
    }
}

/// The logical indices of a line's items in visual order; made by
/// [`visual_order`].
#[derive(Clone, Debug)]
pub enum VisualOrder {
    /// The items are seen in the order they were written.
    Logical(Range<usize>),
    /// Some items are seen in another order.
    Reordered(std::vec::IntoIter<usize>),
}

impl Iterator for VisualOrder {
    type Item = usize;

    fn next(&mut self) -> Option<usize> {
        match self {
            VisualOrder::Logical(indices) => indices.next(),
            VisualOrder::Reordered(indices) => indices.next(),
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        match self {
            VisualOrder::Logical(indices) => indices.size_hint(),
            VisualOrder::Reordered(indices) => indices.size_hint(),
        }
    }
}

impl ExactSizeIterator for VisualOrder {}

#[cfg(test)]
mod tests {
    use super::*;

    fn level(number: u8) -> Level {
        Level::new(number).unwrap()
    }

    #[test]
    fn a_line_with_no_odd_level_is_seen_as_written() {
        let order = visual_order(&[level(0), level(2), level(0)]);
        assert!(matches!(order, VisualOrder::Logical(_)));
        assert_eq!(order.collect::<Vec<_>>(), [0, 1, 2]);
    }

    #[test]
    fn a_right_to_left_stretch_of_a_line_is_seen_reversed() {
        let order: Vec<usize> = visual_order(&[level(0), level(1), level(1), level(0)]).collect();
        assert_eq!(order, [0, 2, 1, 3]);
    }

    #[test]
    fn each_paragraph_of_an_automatic_text_takes_its_own_direction() {
        let text = "abc\n\u{5D0}\u{5D1}";
        let levels = levels(text, BaseDirection::Auto);
        assert_eq!(levels.at(0), level(0));
        assert_eq!(levels.at(4), level(1));
    }

    #[test]
    fn a_mixed_level_list_reads_back_as_runs() {
        let levels = Levels::Mixed(vec![level(0), level(0), level(1), level(0)]);
        let runs: Vec<_> = levels.runs().collect();
        assert_eq!(runs, [(0..2, level(0)), (2..3, level(1)), (3..4, level(0))]);
    }
}
