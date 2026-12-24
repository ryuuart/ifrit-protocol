//! The style of a text and of a span of it, read from the dictionary Python
//! hands over.

use std::collections::BTreeMap;

use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use pyo3::types::{PyDict, PyString};
use sigil_core::Color;
use sigil_text::{
    CharacterClass, Direction, FontSmooth, FontStyle, FontSynthesis, FontVariantCaps, FontVariantEastAsian, FontVariantEmoji,
    FontVariantLigatures, FontVariantNumeric, FontVariantPosition, HangingMarks, HangingPunctuation, HyphenateCharacter,
    HyphenateLimitChars, HyphenateLimitZone, InitialLetter, InitialLetterWrap, JustificationLimits, Kerning,
    LineBreak, LineHeight, Mojikumi, OpticalSizing, OverflowWrap, Partial, RubyAlign, RubyOverhang, RubyPosition, SpacingTrim, Style,
    TabAlign, TabSize, TabStop, TextAutospace, TextCombineUpright, TextDecorationLine, TextDecorationSkipInk, TextDecorationStyle,
    TextDecorationThickness, TextEmphasisPosition, TextEmphasisStyle, TextIndent, TextOrientation, TextTransform,
    TextUnderlineOffset, TextUnderlinePosition, TextWrapMode, VerticalAlign, WhiteSpaceCollapse, WordBreak,
};

use crate::convert::color;

/// The properties a text style holds, in the order a refusal lists them.
pub(super) const STYLE: [&str; 65] = [
    "font_family", "font_size", "font_weight", "font_style", "font_synthesis", "font_stretch", "horizontal_scale",
    "line_height", "letter_spacing", "word_spacing", "font_variation_settings", "font_optical_sizing", "font_kerning",
    "font_feature_settings", "font_variant_position", "font_variant_caps", "font_variant_numeric",
    "font_variant_ligatures", "font_variant_east_asian", "font_variant_emoji", "text_transform", "text_spacing_trim",
    "text_autospace", "text_autospace_size", "mojikumi",
    "lang", "line_break", "text_orientation", "text_combine_upright", "font_smooth", "color", "text_decoration_line",
    "text_decoration_style", "text_decoration_color", "text_decoration_thickness", "text_underline_offset",
    "text_underline_position", "text_decoration_skip_ink", "ruby_position", "ruby_align", "ruby_overhang",
    "text_emphasis_style", "text_emphasis_color", "text_emphasis_position", "initial_letter_wrap",
    "no_line_start", "no_line_end", "hanging_punctuation", "hanging_marks",
    "line_margin", "word_break", "overflow_wrap", "text_wrap_mode", "white_space_collapse", "tab_size",
    "hyphenate_character", "hyphenate_limit_chars", "hyphenate_limit_lines", "hyphenate_limit_zone", "direction",
    "text_indent", "last_line_indent", "tab_stops", "line_height_step", "justification_limits",
];

/// The properties a span of a text holds beside those of [`STYLE`], which say
/// how it stands against the text it is in.
pub(super) const SPAN_STYLE: [&str; 2] = ["vertical_align", "initial_letter"];

/// The properties the annotation of a ruby does not hold beside those of
/// [`SPAN_STYLE`] and of the lines of a whole text: nothing stands beside it,
/// and it is one line whatever white space is in it.
pub(super) const BESIDE: [&str; 6] = [
    "text_emphasis_style", "text_emphasis_color", "text_emphasis_position", "initial_letter_wrap",
    "white_space_collapse", "text_wrap_mode",
];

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

/// Which side of its base an annotation is on, each by its CSS name.
const RUBY_POSITIONS: [(&str, RubyPosition); 3] =
    [("alternate", RubyPosition::Alternate), ("over", RubyPosition::Over), ("under", RubyPosition::Under)];

/// How a base and its annotation stand in the room of the wider, each by its CSS name.
const RUBY_ALIGNS: [(&str, RubyAlign); 4] = [
    ("space-around", RubyAlign::SpaceAround),
    ("space-between", RubyAlign::SpaceBetween),
    ("center", RubyAlign::Center),
    ("start", RubyAlign::Start),
];

/// What an annotation wider than its base stands over, each by its CSS name.
const RUBY_OVERHANGS: [(&str, RubyOverhang); 3] =
    [("auto", RubyOverhang::Auto), ("spaces", RubyOverhang::Spaces), ("none", RubyOverhang::None)];

/// Which lines beside an initial go by the shape of its letter, each by its CSS name.
const INITIAL_LETTER_WRAPS: [(&str, InitialLetterWrap); 3] =
    [("none", InitialLetterWrap::None), ("first", InitialLetterWrap::First), ("all", InitialLetterWrap::All)];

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

/// How strictly the rules of line breaking are kept, each by its CSS name.
const LINE_BREAKS: [(&str, LineBreak); 5] = [
    ("auto", LineBreak::Auto),
    ("loose", LineBreak::Loose),
    ("normal", LineBreak::Normal),
    ("strict", LineBreak::Strict),
    ("anywhere", LineBreak::Anywhere),
];

/// Where a word may be broken, each by its CSS name.
const WORD_BREAKS: [(&str, WordBreak); 3] =
    [("normal", WordBreak::Normal), ("break-all", WordBreak::BreakAll), ("keep-all", WordBreak::KeepAll)];

/// Whether a word too long for its line is broken, each by its CSS name.
const OVERFLOW_WRAPS: [(&str, OverflowWrap); 3] = [
    ("normal", OverflowWrap::Normal),
    ("break-word", OverflowWrap::BreakWord),
    ("anywhere", OverflowWrap::Anywhere),
];

/// Whether lines break to fit their room, each by its CSS name.
pub(super) const TEXT_WRAP_MODES: [(&str, TextWrapMode); 2] = [("wrap", TextWrapMode::Wrap), ("nowrap", TextWrapMode::Nowrap)];

/// What is left of the white space a text is written with, each by its CSS name.
pub(super) const WHITE_SPACE_COLLAPSES: [(&str, WhiteSpaceCollapse); 4] = [
    ("collapse", WhiteSpaceCollapse::Collapse),
    ("preserve", WhiteSpaceCollapse::Preserve),
    ("preserve-breaks", WhiteSpaceCollapse::PreserveBreaks),
    ("break-spaces", WhiteSpaceCollapse::BreakSpaces),
];

/// Which way a text reads, each by its CSS name.
const DIRECTIONS: [(&str, Direction); 2] = [("ltr", Direction::Ltr), ("rtl", Direction::Rtl)];

/// How the characters of a column stand, each by its CSS name.
const TEXT_ORIENTATIONS: [(&str, TextOrientation); 3] = [
    ("mixed", TextOrientation::Mixed),
    ("upright", TextOrientation::Upright),
    ("sideways", TextOrientation::Sideways),
];

/// Whether the edges of letters are smoothed, each by its CSS name.
const FONT_SMOOTHS: [(&str, FontSmooth); 2] = [("auto", FontSmooth::Auto), ("never", FontSmooth::Never)];

/// The numbers a style has that states none of them, by the names Python gives them.
pub(super) fn unstated() -> BTreeMap<&'static str, f32> {
    let style = Style::default();
    let mut numbers = BTreeMap::from([
        ("font_weight", style.weight),
        ("font_stretch", style.stretch),
        ("horizontal_scale", style.horizontal_scale),
        ("letter_spacing", style.letter_spacing),
        ("word_spacing", style.word_spacing),
        ("text_autospace_size", style.text_autospace_size),
    ]);
    if let TabSize::Spaces(spaces) = style.tab_size {
        numbers.insert("tab_size", spaces);
    }
    numbers
}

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
    pub(super) hanging_marks: HangingMarks,
    pub(super) mojikumi: Mojikumi,
    pub(super) line_margin: (f32, f32),
    pub(super) hyphenate_limit_lines: Option<usize>,
    pub(super) hyphenate_limit_zone: HyphenateLimitZone,
    pub(super) direction: Option<Direction>,
    pub(super) text_indent: TextIndent,
    pub(super) last_line_indent: f32,
    pub(super) tab_stops: Vec<TabStop>,
    pub(super) line_height_step: f32,
    pub(super) justification_limits: Option<JustificationLimits>,
}

/// The names of what a [`Whole`] holds.
pub(super) const WHOLE: [&str; 14] = [
    "no_line_start", "no_line_end", "hanging_punctuation", "hanging_marks", "mojikumi", "line_margin", "hyphenate_limit_lines", "hyphenate_limit_zone",
    "direction", "text_indent", "last_line_indent", "tab_stops", "line_height_step", "justification_limits",
];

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
            "hanging_marks" => {
                let marks: Vec<(char, f32, f32)> = value.extract()?;
                if let Some((mark, ..)) = marks.iter().find(|(_, before, after)| !(before.abs() <= 1.0 && after.abs() <= 1.0)) {
                    return Err(PyValueError::new_err(format!(
                        "'hanging_marks' takes how much of the width of '{mark}' stands past an edge, from -1 to 1"
                    )));
                }
                self.hanging_marks = HangingMarks::new(marks);
            }
            "mojikumi" => {
                let pairs: Vec<(PyBackedStr, PyBackedStr, f32)> = value.extract()?;
                if pairs.iter().any(|(.., room)| !room.is_finite()) {
                    return Err(PyValueError::new_err("'mojikumi' takes a finite room between two characters"));
                }
                let kind = |written: &str| {
                    CharacterClass::parse(written).ok_or_else(|| {
                        PyValueError::new_err(format!(
                            "'{written}' is not a kind of character 'mojikumi' has: use ideographs, letters, digits, opening, \
                             closing or middle, or the characters themselves, such as '\u{3001}\u{3002}', two Latin letters \
                             each in a pair of its own"
                        ))
                    })
                };
                let pairs = pairs.iter().map(|(one, other, room)| Ok((kind(one)?, kind(other)?, *room)));
                self.mojikumi = Mojikumi::new(pairs.collect::<PyResult<Vec<_>>>()?);
            }
            "hyphenate_limit_lines" => {
                self.hyphenate_limit_lines = match value.cast::<PyString>() {
                    Ok(word) if word == "no-limit" => None,
                    _ => Some(value.extract().map_err(|_| {
                        PyValueError::new_err(format!(
                            "'{value}' is not how many lines on end may break a word: use a whole number of 0 or more, or \
                             'no-limit'"
                        ))
                    })?),
                }
            }
            "hyphenate_limit_zone" => {
                self.hyphenate_limit_zone = worded(
                    value,
                    HyphenateLimitZone::parse,
                    "how much of a line may be left empty before a word is broken",
                    "a length of 0 or more, or a percentage of the line, such as '8%'",
                )?;
            }
            "direction" => {
                let name: String = value.extract()?;
                self.direction = Some(named(&DIRECTIONS, &name, "a way a text reads")?);
            }
            "text_indent" => {
                self.text_indent = worded(
                    value,
                    TextIndent::parse,
                    "a 'text_indent'",
                    "a length, and beside it hanging, each-line or both, such as '24px hanging'",
                )?;
            }
            "last_line_indent" => self.last_line_indent = finite(name, value, f32::NEG_INFINITY)?,
            "tab_stops" => self.tab_stops = tab_stops(value)?,
            "line_height_step" => self.line_height_step = finite(name, value, 0.0)?,
            "justification_limits" => self.justification_limits = Some(justification_limits(value)?),
            _ => {}
        }
        Ok(())
    }
}

/// The number `name` was given, or a refusal of what is no number, is not finite or is below `least`.
fn finite(name: &str, value: &Bound<'_, PyAny>, least: f32) -> PyResult<f32> {
    let of = if least.is_finite() { format!(" of {least} or more") } else { String::new() };
    let refusal = || format!("'{name}' takes a finite number{of}, not {value}");
    let number: f32 = value.extract().map_err(|_| PyTypeError::new_err(refusal()))?;
    if number.is_finite() && number >= least { Ok(number) } else { Err(PyValueError::new_err(refusal())) }
}

/// The places a tab goes on to, each where it is, what of the text stands there and what fills the gap.
fn tab_stops(value: &Bound<'_, PyAny>) -> PyResult<Vec<TabStop>> {
    let stops: Vec<(f32, String, String)> = value.extract()?;
    let read = stops.into_iter().map(|(position, align, leader)| {
        if !position.is_finite() {
            return Err(PyValueError::new_err(format!("a tab stop is at a finite distance, not {position}")));
        }
        let align = TabAlign::parse(&align).ok_or_else(|| {
            PyValueError::new_err(format!(
                "'{align}' is not what of a text stands at a tab stop: use left, center, right, or decimal, which may have \
                 its mark beside it, as in 'decimal ,'"
            ))
        })?;
        Ok(TabStop { position, align, leader })
    });
    read.collect()
}

/// How far a justified line may go with each of what gives, from a dictionary of the least and the most of each.
fn justification_limits(value: &Bound<'_, PyAny>) -> PyResult<JustificationLimits> {
    let mut limits = JustificationLimits::default();
    for (name, bounds) in value.cast::<PyDict>()?.iter() {
        let name: String = name.extract()?;
        let held = match name.as_str() {
            "word_spacing" => &mut limits.word_spacing,
            "letter_spacing" => &mut limits.letter_spacing,
            "horizontal_scale" => &mut limits.horizontal_scale,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not what gives in a justified line: use word_spacing, letter_spacing or horizontal_scale"
                )));
            }
        };
        *held = bounds
            .extract()
            .map_err(|_| PyTypeError::new_err(format!("the {name} of justification limits is a least and a most, not {bounds}")))?;
    }
    limits.checked().map_err(PyValueError::new_err)
}

/// How far apart the stops of a tab are: a number of spaces, or a length such as `"32px"`.
fn tab_size(value: &Bound<'_, PyAny>) -> PyResult<TabSize> {
    let size = match value.extract::<f32>() {
        Ok(spaces) => Some(TabSize::Spaces(spaces)),
        Err(_) => value.extract::<String>()?.strip_suffix("px").and_then(|units| units.parse().ok()).map(TabSize::Length),
    };
    match size {
        Some(size @ (TabSize::Spaces(amount) | TabSize::Length(amount))) if amount >= 0.0 && amount.is_finite() => Ok(size),
        _ => Err(PyValueError::new_err(format!(
            "'{value}' is not a 'tab_size': use a number of spaces of 0 or more, or a length such as '32px'"
        ))),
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
/// is `refusal` and what `takes`. A number is read as text that says it.
fn worded<T>(value: &Bound<'_, PyAny>, parse: fn(&str) -> Option<T>, refusal: &str, takes: &str) -> PyResult<T> {
    let written = value.extract().or_else(|problem| value.extract::<f32>().map(|number| number.to_string()).map_err(|_| problem))?;
    let written: String = written;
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

/// The colour of the lines or the marks drawn with the letters, or `None` for that of the letters.
fn color_beside(value: &Bound<'_, PyAny>) -> PyResult<Option<Color>> {
    if value.extract::<PyBackedStr>().is_ok_and(|written| written.trim().eq_ignore_ascii_case("currentcolor")) {
        return Ok(None);
    }
    color(value).map(Some)
}

/// What a style is of, which is what says the properties it may hold.
pub(super) enum Of<'a> {
    /// A whole text, with where the properties of its lines are read into.
    Text(&'a mut Whole),
    Span,
    /// The annotation of a ruby.
    Annotation,
}

impl Of<'_> {
    /// Why `name`, a property a style may hold, is none of what this is, if it is none.
    fn refuses(&self, name: &str) -> Option<String> {
        match self {
            Self::Text(_) if name == "vertical_align" => {
                Some("'vertical_align' is of a span and the text it is in: a whole text does not state it".into())
            }
            Self::Text(_) if name == "initial_letter" => Some(
                "'initial_letter' is of a span that starts a text or a paragraph of it: a whole text does not state it".into(),
            ),
            Self::Span if WHOLE.contains(&name) => {
                Some(format!("'{name}' is of a whole text and its lines: a span of the text does not state it"))
            }
            Self::Annotation if [&WHOLE[..], &SPAN_STYLE, &BESIDE].iter().any(|names| names.contains(&name)) => Some(format!(
                "'{name}' is not of the annotation of a ruby, which is one line by itself with nothing beside it"
            )),
            _ => None,
        }
    }
}

/// The properties a style dictionary may hold, as a partial style, with
/// those of the lines of a whole text read into what `of` has for them.
pub(super) fn read_style(style: &Bound<'_, PyDict>, mut of: Of<'_>) -> PyResult<Partial> {
    let mut partial = Partial::default();
    for (key, value) in style.iter() {
        let key: String = key.extract()?;
        if let Some(refusal) = of.refuses(&key) {
            return Err(PyValueError::new_err(refusal));
        }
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
            "horizontal_scale" => partial.horizontal_scale = Some(finite("horizontal_scale", &value, 0.0)?),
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
                partial.text_spacing_trim = Some(worded(
                    &value,
                    SpacingTrim::parse,
                    "a 'text_spacing_trim'",
                    "normal, space-all, trim-both or trim-all, or one of space-start, space-first and trim-start, one of \
                     space-adjacent and trim-adjacent, and one of space-end, allow-end and trim-end, any of them together",
                )?);
            }
            "text_autospace" => {
                partial.text_autospace = Some(worded(
                    &value,
                    TextAutospace::parse,
                    "a 'text_autospace'",
                    "normal, no-autospace, or ideograph-alpha, ideograph-numeric or both; no room is made round French \
                     punctuation, and no space that is typed is replaced",
                )?);
            }
            "text_autospace_size" => partial.text_autospace_size = Some(finite("text_autospace_size", &value, 0.0)?),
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
            "word_break" => {
                let name: String = value.extract()?;
                partial.word_break = Some(named(&WORD_BREAKS, &name, "a 'word_break'")?);
            }
            "overflow_wrap" => {
                let name: String = value.extract()?;
                partial.overflow_wrap = Some(named(&OVERFLOW_WRAPS, &name, "an 'overflow_wrap'")?);
            }
            "text_wrap_mode" => {
                let name: String = value.extract()?;
                partial.text_wrap_mode = Some(named(&TEXT_WRAP_MODES, &name, "a 'text_wrap_mode'")?);
            }
            "white_space_collapse" => {
                let name: String = value.extract()?;
                partial.white_space_collapse = Some(named(&WHITE_SPACE_COLLAPSES, &name, "a 'white_space_collapse'")?);
            }
            "tab_size" => partial.tab_size = Some(tab_size(&value)?),
            "hyphenate_character" => {
                let written: String = value.extract()?;
                partial.hyphenate_character = Some(match written.as_str() {
                    "auto" => HyphenateCharacter::Auto,
                    _ => HyphenateCharacter::Text(written),
                });
            }
            "hyphenate_limit_chars" => {
                partial.hyphenate_limit_chars = Some(worded(
                    &value,
                    HyphenateLimitChars::parse,
                    "how many characters a word that is broken has",
                    "one to three whole numbers, for the word, before the hyphen and after it, or auto for any of them, \
                     such as '6 3 2'",
                )?);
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
            "text_decoration_color" => partial.text_decoration_color = Some(color_beside(&value)?),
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
            "ruby_position" => {
                let name: String = value.extract()?;
                partial.ruby_position = Some(named(&RUBY_POSITIONS, &name, "a 'ruby_position'")?);
            }
            "ruby_align" => {
                let name: String = value.extract()?;
                partial.ruby_align = Some(named(&RUBY_ALIGNS, &name, "a 'ruby_align'")?);
            }
            "ruby_overhang" => {
                let name: String = value.extract()?;
                partial.ruby_overhang = Some(named(&RUBY_OVERHANGS, &name, "a 'ruby_overhang'")?);
            }
            "text_emphasis_style" => {
                partial.text_emphasis_style = Some(worded(
                    &value,
                    TextEmphasisStyle::parse,
                    "a 'text_emphasis_style'",
                    "none, or one of dot, circle, double-circle, triangle and sesame, with filled or open beside it or \
                     alone, or a character of your own in quotes, such as '\"x\"'",
                )?);
            }
            "text_emphasis_color" => partial.text_emphasis_color = Some(color_beside(&value)?),
            "text_emphasis_position" => {
                partial.text_emphasis_position = Some(worded(
                    &value,
                    TextEmphasisPosition::parse,
                    "a 'text_emphasis_position'",
                    "over or under, and beside it right or left, which is where the marks of a column are, such as \
                     'under left'",
                )?);
            }
            "initial_letter_wrap" => {
                let name: String = value.extract()?;
                partial.initial_letter_wrap = Some(named(&INITIAL_LETTER_WRAPS, &name, "an 'initial_letter_wrap'")?);
            }
            "initial_letter" => {
                partial.initial_letter = worded(
                    &value,
                    |written| if written.trim() == "normal" { Some(None) } else { InitialLetter::parse(written).map(Some) },
                    "an 'initial_letter'",
                    "normal, or how many lines tall it is, 1 or more, and beside it the line it stands on, drop or raise, \
                     such as 3, '3 2' or '3 raise'",
                )?;
            }
            "vertical_align" => partial.vertical_align = Some(vertical_align(&value, "a way a span stands in its line")?),
            name if WHOLE.contains(&name) => {
                if let Of::Text(whole) = &mut of {
                    whole.read(name, &value)?;
                }
            }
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
