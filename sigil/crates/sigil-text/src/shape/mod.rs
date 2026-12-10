//! Text as glyphs: a segment of one face, script and direction in, its
//! glyphs, advances and clusters out.
//!
//! A [`ShapeRequest`] names the segment and everything the shaper reads of
//! it; [`Fonts::shape`](crate::fonts::Fonts::shape) answers with a shared
//! [`Shaped`], shaping it only the first time a request that reads alike
//! is made. Cutting text into such segments, and placing them on lines,
//! is the caller's.

mod cache;
mod request;
mod shaped;
mod shaper;

pub(crate) use cache::ShapeCache;
pub use cache::ShapeCounts;
pub use request::{Direction, ShapeRequest};
pub use shaped::Shaped;
pub(crate) use shaper::Shaper;

#[cfg(test)]
mod tests;
