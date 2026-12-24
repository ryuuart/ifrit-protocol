//! The style of a text and of a span of it, read from the dictionary Python
//! hands over.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_text::{
    FontSmooth, FontStyle, HangingPunctuation, Kerning, LineBreak, LineHeight, OpticalSizing, Partial, SpacingTrim,
    TextCombineUpright, TextDecorationLine, TextOrientation,
};

use crate::convert::color;

/// The properties a text style holds, in the order a refusal lists them.
pub(super) const STYLE: [&str; 24] = [
    "font_family", "font_size", "font_weight", "font_style", "font_stretch", "line_height",
    "letter_spacing", "word_spacing", "font_variation_settings", "font_optical_sizing", "font_kerning",
    "font_feature_settings", "text_spacing_trim", "lang", "line_break", "text_orientation",
    "text_combine_upright", "font_smooth", "color", "text_decoration", "no_line_start", "no_line_end",
    "hanging_punctuation", "line_margin",
];

/// Whether the letters are a face's italic, each by its CSS name.
const FONT_STYLES: [(&str, FontStyle); 2] = [("normal", FontStyle::Normal), ("italic", FontStyle::Italic)];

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

/// The value `name` stands for in `table`, or a refusal saying what
/// `table` holds, the last joined by "or".
pub(super) fn named<T: Copy>(table: &[(&str, T)], name: &str, refusal: &str) -> PyResult<T> {
    if let Some((_, value)) = table.iter().find(|(known, _)| *known == name) {
        return Ok(*value);
    }
    let names: Vec<&str> = table.iter().map(|(known, _)| *known).collect();
    Err(PyValueError::new_err(format!("'{name}' is not {refusal}: use {}", listed(&names))))
}

/// Names written as a list in a sentence: commas, and "or" before the last.
pub(super) fn listed(names: &[&str]) -> String {
    match names.split_last() {
        Some((last, [])) => (*last).to_owned(),
        Some((last, rest)) => format!("{} or {last}", rest.join(", ")),
        None => String::new(),
    }
}

/// The properties of a style that say how the lines of a whole text are
/// set, which a span of it does not state.
#[derive(Default)]
pub(super) struct Whole {
    pub(super) no_line_start: String,
    pub(super) no_line_end: String,
    pub(super) hanging_punctuation: HangingPunctuation,
    pub(super) line_margin: (f32, f32),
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
pub(super) fn read_style(style: &Bound<'_, PyDict>, mut whole: Option<&mut Whole>) -> PyResult<Partial> {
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
