//! What a paragraph is after it is set: its lines, the runs of
//! positioned glyphs on them, and each glyph as an author addresses it.

use std::borrow::Cow;
use std::ops::Range;

use parley::PositionedLayoutItem;
use sigil_core::Color;
use sigil_picture::kurbo::{Affine, Rect};
use sigil_picture::{GlyphRun, Paint, Picture};

use crate::paragraph::Ink;
use crate::units::Units;
use crate::{FontSmooth, PlacedBox, hyphen};

/// One line of a layout.
#[derive(Clone, Debug, PartialEq)]
pub struct Line {
    /// The bytes of the paragraph's text this line holds.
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
    /// How much of `width` hangs past the edges the line was set between.
    pub(crate) hung: f32,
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

/// Glyphs of one face, size and colour on one line, with the decoration
/// drawn beneath or through them.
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
    /// The underline and strikethrough bars, when the style asks for them.
    pub decorations: Vec<(Rect, Color)>,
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
    /// Where the paragraph's boxes stand, for those in lines that are set.
    pub boxes: Vec<PlacedBox>,
    /// The byte of the paragraph's text from which it is not set, for
    /// want of room in its flow or of lines. `None` when all of it is.
    pub overflow: Option<usize>,
    /// Whether the lines are columns that read downward. A column's
    /// `left` and `width` are then where it stands and how thick it is,
    /// its `top` and `bottom` where its text starts and ends, and its
    /// `baseline` the x of the line that glyphs lying on their side
    /// stand on.
    pub vertical: bool,
    /// Which cluster and which word each glyph belongs to.
    pub(crate) units: Units,
}

/// Two layouts are equal where all they say is, whether or not anybody has
/// asked either which cluster and which word each glyph belongs to.
impl PartialEq for Layout {
    fn eq(&self, other: &Self) -> bool {
        // Every field is named, so one added is not forgotten.
        let Self { width, height, lines, runs, boxes, overflow, vertical, units: _ } = self;
        (width, height, overflow, vertical) == (&other.width, &other.height, &other.overflow, &other.vertical)
            && (lines, boxes, runs) == (&other.lines, &other.boxes, &other.runs)
            && self.numbered() == other.numbered()
    }
}

impl Layout {
    pub(crate) fn read(set: &parley::Layout<Ink>, text: &str) -> Layout {
        let mut layout = Layout {
            width: set.width(),
            height: set.height(),
            units: Units::of(text),
            ..Layout::default()
        };
        let own = set.root_span_metrics().map_or((0.0, 0.0), |face| (face.ascent, face.descent));
        // The glyphs of the run being read, so that its lists are made once
        // it is known how many there are.
        let mut raws: Vec<parley::Glyph> = Vec::new();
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
                hung: 0.0,
            });
            let mut reach: Option<(f32, f32)> = None;

            // One shaped run can come out as several glyph runs, split where
            // the style changes. The clusters of a shaped run are walked
            // once across all of them, so each glyph run takes the clusters
            // that follow the ones the previous took.
            let mut walked: Option<(usize, usize)> = None;
            for item in line.items() {
                let glyph_run = match item {
                    PositionedLayoutItem::GlyphRun(glyph_run) => glyph_run,
                    PositionedLayoutItem::InlineBox(object) => {
                        layout.boxes.push(PlacedBox::read(&object, line_index));
                        continue;
                    }
                };
                let run = glyph_run.run();
                let face = run.font_metrics();
                let (ascent, descent) = reach.unwrap_or((face.ascent, face.descent));
                reach = Some((ascent.max(face.ascent), descent.max(face.descent)));
                let style = glyph_run.style();
                raws.clear();
                raws.extend(glyph_run.glyphs());
                let mut glyphs = Vec::with_capacity(raws.len());
                let mut advances = Vec::with_capacity(raws.len());
                // An upright run keeps where each glyph starts along the
                // line apart from the glyph's offset from that point,
                // which only means something once the line is a column.
                let mut upright = run.is_upright().then(|| Vec::with_capacity(raws.len()));
                let mut stands_off = false;
                let mut along = glyph_run.offset();
                for raw in &raws {
                    let (mut x, mut y) = (raw.x + along, raw.y + glyph_run.baseline());
                    match &mut upright {
                        Some(offsets) => {
                            (x, y) = (x - raw.x, y - raw.y);
                            offsets.push((raw.x, raw.y));
                        }
                        None => stands_off |= raw.x != 0.0,
                    }
                    glyphs.push(sigil_picture::Glyph { id: raw.id, x, y });
                    advances.push(raw.advance);
                    along += raw.advance;
                }
                let starts = stands_off.then(|| glyphs.iter().zip(&raws).map(|(glyph, raw)| glyph.x - raw.x).collect());

                let mut skip = match walked {
                    Some((index, taken)) if index == run.index() => taken,
                    _ => 0,
                };
                let mut text = Vec::with_capacity(glyphs.len());
                let mut taken = skip;
                for cluster in run.visual_clusters() {
                    if text.len() >= glyphs.len() {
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
                    taken += count;
                }
                text.resize(glyphs.len(), run.text_range().start);
                walked = Some((run.index(), taken));

                let mut decorations = Vec::new();
                let metrics = run.font_metrics();
                let left = f64::from(glyph_run.offset());
                let right = left + f64::from(glyph_run.advance());
                let baseline = f64::from(glyph_run.baseline());
                let mut bar = |offset: f32, size: f32, color: Color| {
                    let top = baseline - f64::from(offset);
                    decorations.push((Rect::new(left, top, right, top + f64::from(size)), color));
                };
                if let Some(underline) = &style.underline {
                    bar(
                        underline.offset.unwrap_or(metrics.underline_offset),
                        underline.size.unwrap_or(metrics.underline_size),
                        underline.brush.color,
                    );
                }
                if let Some(strikethrough) = &style.strikethrough {
                    bar(
                        strikethrough.offset.unwrap_or(metrics.strikethrough_offset),
                        strikethrough.size.unwrap_or(metrics.strikethrough_size),
                        strikethrough.brush.color,
                    );
                }

                // A letter's top is at the lesser y, and leans to the right.
                let slant = run
                    .synthesis()
                    .skew()
                    .map(|degrees| Affine::skew(-f64::from(degrees).to_radians().tan(), 0.0));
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
                        glyph_transform: slant,
                        stroke: None,
                        antialias: style.brush.smooth == FontSmooth::Auto,
                    },
                    text,
                    advances,
                    starts,
                    decorations,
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

    /// How many clusters the glyphs belong to between them.
    pub fn clusters(&self) -> usize {
        self.numbered().cluster_count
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
    /// where `transform` puts the origin.
    pub fn draw(&self, picture: &mut Picture, transform: Affine) {
        for run in &self.runs {
            let mut glyphs = run.glyphs.clone();
            glyphs.transform = transform * glyphs.transform;
            picture.glyphs(glyphs);
            for (bar, color) in &run.decorations {
                picture.fill(bar, *color, transform);
            }
        }
    }

    /// This layout with each run a span coloured, and its decorations, in
    /// the colour `colors` gives that span, by the span's place among the
    /// paragraph's spans. A run whose span `colors` gives no colour keeps
    /// its own. Nothing is set again: a span whose colour alone changed
    /// needs no other lines.
    pub fn with_span_colors(&self, colors: &[Option<Color>]) -> Layout {
        let mut layout = self.clone();
        for run in &mut layout.runs {
            let Some(color) = run.colored_by.and_then(|span| colors.get(span).copied().flatten()) else {
                continue;
            };
            run.glyphs.paint = Paint::Solid(color);
            for (_, bar) in &mut run.decorations {
                *bar = color;
            }
        }
        layout
    }
}

impl Run {
    /// Where the room of each glyph starts along its line.
    pub(crate) fn starts(&self) -> Cow<'_, [f32]> {
        match &self.starts {
            Some(starts) => Cow::Borrowed(starts),
            None => self.glyphs.glyphs.iter().map(|glyph| glyph.x).collect(),
        }
    }
}

/// Joins the last run of a line, which holds the soft hyphen at byte
/// `soft`, to the run before it, when both are in one face, size, paint and
/// slant, lie across, and the second starts where the first ends, its
/// decorations included. `first` is the line's first run.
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
        && (&a.font, a.size, &a.coords, &a.paint, a.transform, a.glyph_transform, &a.stroke, a.antialias)
            == (&b.font, b.size, &b.coords, &b.paint, b.transform, b.glyph_transform, &b.stroke, b.antialias)
        && match (a.glyphs.last().zip(before.advances.last()), b.glyphs.first()) {
            (Some((last, advance)), Some(next)) => adjoining(last.x + advance, next.x) && last.y == next.y,
            _ => false,
        }
        && before.decorations.len() == end.decorations.len()
        && before.decorations.iter().zip(&end.decorations).all(|((left, colour), (right, other))| {
            let level = left.y0 == right.y0 && left.y1 == right.y1;
            colour == other && level && adjoining(left.x1 as f32, right.x0 as f32)
        });
    if !joins {
        return;
    }
    let Some(end) = runs.pop() else {
        return;
    };
    let Some(before) = runs.last_mut() else {
        return;
    };
    if before.starts.is_some() || end.starts.is_some() {
        before.starts = Some([before.starts(), end.starts()].concat());
    }
    before.glyphs.glyphs.extend(end.glyphs.glyphs);
    before.text.extend(end.text);
    before.advances.extend(end.advances);
    for ((bar, _), (other, _)) in before.decorations.iter_mut().zip(&end.decorations) {
        bar.x1 = other.x1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Fonts, Paragraph, Partial, Span, Style};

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
                underline: Some(true),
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
        assert_eq!(recolored.runs[2].decorations[0].1, blue);
        assert_eq!(recolored.runs[1].decorations[0].1, red);
        assert_eq!(recolored.glyphs(), layout.glyphs());
    }

    #[test]
    fn a_layout_records_its_runs_and_its_decorations() {
        let layout = Paragraph::new(
            "ab",
            Style {
                underline: true,
                ..ten()
            },
        )
        .layout(&mut fonts());
        let mut picture = Picture::new();
        layout.draw(&mut picture, Affine::translate((100.0, 50.0)));
        let transcript = picture.transcript();
        let lines: Vec<&str> = transcript.lines().collect();
        assert_eq!(lines.len(), 2, "{transcript}");
        assert!(lines[0].starts_with("glyphs 2 size 10 from (0, "), "{transcript}");
        assert!(lines[0].ends_with("#000000 at (100, 50)"), "{transcript}");
        assert!(lines[1].starts_with("fill rect (0, "), "{transcript}");
    }
}
