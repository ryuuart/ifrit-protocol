//! Marks that hang: a bracket, a quote or a stop at a line's edge that
//! stands past it, so that the letters are what line up.

use icu_properties::CodePointMapData;
use icu_properties::props::GeneralCategory;

/// Which marks hang past the edges of a line. The names are those of the
/// CSS `hanging-punctuation` property. The default hangs none.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct HangingPunctuation {
    /// An opening bracket or a quote at the start of the text's first line.
    pub first: bool,
    /// A closing bracket or a quote at the end of the text's last line.
    pub last: bool,
    /// A stop or a comma at the end of any line.
    pub end: HangingEnd,
}

/// When a stop or a comma at the end of a line hangs.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum HangingEnd {
    #[default]
    Never,
    /// Where the line has no room for it.
    Allow,
    /// Always.
    Force,
}

impl HangingPunctuation {
    /// The marks CSS's words name, in any order, or `None` for text that is
    /// not a value of the property: `none`, or one or more of `first`,
    /// `last`, and one of `allow-end` and `force-end`, each at most once.
    pub fn parse(text: &str) -> Option<Self> {
        let mut marks = Self::default();
        if text.trim() == "none" {
            return Some(marks);
        }
        for word in text.split_whitespace() {
            match word {
                "first" if !marks.first => marks.first = true,
                "last" if !marks.last => marks.last = true,
                "allow-end" if marks.end == HangingEnd::Never => marks.end = HangingEnd::Allow,
                "force-end" if marks.end == HangingEnd::Never => marks.end = HangingEnd::Force,
                _ => return None,
            }
        }
        (!marks.is_none()).then_some(marks)
    }

    pub(crate) fn is_none(self) -> bool {
        self == Self::default()
    }
}

/// Whether a character is a bracket or a quote that may hang before a line.
pub(crate) fn is_opening(character: char) -> bool {
    use GeneralCategory::{FinalPunctuation, InitialPunctuation, OpenPunctuation};
    is_plain_quote(character) || matches!(category(character), OpenPunctuation | InitialPunctuation | FinalPunctuation)
}

/// Whether a character is a bracket or a quote that may hang after a line.
pub(crate) fn is_closing(character: char) -> bool {
    use GeneralCategory::{ClosePunctuation, FinalPunctuation, InitialPunctuation};
    is_plain_quote(character) || matches!(category(character), ClosePunctuation | InitialPunctuation | FinalPunctuation)
}

/// Whether a character is one of the stops and commas CSS lets hang.
pub(crate) fn is_stop(character: char) -> bool {
    matches!(
        character,
        ',' | '.'
            | '\u{060C}'
            | '\u{06D4}'
            | '\u{3001}'
            | '\u{3002}'
            | '\u{FF0C}'
            | '\u{FF0E}'
            | '\u{FE50}'
            | '\u{FE51}'
            | '\u{FE52}'
            | '\u{FF61}'
            | '\u{FF64}'
    )
}

fn is_plain_quote(character: char) -> bool {
    matches!(character, '\'' | '"')
}

fn category(character: char) -> GeneralCategory {
    CodePointMapData::<GeneralCategory>::new().get(character)
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use super::*;
    use crate::{Align, Block, Direction, Exclusions, Fonts, Layout, Paragraph, Style, Wrap, WritingMode};

    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    /// Letters are six wide, a space three and a stop or a bracket four.
    fn paragraph(text: &str, width: f32, marks: &str) -> Paragraph {
        let style = Style { family: crate::testing::SANS.into(), size: 10.0, ..Style::default() };
        Paragraph {
            width: Some(width),
            hanging_punctuation: HangingPunctuation::parse(marks).unwrap(),
            ..Paragraph::new(text, style)
        }
    }

    /// Where each line starts in the text, its left edge and its width.
    fn lines(layout: &Layout) -> Vec<(usize, f32, f32)> {
        layout.lines.iter().map(|line| (line.text.start, line.left, line.width)).collect()
    }

    #[test]
    fn the_words_are_the_ones_css_has() {
        let marks = HangingPunctuation::parse("last force-end  first").unwrap();
        assert_eq!(marks, HangingPunctuation { first: true, last: true, end: HangingEnd::Force });
        assert_eq!(HangingPunctuation::parse("none"), Some(HangingPunctuation::default()));
        for text in ["", "none first", "first first", "allow-end force-end", "end"] {
            assert_eq!(HangingPunctuation::parse(text), None, "{text:?}");
        }
    }

    #[test]
    fn a_stop_with_no_room_hangs_past_the_line_it_ends() {
        let set = |marks, align| {
            lines(&Paragraph { align, ..paragraph("aaa bbb. ccc", 40.0, marks) }.layout(&mut fonts()))
        };
        assert_eq!(set("none", Align::Start), [(0, 0.0, 18.0), (4, 0.0, 22.0), (9, 0.0, 18.0)]);
        // The letters end at the edge or short of it, and the stop is past it.
        assert_eq!(set("allow-end", Align::Start), [(0, 0.0, 43.0), (9, 0.0, 18.0)]);
        assert_eq!(set("allow-end", Align::End), [(0, 1.0, 43.0), (9, 22.0, 18.0)]);
        assert_eq!(set("allow-end", Align::Center), [(0, 0.5, 43.0), (9, 11.0, 18.0)]);
        assert_eq!(set("allow-end", Align::Justify), [(0, 0.0, 44.0), (9, 0.0, 18.0)]);
    }

    #[test]
    fn a_stop_with_room_hangs_only_where_it_is_forced_to() {
        let set = |marks| lines(&Paragraph { align: Align::End, ..paragraph("aaa.", 40.0, marks) }.layout(&mut fonts()));
        assert_eq!(set("allow-end"), [(0, 18.0, 22.0)]);
        assert_eq!(set("force-end"), [(0, 22.0, 22.0)]);
        // The mark that ends a text is not one that ends a line.
        assert_eq!(set("last"), [(0, 18.0, 22.0)]);
    }

    #[test]
    fn brackets_hang_before_the_first_line_and_after_the_last() {
        let text = "(aaa) bbb\n(ccc)";
        let set = |marks, align| lines(&Paragraph { align, ..paragraph(text, 30.0, marks) }.layout(&mut fonts()));
        assert_eq!(set("first", Align::Start), [(0, -4.0, 26.0), (6, 0.0, 18.0), (10, 0.0, 26.0)]);
        assert_eq!(set("last", Align::End), [(0, 4.0, 26.0), (6, 12.0, 18.0), (10, 8.0, 26.0)]);
    }

    #[test]
    fn a_hung_stop_takes_no_room_however_the_lines_are_chosen() {
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let hung = Paragraph { wrap, ..paragraph("aaa bbb. ccc ddd.", 39.0, "allow-end") };
            assert_eq!(lines(&hung.layout(&mut fonts())), [(0, 0.0, 43.0), (9, 0.0, 43.0)], "{wrap:?}");
        }
    }

    #[test]
    fn marks_hang_in_a_flow_as_they_do_in_its_width() {
        for marks in ["first last", "allow-end", "first force-end last"] {
            for align in [Align::Start, Align::Center, Align::End, Align::Justify] {
                for direction in [Direction::Ltr, Direction::Rtl] {
                    let own = Paragraph { align, direction: Some(direction), last_line_indent: 2.0, ..paragraph("(aaa bbb.\nccc, ddd bbb. (ccc)", 40.0, marks) };
                    let plain = own.layout(&mut fonts());
                    let flowed = own.layout_in(&mut fonts(), &mut Block { width: 40.0, height: None });
                    assert_eq!(flowed.lines, plain.lines, "{marks} {align:?} {direction:?}");
                    assert_eq!(flowed.glyphs(), plain.glyphs(), "{marks} {align:?} {direction:?}");
                }
            }
        }
    }

    #[test]
    fn marks_hang_past_each_stretch_of_a_flow_and_take_none_of_its_width() {
        let mut flow = Exclusions::new(64.0, None);
        flow.exclude(&Rect::new(18.0, 0.0, 42.0, 10.0).to_path(0.1), 0.0);
        let mut own = paragraph("aaa. bbb. ccc", 64.0, "allow-end");
        own.style.line_height = crate::LineHeight::Multiple(1.0);
        let layout = own.layout_in(&mut fonts(), &mut flow);
        // The first stretch is as wide as the letters, and the second has room.
        assert_eq!(lines(&layout), [(0, 0.0, 22.0), (5, 42.0, 22.0), (10, 0.0, 18.0)]);
        own.hanging_punctuation.end = HangingEnd::Force;
        let mut block = Block { width: 18.0, height: None };
        let forced = Paragraph { align: Align::End, ..own }.layout_in(&mut fonts(), &mut block);
        assert_eq!((lines(&forced)[0], forced.width), ((0, 0.0, 22.0), 18.0));
    }

    #[test]
    fn a_stop_hangs_below_a_column() {
        let mut hung = paragraph("aaa.", 18.0, "allow-end");
        hung.writing_mode = WritingMode::VerticalRl;
        hung.align = Align::End;
        let layout = hung.layout(&mut fonts());
        assert_eq!((layout.lines.len(), layout.lines[0].top, layout.lines[0].bottom), (1, 0.0, 22.0));
    }

    #[test]
    fn an_ellipsis_stands_after_text_whose_marks_hang() {
        let mut clamped = paragraph("aaa bbb. ccc ddd eee", 40.0, "allow-end");
        clamped.max_lines = Some(2);
        clamped.ellipsis = Some("-".into());
        let layout = clamped.layout(&mut fonts());
        assert_eq!((layout.lines.len(), layout.lines[0].width), (2, 43.0));
    }
}
