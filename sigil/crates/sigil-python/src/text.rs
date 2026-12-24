use std::cell::RefCell;
use std::rc::Rc;
use std::sync::{Arc, Mutex, PoisonError};

use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_picture::check_dashes;
use sigil_text::{
    Align, Along, Distance, Exclusions, FontSmooth, FontStyle, Frames, HangingPunctuation, InlineBox, Interval, Kerning,
    Kinsoku, LengthAdjust, LineBreak, LineHeight, OpticalSizing, Partial, Placed, Side, SpacingTrim, Span, Style, TextAnchor,
    TextAutospace, TextBoxEdge, TextBoxTrim, TextCombineUpright, TextDecorationLine, TextIndent, TextJustify, TextOrientation,
    VerticalAlign, Wrap, WritingMode, OBJECT,
};

use crate::convert::{affine, color, refused};
use crate::outline::Path;
use crate::picture::{Picture, paint, stroke};

/// The fonts installed on this machine. They set one text at a time.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct Fonts {
    pub(crate) inner: Rc<RefCell<sigil_text::Fonts>>,
}

impl Fonts {
    /// The fonts, for as long as one text is being set, or a refusal while
    /// another is.
    fn setting(&self) -> PyResult<std::cell::RefMut<'_, sigil_text::Fonts>> {
        self.inner.try_borrow_mut().map_err(|_| busy())
    }
}

/// The refusal of a text asked for while its fonts are setting another.
pub(crate) fn busy() -> PyErr {
    PyRuntimeError::new_err("the fonts are setting another text")
}

#[pymethods]
impl Fonts {
    #[new]
    fn new() -> Self {
        Self {
            inner: Rc::new(RefCell::new(sigil_text::Fonts::new())),
        }
    }

    /// Every family name the machine has, sorted.
    fn families(&self) -> PyResult<Vec<String>> {
        Ok(self.setting()?.families())
    }

    /// Whether a family of exactly this name is installed.
    fn has(&self, family: &str) -> PyResult<bool> {
        Ok(self.setting()?.has(family))
    }
}

/// The properties a text style holds, in the order a refusal lists them.
const STYLE: [&str; 24] = [
    "font_family", "font_size", "font_weight", "font_style", "font_stretch", "line_height",
    "letter_spacing", "word_spacing", "font_variation_settings", "font_optical_sizing", "font_kerning",
    "font_feature_settings", "text_spacing_trim", "lang", "line_break", "text_orientation",
    "text_combine_upright", "font_smooth", "color", "text_decoration", "no_line_start", "no_line_end",
    "hanging_punctuation", "line_margin",
];

/// Where a box stands against its line, each by its CSS name.
const VERTICAL_ALIGNS: [(&str, VerticalAlign); 8] = [
    ("baseline", VerticalAlign::Raised(0.0)),
    ("sub", VerticalAlign::Sub),
    ("super", VerticalAlign::Super),
    ("text-top", VerticalAlign::TextTop),
    ("text-bottom", VerticalAlign::TextBottom),
    ("middle", VerticalAlign::Middle),
    ("top", VerticalAlign::Top),
    ("bottom", VerticalAlign::Bottom),
];

/// The boxes of a text, one for each of its object characters.
fn read_boxes(text: &str, boxes: Vec<(f32, f32, Bound<'_, PyAny>)>) -> PyResult<Vec<InlineBox>> {
    let objects = text.matches(OBJECT).count();
    if !boxes.is_empty() && boxes.len() != objects {
        return Err(PyValueError::new_err(format!(
            "{} inline boxes are given for a text with {objects} places for one: each stands at a '\\ufffc' of the \
             text, in order",
            boxes.len()
        )));
    }
    boxes
        .into_iter()
        .map(|(width, height, align)| {
            if !(width >= 0.0 && height >= 0.0 && width.is_finite() && height.is_finite()) {
                return Err(PyValueError::new_err(format!("an inline box is not {width} by {height}")));
            }
            let vertical_align = match align.extract::<f32>() {
                Ok(distance) if distance.is_finite() => VerticalAlign::Raised(distance),
                Ok(_) => {
                    return Err(PyValueError::new_err(format!(
                        "'vertical_align' takes a finite distance above the baseline, not {}",
                        align.str()?
                    )));
                }
                Err(_) => named(&VERTICAL_ALIGNS, &align.extract::<String>()?, "a way to align a box in its line")?,
            };
            Ok(InlineBox { width, height, vertical_align })
        })
        .collect()
}

/// How lines are aligned, each by its CSS name.
const TEXT_ALIGNS: [(&str, Align); 6] = [
    ("start", Align::Start),
    ("center", Align::Center),
    ("end", Align::End),
    ("left", Align::Left),
    ("right", Align::Right),
    ("justify", Align::Justify),
];

/// Where a justified line is opened, each by its CSS name.
const TEXT_JUSTIFIES: [(&str, TextJustify); 4] = [
    ("auto", TextJustify::Auto),
    ("none", TextJustify::None),
    ("inter-word", TextJustify::InterWord),
    ("inter-character", TextJustify::InterCharacter),
];

/// Which ends of a text are cut back to its letters, each by its CSS name.
const TEXT_BOX_TRIMS: [(&str, TextBoxTrim); 4] = [
    ("none", TextBoxTrim::None),
    ("trim-start", TextBoxTrim::TrimStart),
    ("trim-end", TextBoxTrim::TrimEnd),
    ("trim-both", TextBoxTrim::TrimBoth),
];

/// How breaks are chosen in text set to a width, each by its CSS name.
const TEXT_WRAPS: [(&str, Wrap); 3] = [("wrap", Wrap::Wrap), ("balance", Wrap::Balance), ("pretty", Wrap::Pretty)];

/// Whether the letters are a face's italic, each by its CSS name.
const FONT_STYLES: [(&str, FontStyle); 2] = [("normal", FontStyle::Normal), ("italic", FontStyle::Italic)];

/// Which way lines run and stack, each by its CSS name.
const WRITING_MODES: [(&str, WritingMode); 3] = [
    ("horizontal-tb", WritingMode::HorizontalTb),
    ("vertical-rl", WritingMode::VerticalRl),
    ("vertical-lr", WritingMode::VerticalLr),
];

/// Whether the optical size follows the type size, each by its CSS name.
const OPTICAL_SIZINGS: [(&str, OpticalSizing); 2] = [("auto", OpticalSizing::Auto), ("none", OpticalSizing::None)];

/// How the room between two letters is adjusted, each by its name.
const KERNINGS: [(&str, Kerning); 4] = [
    ("auto", Kerning::Auto),
    ("normal", Kerning::Normal),
    ("none", Kerning::None),
    ("optical", Kerning::Optical),
];

/// Whether full-width marks give up their blank halves, by CSS's names.
const SPACING_TRIMS: [(&str, SpacingTrim); 2] =
    [("normal", SpacingTrim::Normal), ("space-all", SpacingTrim::SpaceAll)];

/// How strictly the rules of line breaking are kept, each by its CSS name.
const LINE_BREAKS: [(&str, LineBreak); 5] = [
    ("auto", LineBreak::Auto),
    ("loose", LineBreak::Loose),
    ("normal", LineBreak::Normal),
    ("strict", LineBreak::Strict),
    ("anywhere", LineBreak::Anywhere),
];

/// How the characters of a column stand, each by its CSS name.
const TEXT_ORIENTATIONS: [(&str, TextOrientation); 3] = [
    ("mixed", TextOrientation::Mixed),
    ("upright", TextOrientation::Upright),
    ("sideways", TextOrientation::Sideways),
];

/// Whether the edges of letters are smoothed, each by its CSS name.
const FONT_SMOOTHS: [(&str, FontSmooth); 2] = [("auto", FontSmooth::Auto), ("never", FontSmooth::Never)];

/// Which part of a text stands at its start on a path, by SVG's names.
const TEXT_ANCHORS: [(&str, TextAnchor); 3] =
    [("start", TextAnchor::Start), ("middle", TextAnchor::Middle), ("end", TextAnchor::End)];

/// The side of a path text stands on, each by its name.
const SIDES: [(&str, Side); 3] = [("left", Side::Left), ("right", Side::Right), ("auto", Side::Auto)];

/// What gives way when text is brought to a length, by SVG's names.
const LENGTH_ADJUSTS: [(&str, LengthAdjust); 2] =
    [("spacing", LengthAdjust::Spacing), ("spacingAndGlyphs", LengthAdjust::SpacingAndGlyphs)];

/// The value `name` stands for in `table`, or a refusal saying what
/// `table` holds, the last joined by "or".
fn named<T: Copy>(table: &[(&str, T)], name: &str, refusal: &str) -> PyResult<T> {
    if let Some((_, value)) = table.iter().find(|(known, _)| *known == name) {
        return Ok(*value);
    }
    let names: Vec<&str> = table.iter().map(|(known, _)| *known).collect();
    Err(PyValueError::new_err(format!("'{name}' is not {refusal}: use {}", listed(&names))))
}

/// Names written as a list in a sentence: commas, and "or" before the last.
fn listed(names: &[&str]) -> String {
    match names.split_last() {
        Some((last, [])) => (*last).to_owned(),
        Some((last, rest)) => format!("{} or {last}", rest.join(", ")),
        None => String::new(),
    }
}

/// The properties of a style that say how the lines of a whole text are
/// set, which a span of it does not state.
#[derive(Default)]
struct Whole {
    no_line_start: String,
    no_line_end: String,
    hanging_punctuation: HangingPunctuation,
    line_margin: (f32, f32),
}

impl Whole {
    fn read(&mut self, name: &str, value: &Bound<'_, PyAny>) -> PyResult<()> {
        match name {
            "no_line_start" => self.no_line_start = value.extract()?,
            "no_line_end" => self.no_line_end = value.extract()?,
            "line_margin" => {
                let (before, after) = match value.extract::<f32>() {
                    Ok(both) => (both, both),
                    Err(_) => value.extract()?,
                };
                if !(before >= 0.0 && after >= 0.0 && before.is_finite() && after.is_finite()) {
                    return Err(PyValueError::new_err(format!(
                        "the room before and after every line is not less than 0: ({before}, {after})"
                    )));
                }
                self.line_margin = (before, after);
            }
            "hanging_punctuation" => {
                let marks: String = value.extract()?;
                self.hanging_punctuation = HangingPunctuation::parse(&marks).ok_or_else(|| {
                    PyValueError::new_err(format!(
                        "'{marks}' does not say which marks hang: use none, or any of first, last, and allow-end or \
                         force-end, such as 'first allow-end last'"
                    ))
                })?;
            }
            _ => {}
        }
        Ok(())
    }
}

/// The distance between baselines: a number of times the size of the type,
/// `"normal"`, or a length such as `"18px"`.
fn line_height(value: &Bound<'_, PyAny>) -> PyResult<LineHeight> {
    let height = match value.extract::<f32>() {
        Ok(multiple) => Some(LineHeight::Multiple(multiple)),
        Err(_) => match value.extract::<String>()?.as_str() {
            "normal" => Some(LineHeight::Normal),
            written => written.strip_suffix("px").and_then(|units| units.parse().ok()).map(LineHeight::Length),
        },
    };
    match height {
        Some(LineHeight::Multiple(amount) | LineHeight::Length(amount)) if !(amount >= 0.0 && amount.is_finite()) => {
            Err(PyValueError::new_err(format!(
                "'line_height' takes a finite number of 0 or more, not {}",
                value.str()?
            )))
        }
        Some(height) => Ok(height),
        None => Err(PyValueError::new_err(format!(
            "'{}' is not a 'line_height': use a number of times the size of the type, 'normal' or a length such as \
             '18px'",
            value.str()?
        ))),
    }
}

/// Which lines are drawn with the letters, one under them and one through
/// them, from CSS's names for them, or a refusal of the first word that names
/// neither.
fn decoration(written: &str) -> PyResult<TextDecorationLine> {
    let mut lines = TextDecorationLine::NONE;
    let words: Vec<&str> = written.split_whitespace().collect();
    if words == ["none"] {
        return Ok(lines);
    }
    let refusal = |word: &str| {
        PyValueError::new_err(format!(
            "'{word}' is not a line of a 'text_decoration' that is drawn: use none, underline, line-through, or \
             'underline line-through' for both"
        ))
    };
    for word in &words {
        let line = match *word {
            "underline" => &mut lines.underline,
            "line-through" => &mut lines.line_through,
            _ => return Err(refusal(word)),
        };
        if std::mem::replace(line, true) {
            return Err(refusal(written));
        }
    }
    if words.is_empty() { Err(refusal(written)) } else { Ok(lines) }
}

/// The properties a style dictionary may hold, as a partial style, with
/// those of the whole text read into `whole`, which a span has none of.
fn read_style(style: &Bound<'_, PyDict>, mut whole: Option<&mut Whole>) -> PyResult<Partial> {
    let mut partial = Partial::default();
    for (key, value) in style.iter() {
        let key: String = key.extract()?;
        match key.as_str() {
            "font_family" => partial.family = Some(value.extract()?),
            "font_size" => partial.size = Some(value.extract()?),
            "font_weight" => partial.weight = Some(value.extract()?),
            "font_style" => {
                let name: String = value.extract()?;
                partial.font_style = Some(named(&FONT_STYLES, &name, "a 'font_style' that is drawn")?);
            }
            "font_stretch" => partial.stretch = Some(value.extract()?),
            "line_height" => partial.line_height = Some(line_height(&value)?),
            "letter_spacing" => partial.letter_spacing = Some(value.extract()?),
            "word_spacing" => partial.word_spacing = Some(value.extract()?),
            "font_variation_settings" => partial.variations = Some(value.extract()?),
            "font_optical_sizing" => {
                let name: String = value.extract()?;
                partial.font_optical_sizing = Some(named(&OPTICAL_SIZINGS, &name, "a way to size a face optically")?);
            }
            "font_kerning" => {
                let name: String = value.extract()?;
                partial.font_kerning = Some(named(&KERNINGS, &name, "a way to kern text")?);
            }
            "font_feature_settings" => partial.features = Some(value.extract()?),
            "text_spacing_trim" => {
                let name: String = value.extract()?;
                partial.text_spacing_trim = Some(named(&SPACING_TRIMS, &name, "a way to trim full-width marks")?);
            }
            "lang" => partial.lang = Some(value.extract()?),
            "line_break" => {
                let name: String = value.extract()?;
                partial.line_break = Some(named(&LINE_BREAKS, &name, "a strictness of line breaking")?);
            }
            "text_orientation" => {
                let name: String = value.extract()?;
                partial.text_orientation = Some(named(&TEXT_ORIENTATIONS, &name, "a way characters stand in a column")?);
            }
            "text_combine_upright" => {
                let written: String = value.extract()?;
                partial.text_combine_upright = Some(TextCombineUpright::parse(&written).ok_or_else(|| {
                    PyValueError::new_err(format!(
                        "'{written}' does not say what is set across a column in the room of one character: use none, \
                         all, or digits and a number from 2 to 4, such as 'digits 2'"
                    ))
                })?);
            }
            "font_smooth" => {
                let name: String = value.extract()?;
                partial.font_smooth = Some(named(&FONT_SMOOTHS, &name, "a way to smooth the edges of letters")?);
            }
            "color" => partial.color = Some(color(&value)?),
            "text_decoration" => {
                let written: String = value.extract()?;
                partial.text_decoration_line = Some(decoration(&written)?);
            }
            "no_line_start" | "no_line_end" | "hanging_punctuation" | "line_margin" => match &mut whole {
                Some(whole) => whole.read(&key, &value)?,
                None => {
                    return Err(PyValueError::new_err(format!(
                        "'{key}' is of a whole text and its lines: a span of the text does not state it"
                    )));
                }
            },
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a text style property: use {}",
                    listed(&STYLE)
                )));
            }
        }
    }
    if let Some(problem) = partial.unread() {
        return Err(PyValueError::new_err(problem));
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

    /// Cuts a shape out, with `margin` kept clear all round, and returns
    /// this flow. For linked columns the shape is in the page's
    /// coordinates and is cut out of every column it reaches.
    #[pyo3(signature = (shape, margin=0.0))]
    fn exclude<'py>(mut flow: PyRefMut<'py, Self>, shape: &Path, margin: f32) -> PyRefMut<'py, Self> {
        match &mut flow.inner {
            Column::One(column) => column.exclude(&shape.inner, margin),
            Column::Several(frames) => frames.exclude(&shape.inner, margin),
        }
        flow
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

/// `text` with a soft hyphen wherever the rules of `lang` let a word
/// break.
#[pyfunction]
#[pyo3(signature = (text, lang="en-us"))]
pub(crate) fn hyphenate(text: &str, lang: &str) -> PyResult<String> {
    sigil_text::hyphenate(text, lang).map_err(refused)
}

/// Text and how it is to be set, at any width asked: `sigil_text`'s
/// paragraph.
///
/// `style` holds the properties of the whole text and each span is
/// `(start, end, style)` over a range of characters. Positions in a
/// layout count characters too. `text_wrap` chooses the breaks of text set to
/// a width: wrap, balance or pretty. `indent` starts the first line of
/// every paragraph in from the edge, or with `hanging` every other line.
/// At most `max_lines` lines are set, and `ellipsis` ends text that is
/// not all set. `writing_mode` is horizontal-tb, vertical-rl or
/// vertical-lr. `paragraph_spacing` is the room between one paragraph and
/// the next. `inline_boxes` are the room for what the author draws at each
/// U+FFFC of the text, `(width, height, vertical_align)`, the last a CSS
/// name or how far above the baseline the box stands. `text_align_last` is
/// where the last line of each paragraph sits, auto or an alignment,
/// `text_justify` where justified lines open, and `text_box_trim` and
/// `text_box_edge` which ends are cut back to the letters and to which of
/// their lines, by CSS's names.
#[pyclass(module = "sigil._native")]
pub(crate) struct Paragraph {
    /// The text with the settings lately made of it, which the boxes that
    /// measure it make and find there too.
    pub(crate) inner: Arc<Mutex<sigil_elements::Text>>,
    /// For each byte a character starts at, which character it is.
    characters: Arc<[usize]>,
}

#[pymethods]
impl Paragraph {
    #[new]
    #[pyo3(signature = (text, style, spans=None, text_align="start", text_wrap="wrap", indent=0.0,
                        hanging=false, max_lines=None, ellipsis=None, writing_mode="horizontal-tb", paragraph_spacing=0.0,
                        inline_boxes=Vec::new(), text_align_last="auto", text_justify="auto", text_box_trim="none",
                        text_box_edge="auto"))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        text: &str,
        style: &Bound<'_, PyDict>,
        spans: Option<Vec<(usize, usize, Bound<'_, PyDict>)>>,
        text_align: &str,
        text_wrap: &str,
        indent: f32,
        hanging: bool,
        max_lines: Option<usize>,
        ellipsis: Option<String>,
        writing_mode: &str,
        paragraph_spacing: f32,
        inline_boxes: Vec<(f32, f32, Bound<'_, PyAny>)>,
        text_align_last: &str,
        text_justify: &str,
        text_box_trim: &str,
        text_box_edge: &str,
    ) -> PyResult<Self> {
        let writing_mode = named(&WRITING_MODES, writing_mode, "a writing mode")?;
        let wrap = named(&TEXT_WRAPS, text_wrap, "a way to wrap text")?;
        let align = named(&TEXT_ALIGNS, text_align, "a text alignment")?;
        let text_align_last = match text_align_last {
            "auto" => None,
            name => {
                let refusal = "an alignment of a last line, which is auto or one of a text's";
                Some(named(&TEXT_ALIGNS, name, refusal)?)
            }
        };
        let text_justify = named(&TEXT_JUSTIFIES, text_justify, "a way to justify text")?;
        let text_box_trim = named(&TEXT_BOX_TRIMS, text_box_trim, "a way to trim a text's box")?;
        let text_box_edge = TextBoxEdge::parse(text_box_edge).ok_or_else(|| {
            PyValueError::new_err(format!(
                "'{text_box_edge}' does not say what a text's box is trimmed to: use auto, text, or text, cap or ex \
                 over the letters and text or alphabetic under them, such as 'cap alphabetic'"
            ))
        })?;

        // Python counts characters and the shaper counts bytes; `starts`
        // holds the byte each character begins at, and one past the last.
        let mut starts: Vec<usize> = text.char_indices().map(|(byte, _)| byte).collect();
        starts.push(text.len());
        let byte = |character: usize| starts[character.min(starts.len() - 1)];
        let mut read = Vec::new();
        for (start, end, style) in spans.unwrap_or_default() {
            read.push(Span {
                range: byte(start)..byte(end.max(start)),
                style: read_style(&style, None)?,
            });
        }
        let mut whole = Whole::default();
        // No word says whether a Han character stands off a letter, so none does.
        let initial = Style { text_autospace: TextAutospace::NONE, ..Style::default() };
        let style = initial.with(&read_style(style, Some(&mut whole))?);
        let mut characters = vec![0; text.len() + 1];
        for (character, start) in starts.iter().enumerate() {
            characters[*start] = character;
        }
        let mut paragraph = sigil_text::Paragraph {
            text: text.to_owned(),
            style,
            spans: read,
            align,
            text_align_last,
            text_justify,
            text_box_trim,
            text_box_edge,
            wrap,
            inline_boxes: read_boxes(text, inline_boxes)?,
            kinsoku: Kinsoku::new(whole.no_line_start.chars(), whole.no_line_end.chars()),
            hanging_punctuation: whole.hanging_punctuation,
            line_margin: whole.line_margin,
            text_indent: TextIndent { length: indent, hanging, each_line: true },
            max_lines,
            ellipsis,
            writing_mode,
            paragraph_spacing,
            ..sigil_text::Paragraph::default()
        };
        paragraph.hand_down_decorations();
        Ok(Self {
            inner: Arc::new(Mutex::new(sigil_elements::Text::new(paragraph))),
            characters: characters.into(),
        })
    }

    /// The properties a text style holds.
    #[classattr]
    #[allow(non_snake_case)]
    fn STYLE() -> Vec<&'static str> {
        STYLE.to_vec()
    }

    /// The names of the ways lines are aligned.
    #[classattr]
    #[allow(non_snake_case)]
    fn TEXT_ALIGNS() -> Vec<&'static str> {
        TEXT_ALIGNS.iter().map(|(name, _)| *name).collect()
    }

    /// The names of the ways breaks are chosen.
    #[classattr]
    #[allow(non_snake_case)]
    fn TEXT_WRAPS() -> Vec<&'static str> {
        TEXT_WRAPS.iter().map(|(name, _)| *name).collect()
    }

    /// The names of the ways lines run and stack.
    #[classattr]
    #[allow(non_snake_case)]
    fn WRITING_MODES() -> Vec<&'static str> {
        WRITING_MODES.iter().map(|(name, _)| *name).collect()
    }

    /// The text set into lines `width` long, or with none broken only where
    /// the text breaks, or with a `flow` into the stretches the flow opens,
    /// where `width` is not used. For vertical text `width` is how long a
    /// column may be. The text is shaped once in `fonts`, however many
    /// widths it is set at, and is not set again at one of the last widths
    /// it was set at.
    #[pyo3(signature = (fonts, width=None, flow=None))]
    fn layout(&self, fonts: &Fonts, width: Option<f32>, flow: Option<&Bound<'_, PyAny>>) -> PyResult<TextLayout> {
        let mut fonts = fonts.setting()?;
        // A text whose setting panicked is whole, and is used as it is.
        let mut text = self.inner.lock().unwrap_or_else(PoisonError::into_inner);
        if flow.is_some() && text.paragraph().text_box_trim != TextBoxTrim::None {
            return Err(PyValueError::new_err(
                "'text_box_trim' is not for text set into a flow, whose lines stand where the flow opens: trim text \
                 set to a width",
            ));
        }
        let inner = match flow {
            None => text.set(width, &mut fonts),
            Some(flow) => Arc::new(match flow.cast::<Flow>() {
                Ok(column) => text.set_in(column.borrow_mut().flow(), &mut fonts),
                Err(_) => {
                    let mut authored = Authored {
                        flow: flow.clone(),
                        width: flow.getattr("width")?.extract()?,
                        places: flow.hasattr("page_top")?,
                        raised: None,
                    };
                    let layout = text.set_in(&mut authored, &mut fonts);
                    if let Some(raised) = authored.raised {
                        return Err(raised);
                    }
                    layout
                }
            }),
        };
        Ok(TextLayout {
            inner,
            characters: Arc::clone(&self.characters),
        })
    }

    /// The width and the height `layout` comes to at `width`, with no glyph
    /// placed where the lines alone say them.
    #[pyo3(signature = (fonts, width=None))]
    fn measure(&self, fonts: &Fonts, width: Option<f32>) -> PyResult<(f32, f32)> {
        let mut fonts = fonts.setting()?;
        let mut text = self.inner.lock().unwrap_or_else(PoisonError::into_inner);
        Ok(text.size(width, &mut fonts))
    }

    /// The width and the height of the text made as narrow as it goes, no line
    /// of it broken within a word: as short as its columns go, for vertical text.
    fn least_size(&self, fonts: &Fonts) -> PyResult<(f32, f32)> {
        let mut fonts = fonts.setting()?;
        let mut text = self.inner.lock().unwrap_or_else(PoisonError::into_inner);
        Ok(text.least_size(&mut fonts))
    }
}

/// Text after setting.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct TextLayout {
    inner: Arc<sigil_text::Layout>,
    /// For each byte a character starts at, which character it is.
    characters: Arc<[usize]>,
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

    /// Each line as `(start, end, baseline, top, bottom, left, width,
    /// ascent, descent)`, with `start` and `end` in characters.
    #[allow(clippy::type_complexity)]
    fn lines(&self) -> Vec<(usize, usize, f32, f32, f32, f32, f32, f32, f32)> {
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
                    line.ascent,
                    line.descent,
                )
            })
            .collect()
    }

    /// Each inline box that is set, as `(index, line, x, y, width, height)`.
    fn inline_boxes(&self) -> Vec<(usize, usize, f32, f32, f32, f32)> {
        self.inner
            .boxes
            .iter()
            .map(|placed| (placed.index, placed.line, placed.x, placed.y, placed.width, placed.height))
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
        self.inner.clusters()
    }

    /// How many words the text holds.
    #[getter]
    fn words(&self) -> usize {
        self.inner.words()
    }

    /// The character at which the flow ran out of room, or `None` when all
    /// of the text is set.
    #[getter]
    fn overflow_start(&self) -> Option<usize> {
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

    /// Where the room of each glyph starts and ends along its line, across
    /// it or down a column, in the order of `glyphs`.
    fn rooms(&self) -> Vec<(f32, f32)> {
        self.inner.rooms()
    }

    /// Records the whole layout into a picture: the lines under the letters,
    /// the letters, then the lines through them. With `paint` all of it takes
    /// that paint, whose coordinates are the layout's own, but a run or a line
    /// whose colour a span stated: that keeps its colour, and with
    /// `over_spans` takes the paint like the rest. With `stroke_width` the
    /// letters' outlines are stroked instead of filled, with the cap, the join
    /// and the dashes `Picture.stroke` takes.
    #[pyo3(signature = (picture, transform=None, paint=None, over_spans=false, stroke_width=None, linecap="butt",
                        linejoin="miter", miterlimit=4.0, dasharray=None, dashoffset=0.0))]
    #[allow(clippy::too_many_arguments)]
    fn draw(
        &self,
        picture: &mut Picture,
        transform: Option<[f64; 6]>,
        paint: Option<&Bound<'_, PyAny>>,
        over_spans: bool,
        stroke_width: Option<f64>,
        linecap: &str,
        linejoin: &str,
        miterlimit: f64,
        dasharray: Option<Vec<f64>>,
        dashoffset: f64,
    ) -> PyResult<()> {
        let transform = affine(transform);
        let paint = paint.map(self::paint).transpose()?;
        let stroke = stroke_width
            .map(|width| self::stroke(width, linecap, linejoin, miterlimit, dasharray, dashoffset))
            .transpose()?;
        if let Some(stroke) = stroke.as_ref().filter(|stroke| !stroke.dash_pattern.is_empty()) {
            check_dashes(&self.inner.outline(), stroke).map_err(refused)?;
        }
        self.inner.draw_in(&mut picture.inner, transform, paint.as_ref(), over_spans, stroke.as_ref());
        Ok(())
    }

    /// This layout with the runs of each span that stated a colour in the
    /// colour `colors` gives that span, by its place among the spans it was
    /// set with; a span given `None` keeps its own. Nothing is set again.
    fn with_span_colors(&self, colors: Vec<Option<Bound<'_, PyAny>>>) -> PyResult<TextLayout> {
        let colors = colors.iter().map(|value| value.as_ref().map(color).transpose()).collect::<PyResult<Vec<_>>>()?;
        Ok(TextLayout {
            inner: Arc::new(self.inner.with_span_colors(&colors)),
            characters: Arc::clone(&self.characters),
        })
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

    /// Where each glyph goes when the lines run along `path`, each
    /// `(run, index, transform)`. `start_offset` and `text_length` are
    /// `(amount, share)`, an amount of units or, when `share`, of the path's own
    /// length; `offset_rotate` is `(follows, radians)`.
    #[pyo3(signature = (path, start_offset=(0.0, false), text_anchor="start", side="left", baseline_shift=0.0,
                        text_length=None, length_adjust="spacing", offset_rotate=(true, 0.0)))]
    #[allow(clippy::too_many_arguments, clippy::type_complexity)]
    fn on_path(
        &self,
        path: &Path,
        start_offset: (f64, bool),
        text_anchor: &str,
        side: &str,
        baseline_shift: f64,
        text_length: Option<(f64, bool)>,
        length_adjust: &str,
        offset_rotate: (bool, f64),
    ) -> PyResult<Vec<(usize, usize, [f64; 6])>> {
        let distance = |(amount, share)| if share { Distance::Share(amount) } else { Distance::Units(amount) };
        let adjust = named(&LENGTH_ADJUSTS, length_adjust, "a way to bring text to a length")?;
        let along = Along {
            start: distance(start_offset),
            anchor: named(&TEXT_ANCHORS, text_anchor, "a part of the text to stand at the start")?,
            side: named(&SIDES, side, "a side of the path")?,
            offset: baseline_shift,
            length: text_length.map(|length| (distance(length), adjust)),
            follows: offset_rotate.0,
            turned: offset_rotate.1,
        };
        Ok(self
            .inner
            .along(&path.inner, &along)
            .into_iter()
            .map(|placed| (placed.run, placed.index, placed.transform.as_coeffs()))
            .collect())
    }

    /// Records glyphs where the caller puts them: each
    /// `(run, index, transform, paint)`, all under `transform`. A glyph
    /// given `None` is in `paint`, and in the layout's own paint when
    /// there is none or when a span stated the colour of its run.
    #[pyo3(signature = (picture, placed, transform=None, paint=None))]
    fn draw_placed(
        &self,
        picture: &mut Picture,
        placed: Vec<PlacedGlyph<'_>>,
        transform: Option<[f64; 6]>,
        paint: Option<&Bound<'_, PyAny>>,
    ) -> PyResult<()> {
        let rest = paint.map(self::paint).transpose()?;
        let mut read = Vec::with_capacity(placed.len());
        for (run, index, coefficients, own) in placed {
            let own = own.as_ref().map(self::paint).transpose()?;
            let span_color = self.inner.runs.get(run).is_some_and(|run| run.colored_by.is_some());
            read.push(Placed {
                run,
                index,
                transform: kurbo::Affine::new(coefficients),
                paint: own.or_else(|| rest.clone().filter(|_| !span_color)),
                variations: Vec::new(),
            });
        }
        self.inner.draw_placed(&mut picture.inner, &read, affine(transform)).map_err(refused)
    }
}

impl TextLayout {
    fn character(&self, byte: usize) -> usize {
        self.characters.get(byte).copied().unwrap_or(0)
    }
}
