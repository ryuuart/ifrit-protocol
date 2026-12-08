use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_text::{Align, Paragraph, Partial, Span, Style};

use crate::convert::{affine, color, refused};
use crate::picture::{Picture, paint};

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

/// Sets text into lines of positioned glyphs.
///
/// `style` holds the properties of the whole text and each span is
/// `(start, end, style)` over a range of characters. Positions in the
/// result count characters too.
#[pyfunction]
#[pyo3(signature = (fonts, text, style, spans=None, align="start", width=None))]
pub(crate) fn layout_text(
    fonts: &mut Fonts,
    text: &str,
    style: &Bound<'_, PyDict>,
    spans: Option<Vec<(usize, usize, Bound<'_, PyDict>)>>,
    align: &str,
    width: Option<f32>,
) -> PyResult<TextLayout> {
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
    };
    let inner = paragraph.layout(&mut fonts.inner);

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

    /// Each glyph as `(run, index, line, character, x, y, advance)`.
    fn glyphs(&self) -> Vec<(usize, usize, usize, usize, f32, f32, f32)> {
        self.inner
            .glyphs()
            .into_iter()
            .map(|glyph| {
                (
                    glyph.run,
                    glyph.index,
                    glyph.line,
                    self.character(glyph.text),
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
