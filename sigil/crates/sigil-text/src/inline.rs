//! Boxes that stand in a line among its letters: the room a picture, a chip
//! or a drawing takes in running text, which its author draws.

use parley::PositionedInlineBox;

use crate::paragraph::{Ink, Reach};
use crate::{Layout, Paragraph, WritingMode};

/// The character of a text that a box stands in for.
pub const OBJECT: char = '\u{FFFC}';

/// Room for something an author draws in a line of text, in place of one
/// [`OBJECT`] of the text. Its width and height are as it stands on the
/// page, in a column too.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct InlineBox {
    pub width: f32,
    pub height: f32,
    pub vertical_align: VerticalAlign,
}

/// Where a box or a span stands against the line it is in. The names are those
/// of the CSS `vertical-align` property. A span stands with its own baseline
/// where a box does with its foot. In a column "up" is to the right, and the
/// baseline a box is raised from is the column's middle, which its own
/// middle stands on, unless the whole text lies on its side.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum VerticalAlign {
    /// Its foot this far above the baseline, or below it when negative.
    Raised(f32),
    /// The same in hundredths of the height of its line.
    Percentage(f32),
    /// Its foot where that of a subscript is.
    Sub,
    /// Its foot where that of a superscript is.
    Super,
    /// Its top at the top of the letters' face.
    TextTop,
    /// Its foot at the bottom of the letters' face.
    TextBottom,
    /// Its middle half the height of an x above the baseline.
    Middle,
    /// Its top at the top of the line.
    Top,
    /// Its foot at the bottom of the line.
    Bottom,
}

impl VerticalAlign {
    /// The value CSS writes as `text`: one of its names, a length above the
    /// baseline in the layout's units with `px` after it or without, or a
    /// percentage of the height of its line. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        Some(match text.trim() {
            "baseline" => Self::default(),
            "sub" => Self::Sub,
            "super" => Self::Super,
            "text-top" => Self::TextTop,
            "text-bottom" => Self::TextBottom,
            "middle" => Self::Middle,
            "top" => Self::Top,
            "bottom" => Self::Bottom,
            reach => match Reach::parse(reach)? {
                Reach::Length(distance) => Self::Raised(distance),
                Reach::Percentage(share) => Self::Percentage(share),
            },
        })
    }
}

impl Default for VerticalAlign {
    fn default() -> Self {
        Self::Raised(0.0)
    }
}

impl From<VerticalAlign> for parley::VerticalAlign {
    fn from(align: VerticalAlign) -> Self {
        match align {
            VerticalAlign::Raised(distance) => Self::length(distance),
            // How high a line is depends on the text round it, by which it
            // is a distance before it is handed on.
            VerticalAlign::Percentage(_) => Self::BASELINE,
            VerticalAlign::Sub => Self::SUB,
            VerticalAlign::Super => Self::SUPER,
            VerticalAlign::TextTop => Self::TEXT_TOP,
            VerticalAlign::TextBottom => Self::TEXT_BOTTOM,
            VerticalAlign::Middle => Self::MIDDLE,
            VerticalAlign::Top => Self::TOP,
            VerticalAlign::Bottom => Self::BOTTOM,
        }
    }
}

/// Where a box of a paragraph came to stand in its layout.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PlacedBox {
    /// Which of the paragraph's boxes it is.
    pub index: usize,
    pub line: usize,
    /// Its left and top edges.
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
}

impl PlacedBox {
    pub(crate) fn read(placed: &PositionedInlineBox, line: usize) -> Self {
        Self {
            index: placed.id as usize,
            line,
            x: placed.x,
            y: placed.y,
            width: placed.width,
            height: placed.height,
        }
    }

    /// The box in the column its line becomes, whose left edge is `left`
    /// when the line's bottom is `bottom`. A raised box stands on `middle`,
    /// the column's own, where its text stands upright.
    pub(crate) fn upend(self, align: VerticalAlign, left: f32, middle: Option<f32>, bottom: f32) -> Self {
        Self {
            x: match (align, middle) {
                (VerticalAlign::Raised(distance), Some(middle)) => middle + distance - self.height / 2.0,
                _ => left + bottom - self.y - self.height,
            },
            y: self.x,
            width: self.height,
            height: self.width,
            ..self
        }
    }
}

impl Paragraph {
    /// `boxes`, the paragraph's, as the shaper takes them, each at the next
    /// [`OBJECT`] of the text. A box with none left to stand at, as of text
    /// cut short, is left out.
    pub(crate) fn objects<'a>(&'a self, boxes: &'a [InlineBox]) -> impl Iterator<Item = parley::InlineBox> + 'a {
        let standing = self.writing_mode != WritingMode::HorizontalTb;
        self.text.match_indices(OBJECT).zip(boxes).enumerate().map(move |(id, ((index, _), object))| {
            let (width, height) =
                if standing { (object.height, object.width) } else { (object.width, object.height) };
            parley::InlineBox {
                id: id as u64,
                index,
                width,
                height,
                baseline: None,
                vertical_align: object.vertical_align.into(),
            }
        })
    }
}

/// Raises the boxes of text shaped for a column to where the characters
/// that stand upright are centred, so that a box thicker than its column
/// opens it on both sides alike. Where that is follows from the face, which
/// is known only once the text is shaped.
pub(crate) fn center_in_column(set: &mut parley::Layout<Ink>, boxes: &[InlineBox]) {
    let Some(face) = set.root_span_metrics() else {
        return;
    };
    let middle = (face.ascent - face.descent) / 2.0;
    let count = set.inline_boxes().len();
    for (index, object) in boxes.iter().enumerate().take(count) {
        if let VerticalAlign::Raised(distance) = object.vertical_align {
            set.edit_inline_box(index, |placed| {
                placed.vertical_align = parley::VerticalAlign::length(middle + distance - placed.height / 2.0);
            });
        }
    }
}

impl Layout {
    /// Leaves out the boxes of the lines from `most` on.
    pub(crate) fn drop_boxes_from(&mut self, most: usize) {
        self.boxes.retain(|placed| placed.line < most);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Fonts, LineHeight, Style, Wrap};

    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    /// Letters are six wide and a space three, on lines ten tall.
    fn paragraph(text: &str, boxes: &[InlineBox]) -> Paragraph {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        Paragraph { inline_boxes: boxes.to_vec(), ..Paragraph::new(text, style) }
    }

    fn sized(width: f32, height: f32) -> InlineBox {
        InlineBox { width, height, ..InlineBox::default() }
    }

    fn rects(layout: &Layout) -> Vec<(usize, usize, f32, f32)> {
        layout.boxes.iter().map(|placed| (placed.index, placed.line, placed.x, placed.y)).collect()
    }

    #[test]
    fn a_vertical_align_is_read_as_css_writes_it() {
        assert_eq!(VerticalAlign::parse("baseline"), Some(VerticalAlign::Raised(0.0)));
        assert_eq!(VerticalAlign::parse("text-top"), Some(VerticalAlign::TextTop));
        assert_eq!(VerticalAlign::parse("-3px"), Some(VerticalAlign::Raised(-3.0)));
        assert_eq!(VerticalAlign::parse("25%"), Some(VerticalAlign::Percentage(25.0)));
        for wrong in ["", "high", "Super", "inf", "NaN%"] {
            assert_eq!(VerticalAlign::parse(wrong), None, "{wrong:?}");
        }
    }

    #[test]
    fn a_box_takes_its_width_in_the_line_and_stands_on_the_baseline() {
        let layout = paragraph("a\u{FFFC}b", &[sized(20.0, 5.0)]).layout(&mut fonts());
        let xs: Vec<f32> = layout.glyphs().iter().map(|glyph| glyph.x).collect();
        assert_eq!((xs, layout.width), (vec![0.0, 26.0], 32.0));
        assert_eq!(rects(&layout), [(0, 0, 6.0, layout.lines[0].baseline - 5.0)]);
        assert_eq!(layout.height, 10.0);
    }

    #[test]
    fn a_box_goes_down_with_the_line_it_breaks_to_however_lines_are_chosen() {
        let boxes = [sized(12.0, 5.0), sized(12.0, 5.0)];
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let text = Paragraph { width: Some(34.0), wrap, ..paragraph("aaa \u{FFFC} bbb \u{FFFC}", &boxes) };
            let layout = text.layout(&mut fonts());
            let places: Vec<_> = rects(&layout).into_iter().map(|(index, line, x, _)| (index, line, x)).collect();
            assert_eq!(places, [(0, 0, 21.0), (1, 1, 21.0)], "{wrap:?}");
        }
    }

    #[test]
    fn a_box_takes_its_width_of_the_line_however_lines_are_chosen() {
        // With the box the first line is thirty-six wide, and with the word
        // after it fifty-four.
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let text = Paragraph { width: Some(50.0), wrap, ..paragraph("aaa \u{FFFC} bbb ccc", &[sized(12.0, 5.0)]) };
            let starts: Vec<usize> = text.layout(&mut fonts()).lines.iter().map(|line| line.text.start).collect();
            assert_eq!(starts, [0, 8], "{wrap:?}");
        }
    }

    #[test]
    fn a_line_breaks_beside_a_box_whatever_stands_there_but_a_character_that_joins() {
        // Three letters, a space and the box fill thirty-three, and what is
        // after it has no room.
        let ends = |before: &str, after: &str| {
            let text = format!("{before}\u{FFFC}{after}");
            let own = Paragraph { width: Some(34.0), ..paragraph(&text, &[sized(12.0, 5.0)]) };
            let layout = own.layout(&mut fonts());
            (layout.boxes[0].line, layout.lines.len())
        };
        // A mark that starts no line after a letter may start one after a box,
        // as on the web, and so may a no-break space.
        for after in [")", ",", "\u{a0}b", "b"] {
            assert_eq!(ends("aaa ", after), (0, 2), "{after:?}");
        }
        // What holds the characters on either side of it together holds a box
        // as well: a word joiner, a joiner, a narrow no-break space, a no-break
        // hyphen.
        for joins in ["\u{2060}", "\u{200d}", "\u{202f}", "\u{2011}"] {
            assert_eq!(ends("aaa ", &format!("{joins}b")), (1, 2), "{joins:?} after");
            assert_eq!(ends(&format!("aa aa{joins}"), ""), (1, 2), "{joins:?} before");
        }
        assert_eq!(ends("aaaaa", ""), (1, 2));
    }

    #[test]
    fn a_tall_box_opens_the_line_that_holds_it_and_no_other() {
        let text = Paragraph { width: Some(34.0), ..paragraph("aaa \u{FFFC} bbb ccc", &[sized(12.0, 40.0)]) };
        let layout = text.layout(&mut fonts());
        let heights: Vec<f32> = layout.lines.iter().map(|line| line.bottom - line.top).collect();
        assert!(heights[0] > 40.0 && heights[1..] == [10.0, 10.0], "{heights:?}");
        assert_eq!(layout.boxes[0].y, layout.lines[0].top);
    }

    #[test]
    fn a_box_is_raised_or_held_to_an_edge_of_its_line() {
        let top = |vertical_align| {
            let boxes = [InlineBox { width: 5.0, height: 4.0, vertical_align }];
            let layout = paragraph("a\u{FFFC}", &boxes).layout(&mut fonts());
            (layout.boxes[0].y, layout.lines[0].clone())
        };
        let (y, line) = top(VerticalAlign::Raised(2.0));
        assert_eq!(y, line.baseline - 6.0);
        let (y, line) = top(VerticalAlign::Top);
        assert_eq!(y, line.top);
        let (y, line) = top(VerticalAlign::Bottom);
        assert_eq!(y, line.bottom - 4.0);
    }

    #[test]
    fn boxes_past_the_last_line_set_are_left_out() {
        let boxes = [sized(12.0, 5.0), sized(12.0, 5.0)];
        for ellipsis in [None, Some("-".to_owned())] {
            let mut text = Paragraph { width: Some(34.0), ..paragraph("aaa \u{FFFC} bbb \u{FFFC}", &boxes) };
            text.max_lines = Some(1);
            let whole = ellipsis.is_none();
            text.ellipsis = ellipsis;
            let layout = text.layout(&mut fonts());
            assert!(layout.boxes.len() <= 1 && (!whole || layout.boxes.len() == 1), "{:?}", layout.boxes);
            assert_eq!(layout.lines.len(), 1);
        }
    }

    #[test]
    fn in_a_column_a_box_keeps_its_shape_and_takes_its_height() {
        let mut text = paragraph("a\u{FFFC}b", &[sized(5.0, 20.0)]);
        text.writing_mode = WritingMode::VerticalRl;
        let layout = text.layout(&mut fonts());
        let placed = layout.boxes[0];
        assert_eq!((placed.width, placed.height, placed.y), (5.0, 20.0, 6.0));
        assert_eq!(layout.height, 32.0);
    }

    #[test]
    fn in_a_column_a_box_stands_on_the_middle_the_upright_characters_do() {
        let set = |width: f32, vertical_align| {
            let style = Style {
                family: crate::testing::HAN_THEN_SANS.into(),
                size: 10.0,
                line_height: LineHeight::Multiple(2.0),
                ..Style::default()
            };
            let layout = Paragraph {
                inline_boxes: vec![InlineBox { width, height: 10.0, vertical_align }],
                writing_mode: WritingMode::VerticalRl,
                ..Paragraph::new("\u{4E2D}\u{FFFC}\u{3042}", style)
            }
            .layout(&mut fonts());
            let character = layout.glyphs()[0].x + 5.0;
            (layout.width, character, layout.boxes[0].x + width / 2.0)
        };
        // The column is twenty wide, and one with a wider box is as wide as it.
        assert_eq!(set(10.0, VerticalAlign::default()), (20.0, 10.0, 10.0));
        let (width, character, middle) = set(30.0, VerticalAlign::default());
        assert!((width - 30.0).abs() < 0.01 && (character - 15.0).abs() < 0.01, "{width} {character}");
        assert!((middle - 15.0).abs() < 0.01, "{middle}");
        assert_eq!(set(4.0, VerticalAlign::Raised(3.0)), (20.0, 10.0, 13.0));
    }

    #[test]
    fn a_box_of_another_size_is_another_shaped_text() {
        let mut fonts = fonts();
        assert_eq!(paragraph("\u{FFFC}", &[sized(5.0, 5.0)]).layout(&mut fonts).width, 5.0);
        assert_eq!(paragraph("\u{FFFC}", &[sized(9.0, 5.0)]).layout(&mut fonts).width, 9.0);
    }
}
