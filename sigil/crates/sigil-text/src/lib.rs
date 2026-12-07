//! Fonts, and text set into lines of positioned glyphs.
//!
//! Shaping, bidirectional reordering, font matching and line breaking are
//! Parley's. This crate is the adapter around it: [`Fonts`] holds the faces
//! an author registered, a [`Paragraph`] is the comparable description of
//! some text and how it is styled, and a [`Layout`] is the result, as glyph
//! runs a picture records and as per-glyph positions an author can move one
//! at a time.

mod fonts;
mod layout;

pub use fonts::Fonts;
pub use layout::{Align, Glyph, Layout, Line, Paragraph, Partial, Run, Span, Style};
