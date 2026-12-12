//! What crosses between a page engine built as a dynamic library and the
//! program that loads it.
//!
//! The two halves are separate Rust binaries, so no Rust type is shared
//! between them: every value here is C-layout data and every function is a
//! C-ABI pointer. Both halves compile this crate from the same source, so a
//! disagreement about a field is a compile error rather than a misread.
//!
//! The rules both halves follow:
//!
//! - A pointer handed across is borrowed for the length of the call it is
//!   handed to, unless the function says otherwise. Whoever allocated memory
//!   frees it; neither side ever frees the other's.
//! - A pointer paired with a length is never null, even when the length is
//!   zero, so the reader can view it as a slice directly. A pointer that
//!   stands alone may be null only where its field says what null means.
//! - A `bool` field or argument holds 0 or 1 and nothing else.
//! - Enumerations cross as integers with the named values in this crate.
//!   The numbers are this crate's own and match no other crate's
//!   discriminants: each half converts with an explicit `match`, and treats
//!   a number it does not know as a failure it reports, never as a value.
//! - No function unwinds across the boundary. An engine catches a panic
//!   inside every function it exports and reports it through the call's
//!   [`Reply`]; a taker's [`Sink`] and [`Reply`] functions do the same
//!   for their own failures by recording them.

mod bytes;
mod engine;
mod layer;
mod paint;
mod path;
mod sink;
mod stroke;
mod text;
mod version;

pub use bytes::{Bytes, Color, Transform};
pub use engine::{ENTRY, ENTRY_SYMBOL, Engine, Entry, Fonts, Page, Reply};
pub use layer::{BlurredRectangle, Filter, Layer, compose, filter_kind, mix};
pub use paint::{
    Gradient, Image, Paint, Stop, alpha_space, color_space, extend, gradient_kind, hue_direction,
    image_alpha, image_format, missing, paint_kind,
};
pub use path::{Path, fill_rule, verb};
pub use sink::Sink;
pub use stroke::{Stroke, cap, join};
pub use text::{Font, Glyph, GlyphRun};
pub use version::VERSION;
