//! Text that stands above or below the baseline of the text it is in, as an
//! index or an exponent does.
//!
//! A span is raised from the text round it, so one within another is raised
//! by both together. Parley is given the sum for each stretch of a text whose
//! lines have a baseline. In a column whose characters stand in its middle
//! there is none, and they are moved once the lines are columns.

use std::borrow::Cow;
use std::ops::Range;

use parley::{FontContext, LayoutContext, SpanMetrics, StyleProperty};

use crate::paragraph::Ink;
use crate::settings::stretches;
use crate::{InlineBox, Line, LineHeight, OBJECT, Paragraph, Style, VerticalAlign};

/// Which glyphs a text is set in where its face has forms drawn for an index
/// or an exponent. The names are those of the CSS `font-variant-position`
/// property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum FontVariantPosition {
    /// Those of the text.
    #[default]
    Normal,
    /// Those of an index, by the face's feature `subs`.
    Sub,
    /// Those of an exponent, by the face's feature `sups`.
    Super,
}

/// How far a stretch of a text is raised.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Raise {
    /// Above the baseline, or below it when negative.
    pub(crate) by: f32,
    /// The edge of its line it stands at, where that and not the baseline says
    /// where it is.
    pub(crate) edge: Option<Edge>,
    /// The size of its type.
    size: f32,
}

/// An edge of the box of a line that a stretch of its text stands at, and how
/// far the stretch's own box reaches from its baseline to there.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Edge {
    Top(f32),
    Bottom(f32),
}

impl Edge {
    /// How far above the baseline of `line` that of what stands there is.
    pub(crate) fn raise_on(self, line: &Line) -> f32 {
        self.raise_in(line.reach)
    }

    /// The same in the box of a line that reaches so far over its baseline and
    /// under it.
    fn raise_in(self, (line_over, line_under): (f32, f32)) -> f32 {
        match self {
            Self::Top(over) => line_over - over,
            Self::Bottom(under) => under - line_under,
        }
    }
}

impl Raise {
    fn property<'a>(self) -> StyleProperty<'a, Ink> {
        let align = match self.edge {
            None => VerticalAlign::Raised(self.by),
            Some(Edge::Top(_)) => VerticalAlign::Top,
            Some(Edge::Bottom(_)) => VerticalAlign::Bottom,
        };
        StyleProperty::VerticalAlign(align.into())
    }

    /// How far to one side of the middle of a column its characters reach.
    pub(crate) fn reach(self) -> f32 {
        self.by.abs() + self.size / 2.0
    }
}

/// The stretches of a text that are raised, in order.
#[derive(Clone, Debug, Default)]
pub(crate) struct Raises(Vec<(Range<usize>, Raise)>);

impl Raises {
    pub(crate) fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    /// How much is added on both sides of a column `high` across that holds the
    /// bytes in `range`, for what is raised in it to be within.
    pub(crate) fn over(&self, range: &Range<usize>, high: f32) -> f32 {
        let reach = self.within(range).map(Raise::reach).fold(0.0, f32::max);
        (reach - high / 2.0).max(0.0)
    }

    /// How far the character at `byte` is raised.
    pub(crate) fn at(&self, byte: usize) -> f32 {
        self.within(&(byte..byte + 1)).next().map_or(0.0, |raise| raise.by)
    }

    /// What is raised of the bytes in `range`.
    pub(crate) fn within(&self, range: &Range<usize>) -> impl Iterator<Item = Raise> + '_ {
        let (from, end) = (self.0.partition_point(|(own, _)| own.end <= range.start), range.end);
        self.0[from..].iter().take_while(move |(own, _)| own.start < end).map(|(_, raise)| *raise)
    }

    pub(crate) fn push<'a>(&self, mut push: impl FnMut(StyleProperty<'a, Ink>, Range<usize>)) {
        for (range, raise) in &self.0 {
            push(raise.property(), range.clone());
        }
    }
}

impl Paragraph {
    /// What of the text its spans raise.
    pub(crate) fn raises(&self, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> Raises {
        let raises = |partial: &crate::Partial| partial.vertical_align.is_some();
        if !self.spans.iter().any(|span| raises(&span.style)) {
            return Raises::default();
        }
        let found = stretches(&self.spans, self.text.len(), (), |partial| raises(partial) || partial.size.is_some(), |(), _, _| {});
        let whole = |range: &Range<usize>| self.text.is_char_boundary(range.start) && self.text.is_char_boundary(range.end);
        let raised = found.into_iter().filter(|(range, ())| whole(range)).filter_map(|(range, ())| {
            let raise = self.raise_of(&range, self.spans.len(), context, scratch);
            (raise.by != 0.0 || raise.edge.is_some()).then_some((range, raise))
        });
        Raises(raised.collect())
    }

    /// How far the first `spans` spans that cover the whole of `range` raise
    /// it.
    pub(crate) fn raise_of(
        &self,
        range: &Range<usize>,
        spans: usize,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Raise {
        let mut style = self.style.clone();
        let mut raise = Raise::default();
        for span in &self.spans[..spans] {
            if !self.covered(&span.range).is_some_and(|own| own.start <= range.start && range.end <= own.end) {
                continue;
            }
            let round = style.size;
            style = style.with(&span.style);
            match span.style.vertical_align {
                None => {}
                Some(VerticalAlign::Raised(distance)) => raise.by += distance,
                Some(VerticalAlign::Percentage(percentage)) => {
                    raise.by += line_height(&style, context, scratch) * percentage / 100.0;
                }
                Some(VerticalAlign::Sub) => raise.by += sub(round),
                Some(VerticalAlign::Super) => raise.by += super_(round),
                // A column whose characters stand in its middle has none of
                // what these go by.
                Some(_) if self.stands() => raise = Raise::default(),
                Some(VerticalAlign::Top) => raise = Raise { edge: Some(Edge::Top(0.0)), ..Raise::default() },
                Some(VerticalAlign::Bottom) => raise = Raise { edge: Some(Edge::Bottom(0.0)), ..Raise::default() },
                Some(align) => {
                    let (.., over, under) = reach(&style, context, scratch);
                    raise = Raise { by: against_the_face(&self.style, align, (over, under), context, scratch), ..Raise::default() };
                }
            }
        }
        // What stands at an edge does by the box of its own type.
        if let Some(edge) = &mut raise.edge {
            let (.., over, under) = reach(&style, context, scratch);
            *edge = if matches!(edge, Edge::Top(_)) { Edge::Top(over) } else { Edge::Bottom(under) };
        }
        raise.size = style.size;
        raise
    }

    /// How far above the baseline what is raised by `raise` is, for what is
    /// asked before there is a line. What stands at the edge of its line does as
    /// in one that holds nothing taller than this text and it.
    pub(crate) fn above_the_baseline(&self, raise: Raise, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> f32 {
        raise.edge.map_or(raise.by, |edge| {
            let (_, over, under) = reach(&self.style, context, scratch);
            edge.raise_in((over, under))
        })
    }

    /// How far the box at byte `at`, one of those [`Paragraph::raised_boxes`]
    /// gives, reaches over the baseline and under it, or to the right of the
    /// middle of a column whose characters stand in it and to the left. The text
    /// it is in is above the baseline `by` as much, and one at the edge of its line
    /// is as [`Paragraph::above_the_baseline`] has it.
    pub(crate) fn box_reach(
        &self,
        (object, at): (&InlineBox, usize),
        by: f32,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> (f32, f32) {
        let across = if self.writing_mode.is_vertical() { object.width } else { object.height };
        // In the middle of a column is one that is raised by a length, and it
        // was given what the text round it is raised by.
        if let (VerticalAlign::Raised(distance), true) = (object.vertical_align, self.stands()) {
            return (across / 2.0 + distance, across / 2.0 - distance);
        }
        let (style, _) = self.style_of(&(at..at + OBJECT.len_utf8()), self.spans.len());
        let by = if self.stands() { 0.0 } else { by };
        let (_, line_over, line_under) = reach(&self.style, context, scratch);
        let foot = match object.vertical_align {
            VerticalAlign::Raised(distance) => by + distance,
            VerticalAlign::Percentage(_) => by,
            VerticalAlign::Sub => by + sub(style.size),
            VerticalAlign::Super => by + super_(style.size),
            VerticalAlign::Top => Edge::Top(across).raise_in((line_over, line_under)),
            VerticalAlign::Bottom => Edge::Bottom(0.0).raise_in((line_over, line_under)),
            align => by + against_the_face(&style, align, (across, 0.0), context, scratch),
        };
        let (over, under) = (foot + across, -foot);
        // Any other makes the column wider on the side it is at, and the middle
        // is that of all of it.
        let middle = if self.stands() { (over.max(line_over) - under.max(line_under)) / 2.0 } else { 0.0 };
        (over - middle, under + middle)
    }

    /// The paragraph's boxes, each that stands by the baseline standing a
    /// distance from it. Parley raises one with the text it is in, but for a
    /// column whose characters stand in its middle.
    pub(crate) fn raised_boxes(
        &self,
        raises: &Raises,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Cow<'_, [InlineBox]> {
        let by_line = |object: &InlineBox| matches!(object.vertical_align, VerticalAlign::Percentage(_));
        if raises.0.is_empty() && !self.inline_boxes.iter().any(by_line) {
            return Cow::Borrowed(&self.inline_boxes);
        }
        let mut boxes = self.inline_boxes.clone();
        for ((at, _), object) in self.text.match_indices(OBJECT).zip(&mut boxes) {
            let raise = if self.stands() { raises.at(at) } else { 0.0 };
            let style = |spans: &[crate::Span]| {
                let over = spans.iter().filter(|span| span.range.contains(&at));
                over.fold(self.style.clone(), |style, span| style.with(&span.style))
            };
            object.vertical_align = match object.vertical_align {
                VerticalAlign::Raised(distance) => VerticalAlign::Raised(distance + raise),
                VerticalAlign::Percentage(percentage) => {
                    let line = line_height(&style(&self.spans), context, scratch);
                    VerticalAlign::Raised(line * percentage / 100.0 + raise)
                }
                VerticalAlign::Sub if raise != 0.0 => VerticalAlign::Raised(sub(style(&self.spans).size) + raise),
                VerticalAlign::Super if raise != 0.0 => VerticalAlign::Raised(super_(style(&self.spans).size) + raise),
                other => other,
            };
        }
        Cow::Owned(boxes)
    }
}

/// How far an index is raised in text of this size, which is as Parley and
/// the browsers have it: it is lowered.
fn sub(size: f32) -> f32 {
    -size / 5.0
}

/// How far an exponent is raised in text of this size.
fn super_(size: f32) -> f32 {
    size / 3.0
}

/// How far above the baseline of text in `style` that of what is placed by
/// `align` against its face is, where that reaches `over` its own and `under` it.
fn against_the_face(
    style: &Style,
    align: VerticalAlign,
    (over, under): (f32, f32),
    context: &mut FontContext,
    scratch: &mut LayoutContext<Ink>,
) -> f32 {
    let (Some(face), ..) = reach(style, context, scratch) else {
        return 0.0;
    };
    match align {
        VerticalAlign::TextTop => face.ascent - over,
        VerticalAlign::TextBottom => under - face.descent,
        VerticalAlign::Middle => (face.x_height - over + under) / 2.0,
        _ => 0.0,
    }
}

/// The face text in `style` is in, and how far the box of a line of it reaches
/// over its baseline and under it.
fn reach(style: &Style, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> (Option<SpanMetrics>, f32, f32) {
    let mut set = Paragraph::new(" ", style.clone()).shape_spaced(context, scratch, true);
    set.break_all_lines(None);
    let (over, under) = set.lines().next().map_or((0.0, 0.0), |line| {
        let metrics = line.metrics();
        (metrics.baseline - metrics.block_min_coord, metrics.block_max_coord - metrics.baseline)
    });
    (set.root_span_metrics(), over, under)
}

/// The height of a line of text in `style`.
pub(crate) fn line_height(style: &Style, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> f32 {
    match style.line_height {
        LineHeight::Length(length) => length,
        LineHeight::Multiple(multiple) => multiple * style.size,
        LineHeight::Normal => {
            let mut set = Paragraph::new(" ", style.clone()).shape_spaced(context, scratch, true);
            set.break_all_lines(None);
            set.lines().next().map_or(style.size, |line| line.metrics().line_height)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN_THEN_SANS, SANS, fonts};
    use crate::{Layout, Partial, Span, TextDecorationLine, TextOrientation, WritingMode};

    /// Letters advance 0.6 em, and the face reaches 0.8 em above the baseline
    /// and 0.2 em below it.
    fn paragraph(text: &str, spans: Vec<(Range<usize>, Partial)>) -> Paragraph {
        let style = Style {
            family: HAN_THEN_SANS.into(),
            size: 30.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        let spans = spans.into_iter().map(|(range, style)| Span { range, style }).collect();
        Paragraph { spans, ..Paragraph::new(text, style) }
    }

    fn raised(align: VerticalAlign) -> Partial {
        Partial { vertical_align: Some(align), ..Partial::default() }
    }

    /// How far each glyph of the first line is above its baseline.
    fn heights(layout: &Layout) -> Vec<f32> {
        let baseline = layout.lines[0].baseline;
        layout.glyphs().iter().map(|glyph| ((baseline - glyph.y) * 100.0).round() / 100.0).collect()
    }

    #[test]
    fn a_span_stands_above_or_below_the_text_it_is_in() {
        let height = |partial| heights(&paragraph("ab", vec![(1..2, partial)]).layout(&mut fonts()));
        assert_eq!(height(raised(VerticalAlign::Super)), [0.0, 10.0]);
        assert_eq!(height(raised(VerticalAlign::Sub)), [0.0, -6.0]);
        assert_eq!(height(raised(VerticalAlign::Raised(7.0))), [0.0, 7.0]);
        assert_eq!(height(raised(VerticalAlign::Raised(-7.0))), [0.0, -7.0]);
        // By the size of the text round it, and a share of its own line.
        let small = |align| Partial { size: Some(15.0), ..raised(align) };
        assert_eq!(height(small(VerticalAlign::Super)), [0.0, 10.0]);
        assert_eq!(height(small(VerticalAlign::Percentage(-20.0))), [0.0, -3.0]);
        let normal = Partial { line_height: Some(LineHeight::Normal), ..small(VerticalAlign::Percentage(100.0)) };
        let alone = Style { line_height: LineHeight::Normal, size: 15.0, ..paragraph("", Vec::new()).style };
        let line = Paragraph::new("a", alone).layout(&mut fonts()).height;
        assert_eq!(height(normal), [0.0, (line * 100.0).round() / 100.0]);
    }

    #[test]
    fn a_span_within_a_raised_one_is_raised_from_there() {
        let spans = vec![
            (1..4, Partial { size: Some(15.0), ..raised(VerticalAlign::Super) }),
            (2..3, raised(VerticalAlign::Super)),
            (3..4, raised(VerticalAlign::Sub)),
        ];
        let layout = paragraph("abcde", spans).layout(&mut fonts());
        assert_eq!(heights(&layout), [0.0, 10.0, 15.0, 7.0, 0.0]);
    }

    #[test]
    fn a_line_opens_for_what_is_raised_out_of_it() {
        let plain = paragraph("ab", Vec::new()).layout(&mut fonts());
        let line = |by| {
            let layout = paragraph("ab", vec![(1..2, raised(VerticalAlign::Raised(by)))]).layout(&mut fonts());
            (layout.height, layout.lines[0].ascent, layout.lines[0].descent)
        };
        assert_eq!(plain.height, 30.0);
        assert_eq!(line(8.0), (38.0, 32.0, 6.0));
        assert_eq!(line(-8.0), (38.0, 24.0, 14.0));
        // Where what is raised is small enough nothing opens.
        let small = Partial { size: Some(12.0), ..raised(VerticalAlign::Super) };
        assert_eq!(paragraph("ab", vec![(1..2, small)]).layout(&mut fonts()).height, 30.0);
    }

    #[test]
    fn a_box_goes_up_with_the_text_it_is_in() {
        let top = |spans, align| {
            let object = InlineBox { width: 5.0, height: 5.0, vertical_align: align };
            let text = Paragraph { inline_boxes: vec![object], ..paragraph("a\u{FFFC}b", spans) };
            let layout = text.layout(&mut fonts());
            layout.lines[0].baseline - layout.boxes[0].y - 5.0
        };
        let up = || vec![(1..4, raised(VerticalAlign::Super))];
        assert_eq!(top(Vec::new(), VerticalAlign::Percentage(20.0)), 6.0);
        assert_eq!(top(up(), VerticalAlign::default()), 10.0);
        assert_eq!(top(up(), VerticalAlign::Super), 20.0);
        assert_eq!(top(up(), VerticalAlign::Sub), 4.0);
        // To the right in a column, where its middle is on the text's.
        let object = InlineBox { width: 5.0, height: 5.0, ..InlineBox::default() };
        let text = Paragraph { inline_boxes: vec![object], writing_mode: WritingMode::VerticalRl, ..paragraph("中\u{FFFC}", vec![(3..6, raised(VerticalAlign::Super))]) };
        let layout = text.layout(&mut fonts());
        assert_eq!(layout.boxes[0].x + 2.5 - layout.lines[0].left - layout.lines[0].width / 2.0, 10.0);
    }

    #[test]
    fn up_is_to_the_right_in_a_column_which_opens_on_both_sides_alike() {
        let column = |spans, text_orientation| {
            let mut text = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中a中b", spans) };
            text.style.text_orientation = text_orientation;
            text.layout(&mut fonts())
        };
        let across = |layout: &Layout| -> Vec<f32> {
            let line = &layout.lines[0];
            let middle = line.left + line.width / 2.0;
            layout.glyphs().iter().map(|glyph| glyph.x - middle).collect()
        };
        for orientation in [TextOrientation::Mixed, TextOrientation::Upright, TextOrientation::Sideways] {
            let plain = column(Vec::new(), orientation);
            let up = column(vec![(3..7, raised(VerticalAlign::Super))], orientation);
            assert_eq!(plain.lines[0].width, 30.0);
            let moved: Vec<f32> = across(&up).iter().zip(across(&plain)).map(|(up, plain)| (up - plain).round()).collect();
            if orientation == TextOrientation::Sideways {
                // A line stood on end opens on the side the text is raised to.
                assert_eq!((up.lines[0].width, moved), (40.0, vec![-5.0, 5.0, 5.0, -5.0]));
            } else {
                assert_eq!((up.lines[0].width, moved), (50.0, vec![0.0, 10.0, 10.0, 0.0]), "{orientation:?}");
            }
        }
        // Columns after it stand clear of what it opened to.
        let mut two = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中\n中", vec![(0..3, raised(VerticalAlign::Super))]) };
        let layout = two.layout(&mut fonts());
        assert_eq!((layout.width, layout.lines[0].left, layout.lines[1].left), (80.0, 30.0, 0.0));
        two.writing_mode = WritingMode::VerticalLr;
        let layout = two.layout(&mut fonts());
        assert_eq!((layout.width, layout.lines[0].left, layout.lines[1].left), (80.0, 0.0, 50.0));
    }

    #[test]
    fn a_line_a_raised_span_asks_for_is_raised_with_it_and_one_round_it_is_not() {
        let lined = Partial { text_decoration_line: Some(TextDecorationLine::UNDERLINE), ..raised(VerticalAlign::Super) };
        let tops = |own: Paragraph| -> Vec<f64> {
            let layout = own.layout(&mut fonts());
            let baseline = f64::from(layout.lines[0].baseline);
            layout.decorations.iter().map(|one| ((one.rect.y0 - baseline) * 100.0).round() / 100.0).collect()
        };
        assert_eq!(tops(paragraph("abc", vec![(1..2, lined.clone())])), [1.67 - 10.0]);
        let mut round = paragraph("abc", vec![(1..2, raised(VerticalAlign::Super))]);
        round.style.text_decoration_line = TextDecorationLine::UNDERLINE;
        assert_eq!(tops(round), [1.67]);
        let column = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中中", vec![(3..6, lined)]) };
        let layout = column.layout(&mut fonts());
        let middle = f64::from(layout.lines[0].left + layout.lines[0].width / 2.0);
        assert!((layout.decorations[0].rect.x1 - middle + 5.0).abs() < 0.01);
    }

    #[test]
    fn a_line_goes_with_a_span_that_stands_against_the_face_or_the_line() {
        let lines = TextDecorationLine { underline: true, overline: true, line_through: true };
        // How far each line starts from the baseline of the glyph at `at`.
        let from = |own: &Paragraph, at: usize| -> Vec<f64> {
            let layout = own.layout(&mut fonts());
            let glyph = layout.glyphs()[at];
            let across = |one: &crate::Decoration| if layout.vertical { one.rect.x0 - f64::from(glyph.x) } else { one.rect.y0 - f64::from(glyph.y) };
            layout.decorations.iter().map(|one| (across(one) * 100.0).round() / 100.0).collect()
        };
        let mut alone = paragraph("b", Vec::new());
        (alone.style.size, alone.style.text_decoration_line) = (12.0, lines);
        for writing_mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl] {
            let set = |mut own: Paragraph| {
                own.style.text_orientation = TextOrientation::Sideways;
                Paragraph { writing_mode, ..own }
            };
            let expected = from(&set(alone.clone()), 0);
            for align in [VerticalAlign::TextTop, VerticalAlign::TextBottom, VerticalAlign::Middle, VerticalAlign::Top, VerticalAlign::Bottom] {
                let small = Partial { size: Some(12.0), ..raised(align) };
                let asks = Partial { text_decoration_line: Some(lines), ..small.clone() };
                let own = set(paragraph("abc", vec![(1..2, asks)]));
                assert_eq!(from(&own, 1), expected, "{align:?} {writing_mode:?}");
                let stepped = Paragraph { line_height_step: 50.0, ..own };
                assert_eq!(from(&stepped, 1), expected, "{align:?} {writing_mode:?}");
                let round = |spans| {
                    let mut own = paragraph("abc", spans);
                    own.style.text_decoration_line = lines;
                    set(own)
                };
                assert_eq!(from(&round(vec![(1..2, small)]), 0), from(&round(Vec::new()), 0), "{align:?} {writing_mode:?}");
            }
        }
        // Smaller type within the span is raised as far as the span is.
        let asks = Partial { text_decoration_line: Some(lines), ..raised(VerticalAlign::TextTop) };
        let own = paragraph("abc", vec![(1..3, Partial { size: Some(20.0), ..asks }), (2..3, Partial { size: Some(10.0), ..Partial::default() })]);
        let layout = own.layout(&mut fonts());
        assert_eq!(heights(&layout), [0.0, 8.0, 8.0]);
        assert_eq!(layout.decorations.len(), 3);
    }

    #[test]
    fn a_face_is_asked_for_its_own_forms_of_an_index() {
        // The instrument face has none, and the text is as it was.
        let style = Style { family: SANS.into(), size: 10.0, ..Style::default() };
        let plain = Paragraph::new("a2", style.clone()).layout(&mut fonts());
        let index = Paragraph::new("a2", Style { font_variant_position: FontVariantPosition::Sub, ..style });
        assert_eq!(index.layout(&mut fonts()).glyphs(), plain.glyphs());
    }

    /// PT Mono draws digits for an index and for an exponent.
    #[cfg(target_os = "macos")]
    #[test]
    fn a_face_with_forms_for_an_exponent_is_set_in_them() {
        let ids = |font_variant_position| -> Vec<u32> {
            let style = Style { family: "PT Mono".into(), ..Style::default() };
            let span = Span { range: 1..2, style: Partial { font_variant_position: Some(font_variant_position), ..Partial::default() } };
            let text = Paragraph { spans: vec![span], ..Paragraph::new("a2", style) };
            text.layout(&mut fonts()).runs.iter().flat_map(|run| run.glyphs.glyphs.iter().map(|glyph| glyph.id)).collect()
        };
        let plain = ids(FontVariantPosition::Normal);
        let up = ids(FontVariantPosition::Super);
        assert_eq!(plain[0], up[0]);
        assert_ne!(plain[1], up[1]);
        assert!(![plain[1], up[1]].contains(&ids(FontVariantPosition::Sub)[1]));
    }
}
