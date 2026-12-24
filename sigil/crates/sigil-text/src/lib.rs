//! Fonts, and text set into lines of positioned glyphs.
//!
//! Shaping, bidirectional reordering, font matching and line breaking are
//! Parley's here, and this crate is the adapter around it: [`Fonts`] is
//! the fonts installed on the machine and those an author registers, a
//! [`Paragraph`] is the comparable description of some text and how it is
//! styled, and a [`Layout`] is the result, as glyph runs a picture records
//! and as glyphs an author can address one at a time. A [`Flow`] says where
//! lines may go when that is not the full width of a column, and a
//! [`Kinsoku`] says which characters may not open a line or close one.

mod adjust;
mod along;
mod annotation;
mod autospace;
mod band;
mod bounds;
mod breaking;
mod clamp;
mod decoration;
mod direction;
mod emoji;
mod fill;
mod flow;
mod fonts;
mod frames;
mod hanging;
mod hyphen;
mod indent;
mod initial;
mod inline;
mod installed;
mod justify;
mod kerning;
mod kinsoku;
mod layout;
mod ligature;
mod mojikumi;
mod narrowing;
mod outline;
mod paragraph;
mod pieces;
mod place;
mod raising;
mod registered;
mod rewriting;
mod rhythm;
mod settings;
mod shaped;
mod smoothing;
mod spacing;
mod standing;
mod synthesis;
#[cfg(test)]
mod testing;
mod transform;
mod trim;
mod tabs;
mod unicode;
mod units;
mod variants;
mod vertical;
mod whitespace;
mod wrap;

pub use along::{Along, Distance, LengthAdjust, Side, TextAnchor};
pub use annotation::Annotation;
pub use annotation::emphasis::{EmphasisMark, TextEmphasisPosition, TextEmphasisStyle};
pub use annotation::ruby::{Ruby, RubyAlign, RubyOverhang, RubyPosition};
pub use autospace::TextAutospace;
pub use bounds::JustificationLimits;
pub use breaking::{OverflowWrap, TextWrapMode, WordBreak};
pub use decoration::{
    Decoration, DecorationLine, TextDecorationLine, TextDecorationSkipInk, TextDecorationStyle, TextDecorationThickness,
    TextUnderlineOffset, TextUnderlinePosition, UnderlineSide,
};
pub use direction::Direction;
pub use emoji::FontVariantEmoji;
pub use flow::{Block, Exclusions, Flow, Interval};
pub use fonts::Fonts;
pub use frames::Frames;
pub use hanging::{HangingEnd, HangingMarks, HangingPunctuation};
pub use hyphen::{HyphenateCharacter, HyphenateLimitChars, HyphenateLimitZone, SOFT_HYPHEN, hyphenate};
pub use indent::TextIndent;
pub use initial::{InitialLetter, InitialLetterSink, InitialLetterWrap};
pub use inline::{InlineBox, OBJECT, PlacedBox, VerticalAlign};
pub use justify::TextJustify;
pub use kinsoku::Kinsoku;
pub use mojikumi::{CharacterClass, Mojikumi};
pub use layout::{Glyph, Layout, Line, Run};
pub use paragraph::{Align, Kerning, LineBreak, LineHeight, OpticalSizing, Paragraph, Partial, Span, Style};
pub use place::Placed;
pub use raising::FontVariantPosition;
pub use registered::FontError;
pub use settings::parse_variation_settings;
pub use shaped::ShapedParagraph;
pub use smoothing::FontSmooth;
pub use spacing::{SpacingTrim, TrimEnd, TrimStart};
pub use standing::{TextCombineUpright, TextOrientation};
pub use transform::{TextCase, TextTransform};
pub use trim::{OverEdge, TextBoxEdge, TextBoxTrim, UnderEdge};
pub use variants::{
    EastAsianForm, EastAsianWidth, FontVariantCaps, FontVariantEastAsian, FontVariantLigatures, FontVariantNumeric,
    NumericFigure, NumericFraction, NumericSpacing,
};
pub use vertical::WritingMode;
pub use synthesis::{FontStyle, FontSynthesis};
pub use tabs::{TabAlign, TabSize, TabStop};
pub use whitespace::WhiteSpaceCollapse;
pub use wrap::Wrap;
