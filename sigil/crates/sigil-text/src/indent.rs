//! How far in from the edge lines start.

use std::ops::Range;

use parley::IndentOptions;

use crate::paragraph::units;
use crate::{Paragraph, unicode};

/// Which lines start in from the edge, and by how much. The names are those of
/// the parts of the CSS `text-indent` property.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct TextIndent {
    /// How far. Below nought a line starts before the edge.
    pub length: f32,
    /// Whether every other line does, and not those that would.
    pub hanging: bool,
    /// Whether the first line of every paragraph of the text does, as the
    /// first of the text does. A line break in the text ends a paragraph.
    pub each_line: bool,
}

impl TextIndent {
    /// The value CSS writes as `text`: a length, a number of the layout's units
    /// with `px` after it or without, and beside it, in any order, `hanging`,
    /// `each-line` or both. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut length = None;
        let mut indent = Self::default();
        for word in text.split_whitespace() {
            match word {
                "hanging" if !indent.hanging => indent.hanging = true,
                "each-line" if !indent.each_line => indent.each_line = true,
                _ if length.is_none() => length = Some(units(word)?),
                _ => return None,
            }
        }
        length.map(|length| Self { length, ..indent })
    }

    pub(crate) fn options(self) -> IndentOptions {
        IndentOptions { each_line: self.each_line, hanging: self.hanging }
    }

    /// What of it a line takes that is the first of its paragraph or not, and
    /// that paragraph the first of the text or not.
    pub(crate) fn of(self, first: bool, opens_text: bool) -> f32 {
        if (first && (opens_text || self.each_line)) != self.hanging { self.length } else { 0.0 }
    }
}

impl Paragraph {
    /// How far in the line that holds the bytes in `line` begins.
    pub(crate) fn indent_at(&self, line: &Range<usize>) -> f32 {
        let breaks = |at: usize| self.text[..at].chars().next_back().is_some_and(unicode::is_hard_line_break);
        let first = line.start == 0 || breaks(line.start);
        let last = line.end >= self.text.len() || breaks(line.end);
        self.text_indent.of(first, line.start == 0) + if last { self.last_line_indent } else { 0.0 }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::fonts;
    use crate::{Align, Block, Direction, Layout, OverflowWrap, ShapedParagraph, Style, Wrap};

    /// Letters are six wide and a space three, so three words of three letters
    /// fill sixty.
    fn paragraph(text: &str, text_indent: TextIndent) -> Paragraph {
        let style = Style { family: crate::testing::SANS.into(), size: 10.0, ..Style::default() };
        Paragraph { text_indent, width: Some(40.0), ..Paragraph::new(text, style) }
    }

    /// Where each line starts, and at which byte.
    fn lefts(layout: &Layout) -> Vec<(f32, usize)> {
        layout.lines.iter().map(|line| (line.left, line.text.start)).collect()
    }

    /// Two paragraphs, each of a line of two words and one of one.
    const TWO: &str = "aaa bbb ccc\nddd eee fff";

    #[test]
    fn an_indent_is_read_as_css_writes_one() {
        let indent = |length, hanging, each_line| Some(TextIndent { length, hanging, each_line });
        assert_eq!(TextIndent::parse("24px"), indent(24.0, false, false));
        assert_eq!(TextIndent::parse(" -3.5 "), indent(-3.5, false, false));
        assert_eq!(TextIndent::parse("hanging 24px"), indent(24.0, true, false));
        assert_eq!(TextIndent::parse("each-line 0 hanging"), indent(0.0, true, true));
        for wrong in ["", "hanging", "24px 8px", "24px hanging hanging", "8%", "2em", "infpx", "far"] {
            assert_eq!(TextIndent::parse(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn a_first_line_out_from_the_others_holds_what_it_has_room_for_however_the_breaks_are_chosen() {
        let fonts = &mut fonts();
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let mut starts = |text: &str, width: f32, text_indent: TextIndent| {
                let mut own = Paragraph { width: Some(width), wrap, ..paragraph(text, text_indent) };
                own.style.overflow_wrap = OverflowWrap::BreakWord;
                lefts(&own.layout(fonts)).into_iter().map(|(_, start)| start).collect::<Vec<_>>()
            };
            let hanging = |length| TextIndent { length, hanging: true, each_line: false };
            assert_eq!(starts("abcdefgh", 30.0, hanging(14.0)), [0, 5, 7], "{wrap:?}");
            assert_eq!(starts("a bb cc", 36.0, hanging(20.0)), [0], "{wrap:?}");
            // And one that starts before the edge, where the others are at it.
            let out = TextIndent { length: -14.0, ..TextIndent::default() };
            assert_eq!(starts("abcdefgh", 16.0, out), [0, 5, 7], "{wrap:?}");
        }
    }

    #[test]
    fn a_line_starts_in_where_the_indent_is_its_own() {
        let four = "aaa bbb ccc ddd\neee fff ggg hhh";
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let set = |hanging, each_line| {
                let own = paragraph(four, TextIndent { length: 1.0, hanging, each_line });
                lefts(&Paragraph { wrap, ..own }.layout(&mut fonts()))
            };
            // The first line of the text, or of each of its paragraphs.
            assert_eq!(set(false, false), [(1.0, 0), (0.0, 8), (0.0, 16), (0.0, 24)], "{wrap:?}");
            assert_eq!(set(false, true), [(1.0, 0), (0.0, 8), (1.0, 16), (0.0, 24)], "{wrap:?}");
            // And every line but those.
            assert_eq!(set(true, false), [(0.0, 0), (1.0, 8), (1.0, 16), (1.0, 24)], "{wrap:?}");
            assert_eq!(set(true, true), [(0.0, 0), (1.0, 8), (0.0, 16), (1.0, 24)], "{wrap:?}");
        }
        // The indent is room a line does not have, in a flow as well.
        let own = paragraph(TWO, TextIndent { length: 7.0, ..TextIndent::default() });
        let expected = [(7.0, 0), (0.0, 4), (0.0, 12), (0.0, 20)];
        assert_eq!(lefts(&own.layout(&mut fonts())), expected);
        assert_eq!(lefts(&own.layout_in(&mut fonts(), &mut Block { width: 40.0, height: None })), expected);
    }

    #[test]
    fn the_last_line_of_a_paragraph_has_an_indent_of_its_own() {
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let set = |text: &str, last_line_indent, width| {
                Paragraph { wrap, last_line_indent, width, ..paragraph(text, TextIndent::default()) }.layout(&mut fonts())
            };
            assert_eq!(lefts(&set(TWO, 5.0, Some(40.0))), [(0.0, 0), (5.0, 8), (0.0, 12), (5.0, 20)], "{wrap:?}");
            // A line that has no room for it is not the last.
            assert_eq!(lefts(&set("aaa bbb", 1.0, Some(40.0))), [(1.0, 0)], "{wrap:?}");
            assert_eq!(lefts(&set("aaa bbb", 5.0, Some(40.0))), [(0.0, 0), (5.0, 4)], "{wrap:?}");
        }
        let own = Paragraph { last_line_indent: 5.0, ..paragraph(TWO, TextIndent { length: 2.0, ..TextIndent::default() }) };
        let own = Paragraph { width: Some(41.0), ..own };
        // A paragraph of one line has it with the first line's.
        let one = Paragraph { text: "aaa".into(), ..own.clone() }.layout(&mut fonts());
        assert_eq!((lefts(&one), one.width), (vec![(7.0, 0)], 25.0));
        // With no width to break at the text is as wide as its widest line.
        let free = Paragraph { width: None, ..own.clone() }.layout(&mut fonts());
        assert_eq!((lefts(&free), free.width), (vec![(7.0, 0), (5.0, 12)], 67.0));
        // In a flow, and however it is held.
        let flowed = own.layout_in(&mut fonts(), &mut Block { width: 41.0, height: None });
        let expected = [(2.0, 0), (5.0, 8), (0.0, 12), (5.0, 20)];
        assert_eq!(lefts(&flowed), expected);
        let mut held = ShapedParagraph::new(own.clone());
        assert_eq!(held.measure(Some(41.0), &mut fonts()), None);
        assert_eq!(lefts(&held.layout(Some(41.0), &mut fonts())), expected);
        // Lines stand between the edges it leaves them, from whichever side.
        let right = |align| Paragraph { align, ..own.clone() };
        assert_eq!(lefts(&right(Align::End).layout(&mut fonts()))[1], (23.0, 8));
        assert_eq!(lefts(&right(Align::Center).layout(&mut fonts()))[1], (14.0, 8));
        let other = Paragraph { direction: Some(Direction::Rtl), ..own }.layout(&mut fonts());
        assert_eq!(lefts(&other)[1], (18.0, 8));
    }
}
