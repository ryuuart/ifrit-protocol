//! A paragraph: text, the spans that style it, its inline slots and the
//! settings that decide where it may break, turned into words and shaped.
//!
//! [`Paragraph::analyse`] cuts the text into [`Word`]s from the text and
//! its [`Settings`] alone: the places a line may break under the Unicode
//! rules, filtered by soft hyphens, [`Kinsoku`] and a hyphenator, with the
//! script runs and bidirectional levels shaping reads. No font is touched.
//! [`Paragraph::shape_to`] then shapes words lazily, in order, up to a
//! frontier, each into a [`ShapedWord`]: its [`Segment`]s, its width, the
//! width of its glue and the hyphen it draws if a line ends there. Nothing
//! here breaks a line or places a glyph.
//!
//! Every position is a byte offset into the paragraph's UTF-8 text. A
//! change of paint alone never cuts a segment and never shapes again.

mod analysis;
mod builder;
mod edit_log;
mod edits;
mod glue;
mod kinsoku;
mod measures;
mod opportunities;
#[allow(clippy::module_inception, reason = "the file is named for the type it holds, as each file here is")]
mod paragraph;
mod placeholder;
mod settings;
mod shaped_word;
mod shaping;
mod span;
mod word;

#[cfg(test)]
mod tests;

pub use builder::ParagraphBuilder;
pub use edit_log::TextEdit;
pub use kinsoku::Kinsoku;
pub use paragraph::Paragraph;
pub use placeholder::Placeholder;
pub use settings::{Settings, WritingMode};
pub use shaped_word::{Segment, SegmentForm, ShapedWord};
pub use span::Span;
pub use word::Word;
