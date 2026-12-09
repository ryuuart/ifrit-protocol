//! Fonts, and text set into lines of positioned glyphs.
//!
//! The crate's surface is [`over_parley`]'s: text shaped, broken into lines
//! and placed by Parley, behind an adapter of this crate's own.
//!
//! Beside it stands an engine of the crate's own, one module a stage, in
//! the order text passes through them:
//!
//! - [`unicode`]: what Unicode says of a text before any font or style is
//!   involved (where lines may break, scripts, directions, case).
//! - [`flow`]: where lines may go: the bands a layout asks about and the
//!   line slots a flow hands out for each, straight or along a contour.

pub mod flow;
mod over_parley;
pub mod unicode;

pub use over_parley::{
    Align, Block, Exclusions, Flow, FontSources, Fonts, Frames, Glyph, Interval, Layout, Line, Paragraph, Partial,
    Placed, Run, SOFT_HYPHEN, Span, Style, Wrap, WritingMode, hyphenate,
};
