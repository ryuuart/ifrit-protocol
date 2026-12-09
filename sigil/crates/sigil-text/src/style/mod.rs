//! How text is styled, split by who reads it.
//!
//! [`ShapingStyle`] is everything the shaper reads: the family and the
//! face asked of it, the size, tracking, condensation, language, features
//! and axes. [`PaintStyle`] is what only the painter reads: the fill, the
//! baseline shift and the decorations. [`Style`] holds the two, and a
//! [`Partial`] states some of its fields for a span to lay over it. Paint
//! never shapes again, so a cache keyed on what was shaped keys on the
//! first half alone.

pub(crate) mod bits;
mod family;
mod paint;
mod partial;
mod settings;
mod shaping;
mod text;

pub use family::Family;
pub use paint::{Decoration, DecorationKind, DecorationSide, DecorationSpan, PaintStyle};
pub use partial::Partial;
pub use settings::{feature, parse_features, parse_variations, variation};
pub(crate) use shaping::FeatureList;
pub use shaping::ShapingStyle;
pub use text::Style;

#[cfg(test)]
mod tests;
