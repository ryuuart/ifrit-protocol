use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_text::{Align, Exclusions, Frames, Interval, Paragraph, Partial, Placed, Span, Style, Wrap, WritingMode};

use crate::convert::{affine, color, refused};
use crate::picture::{Path, Picture, paint};

/// The faces text is set in.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct Fonts {
    pub(crate) inner: sigil_text::Fonts,
}

#[pymethods]
impl Fonts {
    /// An empty collection, or with `system` one that also finds the fonts
    /// installed on this machine.
    #[new]
    #[pyo3(signature = (system=false))]
    fn new(system: bool) -> Self {
        Self {
            inner: if system { sigil_text::Fonts::system() } else { sigil_text::Fonts::new() },
        }
    }

    /// Adds every face in a font file and returns the family names it
    /// brought.
    fn register(&mut self, data: Vec<u8>) -> PyResult<Vec<String>> {
        self.inner.register(data).map_err(refused)
    }

    /// Makes `family` what `serif`, `sans-serif`, `monospace` and the other
    /// generic names resolve to.
    fn set_default(&mut self, family: &str) -> PyResult<()> {
        self.inner.set_default(family).map_err(refused)
    }

    fn families(&mut self) -> Vec<String> {
        self.inner.families()
    }
}

/// The properties a style dictionary may hold, laid over `partial`.
fn read_style(style: &Bound<'_, PyDict>) -> PyResult<Partial> {
    let mut partial = Partial::default();
    for (key, value) in style.iter() {
        let key: String = key.extract()?;
        match key.as_str() {
            "family" => partial.family = Some(value.extract()?),
            "size" => partial.size = Some(value.extract()?),
            "weight" => partial.weight = Some(value.extract()?),
            "italic" => partial.italic = Some(value.extract()?),
            "stretch" => partial.stretch = Some(value.extract()?),
            "line_height" => partial.line_height = Some(value.extract()?),
            "letter_spacing" => partial.letter_spacing = Some(value.extract()?),
            "word_spacing" => partial.word_spacing = Some(value.extract()?),
            "variations" => partial.variations = Some(value.extract()?),
            "features" => partial.features = Some(value.extract()?),
            "color" => partial.color = Some(color(&value)?),
            "underline" => partial.underline = Some(value.extract()?),
            "strikethrough" => partial.strikethrough = Some(value.extract()?),
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a text style property: use family, size, weight, italic, \
                     stretch, line_height, letter_spacing, word_spacing, variations, features, \
                     color, underline or strikethrough"
                )));
            }
        }
    }
    Ok(partial)
}

/// Where text is set: a column with shapes cut out of it, or several such
/// columns the text fills one after another.
#[pyclass(module = "sigil._native")]
pub(crate) struct Flow {
    inner: Column,
}

enum Column {
    One(Exclusions),
    Several(Frames),
}

impl Flow {
    fn flow(&mut self) -> &mut dyn sigil_text::Flow {
        match &mut self.inner {
            Column::One(column) => column,
            Column::Several(frames) => frames,
        }
    }
}

#[pymethods]
impl Flow {
    /// A column `width` wide, endless unless `height` says where it stops.
    #[new]
    #[pyo3(signature = (width, height=None))]
    fn new(width: f32, height: Option<f32>) -> Self {
        Self {
            inner: Column::One(Exclusions::new(width, height)),
        }
    }

    /// `count` columns side by side, each `height` tall, sharing `width`
    /// with `gap` between one and the next.
    #[staticmethod]
    #[pyo3(signature = (count, width, height, gap=0.0))]
    fn columns(count: usize, width: f32, height: f32, gap: f32) -> Self {
        Self {
            inner: Column::Several(Frames::columns(count, width, height, gap)),
        }
    }

    /// Columns the text fills one after another, each `(flow, x, y)` with
    /// the column's top left corner at `(x, y)` on the page.
    #[staticmethod]
    fn frames(frames: Vec<(PyRef<'_, Flow>, f32, f32)>) -> PyResult<Self> {
        let mut chain = Frames::new();
        for (frame, x, y) in &frames {
            let Column::One(column) = &frame.inner else {
                return Err(PyValueError::new_err(
                    "a frame is one column: columns already linked are not linked again",
                ));
            };
            chain.push(column.clone(), *x, *y);
        }
        Ok(Self {
            inner: Column::Several(chain),
        })
    }

    /// The widest a line can be.
    #[getter]
    fn width(&mut self) -> f32 {
        self.flow().width()
    }

    /// Cuts a shape out, with `margin` kept clear all round. For linked
    /// columns the shape is in the page's coordinates and is cut out of
    /// every column it reaches.
    #[pyo3(signature = (shape, margin=0.0))]
    fn exclude(&mut self, shape: &Path, margin: f32) {
        match &mut self.inner {
            Column::One(column) => column.exclude(&shape.inner, margin),
            Column::Several(frames) => frames.exclude(&shape.inner, margin),
        }
    }

    /// The stretches open to text in one band, each `(start, length)`, or
    /// `None` where the flow ends.
    fn band(&mut self, top: f32, height: f32) -> Option<Vec<(f32, f32)>> {
        self.flow()
            .band(top, height)
            .map(|open| open.into_iter().map(|stretch| (stretch.start, stretch.length)).collect())
    }

    /// Where the top of the band last asked for stands on the page.
    fn page_top(&mut self, top: f32) -> f32 {
        self.flow().page_top(top)
    }
}

/// A glyph and where to draw it, as Python hands one over: its run and
/// index, the transform, and a paint or `None` for the layout's own.
type PlacedGlyph<'py> = (usize, usize, [f64; 6], Option<Bound<'py, PyAny>>);

/// A flow an author wrote: anything with a `width` and a
/// `band(top, height)` that answers as [`Flow::band`] does.
struct Authored<'py> {
    flow: Bound<'py, PyAny>,
    width: f32,
    /// Whether the author wrote a `page_top` too.
    places: bool,
    /// What the author's `band` raised, kept until setting is over.
    raised: Option<PyErr>,
}

impl sigil_text::Flow for Authored<'_> {
    fn width(&self) -> f32 {
        self.width
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        if self.raised.is_some() {
            return None;
        }
        let answer = self
            .flow
            .call_method1("band", (top, height))
            .and_then(|answer| answer.extract::<Option<Vec<(f32, f32)>>>());
        match answer {
            Ok(open) => open.map(|open| {
                open.into_iter().map(|(start, length)| Interval { start, length }).collect()
            }),
            Err(raised) => {
                self.raised = Some(raised);
                None
            }
        }
    }

    fn page_top(&self, top: f32) -> f32 {
        if !self.places {
            return top;
        }
        self.flow
            .call_method1("page_top", (top,))
            .and_then(|answer| answer.extract::<f32>())
            .unwrap_or(top)
    }
}

/// `text` with a soft hyphen wherever the rules of `language` let a word
/// break.
#[pyfunction]
#[pyo3(signature = (text, language="en-us"))]
pub(crate) fn hyphenate(text: &str, language: &str) -> PyResult<String> {
    sigil_text::hyphenate(text, language).map_err(refused)
}

/// Sets text into lines of positioned glyphs.
///
/// `style` holds the properties of the whole text and each span is
/// `(start, end, style)` over a range of characters. Positions in the
/// result count characters too. With `flow` the lines fill the stretches
/// the flow opens and `width` is not used. `wrap` chooses the breaks of
/// text set to a `width`: wrap, balance or pretty. `indent` starts the
/// first line of every paragraph in from the edge, or with `hanging`
/// every other line. At most `max_lines` lines are set, and `ellipsis`
/// ends text that is not all set. `writing_mode` is horizontal-tb,
/// vertical-rl or vertical-lr; for the vertical two `width` is how long a
/// column may be. `paragraph_spacing` is the room between one paragraph
/// and the next.
#[pyfunction]
#[pyo3(signature = (fonts, text, style, spans=None, align="start", width=None, flow=None, wrap="wrap",
                    indent=0.0, hanging=false, max_lines=None, ellipsis=None,
                    writing_mode="horizontal-tb", paragraph_spacing=0.0))]
#[allow(clippy::too_many_arguments)]
pub(crate) fn layout_text(
    fonts: &mut Fonts,
    text: &str,
    style: &Bound<'_, PyDict>,
    spans: Option<Vec<(usize, usize, Bound<'_, PyDict>)>>,
    align: &str,
    width: Option<f32>,
    flow: Option<&Bound<'_, PyAny>>,
    wrap: &str,
    indent: f32,
    hanging: bool,
    max_lines: Option<usize>,
    ellipsis: Option<String>,
    writing_mode: &str,
    paragraph_spacing: f32,
) -> PyResult<TextLayout> {
    let writing_mode = match writing_mode {
        "horizontal-tb" => WritingMode::HorizontalTb,
        "vertical-rl" => WritingMode::VerticalRl,
        "vertical-lr" => WritingMode::VerticalLr,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a writing mode: use horizontal-tb, vertical-rl or vertical-lr"
            )));
        }
    };
    let wrap = match wrap {
        "wrap" => Wrap::Wrap,
        "balance" => Wrap::Balance,
        "pretty" => Wrap::Pretty,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a way to wrap text: use wrap, balance or pretty"
            )));
        }
    };
    let align = match align {
        "start" => Align::Start,
        "center" => Align::Center,
        "end" => Align::End,
        "left" => Align::Left,
        "right" => Align::Right,
        "justify" => Align::Justify,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a text alignment: use start, center, end, left, right or justify"
            )));
        }
    };

    // Python counts characters and the shaper counts bytes; `starts` holds
    // the byte each character begins at, and one past the last.
    let mut starts: Vec<usize> = text.char_indices().map(|(byte, _)| byte).collect();
    starts.push(text.len());
    let byte = |character: usize| starts[character.min(starts.len() - 1)];

    let mut read = Vec::new();
    for (start, end, style) in spans.unwrap_or_default() {
        read.push(Span {
            range: byte(start)..byte(end.max(start)),
            style: read_style(&style)?,
        });
    }
    let paragraph = Paragraph {
        text: text.to_owned(),
        style: Style::default().with(&read_style(style)?),
        spans: read,
        align,
        width,
        wrap,
        indent,
        hanging,
        max_lines,
        ellipsis,
        writing_mode,
        paragraph_spacing,
    };
    let inner = match flow {
        None => paragraph.layout(&mut fonts.inner),
        Some(flow) => match flow.cast::<Flow>() {
            Ok(column) => paragraph.layout_in(&mut fonts.inner, column.borrow_mut().flow()),
            Err(_) => {
                let mut authored = Authored {
                    flow: flow.clone(),
                    width: flow.getattr("width")?.extract()?,
                    places: flow.hasattr("page_top")?,
                    raised: None,
                };
                let layout = paragraph.layout_in(&mut fonts.inner, &mut authored);
                if let Some(raised) = authored.raised {
                    return Err(raised);
                }
                layout
            }
        },
    };

    let mut characters = vec![0; text.len() + 1];
    for (character, start) in starts.iter().enumerate() {
        characters[*start] = character;
    }
    Ok(TextLayout { inner, characters })
}

/// Text after setting.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct TextLayout {
    inner: sigil_text::Layout,
    /// For each byte a character starts at, which character it is.
    characters: Vec<usize>,
}

#[pymethods]
impl TextLayout {
    #[getter]
    fn width(&self) -> f32 {
        self.inner.width
    }

    #[getter]
    fn height(&self) -> f32 {
        self.inner.height
    }

    /// Each line as `(start, end, baseline, top, bottom, left, width)`,
    /// with `start` and `end` in characters.
    fn lines(&self) -> Vec<(usize, usize, f32, f32, f32, f32, f32)> {
        self.inner
            .lines
            .iter()
            .map(|line| {
                (
                    self.character(line.text.start),
                    self.character(line.text.end),
                    line.baseline,
                    line.top,
                    line.bottom,
                    line.left,
                    line.width,
                )
            })
            .collect()
    }

    /// Whether the lines are columns that read downward.
    #[getter]
    fn vertical(&self) -> bool {
        self.inner.vertical
    }

    /// How many clusters the glyphs belong to between them.
    #[getter]
    fn clusters(&self) -> usize {
        self.inner.clusters
    }

    /// How many words the text holds.
    #[getter]
    fn words(&self) -> usize {
        self.inner.words
    }

    /// The character at which the flow ran out of room, or `None` when all
    /// of the text is set.
    #[getter]
    fn overflow(&self) -> Option<usize> {
        self.inner.overflow.map(|byte| self.character(byte))
    }

    /// Each glyph as
    /// `(run, index, line, character, cluster, word, x, y, advance)`.
    #[allow(clippy::type_complexity)]
    fn glyphs(&self) -> Vec<(usize, usize, usize, usize, usize, usize, f32, f32, f32)> {
        self.inner
            .glyphs()
            .into_iter()
            .map(|glyph| {
                (
                    glyph.run,
                    glyph.index,
                    glyph.line,
                    self.character(glyph.text),
                    glyph.cluster,
                    glyph.word,
                    glyph.x,
                    glyph.y,
                    glyph.advance,
                )
            })
            .collect()
    }

    /// Records the whole layout into a picture. With `paint` every run and
    /// decoration takes that paint, whose coordinates are the layout's own;
    /// with `stroke_width` the outlines are stroked instead of filled.
    #[pyo3(signature = (picture, transform=None, paint=None, stroke_width=None))]
    fn draw(
        &self,
        picture: &mut Picture,
        transform: Option<[f64; 6]>,
        paint: Option<&Bound<'_, PyAny>>,
        stroke_width: Option<f64>,
    ) -> PyResult<()> {
        let transform = affine(transform);
        let paint = paint.map(self::paint).transpose()?;
        if paint.is_none() && stroke_width.is_none() {
            self.inner.draw(&mut picture.inner, transform);
            return Ok(());
        }
        for run in &self.inner.runs {
            let mut glyphs = run.glyphs.clone();
            glyphs.transform = transform * glyphs.transform;
            if let Some(paint) = &paint {
                glyphs.paint = paint.clone();
            }
            if let Some(width) = stroke_width {
                glyphs.stroke = Some(kurbo::Stroke::new(width));
            }
            picture.inner.glyphs(glyphs);
            for (bar, color) in &run.decorations {
                match &paint {
                    Some(paint) => picture.inner.fill(bar, paint.clone(), transform),
                    None => picture.inner.fill(bar, *color, transform),
                }
            }
        }
        Ok(())
    }

    /// One glyph's outline about its own origin when `run` and `index`
    /// name it, and otherwise every glyph's as one path in the layout's
    /// coordinates.
    #[pyo3(signature = (run=None, index=None))]
    fn outline(&self, run: Option<usize>, index: Option<usize>) -> PyResult<Path> {
        let inner = match (run, index) {
            (Some(run), Some(index)) => self.inner.glyph_outline(run, index).ok_or_else(|| {
                PyValueError::new_err(format!("glyph {index} of run {run} has no outline to give"))
            })?,
            (None, None) => self.inner.outline(),
            _ => {
                return Err(PyValueError::new_err(
                    "an outline is of one glyph, by its run and index, or of the whole layout",
                ));
            }
        };
        Ok(Path { inner })
    }

    /// Where each glyph goes when the lines run along `path`, starting
    /// `start` along it, each `(run, index, transform)`.
    #[pyo3(signature = (path, start=0.0))]
    fn along(&self, path: &Path, start: f64) -> Vec<(usize, usize, [f64; 6])> {
        self.inner
            .along(&path.inner, start)
            .into_iter()
            .map(|placed| (placed.run, placed.index, placed.transform.as_coeffs()))
            .collect()
    }

    /// Records glyphs where the caller puts them: each
    /// `(run, index, transform, paint)`, with `None` for the layout's own
    /// paint, all under `transform`.
    #[pyo3(signature = (picture, placed, transform=None))]
    fn draw_placed(
        &self,
        picture: &mut Picture,
        placed: Vec<PlacedGlyph<'_>>,
        transform: Option<[f64; 6]>,
    ) -> PyResult<()> {
        let mut read = Vec::with_capacity(placed.len());
        for (run, index, coefficients, paint) in placed {
            read.push(Placed {
                run,
                index,
                transform: kurbo::Affine::new(coefficients),
                paint: paint.as_ref().map(self::paint).transpose()?,
            });
        }
        self.inner.draw_placed(&mut picture.inner, &read, affine(transform)).map_err(refused)
    }

    /// Records one glyph with its origin at the origin of `transform`, in
    /// the layout's own paint or in `paint`. Where the layout put that
    /// origin is the glyph's position in `glyphs()`.
    #[pyo3(signature = (picture, run, index, transform=None, paint=None))]
    fn draw_glyph(
        &self,
        picture: &mut Picture,
        run: usize,
        index: usize,
        transform: Option<[f64; 6]>,
        paint: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<()> {
        let source = self
            .inner
            .runs
            .get(run)
            .ok_or_else(|| PyValueError::new_err(format!("the layout has no run {run}")))?;
        let glyph = source
            .glyphs
            .glyphs
            .get(index)
            .ok_or_else(|| PyValueError::new_err(format!("run {run} has no glyph {index}")))?;
        let mut single = source.glyphs.clone();
        single.glyphs = vec![sigil_picture::Glyph {
            id: glyph.id,
            x: 0.0,
            y: 0.0,
        }];
        single.transform = affine(transform);
        if let Some(paint) = paint {
            single.paint = self::paint(paint)?;
        }
        picture.inner.glyphs(single);
        Ok(())
    }
}

impl TextLayout {
    fn character(&self, byte: usize) -> usize {
        self.characters.get(byte).copied().unwrap_or(0)
    }
}
