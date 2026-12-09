//! Fonts, and text set into lines of positioned glyphs.
//!
//! The crate's surface is [`over_parley`]'s: text shaped, broken into lines
//! and placed by Parley, behind an adapter of this crate's own.

mod over_parley;

pub use over_parley::{
    Align, Block, Exclusions, Flow, FontSources, Fonts, Frames, Glyph, Interval, Layout, Line, Paragraph, Partial,
    Placed, Run, SOFT_HYPHEN, Span, Style, Wrap, WritingMode, hyphenate,
};
