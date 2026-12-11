use std::borrow::Cow;
use std::ops::Range;

use parley::{
    Alignment, AlignmentOptions, FontContext, FontFamily, FontFeatures, FontStyle, FontVariations,
    FontWeight, FontWidth, IndentOptions, LayoutContext, LineHeight, PositionedLayoutItem,
    StyleProperty,
};
use sigil_core::Color;
use sigil_picture::kurbo::{Affine, Rect};
use sigil_picture::{GlyphRun, Paint, Picture};

use crate::over_parley::{Block, Fonts, Wrap, WritingMode, hyphen, units};

/// How text looks, with every property stated.
#[derive(Clone, Debug, PartialEq)]
pub struct Style {
    /// A CSS `font-family` list: names tried in order, generic names
    /// included.
    pub family: String,
    /// The em size in the layout's units.
    pub size: f32,
    /// 1 to 1000; 400 is regular and 700 bold.
    pub weight: f32,
    pub italic: bool,
    /// The width of the face as a ratio of normal, for families that carry
    /// condensed or expanded faces.
    pub stretch: f32,
    /// The distance between baselines as a multiple of `size`. `None` uses
    /// the face's own ascent, descent and line gap.
    pub line_height: Option<f32>,
    /// Added after every character, in the layout's units.
    pub letter_spacing: f32,
    /// Added after every space, in the layout's units.
    pub word_spacing: f32,
    /// A CSS `font-variation-settings` list, such as `"wght" 520, "opsz" 14`.
    pub variations: String,
    /// A CSS `font-feature-settings` list, such as `"liga" 0, "tnum"`.
    pub features: String,
    pub color: Color,
    pub underline: bool,
    pub strikethrough: bool,
}

impl Default for Style {
    fn default() -> Self {
        Self {
            family: "sans-serif".to_owned(),
            size: 16.0,
            weight: 400.0,
            italic: false,
            stretch: 1.0,
            line_height: None,
            letter_spacing: 0.0,
            word_spacing: 0.0,
            variations: String::new(),
            features: String::new(),
            color: Color::BLACK,
            underline: false,
            strikethrough: false,
        }
    }
}

impl Style {
    /// This style with whatever `partial` states laid over it.
    pub fn with(&self, partial: &Partial) -> Style {
        let mut style = self.clone();
        macro_rules! lay {
            ($($field:ident),*) => {
                $(if let Some(value) = &partial.$field { style.$field = value.clone(); })*
            };
        }
        lay!(
            family,
            size,
            weight,
            italic,
            stretch,
            letter_spacing,
            word_spacing,
            variations,
            features,
            color,
            underline,
            strikethrough
        );
        if let Some(line_height) = partial.line_height {
            style.line_height = Some(line_height);
        }
        style
    }
}

/// The properties an author wrote, and nothing else. Laid over a [`Style`],
/// what is `None` here is left as the style has it.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Partial {
    pub family: Option<String>,
    pub size: Option<f32>,
    pub weight: Option<f32>,
    pub italic: Option<bool>,
    pub stretch: Option<f32>,
    pub line_height: Option<f32>,
    pub letter_spacing: Option<f32>,
    pub word_spacing: Option<f32>,
    pub variations: Option<String>,
    pub features: Option<String>,
    pub color: Option<Color>,
    pub underline: Option<bool>,
    pub strikethrough: Option<bool>,
}

/// What the shaper carries with each stretch of text as its brush: the
/// colour, and whether a span stated it. A colour the paragraph's own
/// style gave is a different brush from the same colour stated by a span,
/// so the two are never set as one run.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Ink {
    pub(crate) color: Color,
    pub(crate) span: bool,
}

/// A stretch of a paragraph's text styled apart from the rest, by byte
/// range. Later spans lie over earlier ones.
#[derive(Clone, Debug, PartialEq)]
pub struct Span {
    pub range: Range<usize>,
    pub style: Partial,
}

/// Where each line sits in the width it was broken to.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Align {
    /// The side the paragraph's script starts reading from.
    #[default]
    Start,
    Center,
    End,
    Left,
    Right,
    /// Both edges flush, the last line excepted.
    Justify,
}

/// Text and how it is to be set: a value that compares, so the same
/// paragraph twice is known to need setting once.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Paragraph {
    pub text: String,
    pub style: Style,
    pub spans: Vec<Span>,
    pub align: Align,
    /// The width lines break at. `None` breaks only where the text does.
    pub width: Option<f32>,
    /// How the breaks are chosen when the text is set to a `width`. Text
    /// set into a flow always takes all that fits in each stretch.
    pub wrap: Wrap,
    /// How far the first line of every paragraph of the text starts in
    /// from the edge. A line break in the text ends a paragraph.
    pub indent: f32,
    /// Whether the indent is taken by every line but a paragraph's first
    /// instead, which is what a bullet or a number hangs into.
    pub hanging: bool,
    /// The room left between one paragraph of the text and the next,
    /// besides what their lines take.
    pub paragraph_spacing: f32,
    /// The most lines that are set. Text past them is left unset and
    /// [`Layout::overflow`] says where it starts.
    pub max_lines: Option<usize>,
    /// What stands at the end of the text that is set when not all of it
    /// is: the last of the text gives way until this fits after it.
    pub ellipsis: Option<String>,
    /// Which way lines run and stack. For vertical text `width` is how
    /// long a column may be, and the layout's lines are its columns.
    pub writing_mode: WritingMode,
}

impl Paragraph {
    pub fn new(text: impl Into<String>, style: Style) -> Self {
        Self {
            text: text.into(),
            style,
            ..Self::default()
        }
    }

    /// Breaks the text into lines and positions every glyph, all of it
    /// however many lines that takes, from the text shaped as `fonts`
    /// keeps it.
    pub(crate) fn set(&self, fonts: &mut Fonts) -> Layout {
        if let (Some(width), true) = (self.width, self.wrap != Wrap::Wrap) {
            return fonts.shaped(self, |shaped| self.layout_chosen(shaped, width));
        }
        // Only the filling of a flow keeps room between paragraphs.
        if self.paragraph_spacing != 0.0 {
            let mut column = Block {
                width: self.width.unwrap_or(f32::MAX),
                height: None,
            };
            let mut layout = self.set_in(fonts, &mut column);
            if let Some(width) = self.width {
                layout.width = width;
            }
            return layout;
        }
        fonts.shaped(self, |shaped| {
            shaped.layout.break_all_lines(self.width);
            Layout::read(&shaped.layout, &self.text)
        })
    }

    /// The text shaped and styled, with no lines yet and nothing set on it
    /// that is not read while shaping: what a kept text holds.
    pub(crate) fn shape(&self, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> parley::Layout<Ink> {
        let mut builder = scratch.ranged_builder(context, &self.text, 1.0, false);
        // Characters that stand upright in a column are shaped top to
        // bottom, with the forms and the advances their face has for one.
        builder.set_vertical(self.writing_mode.is_vertical());
        push_style(&self.style, |property| builder.push_default(property));
        for span in &self.spans {
            let start = span.range.start.min(self.text.len());
            let end = span.range.end.clamp(start, self.text.len());
            if !(self.text.is_char_boundary(start) && self.text.is_char_boundary(end)) {
                sigil_core::report_once(
                    "text",
                    "a span that starts or ends inside a character is not applied",
                );
                continue;
            }
            push_partial(&span.style, |property| builder.push(property, start..end));
        }
        builder.build(&self.text)
    }

    /// Sets on shaped text what lines are broken by and placed with but
    /// shaping never reads: the alignment and the indent.
    pub(crate) fn arrange(&self, set: &mut parley::Layout<Ink>) {
        set.set_alignment(
            match self.align {
                Align::Start => Alignment::Start,
                Align::Center => Alignment::Center,
                Align::End => Alignment::End,
                Align::Left => Alignment::Left,
                Align::Right => Alignment::Right,
                Align::Justify => Alignment::Justify,
            },
            AlignmentOptions::default(),
        );
        set.set_text_indent(
            self.indent,
            IndentOptions {
                each_line: true,
                hanging: self.hanging,
            },
        );
    }
}

fn push_style<'a>(style: &'a Style, mut push: impl FnMut(StyleProperty<'a, Ink>)) {
    push(StyleProperty::FontFamily(FontFamily::Source(Cow::Borrowed(&style.family))));
    push(StyleProperty::FontSize(style.size));
    push(StyleProperty::FontWeight(FontWeight::new(style.weight)));
    push(StyleProperty::FontStyle(font_style(style.italic)));
    push(StyleProperty::FontWidth(FontWidth::from_ratio(style.stretch)));
    push(StyleProperty::LineHeight(line_height(style.line_height)));
    push(StyleProperty::LetterSpacing(style.letter_spacing));
    push(StyleProperty::WordSpacing(style.word_spacing));
    push(StyleProperty::FontVariations(FontVariations::Source(Cow::Borrowed(&style.variations))));
    push(StyleProperty::FontFeatures(FontFeatures::Source(Cow::Borrowed(&style.features))));
    push(StyleProperty::Brush(Ink { color: style.color, span: false }));
    push(StyleProperty::Underline(style.underline));
    push(StyleProperty::Strikethrough(style.strikethrough));
}

fn push_partial<'a>(partial: &'a Partial, mut push: impl FnMut(StyleProperty<'a, Ink>)) {
    if let Some(family) = &partial.family {
        push(StyleProperty::FontFamily(FontFamily::Source(Cow::Borrowed(family))));
    }
    if let Some(size) = partial.size {
        push(StyleProperty::FontSize(size));
    }
    if let Some(weight) = partial.weight {
        push(StyleProperty::FontWeight(FontWeight::new(weight)));
    }
    if let Some(italic) = partial.italic {
        push(StyleProperty::FontStyle(font_style(italic)));
    }
    if let Some(stretch) = partial.stretch {
        push(StyleProperty::FontWidth(FontWidth::from_ratio(stretch)));
    }
    if let Some(height) = partial.line_height {
        push(StyleProperty::LineHeight(line_height(Some(height))));
    }
    if let Some(spacing) = partial.letter_spacing {
        push(StyleProperty::LetterSpacing(spacing));
    }
    if let Some(spacing) = partial.word_spacing {
        push(StyleProperty::WordSpacing(spacing));
    }
    if let Some(variations) = &partial.variations {
        push(StyleProperty::FontVariations(FontVariations::Source(Cow::Borrowed(variations))));
    }
    if let Some(features) = &partial.features {
        push(StyleProperty::FontFeatures(FontFeatures::Source(Cow::Borrowed(features))));
    }
    if let Some(color) = partial.color {
        push(StyleProperty::Brush(Ink { color, span: true }));
    }
    if let Some(underline) = partial.underline {
        push(StyleProperty::Underline(underline));
    }
    if let Some(strikethrough) = partial.strikethrough {
        push(StyleProperty::Strikethrough(strikethrough));
    }
}

fn font_style(italic: bool) -> FontStyle {
    if italic { FontStyle::Italic } else { FontStyle::Normal }
}

fn line_height(multiple: Option<f32>) -> LineHeight {
    match multiple {
        Some(multiple) => LineHeight::FontSizeRelative(multiple),
        None => LineHeight::MetricsRelative(1.0),
    }
}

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
    /// Where the line's content starts and how far it runs.
    pub left: f32,
    pub width: f32,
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
    /// For each glyph, which cluster of the paragraph it belongs to.
    pub clusters: Vec<usize>,
    /// For each glyph, which word of the paragraph it belongs to.
    pub words: Vec<usize>,
    pub advances: Vec<f32>,
    /// The underline and strikethrough bars, when the style asks for them.
    pub decorations: Vec<(Rect, Color)>,
    /// Whether a span stated the colour the run is in. Such a run keeps
    /// its colour where the rest of the text is given another paint.
    pub span_color: bool,
    /// For a run shaped top to bottom, to stand upright in a column: how
    /// far across and down the column each glyph's origin is from the
    /// point at the column's middle where the glyph starts.
    pub(crate) upright: Option<Vec<(f32, f32)>>,
}

/// Text after setting: lines, and on them runs of positioned glyphs.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Layout {
    /// The width of the widest line, trailing spaces excluded.
    pub width: f32,
    pub height: f32,
    pub lines: Vec<Line>,
    pub runs: Vec<Run>,
    /// How many clusters the glyphs belong to between them.
    pub clusters: usize,
    /// How many words the paragraph's text holds.
    pub words: usize,
    /// The byte of the paragraph's text from which it is not set, for
    /// want of room in its flow or of lines. `None` when all of it is.
    pub overflow: Option<usize>,
    /// Whether the lines are columns that read downward. A column's
    /// `left` and `width` are then where it stands and how thick it is,
    /// its `top` and `bottom` where its text starts and ends, and its
    /// `baseline` the x of the line that glyphs lying on their side
    /// stand on.
    pub vertical: bool,
}

impl Layout {
    pub(crate) fn read(set: &parley::Layout<Ink>, text: &str) -> Layout {
        let mut layout = Layout {
            width: set.width(),
            height: set.height(),
            ..Layout::default()
        };
        for (line_index, line) in set.lines().enumerate() {
            let metrics = line.metrics();
            let first_run = layout.runs.len();
            layout.lines.push(Line {
                text: line.text_range(),
                baseline: metrics.baseline,
                top: metrics.block_min_coord,
                bottom: metrics.block_max_coord,
                left: metrics.offset + metrics.inline_min_coord,
                width: metrics.advance - metrics.hanging_advance,
            });

            // One shaped run can come out as several glyph runs, split where
            // the style changes. The clusters of a shaped run are walked
            // once across all of them, so each glyph run takes the clusters
            // that follow the ones the previous took.
            let mut walked: Option<(usize, usize)> = None;
            for item in line.items() {
                let PositionedLayoutItem::GlyphRun(glyph_run) = item else {
                    continue;
                };
                let run = glyph_run.run();
                let style = glyph_run.style();
                let mut glyphs = Vec::new();
                let mut advances = Vec::new();
                // An upright run keeps where each glyph starts along the
                // line apart from the glyph's offset from that point,
                // which only means something once the line is a column.
                let mut upright = run.is_upright().then(Vec::new);
                for (glyph, raw) in glyph_run.positioned_glyphs().zip(glyph_run.glyphs()) {
                    match &mut upright {
                        Some(offsets) => {
                            glyphs.push(sigil_picture::Glyph {
                                id: glyph.id,
                                x: glyph.x - raw.x,
                                y: glyph.y - raw.y,
                            });
                            offsets.push((raw.x, raw.y));
                        }
                        None => glyphs.push(sigil_picture::Glyph {
                            id: glyph.id,
                            x: glyph.x,
                            y: glyph.y,
                        }),
                    }
                    advances.push(glyph.advance);
                }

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

                let slant = run
                    .synthesis()
                    .skew()
                    .map(|degrees| Affine::skew(f64::from(degrees).to_radians().tan(), 0.0));
                layout.runs.push(Run {
                    line: line_index,
                    glyphs: GlyphRun {
                        font: run.font().clone(),
                        size: run.font_size(),
                        coords: run.normalized_coords().iter().map(|coord| coord.to_bits()).collect(),
                        glyphs,
                        paint: Paint::Solid(style.brush.color),
                        transform: Affine::IDENTITY,
                        glyph_transform: slant,
                        stroke: None,
                    },
                    text,
                    clusters: Vec::new(),
                    words: Vec::new(),
                    advances,
                    decorations,
                    span_color: style.brush.span,
                    upright,
                });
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
        units::number(&mut layout, text);
        layout
    }

    /// Every glyph in reading order of the lines, as an author addresses
    /// one.
    pub fn glyphs(&self) -> Vec<Glyph> {
        let mut glyphs = Vec::new();
        for (run_index, run) in self.runs.iter().enumerate() {
            for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
                glyphs.push(Glyph {
                    run: run_index,
                    index,
                    line: run.line,
                    text: run.text[index],
                    cluster: run.clusters[index],
                    word: run.words[index],
                    x: glyph.x,
                    y: glyph.y,
                    advance: run.advances[index],
                });
            }
        }
        glyphs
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
        && before.span_color == end.span_color
        && before.upright.is_none()
        && end.upright.is_none()
        && (&a.font, a.size, &a.coords, &a.paint, a.transform, a.glyph_transform, &a.stroke)
            == (&b.font, b.size, &b.coords, &b.paint, b.transform, b.glyph_transform, &b.stroke)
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

    /// The instrument face: its letters advance 0.6 em, its space advances
    /// 0.3 em, and it sets `ffi` as one glyph.
    const INSTRUMENT: &str = "Sigil Instrument Sans";

    fn fonts() -> Fonts {
        crate::over_parley::testing::fonts()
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
    fn a_ligature_is_one_glyph_until_the_feature_is_turned_off() {
        let set = Paragraph::new("ffi", ten()).layout(&mut fonts());
        assert_eq!(set.glyphs().len(), 1);
        assert_eq!(set.width, 15.0);

        let apart = Paragraph::new(
            "ffi",
            Style {
                features: "\"liga\" 0".to_owned(),
                ..ten()
            },
        )
        .layout(&mut fonts());
        let text: Vec<usize> = apart.glyphs().iter().map(|glyph| glyph.text).collect();
        assert_eq!(text, [0, 1, 2]);
    }

    #[test]
    fn a_span_restyles_its_range_and_every_glyph_still_knows_its_byte() {
        let red = Color::rgb(1.0, 0.0, 0.0);
        let paragraph = Paragraph {
            spans: vec![Span {
                range: 1..2,
                style: Partial {
                    color: Some(red),
                    ..Partial::default()
                },
            }],
            ..Paragraph::new("abc", ten())
        };
        let layout = paragraph.layout(&mut fonts());
        let paints: Vec<&Paint> = layout.runs.iter().map(|run| &run.glyphs.paint).collect();
        assert_eq!(
            paints,
            [&Paint::Solid(Color::BLACK), &Paint::Solid(red), &Paint::Solid(Color::BLACK)]
        );
        let text: Vec<usize> = layout.glyphs().iter().map(|glyph| glyph.text).collect();
        assert_eq!(text, [0, 1, 2]);
    }

    #[test]
    fn a_run_knows_whether_a_span_stated_its_colour() {
        let span = |range: Range<usize>, style: Partial| Span { range, style };
        let paragraph = Paragraph {
            spans: vec![
                // The paragraph's own colour, stated again by a span.
                span(1..2, Partial {
                    color: Some(Color::BLACK),
                    ..Partial::default()
                }),
                // A span that states something else leaves the colour the paragraph's.
                span(3..4, Partial {
                    underline: Some(true),
                    ..Partial::default()
                }),
            ],
            ..Paragraph::new("abcde", ten())
        };
        let layout = paragraph.layout(&mut fonts());
        let stated: Vec<(usize, bool)> = layout.runs.iter().map(|run| (run.text[0], run.span_color)).collect();
        assert_eq!(stated, [(0, false), (1, true), (2, false), (3, false), (4, false)]);
        assert!(layout.runs.iter().all(|run| run.glyphs.paint == Paint::Solid(Color::BLACK)));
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
        assert_eq!((layout.clusters, layout.words), (7, 3));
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

    #[test]
    fn the_same_paragraph_twice_is_one_value() {
        let once = Paragraph::new("ab c", ten());
        assert_eq!(once, once.clone());
        let mut fonts = fonts();
        assert_eq!(once.layout(&mut fonts), once.layout(&mut fonts));
        assert_ne!(once, Paragraph::new("ab d", ten()));
    }
}
