//! What a paragraph is after it is set: its lines, the runs of
//! positioned glyphs on them, and each glyph as an author addresses it.

use std::borrow::Cow;
use std::ops::Range;

use parley::PositionedLayoutItem;
use sigil_core::Color;
use sigil_picture::kurbo::{Affine, Stroke};
use sigil_picture::{GlyphRun, Paint, Picture};

use crate::initial::Stood;
use crate::narrowing::{self, Widened};
use crate::paragraph::Ink;
use crate::tabs::Led;
use crate::units::Units;
use crate::annotation::ruby::Base;
use crate::{Annotation, Decoration, DecorationLine, FontSmooth, PlacedBox, hyphen, synthesis, tabs};

/// One line of a layout.
#[derive(Clone, Debug, PartialEq)]
pub struct Line {
    /// The bytes of the paragraph's text this line holds, those of a letter
    /// that is set as several of which it holds only some included.
    pub text: Range<usize>,
    /// Where the line's glyphs sit vertically, from the layout's top.
    pub baseline: f32,
    /// The top and bottom of the line's box.
    pub top: f32,
    pub bottom: f32,
    /// Where the line's content starts and how far it runs, the marks that
    /// hang past its edges and what justifying it opens included.
    pub left: f32,
    pub width: f32,
    /// How far the line's faces reach above the baseline and below it,
    /// the farthest of any on it, whatever the line height and the boxes
    /// make of the line. In a column they reach right of the baseline and
    /// left of it. A line with no glyphs has those of the text's own face.
    pub ascent: f32,
    pub descent: f32,
    /// How far across a column the middle is that its upright characters stand
    /// in, wherever the edges of its box are.
    pub(crate) middle: f32,
    /// How far the box it was set in reaches over its baseline and under it,
    /// whatever its box has been given or lost since.
    pub(crate) reach: (f32, f32),
    /// The room kept clear before the line's box and after it for what stands
    /// beside the line, where it is set into a flow, until the box takes it in.
    pub(crate) kept: (f32, f32),
    /// How much of `width` hangs past the edges the line was set between.
    pub(crate) hung: f32,
    /// How far in it starts, beside its indent, for an initial letter, from the
    /// edge it is set at or that of its stretch of a flow.
    pub(crate) inset: f32,
}

/// One glyph as an author addresses it: which run it is in and where in
/// that run, the byte of text it came from, where it sits and how far it
/// advances.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Glyph {
    pub run: usize,
    pub index: usize,
    pub line: usize,
    /// The byte in the paragraph's text of the cluster this glyph belongs
    /// to. Glyphs of one ligature share it.
    pub text: usize,
    /// Which cluster of the paragraph this glyph belongs to, counted in
    /// reading order from the start of the text.
    pub cluster: usize,
    /// Which word of the paragraph this glyph belongs to. A word is a
    /// stretch of text with no white space in it, and white space counts
    /// with the word before it.
    pub word: usize,
    pub x: f32,
    pub y: f32,
    pub advance: f32,
}

/// Glyphs of one face, size and colour on one line.
#[derive(Clone, Debug, PartialEq)]
pub struct Run {
    pub line: usize,
    /// The glyphs, positioned in the layout's coordinates.
    pub glyphs: GlyphRun,
    /// For each glyph, the byte of text its cluster starts at.
    pub text: Vec<usize>,
    pub advances: Vec<f32>,
    /// For each glyph, how far along its line the room it advances over
    /// starts: across the line, or down the column. The glyph itself may
    /// stand off that, as a mark over a letter does. `None` where each
    /// glyph's own x is where its room starts, as in most lines across.
    pub(crate) starts: Option<Vec<f32>>,
    /// The span that stated the colour the run is in, by its place among
    /// the paragraph's spans, or `None` where the paragraph's own style
    /// gave it. A run a span coloured keeps its colour where the rest of
    /// the text is given another paint.
    pub colored_by: Option<usize>,
    /// For a run shaped top to bottom, to stand upright in a column: how
    /// far across and down the column each glyph's origin is from the
    /// point at the column's middle where the glyph starts.
    pub(crate) upright: Option<Vec<(f32, f32)>>,
}

/// Text after setting: lines, and on them runs of positioned glyphs.
#[derive(Clone, Debug, Default)]
pub struct Layout {
    /// The width of the widest line, trailing spaces excluded.
    pub width: f32,
    pub height: f32,
    pub lines: Vec<Line>,
    pub runs: Vec<Run>,
    /// The lines under the text, over it and through it, in the order they are
    /// painted within each [`DecorationLine`](crate::DecorationLine): one for
    /// each stretch a style or a span asks for one over, on each line.
    pub decorations: Vec<Decoration>,
    /// What is set small beside the lines, line by line in the order of the
    /// text: the annotation of each ruby whose base is set, and the emphasis
    /// marks of each stretch of a line that has them. None of its glyphs is among
    /// those of `runs`, nor in [`Layout::glyphs`].
    pub annotations: Vec<Annotation>,
    /// Where the paragraph's boxes stand, for those in lines that are set.
    pub boxes: Vec<PlacedBox>,
    /// The byte of the paragraph's text from which it is not set, for want of
    /// room in its flow or of lines, or of room for its last line where it has an
    /// ellipsis. `None` when all of it is.
    pub overflow: Option<usize>,
    /// Whether the lines are columns that read downward. A column's
    /// `left` and `width` are then where it stands and how thick it is,
    /// its `top` and `bottom` where its text starts and ends, and its
    /// `baseline` the x of the line that glyphs lying on their side
    /// stand on.
    pub vertical: bool,
    /// Which cluster and which word each glyph belongs to.
    pub(crate) units: Units,
    /// What the rubies stand on, for them to be set once the lines are where
    /// they stay.
    pub(crate) bases: Vec<Base>,
    /// The gaps before the stops of its tabs that a leader fills, until it does.
    pub(crate) led: Vec<Led>,
    /// Whether its lines read from the right.
    pub(crate) right_to_left: bool,
    /// The initial letters beside its lines, until its text holds them.
    pub(crate) initials: Vec<Stood>,
}

/// Two layouts are equal where all they say is, whether or not anybody has
/// asked either which cluster and which word each glyph belongs to.
impl PartialEq for Layout {
    fn eq(&self, other: &Self) -> bool {
        // Every field is named, so one added is not forgotten.
        let Self { width, height, lines, runs, decorations, annotations, boxes, overflow, vertical, units: _, bases: _, led: _, right_to_left: _, initials: _ } = self;
        (width, height, overflow, vertical) == (&other.width, &other.height, &other.overflow, &other.vertical)
            && (lines, boxes, runs, decorations) == (&other.lines, &other.boxes, &other.runs, &other.decorations)
            && *annotations == other.annotations
            && self.numbered() == other.numbered()
    }
}

impl Layout {
    pub(crate) fn read(set: &parley::Layout<Ink>, text: &str) -> Layout {
        let mut layout = Layout {
            width: set.width(),
            height: set.height(),
            units: Units::of(text),
            right_to_left: set.is_rtl(),
            ..Layout::default()
        };
        let own = set.root_span_metrics().map_or((0.0, 0.0), |face| (face.ascent, face.descent));
        // The glyphs of the run being read, so that its lists are made once
        // it is known how many there are.
        let mut raws: Vec<parley::Glyph> = Vec::new();
        let scaled = set.styles().iter().any(|style| style.brush.scale != 1.0);
        let bytes = text.as_bytes();
        for (line_index, line) in set.lines().enumerate() {
            let metrics = line.metrics();
            let first_run = layout.runs.len();
            layout.lines.push(Line {
                text: line.text_range(),
                baseline: metrics.baseline,
                top: metrics.block_min_coord,
                bottom: metrics.block_max_coord,
                // White space that hangs off a line that reads from the right
                // hangs at its left.
                left: metrics.offset
                    + metrics.inline_min_coord
                    + if set.is_rtl() { metrics.hanging_advance } else { 0.0 },
                width: metrics.advance - metrics.hanging_advance,
                ascent: own.0,
                descent: own.1,
                middle: 0.0,
                reach: (metrics.baseline - metrics.block_min_coord, metrics.block_max_coord - metrics.baseline),
                kept: (0.0, 0.0),
                hung: 0.0,
                inset: 0.0,
            });
            let mut reach: Option<(f32, f32)> = None;
            // How far what comes next on the line stands from where Parley has
            // it, for letters before it that are not as wide as their face's.
            // White space that hangs at the left hangs off letters that stay.
            let mut moved = 0.0;
            let widened = if scaled { Widened::of(&line, text) } else { Widened::default() };
            layout.lines[line_index].width += widened.set;
            if set.is_rtl() {
                moved -= widened.hanging;
            }

            // One shaped run can come out as several glyph runs, split where
            // the style changes. The clusters of a shaped run are walked
            // once across all of them, so each glyph run takes the clusters
            // that follow the ones the previous took.
            let mut walked: Option<(usize, usize)> = None;
            for item in line.items() {
                let glyph_run = match item {
                    PositionedLayoutItem::GlyphRun(glyph_run) => glyph_run,
                    PositionedLayoutItem::InlineBox(object) => {
                        let mut placed = PlacedBox::read(&object, line_index);
                        placed.x += moved;
                        layout.boxes.push(placed);
                        continue;
                    }
                };
                let run = glyph_run.run();
                let face = run.font_metrics();
                let raised = metrics.baseline - glyph_run.baseline();
                let (above, below) = (face.ascent + raised, face.descent - raised);
                let (ascent, descent) = reach.unwrap_or((above, below));
                reach = Some((ascent.max(above), descent.max(below)));
                let style = glyph_run.style();
                raws.clear();
                raws.extend(glyph_run.glyphs());
                let mut glyphs = Vec::with_capacity(raws.len());
                let mut advances = Vec::with_capacity(raws.len());
                // An upright run keeps where each glyph starts along the
                // line apart from the glyph's offset from that point,
                // which only means something once the line is a column.
                let mut upright = run.is_upright().then(|| Vec::with_capacity(raws.len()));
                let mut skip = match walked {
                    Some((index, taken)) if index == run.index() => taken,
                    _ => 0,
                };
                let scale = style.brush.scale;
                // How much wider than Parley's each glyph's own advance is.
                let mut wider: Vec<f32> = Vec::new();
                let mut text = Vec::with_capacity(raws.len());
                let mut taken = skip;
                for cluster in run.visual_clusters() {
                    if text.len() >= raws.len() {
                        break;
                    }
                    let count = cluster.glyphs().count();
                    if skip >= count && count > 0 {
                        skip -= count;
                        continue;
                    }
                    if count == 0 && skip > 0 {
                        continue;
                    }
                    for _ in 0..count {
                        text.push(cluster.text_range().start);
                    }
                    if scale != 1.0 && upright.is_none() {
                        wider.extend(cluster.glyphs().map(|glyph| glyph.advance * (scale - 1.0)));
                        // The last of a cluster has the spacing after it, which
                        // is not another width.
                        if let Some((last, before)) = wider[text.len() - count..].split_last_mut() {
                            *last = widened.at(cluster.text_range().start) - before.iter().sum::<f32>();
                        }
                    }
                    taken += count;
                }
                text.resize(raws.len(), run.text_range().start);
                walked = Some((run.index(), taken));
                tabs::blank(&mut raws, &text, bytes, run.font());

                let mut stands_off = false;
                let mut along = glyph_run.offset() + moved;
                for (index, raw) in raws.iter_mut().enumerate() {
                    raw.x *= scale;
                    let (mut x, mut y) = (raw.x + along, raw.y + glyph_run.baseline());
                    match &mut upright {
                        Some(offsets) => {
                            (x, y) = (x - raw.x, y - raw.y);
                            offsets.push((raw.x, raw.y));
                        }
                        None => stands_off |= raw.x != 0.0,
                    }
                    let by = wider.get(index).copied().unwrap_or(0.0);
                    glyphs.push(sigil_picture::Glyph { id: raw.id, x, y });
                    advances.push(raw.advance + by);
                    along += raw.advance + by;
                    moved += by;
                }
                let starts = stands_off.then(|| glyphs.iter().zip(&raws).map(|(glyph, raw)| glyph.x - raw.x).collect());

                layout.runs.push(Run {
                    line: line_index,
                    glyphs: GlyphRun {
                        font: run.font().clone(),
                        size: run.font_size(),
                        coords: run.normalized_coords().iter().map(|coord| coord.to_bits()).collect(),
                        glyphs,
                        paint: Paint::Solid(style.brush.color),
                        paint_transform: None,
                        transform: Affine::IDENTITY,
                        glyph_transform: narrowing::drawn_at(scale, synthesis::slant(run, &style.brush)),
                        embolden: synthesis::embolden(run, &style.brush),
                        stroke: None,
                        antialias: style.brush.smooth == FontSmooth::Auto,
                    },
                    text,
                    advances,
                    starts,
                    colored_by: style.brush.span,
                    upright,
                });
            }

            if let Some(line) = layout.lines.last_mut() {
                (line.ascent, line.descent) = reach.unwrap_or(own);
            }

            // Parley shapes the end of a line broken at a soft hyphen apart
            // from the rest of the line, so the hyphen it ends the line with,
            // and the letters shaped with it, arrive as a glyph run of their
            // own. That run joins the one before it where nothing else parts
            // them, so a line's runs part only where its text's style or face
            // does.
            let end = line.text_range().end;
            if line.break_reason() == parley::BreakReason::Regular
                && text.get(..end).is_some_and(|set| set.ends_with(hyphen::SOFT_HYPHEN))
            {
                join_line_end(&mut layout.runs, first_run, end - hyphen::SOFT_HYPHEN.len_utf8());
            }
        }
        layout
    }

    /// How far down the lowest line ends, and the room kept clear after it.
    pub(crate) fn depth(&self) -> f32 {
        self.lines.iter().map(|line| line.bottom + line.kept.1).fold(0.0, f32::max)
    }

    /// How many clusters the glyphs belong to between them.
    pub fn clusters(&self) -> usize {
        self.numbered().starts.len()
    }

    /// How many words the paragraph's text holds.
    pub fn words(&self) -> usize {
        self.numbered().word_count
    }

    /// Every glyph in reading order of the lines, as an author addresses
    /// one.
    pub fn glyphs(&self) -> Vec<Glyph> {
        let numbered = self.numbered();
        let mut units = numbered.clusters.iter().zip(&numbered.words);
        let mut glyphs = Vec::with_capacity(numbered.clusters.len());
        for (run_index, run) in self.runs.iter().enumerate() {
            for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
                let (cluster, word) = units.next().map_or((0, 0), |(cluster, word)| (*cluster, *word));
                glyphs.push(Glyph {
                    run: run_index,
                    index,
                    line: run.line,
                    text: run.text[index],
                    cluster,
                    word,
                    x: glyph.x,
                    y: glyph.y,
                    advance: run.advances[index],
                });
            }
        }
        glyphs
    }

    /// Where the room of each glyph starts and ends along its line, across
    /// it or down a column, in the order [`Layout::glyphs`] has them. What
    /// spacing and justifying leave after a glyph is in its room.
    pub fn rooms(&self) -> Vec<(f32, f32)> {
        self.runs
            .iter()
            .flat_map(|run| {
                run.starts().into_owned().into_iter().zip(&run.advances).map(|(start, advance)| (start, start + advance))
            })
            .collect()
    }

    /// Records the whole layout into `picture` with its top-left corner
    /// where `transform` puts the origin: what is drawn under the letters and
    /// over them, the letters, what is drawn through them, and after all of it
    /// what is set beside the lines.
    pub fn draw(&self, picture: &mut Picture, transform: Affine) {
        self.draw_backgrounds(picture, transform);
        self.draw_in(picture, transform, None, false, None);
    }

    /// Whether [`Layout::draw_backgrounds`] records anything.
    pub fn has_backgrounds(&self) -> bool {
        self.decorations.iter().any(|decoration| decoration.kind == DecorationLine::Background)
    }

    /// Records the grounds behind the words of the spans that state one, and
    /// nothing of the text, which whoever paints the text in more than one
    /// pass lays down first and once.
    pub fn draw_backgrounds(&self, picture: &mut Picture, transform: Affine) {
        for ground in self.decorations.iter().filter(|decoration| decoration.kind == DecorationLine::Background) {
            ground.draw(picture, &Paint::Solid(ground.color), self.vertical, transform);
        }
    }

    /// [`Layout::draw`] in `paint`, whose coordinates are the layout's own,
    /// where it is given. What a span coloured, a run or a decoration, and a
    /// decoration with a colour of its own keep that, unless the paint goes
    /// `over_spans`, as what a text casts does. With a `stroke` the letters'
    /// outlines are stroked instead of filled; decorations are not.
    /// The grounds of the spans are left to [`Layout::draw_backgrounds`].
    pub fn draw_in(
        &self,
        picture: &mut Picture,
        transform: Affine,
        paint: Option<&Paint>,
        over_spans: bool,
        stroke: Option<&Stroke>,
    ) {
        let whole = Drawn { paint, over_spans, stroke, vertical: self.vertical, transform };
        whole.draw(picture, &self.runs, &self.decorations);
        for annotation in &self.annotations {
            let own = Drawn { paint: paint.filter(|_| over_spans || !annotation.own_color), ..whole };
            own.draw(picture, &annotation.runs, &annotation.decorations);
        }
    }

    /// This layout with each run and each decoration a span coloured, and what is
    /// set beside its text, in
    /// the colour `colors` gives that span, by the span's place among the
    /// paragraph's spans. What a span `colors` gives no colour coloured keeps
    /// its own. Nothing is set again: a span whose colour alone changed
    /// needs no other lines.
    pub fn with_span_colors(&self, colors: &[Option<Color>]) -> Layout {
        let mut layout = self.clone();
        let given = |colored_by: Option<usize>| colored_by.and_then(|span| colors.get(span).copied().flatten());
        for run in &mut layout.runs {
            if let Some(color) = given(run.colored_by) {
                run.glyphs.paint = Paint::Solid(color);
            }
        }
        for decoration in layout.decorations.iter_mut().filter(|decoration| !decoration.own_color) {
            decoration.color = given(decoration.colored_by).unwrap_or(decoration.color);
        }
        for annotation in &mut layout.annotations {
            annotation.recolor(given);
        }
        layout
    }
}

impl Run {
    /// Takes the glyphs from the one at `index` on out as a run of their own.
    pub(crate) fn split_off(&mut self, index: usize) -> Run {
        let glyphs = self.glyphs.glyphs.split_off(index);
        Run {
            line: self.line,
            glyphs: GlyphRun { glyphs, ..self.glyphs.clone() },
            text: self.text.split_off(index),
            advances: self.advances.split_off(index),
            starts: self.starts.as_mut().map(|starts| starts.split_off(index)),
            colored_by: self.colored_by,
            upright: self.upright.as_mut().map(|offsets| offsets.split_off(index)),
        }
    }

    /// Puts the glyphs of `next`, which are drawn as these are, after these.
    pub(crate) fn append(&mut self, next: Run) {
        if self.starts.is_some() || next.starts.is_some() {
            self.starts = Some([self.starts(), next.starts()].concat());
        }
        if let Some(offsets) = &mut self.upright {
            offsets.extend(next.upright.unwrap_or_default());
        }
        self.glyphs.glyphs.extend(next.glyphs.glyphs);
        self.text.extend(next.text);
        self.advances.extend(next.advances);
    }

    /// Where the room of each glyph starts along its line.
    pub(crate) fn starts(&self) -> Cow<'_, [f32]> {
        match &self.starts {
            Some(starts) => Cow::Borrowed(starts),
            None => self.glyphs.glyphs.iter().map(|glyph| glyph.x).collect(),
        }
    }
}

/// How runs and their decorations are recorded.
#[derive(Clone, Copy)]
struct Drawn<'a> {
    paint: Option<&'a Paint>,
    over_spans: bool,
    stroke: Option<&'a Stroke>,
    vertical: bool,
    transform: Affine,
}

impl Drawn<'_> {
    fn draw(self, picture: &mut Picture, runs: &[Run], decorations: &[Decoration]) {
        let Self { paint, over_spans, stroke, vertical, transform } = self;
        let paint_of = |colored_by: Option<usize>| paint.filter(|_| over_spans || colored_by.is_none());
        let decorate = |picture: &mut Picture, kind: DecorationLine| {
            for decoration in decorations.iter().filter(|decoration| decoration.kind == kind) {
                let paint = paint_of(decoration.colored_by).filter(|_| over_spans || !decoration.own_color);
                let paint = paint.cloned().unwrap_or(Paint::Solid(decoration.color));
                decoration.draw(picture, &paint, vertical, transform);
            }
        };
        decorate(picture, DecorationLine::Underline);
        decorate(picture, DecorationLine::Overline);
        for run in runs {
            let mut glyphs = run.glyphs.clone();
            glyphs.transform = transform * glyphs.transform;
            if let Some(paint) = paint_of(run.colored_by) {
                glyphs.paint = paint.clone();
            }
            if let Some(stroke) = stroke {
                glyphs.stroke = Some(stroke.clone());
            }
            picture.glyphs(glyphs);
        }
        decorate(picture, DecorationLine::LineThrough);
    }
}

/// Joins the last run of a line, which holds the soft hyphen at byte
/// `soft`, to the run before it, when both are in one face, size, paint, slant
/// and boldness, lie across, and the second starts where the first ends.
/// `first` is the line's first run.
fn join_line_end(runs: &mut Vec<Run>, first: usize, soft: usize) {
    let [.., before, end] = &runs[first..] else {
        return;
    };
    let (a, b) = (&before.glyphs, &end.glyphs);
    let adjoining = |left: f32, right: f32| (left - right).abs() < 0.01;
    let joins = end.text.contains(&soft)
        && before.colored_by == end.colored_by
        && before.upright.is_none()
        && end.upright.is_none()
        && (&a.font, a.size, &a.coords, &a.paint, a.transform) == (&b.font, b.size, &b.coords, &b.paint, b.transform)
        && (&a.glyph_transform, a.embolden, &a.stroke, a.antialias) == (&b.glyph_transform, b.embolden, &b.stroke, b.antialias)
        && match (a.glyphs.last().zip(before.advances.last()), b.glyphs.first()) {
            (Some((last, advance)), Some(next)) => adjoining(last.x + advance, next.x) && last.y == next.y,
            _ => false,
        };
    if !joins {
        return;
    }
    let Some(end) = runs.pop() else {
        return;
    };
    let Some(before) = runs.last_mut() else {
        return;
    };
    before.append(end);
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Fonts, Paragraph, Partial, Span, Style, TextDecorationLine};

    /// The instrument face: its letters advance 0.6 em, its space advances
    /// 0.3 em, and it sets `ffi` as one glyph.
    const INSTRUMENT: &str = "Sigil Instrument Sans";

    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn ten() -> Style {
        Style {
            family: INSTRUMENT.to_owned(),
            size: 10.0,
            ..Style::default()
        }
    }

    #[test]
    fn glyphs_sit_where_the_faces_advances_put_them() {
        let layout = Paragraph::new("ab c", ten()).layout(&mut fonts());
        let xs: Vec<f32> = layout.glyphs().iter().map(|glyph| glyph.x).collect();
        assert_eq!(xs, [0.0, 6.0, 12.0, 15.0]);
        assert_eq!(layout.width, 21.0);
        assert_eq!(layout.lines.len(), 1);
    }

    #[test]
    fn lines_break_at_the_width_and_only_between_words() {
        let paragraph = Paragraph {
            width: Some(40.0),
            ..Paragraph::new("aaa bbb ccc", ten())
        };
        let layout = paragraph.layout(&mut fonts());
        let starts: Vec<usize> = layout.lines.iter().map(|line| line.text.start).collect();
        assert_eq!(starts, [0, 8]);
        assert_eq!(layout.lines[0].width, 39.0);
        assert!(layout.lines[1].baseline > layout.lines[0].baseline);
    }

    #[test]
    fn every_glyph_knows_its_cluster_and_its_word() {
        let layout = Paragraph::new("ab  ffi c", ten()).layout(&mut fonts());
        let glyphs = layout.glyphs();
        let clusters: Vec<usize> = glyphs.iter().map(|glyph| glyph.cluster).collect();
        let words: Vec<usize> = glyphs.iter().map(|glyph| glyph.word).collect();
        // The ligature is one cluster, and white space counts with the
        // word before it.
        assert_eq!(clusters, [0, 1, 2, 3, 4, 5, 6]);
        assert_eq!(words, [0, 0, 0, 0, 1, 1, 2]);
        assert_eq!((layout.clusters(), layout.words()), (7, 3));
    }

    #[test]
    fn a_word_keeps_its_number_across_a_line_break_and_a_span() {
        let paragraph = Paragraph {
            width: Some(40.0),
            spans: vec![Span {
                range: 9..10,
                style: Partial {
                    weight: Some(700.0),
                    ..Partial::default()
                },
            }],
            ..Paragraph::new("aaa bbb ccc", ten())
        };
        let layout = paragraph.layout(&mut fonts());
        let last: Vec<usize> =
            layout.glyphs().iter().filter(|glyph| glyph.line == 1).map(|glyph| glyph.word).collect();
        assert_eq!(last, [2, 2, 2]);
    }

    #[test]
    fn a_span_takes_another_colour_with_its_decoration_and_keeps_its_glyphs() {
        let (red, blue) = (Color::rgb(1.0, 0.0, 0.0), Color::rgb(0.0, 0.0, 1.0));
        let span = |range: Range<usize>, color| Span {
            range,
            style: Partial {
                color: Some(color),
                text_decoration_line: Some(TextDecorationLine::UNDERLINE),
                ..Partial::default()
            },
        };
        let layout = Paragraph {
            // Two spans of one colour are two runs, each its span's.
            spans: vec![span(1..2, red), span(2..3, red)],
            ..Paragraph::new("abcd", ten())
        }
        .layout(&mut fonts());
        let colored: Vec<Option<usize>> = layout.runs.iter().map(|run| run.colored_by).collect();
        assert_eq!(colored, [None, Some(0), Some(1), None]);
        let recolored = layout.with_span_colors(&[None, Some(blue)]);
        let paints: Vec<&Paint> = recolored.runs.iter().map(|run| &run.glyphs.paint).collect();
        assert_eq!(
            paints,
            [&Paint::Solid(Color::BLACK), &Paint::Solid(red), &Paint::Solid(blue), &Paint::Solid(Color::BLACK)]
        );
        let bars: Vec<Color> = recolored.decorations.iter().map(|decoration| decoration.color).collect();
        assert_eq!(bars, [red, blue]);
        assert_eq!(recolored.glyphs(), layout.glyphs());
    }

    #[test]
    fn a_layout_records_its_runs_and_its_decorations() {
        let layout = Paragraph::new(
            "ab",
            Style {
                text_decoration_line: TextDecorationLine::UNDERLINE,
                ..ten()
            },
        )
        .layout(&mut fonts());
        let mut picture = Picture::new();
        layout.draw(&mut picture, Affine::translate((100.0, 50.0)));
        let transcript = picture.transcript();
        let lines: Vec<&str> = transcript.lines().collect();
        assert_eq!(lines.len(), 2, "{transcript}");
        assert!(lines[0].starts_with("fill rect (0, "), "{transcript}");
        assert!(lines[1].starts_with("glyphs 2 size 10 from (0, "), "{transcript}");
        assert!(lines[1].ends_with("#000000 at (100, 50)"), "{transcript}");
    }
}
