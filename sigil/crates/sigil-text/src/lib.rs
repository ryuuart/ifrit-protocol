//! Fonts, and text set into lines of positioned glyphs.
//!
//! Shaping, bidirectional reordering, font matching and line breaking are
//! Parley's. This crate is the adapter around it: [`Fonts`] holds the faces
//! an author registered, a [`Paragraph`] is the comparable description of
//! some text and how it is styled, and a [`Layout`] is the result, as glyph
//! runs a picture records and as glyphs an author can address one at a
//! time: each knows its cluster and its word, gives its outline, and can be
//! drawn wherever a [`Placed`] puts it. A [`Flow`] says where lines may go
//! when that is not the full width of a column.

mod along;
mod band;
mod clamp;
mod fill;
mod flow;
mod fonts;
mod frames;
mod hyphen;
mod layout;
mod outline;
mod place;
mod shaped;
mod sources;
mod units;
mod vertical;
mod wrap;

pub use fonts::Fonts;
pub use layout::{Align, Glyph, Layout, Line, Paragraph, Partial, Run, Span, Style};
pub use flow::{Block, Exclusions, Flow, Interval};
pub use frames::Frames;
pub use hyphen::{SOFT_HYPHEN, hyphenate};
pub use place::Placed;
pub use sources::FontSources;
pub use vertical::WritingMode;
pub use wrap::Wrap;
