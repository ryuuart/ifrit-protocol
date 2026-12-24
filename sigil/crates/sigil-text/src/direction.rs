//! Which way a text reads.

use icu_properties::CodePointMapData;
use icu_properties::props::BidiClass;
use parley::BaseDirection;

/// Which way the lines of a text read. The names are those of the CSS
/// `direction` property.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Direction {
    /// From left to right.
    Ltr,
    /// From right to left.
    Rtl,
}

/// What Parley reads of a direction that is stated, or that the text is to say.
pub(crate) fn base(direction: Option<Direction>) -> BaseDirection {
    match direction {
        None => BaseDirection::Auto,
        Some(Direction::Ltr) => BaseDirection::Ltr,
        Some(Direction::Rtl) => BaseDirection::Rtl,
    }
}

/// The direction of the first character of `text` that has one.
pub(crate) fn first_stated(text: &str) -> Option<Direction> {
    let classes = CodePointMapData::<BidiClass>::new();
    text.chars().find_map(|character| match classes.get(character) {
        BidiClass::LeftToRight => Some(Direction::Ltr),
        BidiClass::RightToLeft | BidiClass::ArabicLetter => Some(Direction::Rtl),
        _ => None,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN, SANS, fonts};
    use crate::{Align, HangingEnd, HangingPunctuation, Paragraph, SOFT_HYPHEN, Style, TextIndent, Wrap, WritingMode};

    /// Letters are six wide, a space three and a full stop four.
    fn paragraph(text: &str, direction: Option<Direction>) -> Paragraph {
        let family = format!("'{SANS}', '{HAN}'");
        let style = Style { family, size: 10.0, ..Style::default() };
        Paragraph { width: Some(50.0), direction, ..Paragraph::new(text, style) }
    }

    /// The bytes the glyphs of each line are of, from left to right, and where
    /// the line starts.
    fn set(paragraph: &Paragraph) -> Vec<(String, f32)> {
        let layout = paragraph.layout(&mut fonts());
        let mut lines: Vec<(Vec<(f32, char)>, f32)> = layout.lines.iter().map(|line| (Vec::new(), line.left)).collect();
        for glyph in layout.glyphs() {
            let character = paragraph.text[glyph.text..].chars().next().unwrap();
            lines[glyph.line].0.push((glyph.x, character));
        }
        lines
            .into_iter()
            .map(|(mut glyphs, left)| {
                glyphs.sort_by(|before, after| before.0.total_cmp(&after.0));
                let read: String = glyphs.into_iter().map(|(_, character)| character).collect();
                (read.trim().to_owned(), left)
            })
            .collect()
    }

    #[test]
    fn a_text_reads_as_it_is_told_to_or_as_its_first_letter_does() {
        let line = |text: &str, left: f32| vec![(text.to_owned(), left)];
        // A full stop is of no direction, and stands where the text ends.
        assert_eq!(set(&paragraph("ab.", None)), line("ab.", 0.0));
        assert_eq!(set(&paragraph("ab.", Some(Direction::Ltr))), line("ab.", 0.0));
        assert_eq!(set(&paragraph("ab.", Some(Direction::Rtl))), line(".ab", 34.0));
        assert_eq!(set(&paragraph("ab cd\nef", Some(Direction::Rtl))), [("ab cd".to_owned(), 23.0), ("ef".to_owned(), 38.0)]);
        assert_eq!(set(&paragraph("\u{5D0}.", None))[0].0, ".\u{5D0}");
        assert_eq!(set(&paragraph("\u{5D0}.", Some(Direction::Ltr)))[0], ("\u{5D0}.".to_owned(), 0.0));
        // The same text is shaped again for another direction.
        let mut one = fonts();
        let left = |direction, fonts: &mut _| paragraph("ab.", direction).layout(fonts).lines[0].left;
        assert_eq!([None, Some(Direction::Rtl), None].map(|direction| left(direction, &mut one)), [0.0, 34.0, 0.0]);
    }

    #[test]
    fn what_is_at_the_start_and_the_end_of_a_line_is_at_the_side_it_reads_from() {
        let right = |own: Paragraph| set(&Paragraph { direction: Some(Direction::Rtl), ..own });
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let own = |align| Paragraph { align, text_indent: TextIndent { length: 5.0, ..TextIndent::default() }, wrap, ..paragraph("abc", None) };
            assert_eq!(right(own(Align::Start))[0].1, 27.0, "{wrap:?}");
            assert_eq!(right(own(Align::End))[0].1, 0.0, "{wrap:?}");
            assert_eq!(right(own(Align::Left))[0].1, 0.0, "{wrap:?}");
        }
        // A hyphen is at the left of its line, and a stop hangs off it.
        let own = Paragraph { width: Some(24.0), ..paragraph(&format!("abc{SOFT_HYPHEN}def"), None) };
        assert_eq!(right(own)[0], (format!("{SOFT_HYPHEN}abc"), 2.0));
        let hangs = HangingPunctuation { end: HangingEnd::Force, ..HangingPunctuation::default() };
        let own = Paragraph { hanging_punctuation: hangs, width: Some(18.0), ..paragraph("abc.", None) };
        assert_eq!(right(own), [(".abc".to_owned(), -4.0)]);
    }

    #[test]
    fn a_column_read_the_other_way_starts_at_its_foot() {
        let own = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中中", Some(Direction::Rtl)) };
        let line = &own.layout(&mut fonts()).lines[0];
        assert_eq!((line.top, line.bottom), (30.0, 50.0));
    }
}
