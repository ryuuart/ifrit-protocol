use std::cell::RefCell;
use std::collections::BTreeMap;
use std::path::PathBuf;
use std::rc::Rc;
use std::sync::{Arc, Mutex, PoisonError};

use pyo3::exceptions::{PyIndexError, PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use pyo3::types::PyDict;
use sigil_picture::check_dashes;
use sigil_text::{
    Align, Along, Distance, Exclusions, FontError, Frames, InlineBox, Interval, Kinsoku, LengthAdjust, OBJECT, Placed, Ruby, Side, Span,
    Style, TextAnchor, TextBoxEdge, TextBoxTrim, TextJustify, Wrap, WritingMode,
    parse_variation_settings,
};

use crate::convert::{affine, color, refused};
use crate::outline::Path;
use crate::own_thread::OwnThread;
use crate::picture::{Picture, paint, stroke};

mod style;

use style::{
    BESIDE, DECORATION_STYLES, Of, SPAN_STYLE, STYLE, TEXT_WRAP_MODES, WHITE_SPACE_COLLAPSES, WHOLE, Whole, named, read_style, unstated,
    vertical_align,
};

/// The fonts installed on this machine and those registered here. They set
/// one text at a time.
#[pyclass(module = "sigil._native")]
pub(crate) struct Fonts {
    pub(crate) inner: OwnThread<Rc<RefCell<sigil_text::Fonts>>>,
}

impl Fonts {
    /// The fonts, for as long as one text is being set, or a refusal while
    /// another is.
    fn setting(&self) -> PyResult<std::cell::RefMut<'_, sigil_text::Fonts>> {
        self.inner.get()?.try_borrow_mut().map_err(|_| busy())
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
            inner: OwnThread::new("the fonts", Rc::new(RefCell::new(sigil_text::Fonts::new()))),
        }
    }

    /// Every family name text can be set in, sorted.
    fn families(&self) -> PyResult<Vec<String>> {
        Ok(self.setting()?.families())
    }

    /// Whether a family of exactly this name is installed or registered.
    fn has(&self, family: &str) -> PyResult<bool> {
        Ok(self.setting()?.has(family))
    }

    /// Registers every face of a font's bytes, under `family` or the family
    /// each states, and answers the names they are found by. `path` is the
    /// file the bytes are of, for a refusal to name.
    #[pyo3(signature = (data, family=None, path=None))]
    fn register(&self, data: Vec<u8>, family: Option<&str>, path: Option<PathBuf>) -> PyResult<Vec<String>> {
        self.setting()?.register(data, family).map_err(|error| {
            let named = match error {
                FontError::Face { problem, .. } => FontError::Face { path, problem },
                FontError::Family { given, .. } => FontError::Family { path, given },
                other => other,
            };
            PyValueError::new_err(named.to_string())
        })
    }

    /// A number that is another once a font has been registered here.
    #[getter]
    fn revision(&self) -> PyResult<u64> {
        Ok(self.setting()?.revision())
    }
}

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
            let vertical_align = vertical_align(&align, "a box")?;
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

/// Which way lines run and stack, each by its CSS name.
const WRITING_MODES: [(&str, WritingMode); 3] = [
    ("horizontal-tb", WritingMode::HorizontalTb),
    ("vertical-rl", WritingMode::VerticalRl),
    ("vertical-lr", WritingMode::VerticalLr),
];

/// Which part of a text stands at its start on a path, by SVG's names.
const TEXT_ANCHORS: [(&str, TextAnchor); 3] =
    [("start", TextAnchor::Start), ("middle", TextAnchor::Middle), ("end", TextAnchor::End)];

/// The side of a path text stands on, each by its name.
const SIDES: [(&str, Side); 3] = [("left", Side::Left), ("right", Side::Right), ("auto", Side::Auto)];

/// What gives way when text is brought to a length, by SVG's names.
const LENGTH_ADJUSTS: [(&str, LengthAdjust); 2] =
    [("spacing", LengthAdjust::Spacing), ("spacingAndGlyphs", LengthAdjust::SpacingAndGlyphs)];

/// Where text is set: a part of the page with shapes cut out of it, or several
/// such parts the text fills one after another, for lines that run as
/// `writing_mode` says. A text in another writing mode is refused.
#[pyclass(module = "sigil._native")]
pub(crate) struct Flow {
    inner: Column,
    writing_mode: WritingMode,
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
    /// A part of the page `width` wide and `height` tall. Lines that run
    /// across go on down the page with no end where no `height` is given, and
    /// lines that run down it, by a `writing_mode` of vertical-rl or
    /// vertical-lr, go on across it where no `width` is.
    #[new]
    #[pyo3(signature = (width=None, height=None, writing_mode="horizontal-tb"))]
    fn new(width: Option<f32>, height: Option<f32>, writing_mode: &str) -> PyResult<Self> {
        let mode = named(&WRITING_MODES, writing_mode, "a writing mode")?;
        let is_down = mode.is_vertical();
        let column = match (width, height) {
            (Some(width), Some(height)) => Exclusions::on_page(mode, width, height),
            (Some(length), None) if !is_down => Exclusions::endless(mode, length),
            (None, Some(length)) if is_down => Exclusions::endless(mode, length),
            _ => {
                let length = if is_down { "height" } else { "width" };
                return Err(PyValueError::new_err(format!("a flow whose lines run {writing_mode} takes a {length}, which is how long a line is")));
            }
        };
        Ok(Self { inner: Column::One(column), writing_mode: mode })
    }

    /// `count` columns side by side, each `height` tall, sharing `width`
    /// with `gap` between one and the next. For lines that run down the page
    /// they are rows one below another, each `width` wide, sharing `height`.
    #[staticmethod]
    #[pyo3(signature = (count, width, height, gap=0.0, writing_mode="horizontal-tb"))]
    fn columns(count: usize, width: f32, height: f32, gap: f32, writing_mode: &str) -> PyResult<Self> {
        let writing_mode = named(&WRITING_MODES, writing_mode, "a writing mode")?;
        Ok(Self { inner: Column::Several(Frames::columns(writing_mode, count, width, height, gap)), writing_mode })
    }

    /// Flows the text fills one after another, each `(flow, x, y)` with
    /// its top left corner at `(x, y)` on the page. All are for lines that run
    /// one way.
    #[staticmethod]
    fn frames(frames: Vec<(PyRef<'_, Flow>, f32, f32)>) -> PyResult<Self> {
        let mut chain = Frames::new();
        let writing_mode = frames.first().map_or(WritingMode::HorizontalTb, |(first, ..)| first.writing_mode);
        for (frame, x, y) in &frames {
            let Column::One(column) = &frame.inner else {
                return Err(PyValueError::new_err(
                    "a frame is one column: columns already linked are not linked again",
                ));
            };
            if frame.writing_mode != writing_mode {
                return Err(PyValueError::new_err("the frames of one text are all of one writing_mode"));
            }
            if writing_mode == WritingMode::VerticalRl && sigil_text::Flow::height(column).is_none() {
                return Err(PyValueError::new_err(
                    "a frame whose columns stack from the right takes a width, which says where the first of them is",
                ));
            }
            chain.push(column.clone(), *x, *y);
        }
        Ok(Self { inner: Column::Several(chain), writing_mode })
    }

    /// The longest a line can be: how wide the flow is, or how tall where its
    /// lines run down the page.
    #[getter]
    fn width(&mut self) -> f32 {
        self.flow().width()
    }

    /// Cuts a shape out, with `margin` kept clear all round, and returns
    /// this flow. The shape is where it is on the page, from the flow's top
    /// left corner, and for linked columns it is cut out of every column it
    /// reaches. Where columns stack from the right with no `width` it is from
    /// the corner at the right the first of them starts at, so its x is below 0.
    #[pyo3(signature = (shape, margin=0.0))]
    fn exclude<'py>(mut flow: PyRefMut<'py, Self>, shape: &Path, margin: f32) -> PyRefMut<'py, Self> {
        match &mut flow.inner {
            Column::One(column) => column.exclude(&shape.inner, margin),
            Column::Several(frames) => frames.exclude(&shape.inner, margin),
        }
        flow
    }

    /// The stretches open to text in one band, each `(start, length)`, or
    /// `None` where the flow ends. Where lines run down the page a band is a
    /// strip of it from its head to its foot, `top` from the edge the first
    /// column stands at, and a stretch is from its head.
    fn band(&mut self, top: f32, height: f32) -> Option<Vec<(f32, f32)>> {
        self.flow()
            .band(top, height)
            .map(|open| open.into_iter().map(|stretch| (stretch.start, stretch.length)).collect())
    }

    /// Where the top of the band last asked for stands on the page, from the
    /// edge the first line stands at.
    fn page_top(&mut self, top: f32) -> f32 {
        self.flow().page_top(top)
    }
}

/// A glyph and where to draw it, as Python hands one over: its run and
/// index, the transform, a paint or `None` for the layout's own, and the
/// settings of its face's axes as CSS writes them or `None` for the layout's.
type PlacedGlyph<'py> = (usize, usize, [f64; 6], Option<Bound<'py, PyAny>>, Option<PyBackedStr>);

/// A flow an author wrote: anything with a `width` and a
/// `band(top, height)` that answers as [`Flow::band`] does.
struct Authored<'py> {
    flow: Bound<'py, PyAny>,
    width: f32,
    /// How far from its first line the flow goes, where the author says it.
    height: Option<f32>,
    /// Whether the author wrote a `page_top` too.
    places: bool,
    /// What the author's `band` raised, kept until setting is over.
    raised: Option<PyErr>,
}

impl sigil_text::Flow for Authored<'_> {
    fn width(&self) -> f32 {
        self.width
    }

    fn height(&self) -> Option<f32> {
        self.height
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
/// `(start, end, style)` over a range of characters. A range that goes outside
/// the text or ends before it starts is refused. Positions in a
/// layout count characters too. `text_wrap` chooses the breaks of text set to
/// a width: wrap, balance or pretty.
/// At most `max_lines` lines are set, and `ellipsis` ends text that is
/// not all set. `writing_mode` is horizontal-tb, vertical-rl or
/// vertical-lr. `paragraph_spacing` is the room between one paragraph and
/// the next. `inline_boxes` are the room for what the author draws at each
/// U+FFFC of the text, `(width, height, vertical_align)`, the last a CSS
/// name, how far above the baseline the box stands or that as a percentage
/// of the height of its line. `ruby` are texts set small beside parts of the
/// text, each `(start, end, text, style)` over a range of characters.
/// `text_align_last` is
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
    #[pyo3(signature = (text, style, spans=None, text_align="start", text_wrap="wrap", max_lines=None,
                        ellipsis=None, writing_mode="horizontal-tb", paragraph_spacing=0.0, inline_boxes=Vec::new(),
                        text_align_last="auto", text_justify="auto", text_box_trim="none", text_box_edge="auto",
                        ruby=Vec::new()))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        text: &str,
        style: &Bound<'_, PyDict>,
        spans: Option<Vec<(i64, i64, Bound<'_, PyDict>)>>,
        text_align: &str,
        text_wrap: &str,
        max_lines: Option<usize>,
        ellipsis: Option<String>,
        writing_mode: &str,
        paragraph_spacing: f32,
        inline_boxes: Vec<(f32, f32, Bound<'_, PyAny>)>,
        text_align_last: &str,
        text_justify: &str,
        text_box_trim: &str,
        text_box_edge: &str,
        ruby: Vec<(i64, i64, String, Bound<'_, PyDict>)>,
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
        // The bytes of a range of characters, or a refusal of one that is not of the text, of what `name` lists.
        let range = |name: &str, start: i64, end: i64| {
            let byte = |character: i64| usize::try_from(character).ok().and_then(|character| starts.get(character).copied());
            match (byte(start), byte(end)) {
                (Some(first), Some(last)) if start <= end => Ok(first..last),
                _ => Err(PyValueError::new_err(format!(
                    "'{name}' takes a start and an end among the characters of the text, 0 to {} and the end no earlier than \
                     the start, not {start} to {end}",
                    starts.len() - 1
                ))),
            }
        };
        let mut read = Vec::new();
        for (start, end, style) in spans.unwrap_or_default() {
            read.push(Span {
                range: range("spans", start, end)?,
                style: read_style(&style, Of::Span)?,
            });
        }
        let ruby = ruby.into_iter().map(|(start, end, text, style)| {
            Ok(Ruby { range: range("ruby", start, end)?, text, style: read_style(&style, Of::Annotation)? })
        });
        let ruby = ruby.collect::<PyResult<Vec<Ruby>>>()?;
        let mut whole = Whole::default();
        let style = Style::default().with(&read_style(style, Of::Text(&mut whole))?);
        let mut characters = vec![0; text.len() + 1];
        for (character, start) in starts.iter().enumerate() {
            characters[*start] = character;
        }
        let paragraph = sigil_text::Paragraph {
            text: text.to_owned(),
            style,
            spans: read,
            ruby,
            align,
            text_align_last,
            text_justify,
            text_box_trim,
            text_box_edge,
            wrap,
            inline_boxes: read_boxes(text, inline_boxes)?,
            kinsoku: Kinsoku::new(whole.no_line_start.chars(), whole.no_line_end.chars()),
            hanging_punctuation: whole.hanging_punctuation,
            hanging_marks: whole.hanging_marks,
            mojikumi: whole.mojikumi,
            line_margin: whole.line_margin,
            hyphenate_limit_lines: whole.hyphenate_limit_lines,
            hyphenate_limit_zone: whole.hyphenate_limit_zone,
            direction: whole.direction,
            text_indent: whole.text_indent,
            last_line_indent: whole.last_line_indent,
            tab_stops: whole.tab_stops,
            line_height_step: whole.line_height_step,
            justification_limits: whole.justification_limits,
            max_lines,
            ellipsis,
            writing_mode,
            paragraph_spacing,
            width: None,
        };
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

    /// Which of those are of a whole text and its lines, so that a span states none of them.
    #[classattr]
    #[allow(non_snake_case)]
    fn WHOLE_STYLE() -> Vec<&'static str> {
        WHOLE.to_vec()
    }

    /// Which of those a span states and the annotation of a ruby does not.
    #[classattr]
    #[allow(non_snake_case)]
    fn UNANNOTATED_STYLE() -> Vec<&'static str> {
        BESIDE.to_vec()
    }

    /// The numbers of the type, but its size, each as it is where no style states it.
    #[classattr]
    #[allow(non_snake_case)]
    fn UNSTATED() -> BTreeMap<&'static str, f32> {
        unstated()
    }

    /// How large the type of an annotation is that states no size, as a ratio of that of its base.
    #[classattr]
    #[allow(non_snake_case)]
    fn RUBY_SIZE() -> f32 {
        Ruby::SIZE
    }

    /// What a span's style holds beside those, by the names Python gives them.
    #[classattr]
    #[allow(non_snake_case)]
    fn SPAN_STYLE() -> Vec<&'static str> {
        SPAN_STYLE.to_vec()
    }

    /// The names of the ways a line under, over or through a text is drawn.
    #[classattr]
    #[allow(non_snake_case)]
    fn TEXT_DECORATION_STYLES() -> Vec<&'static str> {
        DECORATION_STYLES.iter().map(|(name, _)| *name).collect()
    }

    /// The names of what is left of the white space a text is written with.
    #[classattr]
    #[allow(non_snake_case)]
    fn WHITE_SPACE_COLLAPSES() -> Vec<&'static str> {
        WHITE_SPACE_COLLAPSES.iter().map(|(name, _)| *name).collect()
    }

    /// The names of whether lines break to fit their room.
    #[classattr]
    #[allow(non_snake_case)]
    fn TEXT_WRAP_MODES() -> Vec<&'static str> {
        TEXT_WRAP_MODES.iter().map(|(name, _)| *name).collect()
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
                Ok(column) => {
                    let mut column = column.borrow_mut();
                    let of = |mode| WRITING_MODES.iter().find(|(_, own)| *own == mode).map_or("", |(name, _)| *name);
                    let (own, lines) = (of(text.paragraph().writing_mode), of(column.writing_mode));
                    if own != lines {
                        return Err(PyValueError::new_err(format!(
                            "a flow for lines that run {lines} does not hold a text whose writing_mode is '{own}': make \
                             the flow with writing_mode='{own}'"
                        )));
                    }
                    text.set_in(column.flow(), &mut fonts)
                }
                Err(_) => {
                    // Only where the first line stands at the far edge does it matter where that is.
                    let height = match text.paragraph().writing_mode {
                        WritingMode::VerticalRl => flow.getattr_opt("height")?.map_or(Ok(None), |height| height.extract())?,
                        _ => None,
                    };
                    let mut authored = Authored {
                        flow: flow.clone(),
                        width: flow.getattr("width")?.extract()?,
                        height,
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

    /// Each text set small beside a line, and the marks beside each stretch of
    /// a line in one style, as `(line, start, end, x, y, width, height)`, with
    /// `start` and `end` in characters.
    #[allow(clippy::type_complexity)]
    fn annotations(&self) -> Vec<(usize, usize, usize, f64, f64, f64, f64)> {
        let read = |annotation: &sigil_text::Annotation| {
            let (text, rect) = (&annotation.text, annotation.rect);
            let (start, end) = (self.character(text.start), self.character(text.end));
            (annotation.line, start, end, rect.x0, rect.y0, rect.width(), rect.height())
        };
        self.inner.annotations.iter().map(read).collect()
    }

    /// The outline of what is set beside a line, by its place among
    /// `annotations`, in the layout's coordinates.
    fn annotation_outline(&self, index: usize) -> PyResult<Path> {
        let annotation = self.inner.annotations.get(index);
        let annotation = annotation.ok_or_else(|| PyIndexError::new_err(format!("the layout has no annotation {index}")))?;
        Ok(Path { inner: annotation.outline() })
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

    /// Whether `draw_backgrounds` records anything.
    #[getter]
    fn has_backgrounds(&self) -> bool {
        self.inner.has_backgrounds()
    }

    /// Records what is behind the words of the spans that state a
    /// `background` into a picture, which `draw` leaves out: whoever paints
    /// the text lays it down first, and once however often the text is painted.
    #[pyo3(signature = (picture, transform=None))]
    fn draw_backgrounds(&self, picture: &mut Picture, transform: Option<[f64; 6]>) {
        self.inner.draw_backgrounds(&mut picture.inner, affine(transform));
    }

    /// Records the whole layout into a picture: the lines under the letters,
    /// the letters, the lines through them, then what is set beside them. With `paint` all of it takes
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
    /// name it, drawn where `font_variation_settings` puts it on the axes of
    /// its face, and otherwise every glyph's as one path in the layout's
    /// coordinates.
    #[pyo3(signature = (run=None, index=None, font_variation_settings=None))]
    fn outline(&self, run: Option<usize>, index: Option<usize>, font_variation_settings: Option<&str>) -> PyResult<Path> {
        let variations = font_variation_settings.map_or_else(|| Ok(Vec::new()), axes)?;
        let inner = match (run, index) {
            (Some(run), Some(index)) => self.inner.glyph_outline(run, index, &variations).ok_or_else(|| {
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
    /// `(run, index, transform, paint, font_variation_settings)`, all under
    /// `transform`. A glyph given no paint is in `paint`, and in the layout's
    /// own paint when there is none or when a span stated the colour of its run.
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
        for (run, index, coefficients, own, variations) in placed {
            let own = own.as_ref().map(self::paint).transpose()?;
            let span_color = self.inner.runs.get(run).is_some_and(|run| run.colored_by.is_some());
            read.push(Placed {
                run,
                index,
                transform: kurbo::Affine::new(coefficients),
                paint: own.or_else(|| rest.clone().filter(|_| !span_color)),
                variations: variations.as_deref().map_or_else(|| Ok(Vec::new()), axes)?,
            });
        }
        self.inner.draw_placed(&mut picture.inner, &read, affine(transform)).map_err(refused)
    }
}

/// Where one glyph is drawn on the axes of its face, as CSS writes it.
fn axes(written: &str) -> PyResult<Vec<([u8; 4], f32)>> {
    parse_variation_settings(written).map_err(PyValueError::new_err)
}

impl TextLayout {
    fn character(&self, byte: usize) -> usize {
        self.characters.get(byte).copied().unwrap_or(0)
    }
}
