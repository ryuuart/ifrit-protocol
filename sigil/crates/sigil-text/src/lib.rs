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
//! - [`fonts`]: the faces text is set in, the face each character falls
//!   back to, and what a face measures.
//! - [`shape`]: a segment of one face, script and direction as glyphs,
//!   shaped once for every request that reads alike.

pub mod fonts;
mod over_parley;
pub mod shape;
pub mod style;
#[cfg(test)]
mod testing;

pub use over_parley::{
    Align, Block, Exclusions, Flow, FontSources, Fonts, Frames, Glyph, Interval, Layout, Line, Paragraph, Partial,
    Placed, Run, SOFT_HYPHEN, Span, Style, Wrap, WritingMode, hyphenate,
};
