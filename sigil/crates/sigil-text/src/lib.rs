//! Fonts, and text set into lines of positioned glyphs.
//!
//! The crate's surface is [`over_parley`]'s: text shaped, broken into lines
//! and placed by Parley, behind an adapter of this crate's own.
//!
//! Beside it grows an engine of the crate's own, one module a stage:
//! [`unicode`] is what Unicode says of a text before any font or style is
//! involved (where lines may break, scripts, directions, case).
//! [`hyphenation`] is where a word may be broken with a hyphen, for the
//! language it is set in.

pub mod hyphenation;
mod over_parley;
pub mod unicode;

pub use over_parley::{
    Align, Block, Exclusions, Flow, FontSources, Fonts, Frames, Glyph, Interval, Layout, Line, Paragraph, Partial,
    Placed, Run, SOFT_HYPHEN, Span, Style, Wrap, WritingMode, hyphenate,
};
