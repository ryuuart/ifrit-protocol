//! Fonts, and text set into lines of positioned glyphs.
//!
//! The crate's surface is [`over_parley`]'s: text shaped, broken into lines
//! and placed by Parley, behind an adapter of this crate's own.
//!
//! Beside it grows an engine of the crate's own, one stage a module, in
//! the order text passes through them:
//!
//! - [`style`]: how text is styled, split into what the shaper reads and
//!   what only the painter reads.

mod over_parley;
pub mod style;

pub use over_parley::{
    Align, Block, Exclusions, Flow, FontSources, Fonts, Frames, Glyph, Interval, Layout, Line, Paragraph, Partial,
    Placed, Run, SOFT_HYPHEN, Span, Style, Wrap, WritingMode, hyphenate,
};
