//! The lines drawn under a text, over it and through it, and the grounds
//! painted behind the words of a span.
//!
//! A line belongs to whatever asked for it, the paragraph's own style or a
//! span, and not to the glyph runs it passes: its height and thickness come
//! from the face and size of the one that asked, so a word in larger type or a
//! character from another face does not step it. It is worked out once the
//! glyphs are where they stay, from the room each takes along its line, so it
//! goes wherever justifying, trimming and columns put them. A ground is one
//! more such band, from the ascent to the descent of the face, under all of
//! them.

use std::collections::HashMap;
use std::ops::Range;

use parley::{Language, PositionedLayoutItem};
use sigil_core::Color;
use sigil_picture::kurbo::{BezPath, PathSeg, Rect, flatten};

use crate::ligature::Shares;
use crate::paragraph::Reach;
use crate::raising::Edge;
use crate::unicode::{self, Orientation};
use crate::vertical::RunFace;
use crate::{Fonts, Layout, Line, OBJECT, Paragraph, Style, TextOrientation};

mod style;

pub use style::TextDecorationStyle;

/// The lines a text asks for, any of them together and none to begin with.
/// The names are those of the values of the CSS `text-decoration-line`
/// property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextDecorationLine {
    pub underline: bool,
    pub overline: bool,
    pub line_through: bool,
}

impl TextDecorationLine {
    pub const NONE: Self = Self { underline: false, overline: false, line_through: false };
    pub const UNDERLINE: Self = Self { underline: true, ..Self::NONE };
    pub const OVERLINE: Self = Self { overline: true, ..Self::NONE };
    pub const LINE_THROUGH: Self = Self { line_through: true, ..Self::NONE };

    /// The value CSS writes as `text`: `none`, or any of `underline`, `overline`
    /// and `line-through`, each once and in any order. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut lines = Self::NONE;
        if text.trim() == "none" {
            return Some(lines);
        }
        for word in text.split_whitespace() {
            let line = match word {
                "underline" => &mut lines.underline,
                "overline" => &mut lines.overline,
                "line-through" => &mut lines.line_through,
                _ => return None,
            };
            if std::mem::replace(line, true) {
                return None;
            }
        }
        (lines != Self::NONE).then_some(lines)
    }

    fn has(self, kind: DecorationLine) -> bool {
        match kind {
            DecorationLine::Background => false,
            DecorationLine::Underline => self.underline,
            DecorationLine::Overline => self.overline,
            DecorationLine::LineThrough => self.line_through,
        }
    }
}

/// How thick the lines a text asks for are. The names are those of the CSS
/// `text-decoration-thickness` property.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum TextDecorationThickness {
    /// As the face has it, which is CSS's `from-font` too, or an eighteenth of
    /// the size where the face says nothing of it.
    #[default]
    Auto,
    /// This much, in the layout's units.
    Length(f32),
    /// This many hundredths of the size of the type.
    Percentage(f32),
}

impl TextDecorationThickness {
    /// The value CSS writes as `text`: `auto`, `from-font`, a length in the
    /// layout's units with `px` after it or without, or a percentage of the
    /// size of the type, neither below zero. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        if matches!(text.trim(), "auto" | "from-font") {
            return Some(Self::Auto);
        }
        Some(match Reach::parse(text)?.not_below_zero()? {
            Reach::Length(length) => Self::Length(length),
            Reach::Percentage(share) => Self::Percentage(share),
        })
    }
}

/// How far an underline is moved off the text. The names are those of the CSS
/// `text-underline-offset` property.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum TextUnderlineOffset {
    /// Where the face has it.
    #[default]
    Auto,
    /// This far from the baseline, or from below the letters or the side of a
    /// column where the line is placed there, in the layout's units.
    Length(f32),
    /// The same in hundredths of the size of the type.
    Percentage(f32),
}

impl TextUnderlineOffset {
    /// The value CSS writes as `text`: `auto`, a length in the layout's units
    /// with `px` after it or without, or a percentage of the size of the type.
    /// `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        if text.trim() == "auto" {
            return Some(Self::Auto);
        }
        Some(match Reach::parse(text)? {
            Reach::Length(length) => Self::Length(length),
            Reach::Percentage(share) => Self::Percentage(share),
        })
    }
}

/// Where an underline is put before it is moved. The names are those of the
/// CSS `text-underline-position` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextUnderlinePosition {
    /// Whether the line is below what the face draws below the baseline, and
    /// not where the face has it, which is CSS's `from-font` too.
    pub under: bool,
    /// The side of a column the line is on. A text set across reads none.
    pub side: UnderlineSide,
}

impl TextUnderlinePosition {
    /// The value CSS writes as `text`: `auto`, or either or both of one of
    /// `from-font` and `under` and one of `left` and `right`, in any order.
    /// `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut words: Vec<&str> = text.split_whitespace().collect();
        if words == ["auto"] {
            return Some(Self::default());
        }
        // The side is read last, wherever it was written.
        words.sort_by_key(|word| matches!(*word, "left" | "right"));
        let side = |word| if word == "left" { UnderlineSide::Left } else { UnderlineSide::Right };
        match words[..] {
            [place @ ("from-font" | "under")] => Some(Self { under: place == "under", side: UnderlineSide::Auto }),
            [word @ ("left" | "right")] => Some(Self { under: false, side: side(word) }),
            [place @ ("from-font" | "under"), word @ ("left" | "right")] => Some(Self { under: place == "under", side: side(word) }),
            _ => None,
        }
    }
}

/// The side of a column an underline is on.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum UnderlineSide {
    /// The right for Japanese and Korean, and the left for every other.
    #[default]
    Auto,
    Left,
    Right,
}

/// Whether a line under or over a text is broken for the letters that reach
/// into it. The names are those of the CSS `text-decoration-skip-ink`
/// property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextDecorationSkipInk {
    /// For every one but those that stand upright in a column, such as Han
    /// characters and kana, which fill their squares.
    #[default]
    Auto,
    /// For none.
    None,
    /// For every one.
    All,
}

/// Which line a decoration is.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum DecorationLine {
    /// The ground behind the words of a span, painted before every line.
    Background,
    /// Under the letters, and painted before them.
    Underline,
    /// Over the letters, and painted before them.
    Overline,
    /// Through the letters, and painted over them.
    LineThrough,
}

/// A line under, over or through one unbroken stretch of the text on one line
/// of a layout, or the ground behind it.
#[derive(Clone, Debug, PartialEq)]
pub struct Decoration {
    /// The line of the layout it is on.
    pub line: usize,
    pub kind: DecorationLine,
    /// The room it takes from end to end, in the layout's coordinates: both
    /// bars of a double line, and a wave from crest to crest.
    pub rect: Rect,
    /// What of that is painted: all of it in one piece, or where letters reach
    /// into the line, the pieces between them.
    pub bars: Vec<Rect>,
    pub style: TextDecorationStyle,
    /// How thick what is painted is: the bar, each of two, the dots, or the
    /// stroke of a wave.
    pub thickness: f32,
    pub color: Color,
    /// Whether the colour was stated for the line itself, by
    /// `text_decoration_color`. Neither a paint given to the text nor another
    /// colour of the span takes its place.
    pub own_color: bool,
    /// The span that stated the colour the line is in, as
    /// [`Run::colored_by`](crate::Run::colored_by) says it of a run.
    pub colored_by: Option<usize>,
}

/// Where a line runs along the text, as lengths across it that grow toward
/// what is under a line of text: down, or to the left in a column. Across, and
/// in a column of text that lies on its side, which is a line stood on end,
/// they are from the baseline. In a column whose characters stand in its
/// middle they are from there.
#[derive(Clone, Copy)]
pub(crate) struct Place {
    pub from: f32,
    to: f32,
    from_middle: bool,
}

impl Place {
    fn raised(self, by: f32) -> Self {
        Self { from: self.from - by, to: self.to - by, ..self }
    }
}

/// What asked for a line: a range of the text, and the line it is drawn.
struct Asker {
    kind: DecorationLine,
    range: Range<usize>,
    place: Place,
    /// The edge of each line that what asked for it stands at, where it does.
    edge: Option<Edge>,
    style: TextDecorationStyle,
    thickness: f32,
    skip_ink: TextDecorationSkipInk,
    color: Color,
    own_color: bool,
    colored_by: Option<usize>,
}

/// The room one glyph or box takes along its line, across it or down a
/// column. A mark on a letter may take none.
#[derive(Clone, Copy)]
struct Taken {
    start: f32,
    end: f32,
    /// The byte of the text a glyph is of, or a box stands in for.
    byte: Option<usize>,
    /// Whether it is a box, which no line runs under and a ground does.
    boxed: bool,
    /// Whether nothing shows there: white space that a line may end or begin
    /// with, which a no-break space is not.
    blank: bool,
    /// The glyph's run and its place in the run.
    inked: Option<(usize, usize)>,
    /// Whether it stands upright in a column, or would.
    upright: bool,
}

impl Paragraph {
    /// Gives `layout`, which is this paragraph's and set where it stays, the
    /// lines its styles ask for.
    pub(crate) fn decorate(&self, layout: &mut Layout, fonts: &mut Fonts) {
        let spans = self.spans.iter().filter_map(|span| span.style.text_decoration_line);
        if spans.chain([self.style.text_decoration_line]).all(|lines| lines == TextDecorationLine::NONE)
            && self.spans.iter().all(|span| span.style.background.is_none())
        {
            return;
        }
        let askers = self.askers(fonts);
        let taken = self.taken(layout, &askers);
        let mut decorations = Vec::new();
        for (index, (line, taken)) in layout.lines.iter().zip(&taken).enumerate() {
            for asker in askers.iter().filter(|asker| asker.range.start <= line.text.end && line.text.start < asker.range.end) {
                let first = decorations.len();
                let place = asker.place.raised(asker.edge.map_or(0.0, |edge| edge.raise_on(line)));
                for (start, end) in stretches(asker, taken) {
                    decorations.push(Decoration {
                        line: index,
                        kind: asker.kind,
                        rect: bar(line, layout.vertical, place, start, end),
                        bars: Vec::new(),
                        style: asker.style,
                        thickness: asker.thickness,
                        color: asker.color,
                        own_color: asker.own_color,
                        colored_by: asker.colored_by,
                    });
                }
                for decoration in &mut decorations[first..] {
                    let skips = decoration.kind != DecorationLine::LineThrough && asker.skip_ink != TextDecorationSkipInk::None;
                    decoration.bars = if skips {
                        layout.between_ink(decoration, taken, asker.skip_ink == TextDecorationSkipInk::All)
                    } else {
                        vec![decoration.rect]
                    };
                }
            }
        }
        layout.decorations = decorations;
    }

    /// Whatever asks for a line, the paragraph's own style first and then the
    /// spans in order, which is the order their lines are painted in. Two that
    /// ask for the same line, one within the other or side by side, are one.
    fn askers(&self, fonts: &mut Fonts) -> Vec<Asker> {
        // Each ground is by itself: one that shows what is beneath it shows
        // the ground of the span it is in.
        let mut askers = self.grounds(fonts);
        for kind in [DecorationLine::Underline, DecorationLine::Overline, DecorationLine::LineThrough] {
            let own = self.style.text_decoration_line.has(kind).then_some((None, 0..self.text.len()));
            let spans = self.spans.iter().enumerate().filter_map(|(index, span)| {
                let range = self.covered(&span.range)?;
                let asks = span.style.text_decoration_line.is_some_and(|lines| lines.has(kind));
                (asks && !range.is_empty()).then_some((Some(index), range))
            });
            for (span, range) in own.into_iter().chain(spans) {
                let (mut style, colored_by) = self.style_of(&range, span.map_or(0, |index| index + 1));
                if let Some(span) = span.map(|index| &self.spans[index].style) {
                    // What a line looks like is no business of the text round
                    // the one that asked for it.
                    style.text_decoration_color = span.text_decoration_color.flatten();
                    style.text_decoration_style = span.text_decoration_style.unwrap_or_default();
                    style.text_decoration_thickness = span.text_decoration_thickness.unwrap_or_default();
                }
                let (place, thickness) = self.place(kind, &style, fonts);
                // A line goes up with the text that asked for it.
                let raise = self.raise_of(&range, span.map_or(0, |index| index + 1), &mut fonts.context, &mut fonts.scratch);
                if !(thickness > 0.0 && thickness.is_finite()) {
                    continue;
                }
                let asker = Asker {
                    kind,
                    range,
                    place: place.raised(raise.by),
                    edge: raise.edge,
                    style: style.text_decoration_style,
                    thickness,
                    skip_ink: style.text_decoration_skip_ink,
                    color: style.text_decoration_color.unwrap_or(style.color),
                    own_color: style.text_decoration_color.is_some(),
                    colored_by,
                };
                match askers.iter_mut().find(|other| other.continued_by(&asker)) {
                    Some(other) => other.range = other.range.start.min(asker.range.start)..other.range.end.max(asker.range.end),
                    None => askers.push(asker),
                }
            }
        }
        askers
    }

    /// The grounds of the spans that state one, those within another after it.
    fn grounds(&self, fonts: &mut Fonts) -> Vec<Asker> {
        let mut grounds = Vec::new();
        for (index, span) in self.spans.iter().enumerate() {
            let (Some(color), Some(range)) = (span.style.background, self.covered(&span.range)) else {
                continue;
            };
            if range.is_empty() {
                continue;
            }
            let (style, _) = self.style_of(&range, index + 1);
            let Face { ascent, descent, .. } = Face::of(&style, fonts);
            // Characters that stand have no baseline, and the room of their
            // face is about their middle.
            let from_middle = self.writing_mode.is_vertical() && style.text_orientation != TextOrientation::Sideways;
            let above = if from_middle { (ascent + descent) / 2.0 } else { ascent };
            let place = Place { from: -above, to: ascent + descent - above, from_middle };
            let raise = self.raise_of(&range, index + 1, &mut fonts.context, &mut fonts.scratch);
            grounds.push(Asker {
                kind: DecorationLine::Background,
                range,
                place: place.raised(raise.by),
                edge: raise.edge,
                style: TextDecorationStyle::Solid,
                thickness: ascent + descent,
                skip_ink: TextDecorationSkipInk::None,
                color,
                own_color: true,
                colored_by: None,
            });
        }
        grounds
    }

    /// The bytes a span over `range` is applied to: none where it starts or
    /// ends inside a character.
    pub(crate) fn covered(&self, range: &Range<usize>) -> Option<Range<usize>> {
        let start = range.start.min(self.text.len());
        let end = range.end.clamp(start, self.text.len());
        (self.text.is_char_boundary(start) && self.text.is_char_boundary(end)).then_some(start..end)
    }

    /// The style of `range` as the first `spans` spans that cover the whole of
    /// it leave it, and the span that stated its colour.
    pub(crate) fn style_of(&self, range: &Range<usize>, spans: usize) -> (Style, Option<usize>) {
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

    /// What stands on each line of `layout`, in the order it stands there: each
    /// letter by itself of those drawn as one that one of `askers` parts.
    fn taken(&self, layout: &Layout, askers: &[Asker]) -> Vec<Vec<Taken>> {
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
                    boxed: false,
                    blank: character.is_some_and(unicode::is_white_space),
                    inked: Some((index, place)),
                    upright: character.is_some_and(|character| unicode::orientation(character) != Orientation::Sideways),
                });
            }
        }
        let objects: Vec<usize> =
            if layout.boxes.is_empty() { Vec::new() } else { self.text.match_indices(OBJECT).map(|(byte, _)| byte).collect() };
        for placed in &layout.boxes {
            if let Some(line) = lines.get_mut(placed.line) {
                let (start, length) = if layout.vertical { (placed.y, placed.height) } else { (placed.x, placed.width) };
                let byte = objects.get(placed.index).copied();
                line.push(Taken { start, end: start + length, byte, boxed: true, blank: false, inked: None, upright: false });
            }
        }
        for cluster in self.clusters_parted(layout, askers) {
            self.part_cluster(layout, cluster, &mut lines);
        }
        for line in &mut lines {
            line.sort_by(|before, after| before.start.total_cmp(&after.start));
        }
        lines
    }

    /// The bytes of each cluster of glyphs one of `askers` starts or ends within.
    fn clusters_parted(&self, layout: &Layout, askers: &[Asker]) -> Vec<Range<usize>> {
        let within = |at: &usize| 0 < *at && *at < self.text.len();
        let edges: Vec<usize> = askers.iter().flat_map(|asker| [asker.range.start, asker.range.end]).filter(within).collect();
        if edges.is_empty() {
            return Vec::new();
        }
        let set_to = layout.overflow.unwrap_or(self.text.len());
        let mut starts: Vec<usize> = layout.runs.iter().flat_map(|run| &run.text).copied().filter(|byte| *byte < set_to).collect();
        starts.sort_unstable();
        starts.dedup();
        let mut parted: Vec<Range<usize>> = edges
            .into_iter()
            .filter(|edge| *edge < set_to)
            .filter_map(|edge| {
                let next = starts.partition_point(|start| *start < edge);
                let to = starts.get(next).copied().unwrap_or(set_to);
                (to != edge).then_some(*starts.get(next.checked_sub(1)?)?..to)
            })
            .collect();
        parted.sort_by_key(|cluster| cluster.start);
        parted.dedup();
        parted
    }

    /// Has each letter that the glyphs of `cluster` draw take its share of their
    /// room, among what stands on the `lines` of `layout`. Room after a glyph is
    /// that of the letter it is after.
    fn part_cluster(&self, layout: &Layout, cluster: Range<usize>, lines: &mut [Vec<Taken>]) {
        let glyphs = |taken: &Taken| taken.byte == Some(cluster.start);
        let Some((index, line)) = lines.iter_mut().enumerate().find(|(_, line)| line.iter().any(glyphs)) else {
            return;
        };
        let own: Vec<Taken> = line.extract_if(.., |taken| glyphs(taken)).collect();
        let drawn = own.iter().filter_map(|taken| {
            let (run, glyph) = taken.inked?;
            let run = &layout.runs[run];
            let advance = RunFace::of(run).advance(run.glyphs.glyphs[glyph].id);
            Some(advance.map_or(taken.end, |advance| taken.start + advance))
        });
        let room = own.iter().map(|taken| taken.start).fold(f32::INFINITY, f32::min)..drawn.fold(f32::NEG_INFINITY, f32::max);
        let shares = Shares::of(&self.text, cluster.start..cluster.end.min(layout.lines[index].text.end), room);
        if shares.len() < 2 {
            line.extend(own);
            return;
        }
        for taken in own {
            if taken.start == taken.end {
                line.push(taken);
                continue;
            }
            let mut start = taken.start;
            for (index, (byte, share)) in shares.iter().enumerate() {
                let end = if index + 1 == shares.len() { taken.end } else { share.end.min(taken.end) };
                if end > start {
                    line.push(Taken { start, end, byte: Some(byte), ..taken });
                    start = end;
                }
            }
        }
    }
}

/// Where along a line `asker` has text on it unbroken: up to a box, which a
/// ground runs on behind, to text that is not the asker's, or to the last
/// letter, white space at either end of the line left out.
fn stretches(asker: &Asker, taken: &[Taken]) -> Vec<(f32, f32)> {
    let has_room = |taken: &Taken| taken.end > taken.start;
    let shown = |taken: &Taken| !taken.blank && has_room(taken);
    let (Some(first), Some(last)) = (taken.iter().position(shown), taken.iter().rposition(shown)) else {
        return Vec::new();
    };
    let mut stretches: Vec<(f32, f32)> = Vec::new();
    let mut open = false;
    for taken in taken[first..=last].iter().filter(|taken| has_room(taken)) {
        let holds = taken.byte.is_some_and(|byte| asker.range.contains(&byte))
            && (!taken.boxed || asker.kind == DecorationLine::Background);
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

/// The room of a line placed at `place`, from `start` to `end` along `line`.
fn bar(line: &Line, vertical: bool, place: Place, start: f32, end: f32) -> Rect {
    let (start, end, baseline) = (f64::from(start), f64::from(end), f64::from(line.baseline));
    let (from, to) = (f64::from(place.from), f64::from(place.to));
    if !vertical {
        return Rect::new(start, baseline + from, end, baseline + to);
    }
    let zero = if place.from_middle { f64::from(line.middle) } else { baseline };
    Rect::new(zero - to, start, zero - from, end)
}

impl Asker {
    /// Whether the line `next` asks for is this one drawn on, or over again.
    fn continued_by(&self, next: &Asker) -> bool {
        let looks = |asker: &Asker| {
            let Place { from, to, from_middle } = asker.place;
            (asker.kind, from, to, from_middle, asker.edge, asker.style, asker.thickness, asker.skip_ink)
        };
        looks(self) == looks(next)
            && (self.color, self.own_color, self.colored_by) == (next.color, next.own_color, next.colored_by)
            && next.range.start <= self.range.end
            && self.range.start <= next.range.end
    }
}

/// What a face says of the lines drawn with it, as lengths down from the
/// baseline to their tops.
pub(crate) struct Face {
    pub ascent: f32,
    pub descent: f32,
    underline: f32,
    line_through: f32,
    /// How thick each of the two is.
    thickness: (f32, f32),
}

impl Face {
    /// The face text in `style` is set in: the one that draws its space,
    /// whichever others draw characters that one lacks. A face that gives a
    /// line no thickness has said nothing of it, and gets the line a face
    /// without the tables for one has.
    pub fn of(style: &Style, fonts: &mut Fonts) -> Self {
        let space = Paragraph::new(" ", style.clone());
        let face = fonts.shaped(&space, |shaped| {
            shaped.lines(&space).lines().flat_map(|line| line.items()).find_map(|item| match item {
                PositionedLayoutItem::GlyphRun(run) => Some(*run.run().font_metrics()),
                PositionedLayoutItem::InlineBox(_) => None,
            })
        });
        let plain = style.size / 18.0;
        let (ascent, descent) = face.map_or((style.size * 0.8, style.size * 0.2), |face| (face.ascent, face.descent));
        let stated = |offset: f32, thickness: f32| (thickness > 0.0).then_some((-offset, thickness));
        let (underline, under) =
            face.and_then(|face| stated(face.underline_offset, face.underline_size)).unwrap_or((plain, plain));
        let (line_through, through) = face
            .and_then(|face| stated(face.strikethrough_offset, face.strikethrough_size))
            .unwrap_or((-ascent / 2.0, plain));
        Self { ascent, descent, underline, line_through, thickness: (under, through) }
    }
}

impl Paragraph {
    /// Where a line of text in `style` stands, and how thick it is. A line
    /// under or over the letters grows away from them as it takes more room,
    /// and one through them to both sides.
    pub(crate) fn place(&self, kind: DecorationLine, style: &Style, fonts: &mut Fonts) -> (Place, f32) {
        let face = Face::of(style, fonts);
        let through = kind == DecorationLine::LineThrough;
        let usual = if through { face.thickness.1 } else { face.thickness.0 };
        let thickness = match style.text_decoration_thickness {
            TextDecorationThickness::Auto => usual,
            TextDecorationThickness::Length(length) => length,
            TextDecorationThickness::Percentage(percentage) => style.size * percentage / 100.0,
        };
        let room = style.text_decoration_style.across(f64::from(thickness)) as f32;
        let vertical = self.writing_mode.is_vertical();
        // Characters that stand have no baseline, and a line runs by the
        // square of the type that asked for it.
        let from_middle = vertical && style.text_orientation != TextOrientation::Sideways;
        if through {
            let middle = if from_middle { 0.0 } else { face.line_through + usual / 2.0 };
            return (Place { from: middle - room / 2.0, to: middle + room / 2.0, from_middle }, thickness);
        }
        let TextUnderlinePosition { under, side } = style.text_underline_position;
        let at_the_right = vertical
            && match side {
                UnderlineSide::Auto => from_middle && underlines_at_the_right(&style.lang),
                UnderlineSide::Left => false,
                UnderlineSide::Right => true,
            };
        let offset = match style.text_underline_offset {
            TextUnderlineOffset::Auto => None,
            TextUnderlineOffset::Length(length) => Some(length),
            TextUnderlineOffset::Percentage(percentage) => Some(style.size * percentage / 100.0),
        };
        // The line over a text is on the side the one under it is not.
        let beneath = (kind == DecorationLine::Underline) != at_the_right;
        let edge = if from_middle {
            style.size / 2.0
        } else if beneath {
            face.descent
        } else {
            face.ascent
        };
        let by_the_face = !from_middle && !under && !(vertical && side != UnderlineSide::Auto);
        let off = match kind {
            DecorationLine::Underline if by_the_face => offset.unwrap_or(face.underline),
            DecorationLine::Underline => edge + offset.unwrap_or(0.0),
            _ => edge,
        };
        let place = if beneath {
            Place { from: off, to: off + room, from_middle }
        } else {
            Place { from: -off - room, to: -off, from_middle }
        };
        (place, thickness)
    }
}

impl Layout {
    /// The pieces of a line that no letter of `taken` on it reaches into, each
    /// letter kept clear by as much as the line is thick, `upright` ones in a
    /// column among them or not.
    fn between_ink(&self, line: &Decoration, taken: &[Taken], upright: bool) -> Vec<Rect> {
        let rect = line.rect;
        let (along, across) =
            if self.vertical { ((rect.y0, rect.y1), (rect.x0, rect.x1)) } else { ((rect.x0, rect.x1), (rect.y0, rect.y1)) };
        let clear = f64::from(line.thickness);
        // One letter meets the line alike wherever it stands along it.
        let mut met: HashMap<(usize, u32, u32), Option<(f64, f64)>> = HashMap::new();
        let mut inks: Vec<(f64, f64)> = Vec::new();
        let on_it = |taken: &&Taken| {
            let (start, end) = (f64::from(taken.start), f64::from(taken.end));
            // A mark at the end of the last letter is on the line with it.
            if start == end { start > along.0 && end <= along.1 } else { end > along.0 && start < along.1 }
        };
        for (run, index) in taken.iter().filter(on_it).filter(|taken| upright || !taken.upright).filter_map(|taken| taken.inked) {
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
pub(crate) fn extent_within(outline: &BezPath, vertical: bool, across: (f64, f64)) -> Option<(f64, f64)> {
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
    use crate::{Align, LineHeight, Partial, Span, TextAutospace, TextJustify, WritingMode};

    const BOTH: TextDecorationLine = TextDecorationLine { underline: true, ..TextDecorationLine::LINE_THROUGH };

    /// Letters advance 6 and are inked from 1 to 5, the space 3 and a Han
    /// character 10. The faces give a line no thickness, so it is an eighteenth
    /// of the size, that far under the baseline or halfway up the ascent.
    fn underlined() -> Style {
        Style {
            family: HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.2),
            text_decoration_line: TextDecorationLine::UNDERLINE,
            text_autospace: TextAutospace::NONE,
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
        Partial { text_decoration_line: Some(TextDecorationLine::UNDERLINE), ..Partial::default() }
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
    fn how_thick_a_line_is_and_how_far_it_is_moved_are_read_as_css_writes_them() {
        use super::{TextDecorationThickness as Thickness, TextUnderlineOffset as Offset};
        for (written, thickness) in
            [("auto", Thickness::Auto), ("from-font", Thickness::Auto), ("2px", Thickness::Length(2.0)), (" 8% ", Thickness::Percentage(8.0))]
        {
            assert_eq!(Thickness::parse(written), Some(thickness), "{written:?}");
        }
        for (written, offset) in [("auto", Offset::Auto), ("-2", Offset::Length(-2.0)), ("-8%", Offset::Percentage(-8.0))] {
            assert_eq!(Offset::parse(written), Some(offset), "{written:?}");
        }
        for wrong in ["", "fat", "-1px", "-1%", "inf"] {
            assert_eq!(Thickness::parse(wrong), None, "{wrong:?}");
        }
        for wrong in ["", "from-font", "NaN%", "inf"] {
            assert_eq!(Offset::parse(wrong), None, "{wrong:?}");
        }
    }

    #[test]
    fn a_value_is_read_as_css_writes_it() {
        let over_and_through = TextDecorationLine { overline: true, ..TextDecorationLine::LINE_THROUGH };
        assert_eq!(TextDecorationLine::parse(" line-through  overline"), Some(over_and_through));
        assert_eq!(TextDecorationLine::parse("none"), Some(TextDecorationLine::NONE));
        for wrong in ["", "none underline", "underline underline", "blink"] {
            assert_eq!(TextDecorationLine::parse(wrong), None, "{wrong}");
        }
        for (written, under, side) in [
            ("auto", false, UnderlineSide::Auto),
            ("from-font", false, UnderlineSide::Auto),
            ("under", true, UnderlineSide::Auto),
            ("right", false, UnderlineSide::Right),
            ("left under", true, UnderlineSide::Left),
            ("from-font left", false, UnderlineSide::Left),
        ] {
            assert_eq!(TextUnderlinePosition::parse(written), Some(TextUnderlinePosition { under, side }), "{written}");
        }
        for wrong in ["", "auto under", "left right", "under from-font", "above"] {
            assert_eq!(TextUnderlinePosition::parse(wrong), None, "{wrong}");
        }
    }

    #[test]
    fn a_line_is_one_bar_at_one_height_under_type_of_every_size_and_face() {
        let mixed = Paragraph {
            spans: vec![span(1..2, sized(20.0)), span(2..3, Partial { color: Some(Color::rgb(1.0, 0.0, 0.0)), ..Partial::default() })],
            ..Paragraph::new("aba中a", Style { text_decoration_line: BOTH, ..underlined() })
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
        let plain = Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() };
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

        // Within an underlined text a span's own line is one more, and one of
        // a span that asks for none runs on.
        let nested = |style| Paragraph { spans: vec![span(1..2, style)], ..Paragraph::new("abc", underlined()) };
        let more = set(&nested(Partial { text_decoration_line: Some(TextDecorationLine::UNDERLINE), ..sized(18.0) }));
        assert_eq!(places(&more), [(0, 0.0, 22.8, 0.56, 0.56), (0, 6.0, 16.8, 1.0, 1.0)]);
        let none = set(&nested(Partial { text_decoration_line: Some(TextDecorationLine::NONE), ..Partial::default() }));
        assert_eq!(places(&none), [(0, 0.0, 18.0, 0.56, 0.56)]);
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
            ..Paragraph::new("a b", Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() })
        };
        assert_eq!(ends(&within), [(0.0, 9.0)]);
    }

    fn on_a_ground(color: Color) -> Partial {
        Partial { background: Some(color), ..Partial::default() }
    }

    const GOLD: Color = Color::rgb(1.0, 0.8, 0.2);

    #[test]
    fn a_ground_is_behind_the_words_of_its_span_from_the_ascent_to_the_descent_of_its_face_on_every_line() {
        // `bb cc` of `aa bb cc dd`, in lines that hold two words each and are
        // three times as far apart as the type is large.
        let plain = Style { text_decoration_line: TextDecorationLine::NONE, line_height: LineHeight::Multiple(3.0), ..underlined() };
        let face = Face::of(&plain, &mut fonts());
        let paragraph = Paragraph { width: Some(30.0), spans: vec![span(3..8, on_a_ground(GOLD))], ..Paragraph::new("aa bb cc dd", plain) };
        let layout = set(&paragraph);
        let (above, tall) = (f64::from(face.ascent), f64::from(face.ascent + face.descent));
        let found = places(&layout);
        assert_eq!(found.iter().map(|(line, from, to, ..)| (*line, *from, *to)).collect::<Vec<_>>(), [(0, 15.0, 27.0), (1, 0.0, 12.0)]);
        assert!(found.iter().all(|(.., top, height)| near(*top, -above) && near(*height, tall)), "{found:?}");
        assert!(tall < 15.0, "the lines are taller than their letters");
    }

    #[test]
    fn a_ground_is_painted_once_beneath_the_lines_and_takes_no_paint_of_the_text() {
        let layout = set(&Paragraph { spans: vec![span(0..1, on_a_ground(GOLD))], ..Paragraph::new("ab", underlined()) });
        let mut picture = Picture::new();
        layout.draw(&mut picture, Affine::IDENTITY);
        let transcript = picture.transcript();
        let kinds: Vec<&str> = transcript.lines().filter_map(|line| line.split(' ').next()).collect();
        assert_eq!(kinds, ["fill", "fill", "glyphs"], "{transcript}");
        assert!(transcript.starts_with("fill") && transcript.lines().next().is_some_and(|line| line.contains("#ffcc33")), "{transcript}");
        // What a text casts is of its letters and lines.
        let mut cast = Picture::new();
        layout.draw_in(&mut cast, Affine::IDENTITY, Some(&Paint::Solid(Color::BLACK)), true, None);
        assert!(!cast.transcript().contains("#ffcc33"), "{}", cast.transcript());
    }

    #[test]
    fn a_ground_within_another_is_painted_over_it_as_tall_as_its_own_type_and_raised_with_it() {
        let plain = Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() };
        let inner = Partial { vertical_align: Some(crate::VerticalAlign::Raised(4.0)), ..sized(20.0) };
        let layout = set(&Paragraph {
            spans: vec![span(0..3, on_a_ground(GOLD)), span(1..2, Partial { background: Some(Color::BLACK), ..inner })],
            ..Paragraph::new("abc", plain.clone())
        });
        let face = |size: f32| Face::of(&Style { size, ..plain.clone() }, &mut fonts());
        let [outer, own] = &places(&layout)[..] else { panic!("{:?}", layout.decorations) };
        assert_eq!((outer.1, outer.2, own.1, own.2), (0.0, 24.0, 6.0, 18.0));
        assert!(near(outer.3, -f64::from(face(10.0).ascent)));
        assert!(near(own.3, -f64::from(face(20.0).ascent) - 4.0));
    }

    #[test]
    fn a_ground_runs_on_behind_a_box_and_under_no_break_spaces_at_the_ends_of_a_line() {
        let boxed = |style: Partial| {
            set(&Paragraph {
                spans: vec![span(1..5, style)],
                inline_boxes: vec![crate::InlineBox { width: 7.0, height: 4.0, ..crate::InlineBox::default() }],
                ..Paragraph::new("aa\u{FFFC}a", Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() })
            })
        };
        assert_eq!(places(&boxed(on_a_ground(GOLD))).iter().map(|one| (one.1, one.2)).collect::<Vec<_>>(), [(6.0, 19.0)]);
        assert_eq!(places(&boxed(under())).len(), 1, "a line stops at the box");
        let spaced = set(&Paragraph {
            spans: vec![span(0..5, on_a_ground(GOLD))],
            ..Paragraph::new("\u{A0}a\u{A0}", Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() })
        });
        let [ground] = &places(&spaced)[..] else { panic!("{:?}", spaced.decorations) };
        assert!(near(ground.1, 0.0) && near(ground.2, f64::from(spaced.width)), "{ground:?} of {}", spaced.width);
    }

    #[test]
    fn a_ground_down_a_column_is_about_the_middle_of_characters_that_stand() {
        let style = Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() };
        let face = Face::of(&style, &mut fonts());
        let layout = set(&Paragraph {
            writing_mode: WritingMode::VerticalRl,
            spans: vec![span(3..6, on_a_ground(GOLD))],
            ..Paragraph::new("中中中", style)
        });
        let [ground] = &layout.decorations[..] else { panic!("{:?}", layout.decorations) };
        assert_eq!((ground.rect.y0, ground.rect.y1), (10.0, 20.0));
        assert!(near((ground.rect.x0 + ground.rect.x1) / 2.0, layout.lines[0].middle.into()));
        assert!(near(ground.rect.width(), (face.ascent + face.descent).into()));
    }

    #[test]
    fn a_line_over_some_letters_that_are_drawn_as_one_runs_along_their_share_of_the_glyph() {
        // Three letters in one glyph fifteen wide, after one of six.
        let plain = Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() };
        let ends = |spans: &[(usize, usize)], text: &str, style: Style| -> Vec<(f64, f64)> {
            let spans = spans.iter().map(|(start, end)| span(*start..*end, under())).collect();
            places(&set(&Paragraph { spans, ..Paragraph::new(text, style) })).iter().map(|(_, from, to, ..)| (*from, *to)).collect()
        };
        assert_eq!(ends(&[(1, 2)], "affia", plain.clone()), [(6.0, 11.0)]);
        assert_eq!(ends(&[(2, 4)], "affia", plain.clone()), [(11.0, 21.0)]);
        assert_eq!(ends(&[(2, 5)], "affia", plain.clone()), [(11.0, 27.0)]);
        assert_eq!(ends(&[(1, 2), (2, 4)], "affia", plain.clone()), [(6.0, 21.0)]);
        assert_eq!(ends(&[(0, 3)], "ffi", Style { horizontal_scale: 0.5, ..plain.clone() }), [(0.0, 7.5)]);
        assert_eq!(ends(&[(1, 3)], "ffi", Style { horizontal_scale: 0.5, ..plain.clone() }), [(2.5, 7.5)]);
        // Room after the glyph is after the last of the letters.
        let room = Style { text_autospace: TextAutospace::NORMAL, ..plain };
        assert_eq!(ends(&[(0, 2)], "ffi中", room.clone()), [(0.0, 10.0)]);
        assert_eq!(ends(&[(2, 6)], "ffi中", room), [(10.0, 26.25)]);
    }

    /// Geeza Pro draws the two letters as one glyph, the first at its right.
    #[cfg(target_os = "macos")]
    #[test]
    fn a_line_over_one_of_two_letters_read_from_the_right_is_at_its_side_of_the_glyph() {
        let plain = Style { family: "Geeza Pro".into(), text_decoration_line: TextDecorationLine::NONE, ..underlined() };
        let ends = |range| {
            let layout = set(&Paragraph { spans: vec![span(range, under())], ..Paragraph::new("\u{0644}\u{0627}", plain.clone()) });
            assert_eq!(layout.glyphs().len(), 1);
            let rect = layout.decorations[0].rect;
            (rect.x0, rect.x1, f64::from(layout.width))
        };
        let ((from, to, width), (other_from, other_to, _)) = (ends(0..2), ends(2..4));
        assert!(near(from, width / 2.0) && near(to, width), "{from}..{to}");
        assert!(near(other_from, 0.0) && near(other_to, width / 2.0), "{other_from}..{other_to}");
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
        let style = Style { text_decoration_line: BOTH, ..underlined() };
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
        let style = Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() };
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
        let bars = |text: &str, line: TextDecorationLine| -> Vec<(f64, f64)> {
            let style = Style { text_decoration_line: line, ..underlined() };
            let layout = set(&Paragraph::new(text, style));
            assert_eq!(layout.decorations.len(), 1);
            layout.decorations[0].bars.iter().map(|bar| (bar.x0, bar.x1)).collect()
        };
        let same = |bars: Vec<(f64, f64)>, expected: &[(f64, f64)]| {
            let same = bars.len() == expected.len()
                && bars.iter().zip(expected).all(|(bar, other)| near(bar.0, other.0) && near(bar.1, other.1));
            assert!(same, "{bars:?} and not {expected:?}");
        };
        same(bars("aga", TextDecorationLine::UNDERLINE), &[(0.0, 7.0 - clear), (11.0 + clear, 18.0)]);
        same(bars("gap", TextDecorationLine::UNDERLINE), &[(0.0, 1.0 - clear), (5.0 + clear, 13.0 - clear), (17.0 + clear, 18.0)]);
        same(bars("aba", TextDecorationLine::UNDERLINE), &[(0.0, 18.0)]);
        same(bars("aga", TextDecorationLine::LINE_THROUGH), &[(0.0, 18.0)]);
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
        let across = |lang: &str, text_decoration_line, text_orientation| {
            let style = Style { lang: lang.into(), text_decoration_line, text_orientation, ..underlined() };
            let layout = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("中あ", style) });
            let middle = f64::from(layout.lines[0].left + layout.lines[0].width / 2.0);
            let rect = layout.decorations[0].rect;
            (rect.x0 - middle, rect.x1 - middle)
        };
        let thickness = 10.0 / 18.0;
        let is = |(from, to): (f64, f64), left: f64| near(from, left) && near(to, left + thickness);
        for lang in ["ja", "ko", "ja-JP"] {
            assert!(is(across(lang, TextDecorationLine::UNDERLINE, TextOrientation::Mixed), 5.0), "{lang}");
            assert!(is(across(lang, TextDecorationLine::UNDERLINE, TextOrientation::Upright), 5.0), "{lang}");
        }
        for lang in ["zh", "zh-Hant", "en", ""] {
            assert!(is(across(lang, TextDecorationLine::UNDERLINE, TextOrientation::Mixed), -5.0 - thickness), "{lang}");
        }
        // A line through the text is in the middle of it either way, and text
        // laid on its side has both where they are across.
        assert!(is(across("ja", TextDecorationLine::LINE_THROUGH, TextOrientation::Mixed), -thickness / 2.0));
        let (from, _) = across("ja", TextDecorationLine::UNDERLINE, TextOrientation::Sideways);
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
                ..Paragraph::new("aaaaaaaa bbb", Style { text_decoration_line: TextDecorationLine::NONE, ..underlined() })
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
        let plain = Paragraph::new("agb", Style { family: SANS.into(), text_decoration_line: TextDecorationLine::NONE, ..underlined() });
        let lined = Paragraph { spans: vec![span(1..2, under())], ..plain.clone() };
        let (plain, lined) = (set(&plain), set(&lined));
        assert_eq!((plain.runs.len(), plain.glyphs()), (lined.runs.len(), lined.glyphs()));
        assert!(plain.decorations.is_empty());
    }

    /// Where the lines of `aga` in `style` run across it, down from the
    /// baseline. The ascent of the face is 8 and its descent 2.
    fn across(style: Style) -> Vec<(f64, f64)> {
        let layout = set(&Paragraph::new("aga", style));
        let baseline = f64::from(layout.lines[0].baseline);
        layout.decorations.iter().map(|one| (one.rect.y0 - baseline, one.rect.y1 - baseline)).collect()
    }

    #[test]
    fn a_line_grows_away_from_the_letters_and_one_through_them_both_ways() {
        let all = TextDecorationLine { underline: true, overline: true, line_through: true };
        let lines = |text_decoration_style, thickness| {
            across(Style {
                text_decoration_line: all,
                text_decoration_style,
                text_decoration_thickness: thickness,
                ..underlined()
            })
        };
        let is = |lines: Vec<(f64, f64)>, expected: [(f64, f64); 3]| {
            let same = lines.iter().zip(expected).all(|(a, b)| near(a.0, b.0) && near(a.1, b.1));
            assert!(lines.len() == 3 && same, "{lines:?} and not {expected:?}");
        };
        let plain = 10.0 / 18.0;
        let through = -4.0 + plain / 2.0;
        let auto = TextDecorationThickness::Auto;
        is(lines(TextDecorationStyle::Solid, auto), [(plain, 2.0 * plain), (-8.0 - plain, -8.0), (-4.0, -4.0 + plain)]);
        for thickness in [TextDecorationThickness::Length(2.0), TextDecorationThickness::Percentage(20.0)] {
            is(lines(TextDecorationStyle::Dashed, thickness), [(plain, plain + 2.0), (-10.0, -8.0), (through - 1.0, through + 1.0)]);
            // Two bars of two with one between them.
            is(lines(TextDecorationStyle::Double, thickness), [(plain, plain + 5.0), (-13.0, -8.0), (through - 2.5, through + 2.5)]);
        }
        assert!(lines(TextDecorationStyle::Solid, TextDecorationThickness::Length(0.0)).is_empty());
    }

    #[test]
    fn an_underline_is_moved_from_the_baseline_or_from_below_the_letters() {
        let top = |text_underline_offset, under| {
            let text_underline_position = TextUnderlinePosition { under, ..TextUnderlinePosition::default() };
            across(Style { text_underline_offset, text_underline_position, ..underlined() })[0].0
        };
        assert!(near(top(TextUnderlineOffset::Auto, true), 2.0));
        assert!(near(top(TextUnderlineOffset::Length(3.0), false), 3.0));
        assert!(near(top(TextUnderlineOffset::Percentage(-10.0), false), -1.0));
        assert!(near(top(TextUnderlineOffset::Length(3.0), true), 5.0));
    }

    #[test]
    fn letters_break_a_line_over_them_too_and_none_where_nothing_is_skipped() {
        let bars = |line, offset, text_decoration_skip_ink| {
            let style = Style {
                text_decoration_line: line,
                text_underline_offset: TextUnderlineOffset::Length(offset),
                text_decoration_skip_ink,
                ..underlined()
            };
            set(&Paragraph::new("aga", style)).decorations[0].bars.len()
        };
        use TextDecorationSkipInk::{All, Auto, None};
        assert_eq!([Auto, None, All].map(|skip| bars(TextDecorationLine::UNDERLINE, 1.0, skip)), [2, 1, 2]);
        // Nothing in the letters reaches over their ascent.
        assert_eq!([Auto, None, All].map(|skip| bars(TextDecorationLine::OVERLINE, 1.0, skip)), [1, 1, 1]);
        // A character that stands is skipped only where every one is.
        let column = |text_decoration_skip_ink| {
            let style = Style { text_decoration_skip_ink, text_underline_offset: TextUnderlineOffset::Length(-3.0), ..underlined() };
            set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("中中", style) }).decorations[0].bars.len()
        };
        assert_eq!(column(Auto), 1);
        assert_ne!(column(All), 1);
    }

    #[test]
    fn a_column_has_its_line_on_the_side_that_is_named_and_the_line_over_it_on_the_other() {
        let sides = |lang: &str, side, text_orientation| -> Vec<f64> {
            let style = Style {
                lang: lang.into(),
                text_orientation,
                text_decoration_line: TextDecorationLine { overline: true, ..TextDecorationLine::UNDERLINE },
                text_decoration_thickness: TextDecorationThickness::Length(1.0),
                text_underline_position: TextUnderlinePosition { under: false, side },
                ..underlined()
            };
            let layout = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new("中中", style) });
            let line = &layout.lines[0];
            let from = match text_orientation {
                TextOrientation::Sideways => line.baseline,
                _ => line.left + line.width / 2.0,
            };
            layout.decorations.iter().map(|one| one.rect.x0 - f64::from(from)).map(|x| (x * 100.0).round() / 100.0).collect()
        };
        use TextOrientation::{Mixed, Sideways};
        assert_eq!(sides("zh", UnderlineSide::Auto, Mixed), [-6.0, 5.0]);
        assert_eq!(sides("zh", UnderlineSide::Right, Mixed), [5.0, -6.0]);
        assert_eq!(sides("ja", UnderlineSide::Auto, Mixed), [5.0, -6.0]);
        assert_eq!(sides("ja", UnderlineSide::Left, Mixed), [-6.0, 5.0]);
        // Text on its side has them past what its face reaches.
        assert_eq!(sides("en", UnderlineSide::Left, Sideways), [-3.0, 8.0]);
        assert_eq!(sides("en", UnderlineSide::Right, Sideways), [8.0, -3.0]);
    }

    #[test]
    fn a_line_in_a_colour_of_its_own_keeps_it_but_in_what_the_text_casts() {
        let (red, blue) = (Color::rgb(1.0, 0.0, 0.0), Color::rgb(0.0, 0.0, 1.0));
        let stated = Partial { text_decoration_color: Some(Some(red)), color: Some(blue), ..under() };
        let paragraph = Paragraph {
            spans: vec![span(1..2, stated)],
            ..Paragraph::new("aba", Style { text_decoration_color: Some(blue), ..underlined() })
        };
        let layout = set(&paragraph);
        let colors: Vec<Color> = layout.decorations.iter().map(|one| one.color).collect();
        assert_eq!(colors, [blue, red]);
        let recolored = layout.with_span_colors(&[Some(Color::BLACK)]);
        assert_eq!(recolored.decorations, layout.decorations);
        for (over_spans, expected) in [(false, ["#0000ff", "#ff0000"]), (true, ["#000000", "#000000"])] {
            let mut picture = Picture::new();
            layout.draw_in(&mut picture, Affine::IDENTITY, Some(&Paint::Solid(Color::BLACK)), over_spans, None);
            let transcript = picture.transcript();
            let fills = transcript.lines().filter(|line| line.starts_with("fill"));
            assert!(fills.zip(expected).all(|(line, color)| line.contains(color)), "{over_spans}: {transcript}");
        }
        // How a line looks is not taken from the text round what asked for it.
        let plain = Paragraph {
            spans: vec![span(1..2, under())],
            ..Paragraph::new("aba", Style {
                text_decoration_line: TextDecorationLine::NONE,
                text_decoration_color: Some(blue),
                text_decoration_style: TextDecorationStyle::Wavy,
                ..underlined()
            })
        };
        let [one] = &set(&plain).decorations[..] else {
            panic!("one line");
        };
        assert_eq!((one.color, one.own_color, one.style), (Color::BLACK, false, TextDecorationStyle::Solid));
    }
}
