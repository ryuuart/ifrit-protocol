//! What a paragraph is before it is set: its text, the style it is set
//! in and the spans styled apart from it, how its lines are broken and
//! aligned, and how that is handed to Parley to shape.

use std::borrow::Cow;
use std::ops::Range;

use parley::{
    Alignment, AlignmentOptions, FontContext, FontFamily, FontWeight,
    FontWidth, Language, LayoutContext, StyleProperty,
};
use sigil_core::Color;

use crate::{Kinsoku, Mojikumi};
use crate::adjust::{Adjustments, Due};
use crate::narrowing::drawable;
use crate::shaped::Hand;
use crate::standing::JOINER;
use crate::{
    Block, Direction, FontSmooth, FontStyle, FontSynthesis, FontVariantCaps, FontVariantEastAsian, FontVariantEmoji,
    FontVariantLigatures, FontVariantNumeric, FontVariantPosition, Fonts, HangingMarks, HangingPunctuation, HyphenateCharacter, HyphenateLimitChars, HyphenateLimitZone, InitialLetter, InitialLetterWrap, InlineBox, JustificationLimits, Layout,
    OverflowWrap, Ruby, RubyAlign, RubyOverhang, RubyPosition, SpacingTrim, TabSize, TabStop, TextAutospace, TextBoxEdge, TextBoxTrim,
    TextCombineUpright, TextDecorationLine, TextDecorationSkipInk, TextDecorationStyle,
    TextDecorationThickness, TextEmphasisPosition, TextEmphasisStyle, TextIndent, TextJustify, TextOrientation, TextUnderlineOffset, TextUnderlinePosition,
    TextTransform, TextWrapMode, VerticalAlign, WhiteSpaceCollapse, WordBreak, Wrap, WritingMode, OBJECT, direction, inline,
    unicode,
};

/// Whether a face drawn for several sizes is set in the drawing for the
/// size of the type. The names are those of the CSS `font-optical-sizing`
/// property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum OpticalSizing {
    /// The face's optical size is the size of the type, unless the
    /// variations set the axis `opsz` themselves.
    #[default]
    Auto,
    /// The face is set at the optical size it has by itself.
    None,
}

/// How the room between two letters is adjusted. `Auto`, `Normal` and
/// `None` are the values of the CSS `font-kerning` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Kerning {
    /// By the face's own table of pairs, but for characters that stand in a
    /// column.
    #[default]
    Auto,
    /// By the face's own tables of pairs, across and down a column.
    Normal,
    /// Not at all: every letter keeps its own advance.
    None,
    /// By the outlines of the letters: each pair in a word stands as far
    /// apart as two of the face's own `n` do. The face's table and its
    /// optional ligatures are off.
    Optical,
}

/// How strictly the rules of where a line may break are kept. The names
/// are those of the CSS `line-break` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum LineBreak {
    /// The strictest rules.
    #[default]
    Auto,
    /// The fewest rules, for short lines such as a newspaper's.
    Loose,
    /// The most common rules: a small kana may start a line.
    Normal,
    /// The strictest rules: a small kana may not start a line.
    Strict,
    /// A line may break between any two characters, punctuation too.
    Anywhere,
}

impl LineBreak {
    fn property<'a>(self) -> StyleProperty<'a, Ink> {
        StyleProperty::LineBreak(match self {
            Self::Auto | Self::Strict => parley::LineBreak::Strict,
            Self::Loose => parley::LineBreak::Loose,
            Self::Normal => parley::LineBreak::Normal,
            Self::Anywhere => parley::LineBreak::Anywhere,
        })
    }
}

/// The distance between baselines. What it leaves over what the face
/// takes is half above the letters and half below.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub enum LineHeight {
    /// The face's own ascent, descent and line gap.
    #[default]
    Normal,
    /// This many times the size of the type.
    Multiple(f32),
    /// This long, in the layout's units, whatever the size of the type.
    Length(f32),
}

impl LineHeight {
    /// The value CSS writes as `text`: `normal`, a number of times the size of
    /// the type, or a length in the layout's units with `px` after it, neither
    /// below zero. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        if text == "normal" {
            return Some(Self::Normal);
        }
        let amount = units(text).filter(|amount| *amount >= 0.0)?;
        Some(if text.ends_with("px") { Self::Length(amount) } else { Self::Multiple(amount) })
    }
}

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
    pub font_style: FontStyle,
    /// What is made up where the family has no face for the weight or the
    /// `font_style` asked for.
    pub font_synthesis: FontSynthesis,
    /// The width of the face as a ratio of normal, for families that carry
    /// condensed or expanded faces.
    pub stretch: f32,
    /// How wide each letter is drawn and advances, as a ratio of what its face
    /// has, which narrows one that has no condensed face. Letter and word
    /// spacing stay as they are stated, and a character that stands in a
    /// column is narrowed across it and advances as far down.
    pub horizontal_scale: f32,
    /// The distance between baselines.
    pub line_height: LineHeight,
    /// Added after every character, in the layout's units.
    pub letter_spacing: f32,
    /// Added after every space, in the layout's units.
    pub word_spacing: f32,
    /// A CSS `font-variation-settings` list, such as `"wght" 520, "opsz" 14`.
    pub variations: String,
    /// Whether the axis `opsz` follows `size` where `variations` leaves it.
    pub font_optical_sizing: OpticalSizing,
    /// How the room between two letters is adjusted. `features` that set
    /// the tag `kern` are heeded over it.
    pub font_kerning: Kerning,
    /// A CSS `font-feature-settings` list, such as `"liga" 0, "tnum"`.
    pub features: String,
    /// Where full-width Chinese and Japanese marks give up their blank
    /// halves. It needs a face with the feature `halt`, or
    /// `vhal` in columns; `features` that set it are heeded over this.
    pub text_spacing_trim: SpacingTrim,
    /// Whether a Han character or a kana is given room beside a letter or a
    /// digit where no space is, and how much, as a ratio of the width of a Han
    /// character. What is between two is as the text that holds both says.
    pub text_autospace: TextAutospace,
    pub text_autospace_size: f32,
    /// Whether the text is set in the forms its face has for an index or an
    /// exponent, which it may not have. They are drawn as high as they stand,
    /// so text set in them is not raised besides. `features` that set the tags
    /// `subs` and `sups` are heeded over this.
    pub font_variant_position: FontVariantPosition,
    /// The forms of its face the text is set in, for those the face has.
    /// `features` that set the same tags are heeded over all four.
    pub font_variant_caps: FontVariantCaps,
    pub font_variant_numeric: FontVariantNumeric,
    pub font_variant_ligatures: FontVariantLigatures,
    pub font_variant_east_asian: FontVariantEastAsian,
    /// How a character is shown that is both text and an emoji.
    pub font_variant_emoji: FontVariantEmoji,
    /// What letters the text is set in: its own, capitals or small ones, and
    /// whether characters are as wide as a Han character. It goes by the rules of
    /// `lang`, and what a layout says of bytes is said of the text as written.
    pub text_transform: TextTransform,
    /// The language the text is in, as a BCP 47 tag such as `ja` or
    /// `zh-Hant`, and empty where it is not known. A face draws a character
    /// as the language does where it knows how, a character the family
    /// lacks is looked for in the language's own faces, and Chinese and
    /// Japanese lines break by their own rules where `line_break` is not
    /// the strictest.
    pub lang: String,
    /// How strictly the rules of where a line may break are kept.
    pub line_break: LineBreak,
    /// Where a line may break within a word.
    pub word_break: WordBreak,
    /// Whether a word that no line has room for is broken.
    pub overflow_wrap: OverflowWrap,
    /// What a line ends in where it breaks a word.
    pub hyphenate_character: HyphenateCharacter,
    /// How long a word must be for a line to break it, and how much of it must
    /// be on either line.
    pub hyphenate_limit_chars: HyphenateLimitChars,
    /// Whether lines are broken for want of room.
    pub text_wrap_mode: TextWrapMode,
    /// What becomes of the white space of the text.
    pub white_space_collapse: WhiteSpaceCollapse,
    /// How far apart the stops are that a tab goes on to.
    pub tab_size: TabSize,
    /// How the characters of a column stand.
    pub text_orientation: TextOrientation,
    /// Which characters of a column are set across it in the room of one.
    pub text_combine_upright: TextCombineUpright,
    /// Whether the edges of the letters are smoothed.
    pub font_smooth: FontSmooth,
    pub color: Color,
    /// The lines drawn under, over and through the text. A span that asks for
    /// one has a line of its own, by the face, the size and the colour the
    /// span is in, whatever is within it, and one the text round the span
    /// asked for runs on through it.
    pub text_decoration_line: TextDecorationLine,
    /// The colour of those lines, and `None` where it is the text's. This, the
    /// style and the thickness are of the lines the same style or span asks
    /// for, and no span takes them from the text it is in.
    pub text_decoration_color: Option<Color>,
    pub text_decoration_style: TextDecorationStyle,
    pub text_decoration_thickness: TextDecorationThickness,
    /// How far a line under the text is from where it is put.
    pub text_underline_offset: TextUnderlineOffset,
    pub text_underline_position: TextUnderlinePosition,
    /// Whether the lines under and over the text are broken for its letters.
    pub text_decoration_skip_ink: TextDecorationSkipInk,
    /// Which side of its base the annotation of a [`Ruby`] is on.
    pub ruby_position: RubyPosition,
    /// How a base stands under an annotation wider than it is, and how an
    /// annotation stands over a wider base.
    pub ruby_align: RubyAlign,
    /// Whether an annotation wider than its base stands over what is beside it.
    pub ruby_overhang: RubyOverhang,
    /// The mark set small beside each character.
    pub text_emphasis_style: TextEmphasisStyle,
    /// The colour of the marks, or `None` for that of the text.
    pub text_emphasis_color: Option<Color>,
    /// Which side of the text they are on.
    pub text_emphasis_position: TextEmphasisPosition,
    /// Whether the lines beside an initial go by the shape of its letter.
    pub initial_letter_wrap: InitialLetterWrap,
}

impl Default for Style {
    fn default() -> Self {
        Self {
            family: "sans-serif".to_owned(),
            size: 16.0,
            weight: 400.0,
            font_style: FontStyle::Normal,
            font_synthesis: FontSynthesis::default(),
            stretch: 1.0,
            horizontal_scale: 1.0,
            line_height: LineHeight::Normal,
            letter_spacing: 0.0,
            word_spacing: 0.0,
            variations: String::new(),
            font_optical_sizing: OpticalSizing::Auto,
            font_kerning: Kerning::Auto,
            features: String::new(),
            text_spacing_trim: SpacingTrim::NORMAL,
            text_autospace: TextAutospace::NORMAL,
            text_autospace_size: 0.125,
            font_variant_position: FontVariantPosition::Normal,
            font_variant_caps: FontVariantCaps::default(),
            font_variant_numeric: FontVariantNumeric::default(),
            font_variant_ligatures: FontVariantLigatures::default(),
            font_variant_east_asian: FontVariantEastAsian::default(),
            font_variant_emoji: FontVariantEmoji::Normal,
            text_transform: TextTransform::NONE,
            lang: String::new(),
            line_break: LineBreak::Auto,
            word_break: WordBreak::Normal,
            overflow_wrap: OverflowWrap::Normal,
            hyphenate_character: HyphenateCharacter::Auto,
            hyphenate_limit_chars: HyphenateLimitChars::default(),
            text_wrap_mode: TextWrapMode::Wrap,
            white_space_collapse: WhiteSpaceCollapse::Preserve,
            tab_size: TabSize::default(),
            text_orientation: TextOrientation::Mixed,
            text_combine_upright: TextCombineUpright::None,
            font_smooth: FontSmooth::Auto,
            color: Color::BLACK,
            text_decoration_line: TextDecorationLine::NONE,
            text_decoration_color: None,
            text_decoration_style: TextDecorationStyle::Solid,
            text_decoration_thickness: TextDecorationThickness::Auto,
            text_underline_offset: TextUnderlineOffset::Auto,
            text_underline_position: TextUnderlinePosition::default(),
            text_decoration_skip_ink: TextDecorationSkipInk::Auto,
            ruby_position: RubyPosition::Alternate,
            ruby_align: RubyAlign::SpaceAround,
            ruby_overhang: RubyOverhang::Auto,
            text_emphasis_style: TextEmphasisStyle::None,
            text_emphasis_color: None,
            text_emphasis_position: TextEmphasisPosition::default(),
            initial_letter_wrap: InitialLetterWrap::None,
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
            font_style,
            font_synthesis,
            stretch,
            horizontal_scale,
            line_height,
            letter_spacing,
            word_spacing,
            variations,
            font_optical_sizing,
            font_kerning,
            features,
            text_spacing_trim,
            text_autospace,
            text_autospace_size,
            font_variant_position,
            font_variant_caps,
            font_variant_numeric,
            font_variant_ligatures,
            font_variant_east_asian,
            font_variant_emoji,
            text_transform,
            lang,
            line_break,
            word_break,
            overflow_wrap,
            hyphenate_character,
            hyphenate_limit_chars,
            text_wrap_mode,
            white_space_collapse,
            tab_size,
            text_orientation,
            text_combine_upright,
            font_smooth,
            color,
            text_decoration_line,
            text_decoration_color,
            text_decoration_style,
            text_decoration_thickness,
            text_underline_offset,
            text_underline_position,
            text_decoration_skip_ink,
            ruby_position,
            ruby_align,
            ruby_overhang,
            text_emphasis_style,
            text_emphasis_color,
            text_emphasis_position,
            initial_letter_wrap
        );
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
    pub font_style: Option<FontStyle>,
    pub font_synthesis: Option<FontSynthesis>,
    pub stretch: Option<f32>,
    pub horizontal_scale: Option<f32>,
    pub line_height: Option<LineHeight>,
    pub letter_spacing: Option<f32>,
    pub word_spacing: Option<f32>,
    pub variations: Option<String>,
    pub font_optical_sizing: Option<OpticalSizing>,
    pub font_kerning: Option<Kerning>,
    pub features: Option<String>,
    pub text_spacing_trim: Option<SpacingTrim>,
    pub text_autospace: Option<TextAutospace>,
    pub text_autospace_size: Option<f32>,
    pub font_variant_position: Option<FontVariantPosition>,
    pub font_variant_caps: Option<FontVariantCaps>,
    pub font_variant_numeric: Option<FontVariantNumeric>,
    pub font_variant_ligatures: Option<FontVariantLigatures>,
    pub font_variant_east_asian: Option<FontVariantEastAsian>,
    pub font_variant_emoji: Option<FontVariantEmoji>,
    pub text_transform: Option<TextTransform>,
    pub lang: Option<String>,
    pub line_break: Option<LineBreak>,
    pub word_break: Option<WordBreak>,
    pub overflow_wrap: Option<OverflowWrap>,
    pub hyphenate_character: Option<HyphenateCharacter>,
    pub hyphenate_limit_chars: Option<HyphenateLimitChars>,
    pub text_wrap_mode: Option<TextWrapMode>,
    pub white_space_collapse: Option<WhiteSpaceCollapse>,
    pub tab_size: Option<TabSize>,
    pub text_orientation: Option<TextOrientation>,
    pub text_combine_upright: Option<TextCombineUpright>,
    pub font_smooth: Option<FontSmooth>,
    pub color: Option<Color>,
    pub text_decoration_line: Option<TextDecorationLine>,
    /// `Some(None)` is the colour of the text, which CSS writes `currentcolor`.
    pub text_decoration_color: Option<Option<Color>>,
    pub text_decoration_style: Option<TextDecorationStyle>,
    pub text_decoration_thickness: Option<TextDecorationThickness>,
    pub text_underline_offset: Option<TextUnderlineOffset>,
    pub text_underline_position: Option<TextUnderlinePosition>,
    pub text_decoration_skip_ink: Option<TextDecorationSkipInk>,
    pub ruby_position: Option<RubyPosition>,
    pub ruby_align: Option<RubyAlign>,
    pub ruby_overhang: Option<RubyOverhang>,
    pub text_emphasis_style: Option<TextEmphasisStyle>,
    /// `Some(None)` is the colour of the text.
    pub text_emphasis_color: Option<Option<Color>>,
    pub text_emphasis_position: Option<TextEmphasisPosition>,
    pub initial_letter_wrap: Option<InitialLetterWrap>,
    /// How many lines tall the span is set where it starts the text or a
    /// paragraph of it, with the lines beside it made shorter, which is a
    /// span's own to say too.
    pub initial_letter: Option<InitialLetter>,
    /// Where the span stands against the text it is in, which is a span's own
    /// to say and no part of a [`Style`]. One within another is raised by both.
    pub vertical_align: Option<VerticalAlign>,
    /// The colour painted behind the span's words, as CSS paints the
    /// background of an inline box. It is a span's own to say, and one within
    /// another is painted over the other's.
    pub background: Option<Color>,
}

impl Partial {
    /// Why Parley cannot read the features, the variations or the language
    /// this states, or `None` when it reads all of each. Parley sets a list as far as
    /// the first setting it cannot read and drops the rest, so a list it
    /// cannot read whole is refused here before it is set. `normal` and
    /// nothing at all are no settings, and are read.
    pub fn unread(&self) -> Option<String> {
        fn stated(text: &Option<String>) -> Option<&str> {
            text.as_deref().filter(|text| !(text.trim().is_empty() || text.trim() == "normal"))
        }
        if let Some(text) = stated(&self.features)
            && let Some(Err(problem)) = parley::FontFeature::parse_css_list(text).find(Result::is_err)
        {
            return Some(format!(
                "'{text}' is not a list of feature settings as CSS writes them, such as '\"liga\" 0, \"tnum\"': {problem}"
            ));
        }
        if let Some(text) = &self.variations
            && let Err(problem) = crate::parse_variation_settings(text)
        {
            return Some(problem);
        }
        if let Some(lang) = self.lang.as_deref().filter(|lang| !lang.is_empty())
            && Language::parse(lang).is_err()
        {
            return Some(format!("'{lang}' is not the tag of a language, such as 'ja', 'en-GB' or 'zh-Hant'"));
        }
        None
    }
}

/// What the shaper carries with each stretch of text as its brush: the
/// colour, which span stated it, by its place among the paragraph's
/// spans, and whether its edges are smoothed. A colour the paragraph's own style gave is a different brush
/// from the same colour stated by a span, and so is the same colour
/// stated by two spans, so none of them are set as one run.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Ink {
    pub(crate) color: Color,
    pub(crate) span: Option<usize>,
    pub(crate) smooth: FontSmooth,
    /// What of its face may be made up, and how many degrees a letter leans
    /// that is slanted for want of a face that does.
    pub(crate) synthesis: FontSynthesis,
    pub(crate) lean: f32,
    /// How wide a letter is as a ratio of its face's.
    pub(crate) scale: f32,
    /// The spacing after each letter and each space, which is as wide however
    /// wide those are.
    pub(crate) letter_spacing: f32,
    pub(crate) word_spacing: f32,
}

impl Default for Ink {
    fn default() -> Self {
        Self::of(&Style::default())
    }
}

impl Ink {
    /// What text in `style` is painted with where no span covers it.
    pub(crate) fn of(style: &Style) -> Self {
        Self {
            color: style.color,
            span: None,
            smooth: style.font_smooth,
            synthesis: style.font_synthesis,
            lean: style.font_style.degrees(),
            scale: drawable(style.horizontal_scale),
            letter_spacing: style.letter_spacing,
            word_spacing: style.word_spacing,
        }
    }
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
    /// Both edges flush, but for the last line of each paragraph where
    /// `text_align_last` does not say so.
    Justify,
}

/// Text and how it is to be set: a value that compares, so the same
/// paragraph twice is known to need setting once.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Paragraph {
    pub text: String,
    pub style: Style,
    pub spans: Vec<Span>,
    /// The short texts set small beside parts of it, each with the part it is
    /// beside. Of two over the same bytes the later stands past the earlier.
    pub ruby: Vec<Ruby>,
    /// Which way its lines read, and `None` where the first letter of the text
    /// that has a direction says, as CSS has it say under `unicode-bidi:
    /// plaintext`. In CSS a text reads from left to right unless it is stated.
    pub direction: Option<Direction>,
    pub align: Align,
    /// Where the last line of each paragraph sits, and `None` where it sits
    /// as the others do, or at the start of a justified text.
    pub text_align_last: Option<Align>,
    /// Where a justified line is opened to reach both edges.
    pub text_justify: TextJustify,
    /// How far a justified line may go with its spaces, with the room between
    /// its letters and with their width, and `None` for one that is opened as far
    /// as it takes wherever `text_justify` says and never drawn together. Each is
    /// tried in that order. What is left of the room once all three are at their
    /// limits goes where `text_justify` says, and a line with no such place is
    /// left as it is.
    pub justification_limits: Option<JustificationLimits>,
    /// Which ends are cut back to the letters, by [`Paragraph::layout`].
    /// Text set into a flow is not.
    pub text_box_trim: TextBoxTrim,
    /// What they are cut back to.
    pub text_box_edge: TextBoxEdge,
    /// The width lines break at. `None` breaks only where the text does.
    pub width: Option<f32>,
    /// How the breaks are chosen when the text is set to a `width`. Text
    /// set into a flow always takes all that fits in each stretch.
    pub wrap: Wrap,
    /// The room in the lines for what the author draws there, one for each
    /// [`OBJECT`](crate::OBJECT) of the text, in order.
    pub inline_boxes: Vec<InlineBox>,
    /// The characters no line may start with, and those none may end with,
    /// besides what the rules of line breaking already keep: such a
    /// character takes the one beside it along to its line.
    pub kinsoku: Kinsoku,
    /// The room between two characters by their kinds. What it says of a pair is
    /// said in place of `text_autospace`, and besides what `text_spacing_trim`
    /// takes out of a mark.
    pub mojikumi: Mojikumi,
    /// The marks that stand past the edges of the lines, or of the stretches of
    /// a flow. Text whose lines have no edge to be set to hangs none.
    pub hanging_punctuation: HangingPunctuation,
    /// How much of each mark stands past the edge of any line it is at, besides
    /// those `hanging_punctuation` has stand past it whole.
    pub hanging_marks: HangingMarks,
    /// The most lines one after another that end where a word breaks, and `None`
    /// for any number. A word that is all there is on its line breaks still.
    pub hyphenate_limit_lines: Option<usize>,
    /// How much of a line may be left empty before a word is broken to fill it,
    /// measured as the line is before it is justified.
    pub hyphenate_limit_zone: HyphenateLimitZone,
    /// Which lines start in from the edge, and by how much.
    pub text_indent: TextIndent,
    /// How far in the last line of every paragraph of the text starts besides.
    pub last_line_indent: f32,
    /// The places its tabs go on to, in any order, each measured from the edge
    /// its line starts at. Past the last of them, and where there is none, the
    /// stops are as far apart as the `tab_size` of the text says.
    pub tab_stops: Vec<TabStop>,
    /// The step every line is a whole number of in height, what it is short of
    /// one added half over it and half under, and zero for lines as high as they
    /// are. The name is that of the CSS `line-height-step` property.
    pub line_height_step: f32,
    /// The room kept clear before every line, and after every line that
    /// another follows, besides what the line takes and what is opened for a
    /// [`Ruby`] or for emphasis marks: for notes an author sets there. It is no part of a line's box.
    pub line_margin: (f32, f32),
    /// The room left between one paragraph of the text and the next,
    /// besides what their lines take.
    pub paragraph_spacing: f32,
    /// The most lines that are set. Text past them is left unset and
    /// [`Layout::overflow`] says where it starts.
    pub max_lines: Option<usize>,
    /// What stands at the end of the text that is set when not all of it
    /// is, or when its last line stands past the edge: the last of the text
    /// gives way until this fits after it.
    pub ellipsis: Option<String>,
    /// Which way lines run and stack. For vertical text `width` is how
    /// long a column may be, and the layout's lines are its columns.
    pub writing_mode: WritingMode,
}

/// What breaks the lines of text set to a width.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Breaking {
    /// Parley, each line taking all that fits.
    Parley,
    /// The choosers of [`Wrap`], over the whole of each paragraph, for lines
    /// this wide.
    Chosen(f32),
    /// The filling of a flow, which keeps room between lines and paragraphs as
    /// the choosers do and Parley does not.
    Filled,
}

impl Paragraph {
    pub fn new(text: impl Into<String>, style: Style) -> Self {
        Self {
            text: text.into(),
            style,
            ..Self::default()
        }
    }

    /// Breaks the text in `hand` into lines and positions every glyph, all
    /// of it however many lines that takes.
    pub(crate) fn set(&self, hand: &mut Hand, fonts: &mut Fonts) -> Layout {
        let initials = hand.initials();
        match self.breaking() {
            Breaking::Chosen(width) => hand.shaped(self, fonts, |shaped| self.layout_chosen(shaped, width, &initials)),
            Breaking::Filled => {
                let width = self.width.unwrap_or_else(|| hand.shaped(self, fonts, |shaped| self.natural_width(shaped, &initials)));
                let mut column = Block { width, height: None };
                // Nothing hangs past an edge that is where the text ends.
                let own = self.hanging_none();
                let mut layout = own.set_in(hand, fonts, &mut column);
                layout.width = self.widest(&layout);
                layout
            }
            Breaking::Parley => hand.shaped(self, fonts, |shaped| {
                if self.last_line_indent != 0.0 || !initials.is_empty() || shaped.is_adjusted(self.width) {
                    self.layout_adjusted(shaped, &initials)
                } else {
                    self.read(shaped.lines(self))
                }
            }),
        }
    }

    /// What breaks the lines of the text set to its `width`.
    pub(crate) fn breaking(&self) -> Breaking {
        match self.width {
            Some(width) if self.wrap != Wrap::Wrap || self.hangs() || self.limits_hyphenated_lines() || self.bounds().is_some() => Breaking::Chosen(width),
            _ if self.paragraph_spacing == 0.0 && self.line_margin == (0.0, 0.0) => Breaking::Parley,
            // A flow has no stretch for a line where there is no width.
            Some(width) if width <= 0.0 => Breaking::Chosen(width),
            _ => Breaking::Filled,
        }
    }

    /// What `set` came to, once its lines are broken, with those justified
    /// that Parley does not justify.
    pub(crate) fn read(&self, set: &parley::Layout<Ink>) -> Layout {
        self.read_adjusted(set, &Adjustments::default(), &[])
    }

    /// [`Paragraph::read`] of text whose lines were broken to be given the
    /// `adjustments`, with them given, and to each line what is in `dues` for
    /// it.
    pub(crate) fn read_adjusted(
        &self,
        set: &parley::Layout<Ink>,
        adjustments: &Adjustments,
        dues: &[Due],
    ) -> Layout {
        let mut layout = Layout::read(set, &self.text);
        // How much wider each line is made, and nothing for a text that is given
        // nothing, as most are.
        let mut given = Vec::new();
        if !adjustments.is_empty() {
            given.extend(set.lines().enumerate().map(|(index, line)| {
                let widened = layout.lines[index].width - (line.metrics().advance - line.metrics().hanging_advance);
                widened + adjustments.give(&mut layout, index, dues.get(index).unwrap_or(&Due::default()), set.is_rtl())
            }));
        }
        for (line, due) in layout.lines.iter_mut().zip(dues) {
            line.hung = due.hung.0 + due.hung.1;
            line.inset = due.inset;
        }
        if self.opens_characters() {
            self.open_characters(set, &given, &mut layout);
        } else if self.text_justify != TextJustify::None {
            self.widen_opened(set, &given, &mut layout);
        }
        for (line, due) in layout.lines.iter_mut().zip(dues) {
            line.width -= due.over;
            line.left += if set.is_rtl() { due.over } else { 0.0 };
        }
        layout
    }

    /// The text shaped and styled, with no lines yet and nothing set on it
    /// that is not read while shaping, and what its lines are given besides:
    /// what a kept text holds.
    pub(crate) fn shape(
        &self,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> (parley::Layout<Ink>, Adjustments) {
        let mut set = self.shape_spaced(context, scratch, true);
        let mut kerns = Vec::new();
        if self.has_optical_kerning() {
            // Letters are measured as they stand with nothing between them.
            kerns = if self.has_letter_spacing() {
                self.optical_kerning(&mut self.shape_spaced(context, scratch, false))
            } else {
                self.optical_kerning(&mut set)
            };
        }
        let hyphens = self.hyphens(&mut set, context, scratch);
        let halves = self.halves(&mut set, context, scratch);
        if self.stands() {
            let raises = self.raises(context, scratch);
            inline::center_in_column(&mut set, &self.raised_boxes(&raises, context, scratch));
        }
        let autospaces = self.autospaces(&mut set);
        let mut adjustments = Adjustments::new(kerns, hyphens, halves, self.tabs(context, scratch), self.has_scaled_letters());
        adjustments.open(autospaces);
        (set, adjustments)
    }

    /// The text shaped, with its letter spacing where it is `spaced`.
    pub(crate) fn shape_spaced(&self, context: &mut FontContext, scratch: &mut LayoutContext<Ink>, spaced: bool) -> parley::Layout<Ink> {
        let kinsoku = self.kinsoku.clone();
        let kept_together =
            move |between: parley::LineBreakContext| kept_together(&kinsoku, between.before, between.after).then_some(false);
        let raises = self.raises(context, scratch);
        let boxes = self.raised_boxes(&raises, context, scratch);
        let styles_found = self.styles_found(context);
        let mut builder = scratch.ranged_builder(context, &self.text, 1.0, false);
        if !self.kinsoku.is_empty() || self.text.contains([JOINER, OBJECT]) {
            builder.set_line_break_override(Some(&kept_together));
        }
        // Characters that stand upright in a column are shaped top to
        // bottom, with the forms and the advances their face has for one.
        builder.set_vertical(self.stands());
        builder.set_base_direction(direction::base(self.direction));
        push_style(&self.style, |property| builder.push_default(property));
        for (index, span) in self.spans.iter().enumerate() {
            let start = span.range.start.min(self.text.len());
            let end = span.range.end.clamp(start, self.text.len());
            if !(self.text.is_char_boundary(start) && self.text.is_char_boundary(end)) {
                sigil_core::report_once(
                    "text",
                    SPLITS_A_CHARACTER,
                );
                continue;
            }
            push_partial(&span.style, index, Ink::of(&self.style), |property| builder.push(property, start..end));
        }
        for (range, font_style) in styles_found {
            match range {
                None => builder.push_default(font_style.property()),
                Some(range) => builder.push(font_style.property(), range),
            }
        }
        self.push_settings(|property, range| match range {
            None => builder.push_default(property),
            Some(range) => builder.push(property, range),
        });
        self.push_inks(|ink, range| builder.push(StyleProperty::Brush(ink), range));
        for base in self.unbroken_bases() {
            builder.push(TextWrapMode::Nowrap.property(), base);
        }
        if !spaced {
            builder.push(StyleProperty::LetterSpacing(0.0), 0..self.text.len());
        }
        // What stands in the middle of a column is raised once it is one.
        if !self.stands() {
            raises.push(|property, range| builder.push(property, range));
        }
        for object in self.objects(&boxes) {
            builder.push_inline_box(object);
        }
        builder.build(&self.text)
    }

    /// Sets on shaped text what lines are broken by and placed with but
    /// shaping never reads: the alignment and the indent.
    pub(crate) fn arrange(&self, set: &mut parley::Layout<Ink>) {
        let alignment = |align: Align| match align {
            Align::Start => Alignment::Start,
            Align::Center => Alignment::Center,
            Align::End => Alignment::End,
            Align::Left => Alignment::Left,
            Align::Right => Alignment::Right,
            // Parley opens a line between its words and nowhere else.
            Align::Justify if self.text_justify != TextJustify::None && !self.opens_characters() => Alignment::Justify,
            Align::Justify => Alignment::Start,
        };
        set.set_alignment(
            alignment(self.align),
            AlignmentOptions {
                last_line_alignment: self.text_align_last.map(alignment),
                ..AlignmentOptions::default()
            },
        );
        set.set_text_indent(self.text_indent.length, self.text_indent.options());
    }
}

/// What is reported of a span whose bytes are not those of whole characters.
pub(crate) const SPLITS_A_CHARACTER: &str = "a span that starts or ends inside a character is not applied";

/// Whether no line breaks between two characters that Unicode has it break
/// between. Parley lets one break beside any object unless told otherwise, where
/// a character that joins stands too.
pub(crate) fn kept_together(kinsoku: &Kinsoku, before: char, after: char) -> bool {
    let joined = before == JOINER
        || after == JOINER
        || (before == OBJECT && unicode::joins_a_box(after))
        || (after == OBJECT && unicode::joins_a_box(before));
    joined || kinsoku.forbids_start(after) || kinsoku.forbids_end(before)
}

/// Pushes every property of `style` but the settings
/// [`Paragraph::push_settings`] works out.
fn push_style<'a>(style: &'a Style, mut push: impl FnMut(StyleProperty<'a, Ink>)) {
    push(StyleProperty::FontFamily(FontFamily::Source(Cow::Borrowed(&style.family))));
    push(StyleProperty::FontSize(style.size));
    push(StyleProperty::FontWeight(FontWeight::new(style.weight)));
    push(style.font_style.property());
    push(StyleProperty::FontWidth(FontWidth::from_ratio(style.stretch)));
    push(line_height(style.line_height));
    push(StyleProperty::LetterSpacing(style.letter_spacing));
    push(StyleProperty::WordSpacing(style.word_spacing));
    push(StyleProperty::Locale(Language::parse(&style.lang).ok()));
    push(style.line_break.property());
    push(style.word_break.property());
    push(style.overflow_wrap.property());
    push(style.text_wrap_mode.property());
    push(style.white_space_collapse.property());
    push(StyleProperty::Brush(Ink::of(style)));
}

/// Pushes what `partial` states, as the span at `index` among the
/// paragraph's spans states it, in letters drawn as those of the `whole` text
/// are, but the settings [`Paragraph::push_settings`] works out and the brushes
/// [`Paragraph::push_inks`] does.
fn push_partial<'a>(
    partial: &'a Partial,
    index: usize,
    whole: Ink,
    mut push: impl FnMut(StyleProperty<'a, Ink>),
) {
    if let Some(family) = &partial.family {
        push(StyleProperty::FontFamily(FontFamily::Source(Cow::Borrowed(family))));
    }
    if let Some(size) = partial.size {
        push(StyleProperty::FontSize(size));
    }
    if let Some(weight) = partial.weight {
        push(StyleProperty::FontWeight(FontWeight::new(weight)));
    }
    if let Some(font_style) = partial.font_style {
        push(font_style.property());
    }
    if let Some(stretch) = partial.stretch {
        push(StyleProperty::FontWidth(FontWidth::from_ratio(stretch)));
    }
    if let Some(height) = partial.line_height {
        push(line_height(height));
    }
    if let Some(spacing) = partial.letter_spacing {
        push(StyleProperty::LetterSpacing(spacing));
    }
    if let Some(spacing) = partial.word_spacing {
        push(StyleProperty::WordSpacing(spacing));
    }
    if let Some(lang) = &partial.lang {
        push(StyleProperty::Locale(Language::parse(lang).ok()));
    }
    if let Some(line_break) = partial.line_break {
        push(line_break.property());
    }
    if let Some(word_break) = partial.word_break {
        push(word_break.property());
    }
    if let Some(overflow_wrap) = partial.overflow_wrap {
        push(overflow_wrap.property());
    }
    if let Some(text_wrap_mode) = partial.text_wrap_mode {
        push(text_wrap_mode.property());
    }
    if let Some(white_space_collapse) = partial.white_space_collapse {
        push(white_space_collapse.property());
    }
    if let Some(color) = partial.color {
        push(StyleProperty::Brush(Ink { color, span: Some(index), ..whole }));
    }
}

/// How far what CSS writes as a length or a percentage reaches.
pub(crate) enum Reach {
    /// In the layout's units.
    Length(f32),
    /// In hundredths of what the property says.
    Percentage(f32),
}

impl Reach {
    /// A finite length or percentage, or `None` for anything else.
    pub(crate) fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        match text.strip_suffix('%') {
            Some(share) => share.parse().ok().filter(|share: &f32| share.is_finite()).map(Self::Percentage),
            None => units(text).map(Self::Length),
        }
    }

    /// It, where it is not below zero.
    pub(crate) fn not_below_zero(self) -> Option<Self> {
        let (Self::Length(amount) | Self::Percentage(amount)) = self;
        (amount >= 0.0).then_some(self)
    }
}

/// A finite number of the layout's units, with `px` after it or without.
pub(crate) fn units(text: &str) -> Option<f32> {
    text.strip_suffix("px").unwrap_or(text).parse().ok().filter(|length: &f32| length.is_finite())
}

fn line_height<'a>(height: LineHeight) -> StyleProperty<'a, Ink> {
    StyleProperty::LineHeight(match height {
        LineHeight::Normal => parley::LineHeight::NORMAL,
        LineHeight::Multiple(multiple) => parley::LineHeight::FontSizeRelative(multiple),
        LineHeight::Length(length) => parley::LineHeight::Absolute(length),
    })
}

#[cfg(test)]
mod tests {
    use sigil_picture::Paint;

    use super::*;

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
    fn a_line_height_is_read_as_css_writes_it() {
        assert_eq!(LineHeight::parse(" normal "), Some(LineHeight::Normal));
        assert_eq!(LineHeight::parse("1.5"), Some(LineHeight::Multiple(1.5)));
        assert_eq!(LineHeight::parse("18px"), Some(LineHeight::Length(18.0)));
        for wrong in ["", "tall", "-1", "-1px", "inf", "NaNpx", "120%", "18 px"] {
            assert_eq!(LineHeight::parse(wrong), None, "{wrong:?}");
        }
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
                    text_decoration_line: Some(TextDecorationLine::UNDERLINE),
                    ..Partial::default()
                }),
            ],
            ..Paragraph::new("abcde", ten())
        };
        let layout = paragraph.layout(&mut fonts());
        let stated: Vec<(usize, Option<usize>)> = layout.runs.iter().map(|run| (run.text[0], run.colored_by)).collect();
        assert_eq!(stated, [(0, None), (1, Some(0)), (2, None)]);
        assert!(layout.runs.iter().all(|run| run.glyphs.paint == Paint::Solid(Color::BLACK)));
    }

    #[test]
    fn settings_parley_cannot_read_whole_are_named() {
        let partial = |features: &str, variations: &str| Partial {
            features: Some(features.to_owned()),
            variations: Some(variations.to_owned()),
            ..Partial::default()
        };
        for (features, variations) in [("", ""), ("normal", " normal "), ("\"liga\" 0, 'tnum',", "\"wght\" 650.5")] {
            assert_eq!(partial(features, variations).unread(), None, "{features} {variations}");
        }
        for (features, variations, named) in [
            ("liga", "", "'liga' is not a list of feature settings"),
            ("\"liga\" 0, \"tnum\" maybe", "", "feature settings"),
            ("\"liga\" 70000", "", "feature settings"),
            ("", "\"wght\"", "'\"wght\"' is not a list of variation settings"),
            ("", "\"wght\" heavy", "variation settings"),
        ] {
            let refused = partial(features, variations).unread().unwrap_or_default();
            assert!(refused.contains(named), "{refused}");
        }
    }

    #[test]
    fn a_small_kana_starts_a_line_only_where_the_rules_are_not_strict() {
        // Two characters fit in a line, and the small kana is the third.
        let starts = |line_break| {
            let style = Style {
                family: crate::testing::HAN.to_owned(),
                size: 10.0,
                line_break,
                ..Style::default()
            };
            let paragraph = Paragraph { width: Some(20.0), ..Paragraph::new("中中\u{3041}中", style) };
            let layout = paragraph.layout(&mut fonts());
            layout.lines.iter().map(|line| line.text.start / 3).collect::<Vec<_>>()
        };
        for strict in [LineBreak::Auto, LineBreak::Strict] {
            assert_eq!(starts(strict), [0, 1, 3], "{strict:?}");
        }
        for free in [LineBreak::Normal, LineBreak::Loose, LineBreak::Anywhere] {
            assert_eq!(starts(free), [0, 2], "{free:?}");
        }
    }

    #[test]
    fn a_japanese_line_starts_with_a_wave_dash_where_another_does_not() {
        // Two characters fit in a line, and the dash is the third.
        let starts = |lang: &str| {
            let style = Style {
                family: crate::testing::HAN.to_owned(),
                size: 10.0,
                lang: lang.to_owned(),
                line_break: LineBreak::Normal,
                ..Style::default()
            };
            let paragraph = Paragraph { width: Some(20.0), ..Paragraph::new("中中\u{301C}中", style) };
            let layout = paragraph.layout(&mut fonts());
            layout.lines.iter().map(|line| line.text.start / 3).collect::<Vec<_>>()
        };
        assert_eq!(starts("ja"), [0, 2]);
        assert_eq!(starts("zh-Hant-TW"), [0, 2]);
        assert_eq!(starts("en"), [0, 1, 3]);
        assert_eq!(starts(""), [0, 1, 3]);
    }

    #[test]
    fn a_language_that_is_not_a_tag_is_named() {
        let partial = |lang: &str| Partial { lang: Some(lang.to_owned()), ..Partial::default() };
        for lang in ["", "ja", "en-GB", "zh-Hant"] {
            assert_eq!(partial(lang).unread(), None, "{lang}");
        }
        assert!(partial("Japanese, please").unread().is_some_and(|problem| problem.starts_with("'Japanese, please' is not the tag")));
    }

    #[test]
    fn a_character_no_line_may_start_or_end_with_moves_with_its_neighbour() {
        // Words are eighteen wide and a space three; two fit in a line.
        let starts = |no_start: &str, no_end: &str, wrap| {
            let paragraph = Paragraph {
                width: Some(40.0),
                kinsoku: Kinsoku::new(no_start.chars(), no_end.chars()),
                wrap,
                ..Paragraph::new("aaa bbb ccc ddd", ten())
            };
            paragraph.layout(&mut fonts()).lines.iter().map(|line| line.text.start).collect::<Vec<_>>()
        };
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            assert_eq!(starts("", "", wrap), [0, 8]);
            assert_eq!(starts("c", "", wrap), [0, 4, 12]);
        }
        // Every break here has a space before it.
        assert_eq!(starts("", " ", Wrap::Wrap), [0]);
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
