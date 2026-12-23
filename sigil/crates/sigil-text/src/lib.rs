//! Fonts, and text set into lines of positioned glyphs.
//!
//! The crate's surface is text shaped, broken into lines and placed by
//! Parley, behind an adapter of this crate's own.
//!
//! Beside it stands an engine of the crate's own, one module a stage, in
//! the order text passes through them:
//!
//! - [`unicode`]: what Unicode says of a text before any font or style is
//!   involved (where lines may break, scripts, directions, case).
//! - [`hyphenation`]: where a word may be broken with a hyphen, for the
//!   language it is set in.
//! - [`style`]: how text is styled, split into what the shaper reads and
//!   what only the painter reads.
//! - [`fonts`]: the faces text is set in, the face each character falls
//!   back to, and what a face measures.
//! - [`shape`]: a segment of one face, script and direction as glyphs,
//!   shaped once for every request that reads alike.
//! - [`paragraph`]: text with its styles and settings cut into words
//!   without a font, and the words shaped lazily, in order, into segments.
//! - [`flow`]: where lines may go: the bands a layout asks about and the
//!   line slots a flow hands out for each, straight or along a contour.

pub mod flow;
pub mod fonts;
pub mod hyphenation;
mod over_parley;
pub mod paragraph;
pub mod shape;
pub mod style;
#[cfg(test)]
mod testing;
pub mod unicode;

/// A language a text is set in, as BCP 47 identifies it: what every stage
/// of the engine takes, so a caller needs no other crate to name one.
pub use icu_locale_core::LanguageIdentifier;
pub use over_parley::{
    Align, Along, Block, Distance, Exclusions, Flow, FontSmooth, Fonts, Frames, Glyph, HangingEnd, HangingPunctuation,
    InlineBox, Interval, Kerning, Layout, LengthAdjust, Line, LineBreak, LineHeight, OpticalSizing, OBJECT,
    OverEdge, Paragraph, Partial, PlacedBox, Placed, Run, SOFT_HYPHEN, Side, Span, SpacingTrim, Style, TextAnchor,
    TextBoxEdge, TextBoxTrim, TextCombineUpright, TextJustify, TextOrientation, UnderEdge, VerticalAlign, Wrap, WritingMode, hyphenate,
};
