//! The lines drawn under a text and through it.
//!
//! A line belongs to whatever asked for it, the paragraph's own style or a
//! span, and not to the glyph runs it passes: its height and thickness come
//! from the face and size of the one that asked, so a word in larger type or a
//! character from another face does not step it. It is worked out once the
//! glyphs are where they stay, from the room each takes along its line, so it
//! goes wherever justifying, trimming and columns put them.

use std::collections::HashMap;
use std::ops::Range;

use parley::{Language, PositionedLayoutItem};
use sigil_core::Color;
use sigil_picture::kurbo::{BezPath, PathSeg, Rect, flatten};

use crate::unicode::{self, Orientation};
use crate::{Fonts, Layout, Line, Paragraph, Partial, Style, TextOrientation};

/// Which line a decoration is. The names are those of the values of the CSS
/// `text-decoration-line` property.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum DecorationLine {
    /// Under the letters, and painted before them.
    Underline,
    /// Through the letters, and painted over them.
    LineThrough,
}

impl DecorationLine {
    /// Whether `style` asks for the line, or for none, or says nothing of it.
    fn stated(self, style: &Partial) -> Option<bool> {
        match self {
            Self::Underline => style.underline,
            Self::LineThrough => style.strikethrough,
        }
    }
}

/// A line under or through one unbroken stretch of the text on one line of a
/// layout.
#[derive(Clone, Debug, PartialEq)]
pub struct Decoration {
    /// The line of the layout it is on.
    pub line: usize,
    pub kind: DecorationLine,
    /// Where it stands from end to end, in the layout's coordinates.
    pub rect: Rect,
    /// What of it is painted: all of it in one piece, or for an underline
    /// that letters reach down through, the pieces between them.
    pub bars: Vec<Rect>,
    pub color: Color,
    /// The span that stated the colour the line is in, as
    /// [`Run::colored_by`](crate::Run::colored_by) says it of a run.
    pub colored_by: Option<usize>,
}

/// How far above the baseline a line's top is, and how thick the line.
#[derive(Clone, Copy)]
struct Place {
    offset: f32,
    thickness: f32,
}

/// How a line runs down a column whose characters stand in its middle: by the
/// square of the type that asked for it, not by a baseline.
#[derive(Clone, Copy)]
struct Beside {
    /// The size of that type.
    em: f32,
    /// Whether what is under a line of the text is to the right of a column.
    right: bool,
}

/// What asked for a line: a range of the text, and the line it is drawn.
struct Asker {
    kind: DecorationLine,
    range: Range<usize>,
    /// The parts of the range a later span takes the line off again.
    without: Vec<Range<usize>>,
    place: Place,
    /// None across, and in a column of text that lies on its side, which is
    /// a line stood on end.
    beside: Option<Beside>,
    color: Color,
    colored_by: Option<usize>,
}

impl Asker {
    fn holds(&self, byte: usize) -> bool {
        self.range.contains(&byte) && !self.without.iter().any(|range| range.contains(&byte))
    }
}

/// The room one glyph or box takes along its line, across it or down a
/// column. A mark on a letter may take none.
struct Taken {
    start: f32,
    end: f32,
    /// The byte of the text a glyph is of, and none for a box.
    byte: Option<usize>,
    /// Whether nothing shows there.
    blank: bool,
    /// The glyph's run and its place in the run, where an underline is
    /// broken for its ink.
    inked: Option<(usize, usize)>,
}

impl Paragraph {
    /// Gives `layout`, which is this paragraph's and set where it stays, the
    /// lines its styles ask for.
    pub(crate) fn decorate(&self, layout: &mut Layout, fonts: &mut Fonts) {
        let asks = |style: &Partial| style.underline == Some(true) || style.strikethrough == Some(true);
        if !(self.style.underline || self.style.strikethrough || self.spans.iter().any(|span| asks(&span.style))) {
            return;
        }
        let askers = self.askers(fonts);
        let taken = self.taken(layout);
        let mut decorations = Vec::new();
        for (index, (line, taken)) in layout.lines.iter().zip(&taken).enumerate() {
            let first = decorations.len();
            for asker in askers.iter().filter(|asker| asker.range.start <= line.text.end && line.text.start < asker.range.end) {
                for (start, end) in stretches(asker, taken) {
                    let rect = bar(line, layout.vertical, asker, start, end);
                    let one = Decoration {
                        line: index,
                        kind: asker.kind,
                        rect,
                        bars: Vec::new(),
                        color: asker.color,
                        colored_by: asker.colored_by,
                    };
                    match decorations[first..].iter_mut().find(|other| continues(other, &one, layout.vertical)) {
                        Some(other) => other.rect = other.rect.union(rect),
                        None => decorations.push(one),
                    }
                }
            }
            for decoration in &mut decorations[first..] {
                decoration.bars = match decoration.kind {
                    DecorationLine::Underline => layout.between_ink(decoration.rect, taken),
                    DecorationLine::LineThrough => vec![decoration.rect],
                };
            }
        }
        layout.decorations = decorations;
    }

    /// Whatever asks for a line, the paragraph's own style first and then the
    /// spans in order, which is the order their lines are painted in.
    fn askers(&self, fonts: &mut Fonts) -> Vec<Asker> {
        let length = self.text.len();
        let kinds =
            [(DecorationLine::Underline, self.style.underline), (DecorationLine::LineThrough, self.style.strikethrough)];
        let mut askers = Vec::new();
        for (kind, whole) in kinds {
            let ranges = |from: usize, wanted: bool| {
                self.spans.iter().enumerate().skip(from).filter_map(move |(index, span)| {
                    let range = self.covered(&span.range)?;
                    (kind.stated(&span.style) == Some(wanted) && !range.is_empty()).then_some((index, range))
                })
            };
            let own = whole.then_some((None, 0..length));
            for (span, range) in own.into_iter().chain(ranges(0, true).map(|(index, range)| (Some(index), range))) {
                let after = span.map_or(0, |index| index + 1);
                let (style, colored_by) = self.style_of(&range, after);
                askers.push(Asker {
                    kind,
                    place: place(kind, &style, fonts),
                    beside: (self.writing_mode.is_vertical() && style.text_orientation != TextOrientation::Sideways)
                        .then(|| Beside { em: style.size, right: underlines_at_the_right(&style.lang) }),
                    without: ranges(after, false).map(|(_, without)| without).collect(),
                    range,
                    color: style.color,
                    colored_by,
                });
            }
        }
        askers
    }

    /// The bytes a span over `range` is applied to: none where it starts or
    /// ends inside a character.
    fn covered(&self, range: &Range<usize>) -> Option<Range<usize>> {
        let start = range.start.min(self.text.len());
        let end = range.end.clamp(start, self.text.len());
        (self.text.is_char_boundary(start) && self.text.is_char_boundary(end)).then_some(start..end)
    }

    /// The style of `range` as the first `spans` spans that cover the whole of
    /// it leave it, and the span that stated its colour.
    fn style_of(&self, range: &Range<usize>, spans: usize) -> (Style, Option<usize>) {
        let mut style = self.style.clone();
        let mut colored_by = None;
        for (index, span) in self.spans[..spans].iter().enumerate() {
            if self.covered(&span.range).is_some_and(|own| own.start <= range.start && range.end <= own.end) {
                style = style.with(&span.style);
                colored_by = span.style.color.map(|_| index).or(colored_by);
            }
        }
        (style, colored_by)
    }

    /// What stands on each line of `layout`, in the order it stands there.
    fn taken(&self, layout: &Layout) -> Vec<Vec<Taken>> {
        let mut lines: Vec<Vec<Taken>> = layout.lines.iter().map(|_| Vec::new()).collect();
        for (index, run) in layout.runs.iter().enumerate() {
            let Some(line) = lines.get_mut(run.line) else {
                continue;
            };
            for (place, ((start, advance), byte)) in run.starts().iter().zip(&run.advances).zip(&run.text).enumerate() {
                let (start, end) = (*start, start + advance);
                // An ellipsis is set as the text it follows is.
                let ellipsis = self.ellipsis.is_some() && layout.overflow == Some(*byte);
                let character = self.text.get(*byte..).and_then(|rest| rest.chars().next()).filter(|_| !ellipsis);
                line.push(Taken {
                    start: start.min(end),
                    end: start.max(end),
                    byte: Some(if ellipsis { byte.saturating_sub(1) } else { *byte }),
                    blank: character.is_some_and(char::is_whitespace),
                    // A line runs unbroken under the characters that stand
                    // upright in a column, which fill their squares.
                    inked: character
                        .is_none_or(|character| unicode::orientation(character) == Orientation::Sideways)
                        .then_some((index, place)),
                });
            }
        }
        for placed in &layout.boxes {
            if let Some(line) = lines.get_mut(placed.line) {
                let (start, length) = if layout.vertical { (placed.y, placed.height) } else { (placed.x, placed.width) };
                line.push(Taken { start, end: start + length, byte: None, blank: false, inked: None });
            }
        }
        for line in &mut lines {
            line.sort_by(|before, after| before.start.total_cmp(&after.start));
        }
        lines
    }
}

/// Where along a line `asker` has text on it unbroken: up to a box, to text
/// that is not the asker's, or to the last letter, white space at either end
/// of the line left out.
fn stretches(asker: &Asker, taken: &[Taken]) -> Vec<(f32, f32)> {
    let has_room = |taken: &Taken| taken.end > taken.start;
    let shown = |taken: &Taken| !taken.blank && has_room(taken);
    let (Some(first), Some(last)) = (taken.iter().position(shown), taken.iter().rposition(shown)) else {
        return Vec::new();
    };
    let mut stretches: Vec<(f32, f32)> = Vec::new();
    let mut open = false;
    for taken in taken[first..=last].iter().filter(|taken| has_room(taken)) {
        let holds = taken.byte.is_some_and(|byte| asker.holds(byte));
        match stretches.last_mut().filter(|_| open && holds) {
            Some(stretch) => stretch.1 = stretch.1.max(taken.end),
            None if holds => stretches.push((taken.start, taken.end)),
            None => {}
        }
        open = holds;
    }
    stretches
}

/// Whether a language has the line under its text at the right of a column.
/// Japanese and Korean have, and Chinese and the rest at the left.
fn underlines_at_the_right(lang: &str) -> bool {
    Language::parse(lang).is_ok_and(|lang| matches!(lang.language(), "ja" | "ko"))
}

/// The line `asker` asks for from `start` to `end` along `line`.
fn bar(line: &Line, vertical: bool, asker: &Asker, start: f32, end: f32) -> Rect {
    let (start, end, baseline) = (f64::from(start), f64::from(end), f64::from(line.baseline));
    let (offset, thickness) = (f64::from(asker.place.offset), f64::from(asker.place.thickness));
    let left = match (asker.beside, asker.kind) {
        _ if !vertical => return Rect::new(start, baseline - offset, end, baseline - offset + thickness),
        // What is under a line stood on end is to the left of it.
        (None, _) => baseline + offset - thickness,
        (Some(beside), kind) => {
            let middle = f64::from(line.left) + f64::from(line.width) / 2.0;
            let half = f64::from(beside.em) / 2.0;
            match kind {
                DecorationLine::LineThrough => middle - thickness / 2.0,
                DecorationLine::Underline if beside.right => middle + half,
                DecorationLine::Underline => middle - half - thickness,
            }
        }
    };
    Rect::new(left, start, left + thickness, end)
}

/// Whether `next` is more of the line `before` is: at the same height, as
/// thick, in the same colour of the same span, and with no room between.
fn continues(before: &Decoration, next: &Decoration, vertical: bool) -> bool {
    let sides = |rect: Rect| if vertical { (rect.x0, rect.x1, rect.y0, rect.y1) } else { (rect.y0, rect.y1, rect.x0, rect.x1) };
    let (a, b) = (sides(before.rect), sides(next.rect));
    (before.kind, before.color, before.colored_by) == (next.kind, next.color, next.colored_by)
        && (a.0, a.1) == (b.0, b.1)
        && b.2 <= a.3 + 0.01
        && a.2 <= b.3 + 0.01
}

/// Where the face text in `style` is set in has the line stand: the face that
/// draws its space, whichever others draw characters that one lacks. A face
/// that gives a line no thickness has said nothing of it, and gets the line a
/// face without the tables for one has.
fn place(kind: DecorationLine, style: &Style, fonts: &mut Fonts) -> Place {
    let space = Paragraph::new(" ", style.clone());
    let face = fonts.shaped(&space, |shaped| {
        shaped.lines(&space).lines().flat_map(|line| line.items()).find_map(|item| match item {
            PositionedLayoutItem::GlyphRun(run) => Some(*run.run().font_metrics()),
            PositionedLayoutItem::InlineBox(_) => None,
        })
    });
    let plain = style.size / 18.0;
    let ascent = face.map_or(style.size * 0.8, |face| face.ascent);
    let (stated, otherwise) = match kind {
        DecorationLine::Underline => (face.map(|face| (face.underline_offset, face.underline_size)), -plain),
        DecorationLine::LineThrough => (face.map(|face| (face.strikethrough_offset, face.strikethrough_size)), ascent / 2.0),
    };
    let (offset, thickness) = stated.filter(|(_, thickness)| *thickness > 0.0).unwrap_or((otherwise, plain));
    Place { offset, thickness }
}

impl Layout {
    /// The pieces of `rect`, an underline, that no letter of `taken` on its
    /// line reaches into, each letter kept clear by as much as the line is
    /// thick.
    fn between_ink(&self, rect: Rect, taken: &[Taken]) -> Vec<Rect> {
        let (along, across) =
            if self.vertical { ((rect.y0, rect.y1), (rect.x0, rect.x1)) } else { ((rect.x0, rect.x1), (rect.y0, rect.y1)) };
        let clear = across.1 - across.0;
        // One letter meets the line alike wherever it stands along it.
        let mut met: HashMap<(usize, u32, u32), Option<(f64, f64)>> = HashMap::new();
        let mut inks: Vec<(f64, f64)> = Vec::new();
        let on_it = |taken: &&Taken| {
            let (start, end) = (f64::from(taken.start), f64::from(taken.end));
            // A mark at the end of the last letter is on the line with it.
            if start == end { start > along.0 && end <= along.1 } else { end > along.0 && start < along.1 }
        };
        for (run, index) in taken.iter().filter(on_it).filter_map(|taken| taken.inked) {
            let glyph = self.runs[run].glyphs.glyphs[index];
            let (at, off) = if self.vertical { (glyph.y, glyph.x) } else { (glyph.x, glyph.y) };
            let ink = *met.entry((run, glyph.id, off.to_bits())).or_insert_with(|| {
                let outline = self.runs[run].outline(index)?;
                extent_within(&outline, self.vertical, (across.0 - f64::from(off), across.1 - f64::from(off)))
            });
            inks.extend(ink.map(|(from, to)| (from + f64::from(at) - clear, to + f64::from(at) + clear)));
        }
        inks.sort_by(|before, after| before.0.total_cmp(&after.0));
        let mut bars = Vec::new();
        let mut from = along.0;
        for (start, end) in inks.into_iter().chain([(along.1, along.1)]) {
            let to = start.min(along.1);
            if to > from {
                bars.push(if self.vertical { Rect::new(rect.x0, from, rect.x1, to) } else { Rect::new(from, rect.y0, to, rect.y1) });
            }
            from = from.max(end);
        }
        bars
    }
}

/// How far along a line the outline of a glyph reaches within the band
/// `across` it, or `None` where it stays out of the band.
fn extent_within(outline: &BezPath, vertical: bool, across: (f64, f64)) -> Option<(f64, f64)> {
    let mut lines = BezPath::new();
    flatten(outline, 0.05, |element| lines.push(element));
    let mut extent: Option<(f64, f64)> = None;
    for segment in lines.segments() {
        let PathSeg::Line(line) = segment else {
            continue;
        };
        let turned = |x: f64, y: f64| if vertical { (y, x) } else { (x, y) };
        let (a, b) = (turned(line.p0.x, line.p0.y), turned(line.p1.x, line.p1.y));
        let (low, high) = if a.1 <= b.1 { (a, b) } else { (b, a) };
        if high.1 <= across.0 || low.1 >= across.1 {
            continue;
        }
        let at = |across: f64| low.0 + (high.0 - low.0) * (across - low.1) / (high.1 - low.1);
        let ends = [
            if low.1 < across.0 { at(across.0) } else { low.0 },
            if high.1 > across.1 { at(across.1) } else { high.0 },
        ];
        for end in ends {
            extent = Some(extent.map_or((end, end), |(from, to)| (from.min(end), to.max(end))));
        }
    }
    extent
}

#[cfg(test)]
mod tests {
    use sigil_picture::{Paint, Picture};
    use sigil_picture::kurbo::Affine;

    use super::*;
    use crate::testing::{HAN_THEN_SANS, SANS, fonts};
    use crate::{Align, LineHeight, Span, TextJustify, WritingMode};

    /// Letters advance 6 and are inked from 1 to 5, the space 3 and a Han
    /// character 10. The faces give a line no thickness, so it is an eighteenth
    /// of the size, that far under the baseline or halfway up the ascent.
    fn underlined() -> Style {
        Style {
            family: HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.2),
            underline: true,
            ..Style::default()
        }
    }

    fn span(range: Range<usize>, style: Partial) -> Span {
        Span { range, style }
    }

    fn sized(size: f32) -> Partial {
        Partial { size: Some(size), ..Partial::default() }
    }

    fn under() -> Partial {
        Partial { underline: Some(true), ..Partial::default() }
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut fonts())
    }

    fn near(a: f64, b: f64) -> bool {
        (a - b).abs() < 0.01
    }

    /// Every decoration as its line, where it starts and ends, how far under
    /// the baseline its top is and how thick it is.
    fn places(layout: &Layout) -> Vec<(usize, f64, f64, f64, f64)> {
        let round = |value: f64| (value * 100.0).round() / 100.0;
        layout
            .decorations
            .iter()
            .map(|one| {
                let baseline = f64::from(layout.lines[one.line].baseline);
                let Rect { x0, x1, y0, y1 } = one.rect;
                (one.line, round(x0), round(x1), round(y0 - baseline), round(y1 - y0))
            })
            .collect()
    }

    #[test]
    fn a_line_is_one_bar_at_one_height_under_type_of_every_size_and_face() {
        let mixed = Paragraph {
            spans: vec![span(1..2, sized(20.0)), span(2..3, Partial { color: Some(Color::rgb(1.0, 0.0, 0.0)), ..Partial::default() })],
            ..Paragraph::new("aba中a", Style { strikethrough: true, ..underlined() })
        };
        let layout = set(&mixed);
        assert!(layout.runs.len() > 3);
        assert_eq!(places(&layout), [(0, 0.0, 40.0, 0.56, 0.56), (0, 0.0, 40.0, -4.0, 0.56)]);
        let kinds: Vec<DecorationLine> = layout.decorations.iter().map(|one| one.kind).collect();
        assert_eq!(kinds, [DecorationLine::Underline, DecorationLine::LineThrough]);
        assert!(layout.decorations.iter().all(|one| one.color == Color::BLACK && one.colored_by.is_none()));
    }

    #[test]
    fn a_span_has_its_line_in_its_own_size_and_colour() {
        let red = Color::rgb(1.0, 0.0, 0.0);
        let plain = Style { underline: false, ..underlined() };
        let own = Paragraph {
            spans: vec![
                span(0..5, Partial { color: Some(red), ..sized(18.0) }),
                span(1..4, under()),
                span(2..3, Partial { color: Some(Color::BLACK), ..sized(10.0) }),
            ],
            ..Paragraph::new("abcde", plain.clone())
        };
        let layout = set(&own);
        assert_eq!(places(&layout), [(0, 10.8, 38.4, 1.0, 1.0)]);
        assert_eq!((layout.decorations[0].color, layout.decorations[0].colored_by), (red, Some(0)));

        // Within an underlined text a span's own line is one more, and a span
        // that has none leaves a gap.
        let nested = |style| Paragraph { spans: vec![span(1..2, style)], ..Paragraph::new("abc", underlined()) };
        let more = set(&nested(Partial { underline: Some(true), ..sized(18.0) }));
        assert_eq!(places(&more), [(0, 0.0, 22.8, 0.56, 0.56), (0, 6.0, 16.8, 1.0, 1.0)]);
        let none = set(&nested(Partial { underline: Some(false), ..Partial::default() }));
        assert_eq!(places(&none), [(0, 0.0, 6.0, 0.56, 0.56), (0, 12.0, 18.0, 0.56, 0.56)]);
        // The same line asked for twice is drawn once, and two spans side by
        // side have one between them.
        assert_eq!(places(&set(&nested(under()))), [(0, 0.0, 18.0, 0.56, 0.56)]);
        let beside = Paragraph { spans: vec![span(0..1, under()), span(1..2, under())], ..Paragraph::new("abc", plain) };
        assert_eq!(places(&set(&beside)), [(0, 0.0, 12.0, 0.56, 0.56)]);
    }

    #[test]
    fn a_line_ends_at_the_last_letter_and_not_at_the_space_after_it() {
        let text = |text: &str| Paragraph { width: Some(20.0), ..Paragraph::new(text, underlined()) };
        let ends = |paragraph: &Paragraph| -> Vec<(f64, f64)> {
            places(&set(paragraph)).iter().map(|(_, from, to, ..)| (*from, *to)).collect()
        };
        assert_eq!(ends(&text("aa bb ")), [(0.0, 12.0), (0.0, 12.0)]);
        assert_eq!(ends(&text(" aa")), [(3.0, 15.0)]);
        assert_eq!(ends(&text("a b")), [(0.0, 15.0)]);
        assert_eq!(ends(&text("  ")), []);
        // A span that ends in a space within the line has a line under it.
        let within = Paragraph {
            spans: vec![span(0..2, under())],
            ..Paragraph::new("a b", Style { underline: false, ..underlined() })
        };
        assert_eq!(ends(&within), [(0.0, 9.0)]);
    }

    #[test]
    fn a_justified_line_is_underlined_from_edge_to_edge() {
        for text_justify in [TextJustify::InterWord, TextJustify::InterCharacter] {
            let layout = set(&Paragraph {
                width: Some(30.0),
                align: Align::Justify,
                text_justify,
                ..Paragraph::new("aa bb cc", underlined())
            });
            let (_, from, to, ..) = places(&layout)[0];
            assert_eq!((from, to), (0.0, 30.0), "{text_justify:?}");
        }
    }

    #[test]
    fn an_underline_is_painted_before_the_letters_and_a_line_through_after_them() {
        let style = Style { strikethrough: true, ..underlined() };
        let paragraph = Paragraph { spans: vec![span(1..2, sized(20.0))], ..Paragraph::new("abc", style) };
        let mut picture = Picture::new();
        set(&paragraph).draw(&mut picture, Affine::IDENTITY);
        let transcript = picture.transcript();
        let kinds: Vec<&str> = transcript.lines().filter_map(|line| line.split(' ').next()).collect();
        assert_eq!(kinds, ["fill", "glyphs", "glyphs", "glyphs", "fill"], "{transcript}");
    }

    #[test]
    fn a_paint_goes_on_all_that_no_span_coloured() {
        let red = Color::rgb(1.0, 0.0, 0.0);
        let green = Paint::Solid(Color::rgb(0.0, 1.0, 0.0));
        let style = Style { underline: false, ..underlined() };
        let layout = set(&Paragraph {
            spans: vec![span(0..1, under()), span(1..2, Partial { color: Some(red), ..under() })],
            ..Paragraph::new("ab", style)
        });
        for (over_spans, expected) in [(false, ["#00ff00", "#ff0000"]), (true, ["#00ff00", "#00ff00"])] {
            let mut picture = Picture::new();
            layout.draw_in(&mut picture, Affine::IDENTITY, Some(&green), over_spans, None);
            let transcript = picture.transcript();
            let fills: Vec<&str> = transcript.lines().filter(|line| line.starts_with("fill")).collect();
            let glyphs: Vec<&str> = transcript.lines().filter(|line| line.starts_with("glyphs")).collect();
            for (lines, name) in [(fills, "fills"), (glyphs, "glyphs")] {
                assert_eq!(lines.len(), 2, "{name}: {transcript}");
                assert!(lines.iter().zip(expected).all(|(line, color)| line.contains(color)), "{over_spans}: {transcript}");
            }
        }
    }

    #[test]
    fn an_underline_is_broken_where_a_letter_reaches_down_through_it() {
        // The ink of `g` and `p` is from 1 to 5 of the 6 each advances, and
        // the line keeps as far from it as it is thick.
        let clear = 10.0 / 18.0;
        let bars = |text: &str, strikethrough: bool| -> Vec<(f64, f64)> {
            let style = Style { strikethrough, underline: !strikethrough, ..underlined() };
            let layout = set(&Paragraph::new(text, style));
            assert_eq!(layout.decorations.len(), 1);
            layout.decorations[0].bars.iter().map(|bar| (bar.x0, bar.x1)).collect()
        };
        let same = |bars: Vec<(f64, f64)>, expected: &[(f64, f64)]| {
            let same = bars.len() == expected.len()
                && bars.iter().zip(expected).all(|(bar, other)| near(bar.0, other.0) && near(bar.1, other.1));
            assert!(same, "{bars:?} and not {expected:?}");
        };
        same(bars("aga", false), &[(0.0, 7.0 - clear), (11.0 + clear, 18.0)]);
        same(bars("gap", false), &[(0.0, 1.0 - clear), (5.0 + clear, 13.0 - clear), (17.0 + clear, 18.0)]);
        same(bars("aba", false), &[(0.0, 18.0)]);
        same(bars("aga", true), &[(0.0, 18.0)]);
    }

    #[test]
    fn a_line_beside_a_column_is_one_bar_past_what_stands_and_what_lies() {
        let layout = set(&Paragraph {
            width: Some(60.0),
            writing_mode: WritingMode::VerticalRl,
            ..Paragraph::new("中ab中 ", underlined())
        });
        assert!(layout.runs.len() > 2);
        // The column is twelve thick, and the characters' squares ten.
        let middle = f64::from(layout.lines[0].left + layout.lines[0].width / 2.0);
        let [one] = &layout.decorations[..] else {
            panic!("{:?}", layout.decorations);
        };
        assert!(near(one.rect.y0, 0.0) && near(one.rect.y1, 32.0), "{:?}", one.rect);
        assert!(near(one.rect.x1, middle - 5.0) && near(one.rect.width(), 10.0 / 18.0), "{:?}", one.rect);
        assert_eq!(one.bars, [one.rect]);
        // A letter that lies on its side breaks it as it does across.
        let sideways = Style { text_orientation: TextOrientation::Sideways, ..underlined() };
        let lying = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("aga", sideways) });
        assert_eq!(lying.decorations[0].bars.len(), 2);
        assert!(near(lying.decorations[0].rect.x1, f64::from(lying.lines[0].baseline) - 10.0 / 18.0));
        // Letters stood upright by hand are on the one line too.
        let mut upright = Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("中a中", underlined()) };
        upright.style.text_orientation = crate::TextOrientation::Upright;
        assert_eq!(set(&upright).decorations.len(), 1);
    }

    #[test]
    fn the_language_says_which_side_of_a_column_a_line_is_on() {
        let across = |lang: &str, strikethrough, text_orientation| {
            let style = Style { lang: lang.into(), strikethrough, underline: !strikethrough, text_orientation, ..underlined() };
            let layout = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("中あ", style) });
            let middle = f64::from(layout.lines[0].left + layout.lines[0].width / 2.0);
            let rect = layout.decorations[0].rect;
            (rect.x0 - middle, rect.x1 - middle)
        };
        let thickness = 10.0 / 18.0;
        let is = |(from, to): (f64, f64), left: f64| near(from, left) && near(to, left + thickness);
        for lang in ["ja", "ko", "ja-JP"] {
            assert!(is(across(lang, false, TextOrientation::Mixed), 5.0), "{lang}");
            assert!(is(across(lang, false, TextOrientation::Upright), 5.0), "{lang}");
        }
        for lang in ["zh", "zh-Hant", "en", ""] {
            assert!(is(across(lang, false, TextOrientation::Mixed), -5.0 - thickness), "{lang}");
        }
        // A line through the text is in the middle of it either way, and text
        // laid on its side has both where they are across.
        assert!(is(across("ja", true, TextOrientation::Mixed), -thickness / 2.0));
        let (from, _) = across("ja", false, TextOrientation::Sideways);
        assert!(from < 0.0 && from > -5.0, "{from}");
    }

    #[test]
    fn a_span_in_another_size_or_language_has_its_line_by_its_own_square() {
        let japanese = Partial { lang: Some("ja".into()), size: Some(20.0), ..under() };
        let own = Paragraph {
            writing_mode: WritingMode::VerticalRl,
            spans: vec![span(3..6, japanese)],
            ..Paragraph::new("中中中", underlined())
        };
        let layout = set(&own);
        let middle = f64::from(layout.lines[0].left + layout.lines[0].width / 2.0);
        let sides: Vec<f64> = layout.decorations.iter().map(|one| one.rect.x0 - middle).collect();
        assert_eq!(sides.len(), 2, "{sides:?}");
        assert!(near(sides[0], -5.0 - 10.0 / 18.0) && near(sides[1], 10.0), "{sides:?}");
    }

    #[test]
    fn an_ellipsis_is_underlined_as_the_text_before_it_is() {
        let clamped = |range: Range<usize>| {
            set(&Paragraph {
                width: Some(40.0),
                max_lines: Some(1),
                ellipsis: Some("...".into()),
                spans: vec![span(range, under())],
                ..Paragraph::new("aaaaaaaa bbb", Style { underline: false, ..underlined() })
            })
        };
        // Four letters stay and three full stops of four follow them.
        let layout = clamped(0..12);
        assert_eq!(layout.overflow, Some(4));
        assert_eq!(places(&layout), [(0, 0.0, 36.0, 0.56, 0.56)]);
        assert_eq!(places(&clamped(0..2)), [(0, 0.0, 12.0, 0.56, 0.56)]);
    }

    #[test]
    fn a_line_asked_for_shapes_nothing_again_and_moves_no_letter() {
        let plain = Paragraph::new("agb", Style { family: SANS.into(), underline: false, ..underlined() });
        let lined = Paragraph { spans: vec![span(1..2, under())], ..plain.clone() };
        let (plain, lined) = (set(&plain), set(&lined));
        assert_eq!((plain.runs.len(), plain.glyphs()), (lined.runs.len(), lined.glyphs()));
        assert!(plain.decorations.is_empty());
    }
}
