//! The style of a text and of a span of it, read from the dictionary Python
//! hands over.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use pyo3::types::PyDict;
use sigil_core::Color;
use sigil_text::{
    FontSmooth, FontStyle, FontSynthesis, FontVariantCaps, FontVariantEastAsian, FontVariantEmoji, FontVariantLigatures,
    FontVariantNumeric, FontVariantPosition, HangingPunctuation, Kerning, LineBreak, LineHeight, OpticalSizing, Partial,
    SpacingTrim, TextCombineUpright, TextDecorationLine, TextDecorationSkipInk, TextDecorationStyle,
    TextDecorationThickness, TextOrientation, TextTransform, TextUnderlineOffset, TextUnderlinePosition, VerticalAlign,
};

use crate::convert::color;

/// The properties a text style holds, in the order a refusal lists them.
pub(super) const STYLE: [&str; 39] = [
    "font_family", "font_size", "font_weight", "font_style", "font_synthesis", "font_stretch", "horizontal_scale",
    "line_height", "letter_spacing", "word_spacing", "font_variation_settings", "font_optical_sizing", "font_kerning",
    "font_feature_settings", "font_variant_position", "font_variant_caps", "font_variant_numeric",
    "font_variant_ligatures", "font_variant_east_asian", "font_variant_emoji", "text_transform", "text_spacing_trim",
    "lang", "line_break", "text_orientation", "text_combine_upright", "font_smooth", "color", "text_decoration_line",
    "text_decoration_style", "text_decoration_color", "text_decoration_thickness", "text_underline_offset",
    "text_underline_position", "text_decoration_skip_ink", "no_line_start", "no_line_end", "hanging_punctuation",
    "line_margin",
];

/// The properties a span of a text holds beside those of [`STYLE`], which say
/// how it stands against the text it is in.
pub(super) const SPAN_STYLE: [&str; 1] = ["vertical_align"];

/// Where a box or a span stands against the line it is in, each by its CSS name.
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

/// Which way a line drawn with the letters is drawn, each by its CSS name.
pub(super) const DECORATION_STYLES: [(&str, TextDecorationStyle); 5] = [
    ("solid", TextDecorationStyle::Solid),
    ("double", TextDecorationStyle::Double),
    ("dotted", TextDecorationStyle::Dotted),
    ("dashed", TextDecorationStyle::Dashed),
    ("wavy", TextDecorationStyle::Wavy),
];

/// Whether a line is broken for the letters that reach into it, each by its CSS name.
const SKIP_INKS: [(&str, TextDecorationSkipInk); 3] = [
    ("auto", TextDecorationSkipInk::Auto),
    ("none", TextDecorationSkipInk::None),
    ("all", TextDecorationSkipInk::All),
];

/// Which of a face's forms above and below the line are set, each by its CSS name.
const VARIANT_POSITIONS: [(&str, FontVariantPosition); 3] = [
    ("normal", FontVariantPosition::Normal),
    ("sub", FontVariantPosition::Sub),
    ("super", FontVariantPosition::Super),
];

/// Which of a face's capitals are set, each by its CSS name.
const VARIANT_CAPS: [(&str, FontVariantCaps); 7] = [
    ("normal", FontVariantCaps::Normal),
    ("small-caps", FontVariantCaps::SmallCaps),
    ("all-small-caps", FontVariantCaps::AllSmallCaps),
    ("petite-caps", FontVariantCaps::PetiteCaps),
    ("all-petite-caps", FontVariantCaps::AllPetiteCaps),
    ("unicase", FontVariantCaps::Unicase),
    ("titling-caps", FontVariantCaps::TitlingCaps),
];

/// Whether a character is drawn as text or as an emoji, each by its CSS name.
const VARIANT_EMOJIS: [(&str, FontVariantEmoji); 4] = [
    ("normal", FontVariantEmoji::Normal),
    ("text", FontVariantEmoji::Text),
    ("emoji", FontVariantEmoji::Emoji),
    ("unicode", FontVariantEmoji::Unicode),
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

/// The value `parse` reads of the text `value`, or a refusal saying that it
/// is `refusal` and what `takes`.
fn worded<T>(value: &Bound<'_, PyAny>, parse: fn(&str) -> Option<T>, refusal: &str, takes: &str) -> PyResult<T> {
    let written: String = value.extract()?;
    parse(&written).ok_or_else(|| PyValueError::new_err(format!("'{written}' is not {refusal}: use {takes}")))
}

/// A length in the layout's units, a percentage such as `"8%"`, or a word that
/// `named` has.
enum Reach<T> {
    Length(f32),
    Percentage(f32),
    Named(T),
}

/// How far `name` says a text's line or a span of it reaches, or a refusal
/// saying that it is not `refusal`.
fn reach<T: Copy>(name: &str, value: &Bound<'_, PyAny>, table: &[(&str, T)], refusal: &str) -> PyResult<Reach<T>> {
    let read = match value.extract::<f32>() {
        Ok(length) => Reach::Length(length),
        Err(_) => {
            let written: String = value.extract()?;
            match written.trim().strip_suffix('%').and_then(|share| share.parse().ok()) {
                Some(share) => Reach::Percentage(share),
                None => Reach::Named(named(table, &written, refusal)?),
            }
        }
    };
    match read {
        Reach::Length(amount) | Reach::Percentage(amount) if !amount.is_finite() => {
            Err(PyValueError::new_err(format!("'{name}' takes a finite distance, not {}", value.str()?)))
        }
        read => Ok(read),
    }
}

/// Where a box or a span stands against the line it is in: a CSS name, how far
/// above the baseline, or that as a percentage of the height of its line.
pub(super) fn vertical_align(value: &Bound<'_, PyAny>, refusal: &str) -> PyResult<VerticalAlign> {
    Ok(match reach("vertical_align", value, &VERTICAL_ALIGNS, refusal)? {
        Reach::Length(distance) => VerticalAlign::Raised(distance),
        Reach::Percentage(share) => VerticalAlign::Percentage(share),
        Reach::Named(align) => align,
    })
}

/// How thick the lines drawn with the letters are.
fn thickness(value: &Bound<'_, PyAny>) -> PyResult<TextDecorationThickness> {
    let names = [("auto", ()), ("from-font", ())];
    match reach("text_decoration_thickness", value, &names, "a thickness of the lines drawn with a text")? {
        Reach::Length(amount) | Reach::Percentage(amount) if amount < 0.0 => Err(PyValueError::new_err(format!(
            "'text_decoration_thickness' takes a thickness of 0 or more, not {}",
            value.str()?
        ))),
        Reach::Length(units) => Ok(TextDecorationThickness::Length(units)),
        Reach::Percentage(share) => Ok(TextDecorationThickness::Percentage(share)),
        Reach::Named(()) => Ok(TextDecorationThickness::Auto),
    }
}

/// The colour of the lines drawn with the letters, or `None` for that of the letters.
fn decoration_color(value: &Bound<'_, PyAny>) -> PyResult<Option<Color>> {
    if value.extract::<PyBackedStr>().is_ok_and(|written| written.trim().eq_ignore_ascii_case("currentcolor")) {
        return Ok(None);
    }
    color(value).map(Some)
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
                partial.font_style = Some(worded(
                    &value,
                    FontStyle::parse,
                    "a 'font_style'",
                    "normal, italic, oblique, or oblique and an angle from -90deg to 90deg, such as 'oblique 20deg'",
                )?);
            }
            "font_synthesis" => {
                partial.font_synthesis = Some(worded(
                    &value,
                    FontSynthesis::parse,
                    "what may be made up of a face that a family lacks",
                    "none, weight, style, or 'weight style' for both; small capitals and raised figures are never made up",
                )?);
            }
            "font_stretch" => partial.stretch = Some(value.extract()?),
            "horizontal_scale" => {
                let scale: f32 = value.extract()?;
                if !(scale >= 0.0 && scale.is_finite()) {
                    return Err(PyValueError::new_err(format!(
                        "'horizontal_scale' takes a finite number of 0 or more, not {}",
                        value.str()?
                    )));
                }
                partial.horizontal_scale = Some(scale);
            }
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
            "font_variant_position" => {
                let name: String = value.extract()?;
                partial.font_variant_position = Some(named(&VARIANT_POSITIONS, &name, "a 'font_variant_position'")?);
            }
            "font_variant_caps" => {
                let name: String = value.extract()?;
                partial.font_variant_caps = Some(named(&VARIANT_CAPS, &name, "a 'font_variant_caps'")?);
            }
            "font_variant_numeric" => {
                partial.font_variant_numeric = Some(worded(
                    &value,
                    FontVariantNumeric::parse,
                    "a 'font_variant_numeric'",
                    "normal, or one of lining-nums and oldstyle-nums, one of proportional-nums and tabular-nums, one of \
                     diagonal-fractions and stacked-fractions, ordinal and slashed-zero, any of them together",
                )?);
            }
            "font_variant_ligatures" => {
                partial.font_variant_ligatures = Some(worded(
                    &value,
                    FontVariantLigatures::parse,
                    "a 'font_variant_ligatures'",
                    "normal, none, or any of common-ligatures, discretionary-ligatures, historical-ligatures and \
                     contextual, each with 'no-' before it to be without them",
                )?);
            }
            "font_variant_east_asian" => {
                partial.font_variant_east_asian = Some(worded(
                    &value,
                    FontVariantEastAsian::parse,
                    "a 'font_variant_east_asian'",
                    "normal, or one of jis78, jis83, jis90, jis04, simplified and traditional, one of full-width and \
                     proportional-width, and ruby, any of them together",
                )?);
            }
            "font_variant_emoji" => {
                let name: String = value.extract()?;
                partial.font_variant_emoji = Some(named(&VARIANT_EMOJIS, &name, "a 'font_variant_emoji'")?);
            }
            "text_transform" => {
                partial.text_transform = Some(worded(
                    &value,
                    TextTransform::parse,
                    "a 'text_transform'",
                    "none, or one of capitalize, uppercase and lowercase, full-width and full-size-kana, any of them \
                     together",
                )?);
            }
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
            "text_decoration_line" => {
                partial.text_decoration_line = Some(worded(
                    &value,
                    TextDecorationLine::parse,
                    "a 'text_decoration_line'",
                    "none, or any of underline, overline and line-through, each once, such as 'underline overline'",
                )?);
            }
            "text_decoration_style" => {
                let name: String = value.extract()?;
                partial.text_decoration_style = Some(named(&DECORATION_STYLES, &name, "a 'text_decoration_style'")?);
            }
            "text_decoration_color" => partial.text_decoration_color = Some(decoration_color(&value)?),
            "text_decoration_thickness" => partial.text_decoration_thickness = Some(thickness(&value)?),
            "text_underline_offset" => {
                let read = reach("text_underline_offset", &value, &[("auto", ())], "how far an underline is moved")?;
                partial.text_underline_offset = Some(match read {
                    Reach::Length(units) => TextUnderlineOffset::Length(units),
                    Reach::Percentage(share) => TextUnderlineOffset::Percentage(share),
                    Reach::Named(()) => TextUnderlineOffset::Auto,
                });
            }
            "text_underline_position" => {
                partial.text_underline_position = Some(worded(
                    &value,
                    TextUnderlinePosition::parse,
                    "a 'text_underline_position'",
                    "auto, or one of from-font and under, one of left and right, or one of each, such as 'under left'",
                )?);
            }
            "text_decoration_skip_ink" => {
                let name: String = value.extract()?;
                partial.text_decoration_skip_ink = Some(named(&SKIP_INKS, &name, "a 'text_decoration_skip_ink'")?);
            }
            "vertical_align" => match &whole {
                None => partial.vertical_align = Some(vertical_align(&value, "a way a span stands in its line")?),
                Some(_) => {
                    return Err(PyValueError::new_err(
                        "'vertical_align' is of a span and the text it is in: a whole text does not state it",
                    ));
                }
            },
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
