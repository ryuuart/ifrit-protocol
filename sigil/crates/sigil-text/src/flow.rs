//! Where lines may go.
//!
//! A line of text is not always the full width of a rectangle. A [`Flow`]
//! is asked, one band at a time going down, which stretches of that band
//! text may fill, and a paragraph set in a flow puts a line in each
//! stretch. A column, a column with pictures cut out of it, and a shape
//! of an author's own are the same thing to the paragraph.
//!
//! A flow is asked in the terms of the lines: along them, and from one to the
//! next. For a text in columns, along is down the page and the next is at the
//! left, or at the right, so that a band is a strip of the page from its head to
//! its foot.

use sigil_picture::kurbo::{Affine, BezPath, Join, Stroke, StrokeOpts, stroke};

use crate::WritingMode;
use crate::band::{Edges, merge};

/// A stretch of a band open to text: where it starts along the lines, which is
/// along x but for text in columns, and how long it is.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Interval {
    pub start: f32,
    pub length: f32,
}

/// Somewhere text is set. What it says is of lines that run across, one below
/// another. A text in columns reads the same of columns, where what is left to
/// right is top to bottom and what is below is at the side the next column is.
pub trait Flow {
    /// The widest any stretch can be. A word too wide for a narrower
    /// stretch waits for a wider one; a word too wide for this overflows.
    fn width(&self) -> f32;

    /// The stretches open to text in the band whose top is `top` below
    /// the flow's own top and which is `height` tall, left to right. An
    /// empty list is a band with no room, and the paragraph tries the next
    /// one down. `None` is the end of the flow: what is not yet set stays
    /// unset. The same `top` is asked for again with another `height` where
    /// what is to stand there is not as high as it was taken to be.
    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>>;

    /// Where the top of the band last asked for, `top` down the flow,
    /// stands on the page. A flow that is one column answers `top`; one
    /// that is several columns end to end answers where that column put
    /// it.
    fn page_top(&self, top: f32) -> f32 {
        top
    }

    /// How far down the page the flow goes, where it ends. Columns that stack
    /// from the right start that far from its left. Those of a flow with no end
    /// start as far from there as they come to reach.
    fn height(&self) -> Option<f32> {
        None
    }
}

/// A column: every band is its full width, down to its height when it has
/// one.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Block {
    pub width: f32,
    pub height: Option<f32>,
}

impl Flow for Block {
    fn width(&self) -> f32 {
        self.width
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        if self.height.is_some_and(|limit| top + height > limit) {
            return None;
        }
        Some(vec![Interval {
            start: 0.0,
            length: self.width,
        }])
    }

    fn height(&self) -> Option<f32> {
        self.height
    }
}

/// A column with shapes cut out of it: text fills what the shapes leave,
/// on both sides of a shape that stands in the middle. [`Exclusions::on_page`]
/// is one for columns too.
#[derive(Clone, Debug, PartialEq)]
pub struct Exclusions {
    width: f32,
    height: Option<f32>,
    shapes: Vec<Edges>,
    /// Which way the lines it is for run on the page.
    pub(crate) writing_mode: WritingMode,
    /// A stretch shorter than this is left empty.
    pub least: f32,
}

impl Exclusions {
    /// Curves are followed to within this many units.
    const TOLERANCE: f64 = 0.05;

    /// A column `width` wide with nothing cut out of it yet, endless
    /// unless `height` says where it stops.
    pub fn new(width: f32, height: Option<f32>) -> Self {
        Self {
            width,
            height,
            shapes: Vec::new(),
            writing_mode: WritingMode::HorizontalTb,
            least: 1.0,
        }
    }

    /// A part of the page `width` wide and `height` tall, for text that runs as
    /// `writing_mode` says. Its columns are `height` long and fill the width from
    /// the right or from the left, and a shape cut out of it is where it is on
    /// the page.
    pub fn on_page(writing_mode: WritingMode, width: f32, height: f32) -> Self {
        let (long, deep) = if writing_mode.is_vertical() { (height, width) } else { (width, height) };
        Self { writing_mode, ..Self::new(long, Some(deep)) }
    }

    /// Lines `length` long that run as `writing_mode` says, one after another
    /// with no end. The page has its corner where the first line starts, so a
    /// shape cut out of one whose columns stack from the right has its x below
    /// nothing, as far to the left of that edge as it is.
    pub fn endless(writing_mode: WritingMode, length: f32) -> Self {
        Self { writing_mode, ..Self::new(length, None) }
    }

    /// Where a point of the page is along the lines and from one to the next.
    fn along_lines(&self) -> Option<Affine> {
        match self.writing_mode {
            WritingMode::HorizontalTb => None,
            WritingMode::VerticalLr => Some(Affine::new([0.0, 1.0, 1.0, 0.0, 0.0, 0.0])),
            WritingMode::VerticalRl => {
                Some(Affine::new([0.0, -1.0, 1.0, 0.0, 0.0, f64::from(self.height.unwrap_or(0.0))]))
            }
        }
    }

    /// Cuts `shape` out, filled by the non-zero rule so a hole in it stays
    /// open to text, with `margin` kept clear all round it: text stands
    /// off by that distance in every direction, so a corner comes out
    /// round.
    pub fn exclude(&mut self, shape: &BezPath, margin: f32) {
        let turned = self.along_lines().map(|turn| turn * shape.clone());
        let shape = turned.as_ref().unwrap_or(shape);
        self.shapes.push(Edges::of(shape, Self::TOLERANCE));
        if margin > 0.0 {
            let style = Stroke::new(f64::from(margin) * 2.0).with_join(Join::Round);
            let around = stroke(shape.elements().iter().copied(), &style, &StrokeOpts::default(), Self::TOLERANCE);
            self.shapes.push(Edges::of(&around, Self::TOLERANCE));
        }
    }
}

impl Flow for Exclusions {
    fn width(&self) -> f32 {
        self.width
    }

    fn height(&self) -> Option<f32> {
        self.height
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        if self.height.is_some_and(|limit| top + height > limit) {
            return None;
        }
        let (from, to) = (f64::from(top), f64::from(top + height));
        let taken = merge(self.shapes.iter().flat_map(|shape| shape.occupied(from, to)).collect());
        let mut open = Vec::new();
        let mut cursor = 0.0_f64;
        let width = f64::from(self.width);
        for (start, end) in taken {
            if start > cursor {
                open.push((cursor, start.min(width)));
            }
            cursor = cursor.max(end);
        }
        if cursor < width {
            open.push((cursor, width));
        }
        Some(
            open.into_iter()
                .filter(|(start, end)| end - start >= f64::from(self.least) && *start < width)
                .map(|(start, end)| Interval {
                    start: start as f32,
                    length: (end - start) as f32,
                })
                .collect(),
        )
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Point, Rect, Shape};

    use super::*;
    use crate::testing::{HAN_THEN_SANS, fonts};
    use crate::{
        Align, Frames, InitialLetter, Layout, LineHeight, Paragraph, Partial, Span, Style, TextAutospace, TextCombineUpright,
        TextEmphasisStyle, VerticalAlign,
    };

    #[test]
    fn a_shape_in_the_middle_leaves_a_stretch_on_either_side() {
        let mut flow = Exclusions::new(100.0, Some(60.0));
        flow.exclude(&Rect::new(40.0, 10.0, 60.0, 30.0).to_path(0.1), 0.0);
        let stretch = |start, length| Interval { start, length };
        assert_eq!(flow.band(0.0, 10.0).unwrap(), [stretch(0.0, 100.0)]);
        assert_eq!(flow.band(10.0, 10.0).unwrap(), [stretch(0.0, 40.0), stretch(60.0, 40.0)]);
        assert_eq!(flow.band(29.0, 10.0).unwrap(), [stretch(0.0, 40.0), stretch(60.0, 40.0)]);
        assert_eq!(flow.band(30.0, 10.0).unwrap(), [stretch(0.0, 100.0)]);
        assert_eq!(flow.band(55.0, 10.0), None);
    }

    #[test]
    fn a_margin_stands_text_off_all_round_and_a_sliver_is_left_empty() {
        let mut flow = Exclusions::new(100.0, None);
        flow.exclude(&Rect::new(40.0, 10.0, 60.0, 30.0).to_path(0.1), 5.0);
        let beside = flow.band(15.0, 10.0).unwrap();
        assert!((beside[0].length - 35.0).abs() < 0.1 && (beside[1].start - 65.0).abs() < 0.1, "{beside:?}");
        // The margin reaches above the shape too.
        assert_eq!(flow.band(0.0, 6.0).unwrap().len(), 2);
        assert_eq!(flow.band(0.0, 4.0).unwrap().len(), 1);

        let mut tight = Exclusions::new(100.0, None);
        tight.exclude(&Rect::new(0.5, 0.0, 100.0, 10.0).to_path(0.1), 0.0);
        assert_eq!(tight.band(0.0, 10.0).unwrap(), []);
    }

    /// Text in columns, each twenty wide and its characters ten tall.
    fn columns(text: &str, writing_mode: WritingMode) -> Paragraph {
        let style = Style {
            family: HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(2.0),
            text_autospace: TextAutospace::NONE,
            ..Style::default()
        };
        Paragraph { writing_mode, ..Paragraph::new(text, style) }
    }

    /// The left and the top of each column, and how far down it goes.
    fn places(layout: &Layout) -> Vec<(f32, f32, f32)> {
        layout.lines.iter().map(|line| (line.left, line.top, line.bottom)).collect()
    }

    #[test]
    fn columns_beside_a_rectangle_are_cut_to_it() {
        let text = "中あ".repeat(12);
        let beside = Rect::new(25.0, 20.0, 60.0, 50.0).to_path(0.1);
        let set = |mode| {
            let mut flow = Exclusions::on_page(mode, 80.0, 80.0);
            flow.exclude(&beside, 0.0);
            columns(&text, mode).layout_in(&mut fonts(), &mut flow)
        };
        // From the right, the first is clear of it and the next two have a head
        // over it and a foot under it.
        let from_right = set(WritingMode::VerticalRl);
        let expected = [(60.0, 0.0, 80.0), (40.0, 0.0, 20.0), (40.0, 50.0, 80.0), (20.0, 0.0, 20.0), (20.0, 50.0, 80.0), (0.0, 0.0, 60.0)];
        assert_eq!(places(&from_right), expected);
        assert_eq!((from_right.width, from_right.overflow), (80.0, None));
        // From the left, the second and the third.
        let from_left = set(WritingMode::VerticalLr);
        let expected = [(0.0, 0.0, 80.0), (20.0, 0.0, 20.0), (20.0, 50.0, 80.0), (40.0, 0.0, 20.0), (40.0, 50.0, 80.0), (60.0, 0.0, 60.0)];
        assert_eq!(places(&from_left), expected);
        // What there is no room for is left unset.
        let mut small = Exclusions::on_page(WritingMode::VerticalRl, 45.0, 80.0);
        let layout = columns(&text, WritingMode::VerticalRl).layout_in(&mut fonts(), &mut small);
        assert_eq!((places(&layout), layout.overflow), (vec![(25.0, 0.0, 80.0), (5.0, 0.0, 80.0)], Some(48)));
        // With no end they are as wide as they come to, and the shape is that far
        // from the edge the first starts at.
        for (mode, moved, bounded) in [(WritingMode::VerticalRl, -80.0, &from_right), (WritingMode::VerticalLr, 0.0, &from_left)] {
            let mut flow = Exclusions::endless(mode, 80.0);
            flow.exclude(&(Affine::translate((moved, 0.0)) * beside.clone()), 0.0);
            let layout = columns(&text, mode).layout_in(&mut fonts(), &mut flow);
            assert_eq!((places(&layout), layout.width), (places(bounded), 80.0), "{mode:?}");
        }
    }

    #[test]
    fn no_character_of_a_column_is_on_a_disc_it_goes_round() {
        let disc = Circle::new((70.0, 55.0), 30.0);
        for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
            let mut flow = Exclusions::on_page(mode, 160.0, 120.0);
            flow.exclude(&disc.to_path(0.01), 3.0);
            let mut own = columns(&"中ab あ中".repeat(12), mode);
            own.style.text_combine_upright = TextCombineUpright::All;
            for combined in [false, true] {
                if !combined {
                    own.style.text_combine_upright = TextCombineUpright::None;
                }
                let layout = own.layout_in(&mut fonts(), &mut flow);
                assert_eq!(layout.overflow, None);
                assert!(layout.lines.windows(2).any(|pair| pair[0].left == pair[1].left), "{mode:?}");
                for glyph in layout.glyphs() {
                    let Some(outline) = layout.glyph_outline(glyph.run, glyph.index, &[]).filter(|outline| !outline.is_empty()) else {
                        continue;
                    };
                    let own = outline.bounding_box() + sigil_picture::kurbo::Vec2::new(glyph.x.into(), glyph.y.into());
                    let near = Point::new(disc.center.x.clamp(own.x0, own.x1), disc.center.y.clamp(own.y0, own.y1));
                    assert!(near.distance(disc.center) > 32.9, "{mode:?} {own:?}");
                    assert!(own.x0 > -0.01 && own.x1 < 160.01 && own.y0 > -0.01 && own.y1 < 120.01, "{own:?}");
                }
            }
        }
    }

    #[test]
    fn columns_in_a_flow_of_one_width_are_as_they_are_in_that_width() {
        let plain = |mode| columns("中あ中ab あ中中あ12中あ中", mode);
        let spanned = |style: Partial| vec![Span { range: 3..6, style }];
        let same = |own: Paragraph| {
            let alone = Paragraph { width: Some(45.0), ..own.clone() }.layout(&mut fonts());
            let flowed = own.layout_in(&mut fonts(), &mut Block { width: 45.0, height: None });
            let read = |layout: &Layout| {
                let lines: Vec<_> = layout.lines.iter().map(|line| (line.text.clone(), line.left, line.width, line.top, line.bottom, line.baseline)).collect();
                let beside: Vec<_> = layout.annotations.iter().map(|own| (own.line, own.text.clone())).collect();
                (lines, layout.glyphs(), beside, (layout.width, layout.height), layout.overflow)
            };
            assert_eq!(read(&flowed), read(&alone), "{own:?}");
            assert_eq!(flowed.outline(), alone.outline());
        };
        for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
            let own = || plain(mode);
            same(own());
            same(Paragraph { align: Align::Justify, ..own() });
            same(Paragraph { max_lines: Some(2), ellipsis: Some("…".into()), ..own() });
            same(Paragraph { line_height_step: 15.0, ..own() });
            same(Paragraph { spans: spanned(Partial { text_emphasis_style: TextEmphasisStyle::parse("dot"), ..Partial::default() }), ..own() });
            same(Paragraph { spans: vec![Span { range: 0..3, style: Partial { initial_letter: Some(InitialLetter::new(2.0)), ..Partial::default() } }], ..own() });
            let raised = Partial { vertical_align: Some(VerticalAlign::Raised(12.0)), ..Partial::default() };
            same(Paragraph { spans: spanned(raised), ..own() });
            let mut combined = own();
            combined.style.text_combine_upright = TextCombineUpright::All;
            same(combined);
        }
    }

    #[test]
    fn columns_go_on_from_one_frame_into_the_next_where_the_page_has_it() {
        for (mode, expected) in [
            // Two at the right of the page, and the rest further left and lower.
            (WritingMode::VerticalRl, [(80.0, 0.0, 30.0), (60.0, 0.0, 30.0), (20.0, 10.0, 50.0)]),
            (WritingMode::VerticalLr, [(60.0, 0.0, 30.0), (80.0, 0.0, 30.0), (0.0, 10.0, 50.0)]),
        ] {
            let mut frames = Frames::new();
            frames.push(Exclusions::on_page(mode, 40.0, 30.0), 60.0, 0.0);
            frames.push(Exclusions::on_page(mode, 40.0, 60.0), 0.0, 10.0);
            let layout = columns(&"中".repeat(10), mode).layout_in(&mut fonts(), &mut frames);
            assert_eq!(places(&layout), expected, "{mode:?}");
        }
        let mode = WritingMode::VerticalRl;
        let mut frames = Frames::new();
        frames.push(Exclusions::on_page(mode, 40.0, 30.0), 60.0, 0.0);
        frames.push(Exclusions::on_page(mode, 40.0, 60.0), 0.0, 10.0);
        frames.exclude(&Rect::new(20.0, 0.0, 80.0, 30.0).to_path(0.1), 0.0);
        let layout = columns(&"中".repeat(10), mode).layout_in(&mut fonts(), &mut frames);
        assert_eq!(places(&layout), [(80.0, 0.0, 30.0), (20.0, 30.0, 70.0), (0.0, 10.0, 40.0)]);
    }
}
