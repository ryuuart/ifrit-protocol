//! The faces text is set in: which face a style asks for, which face each
//! character falls back to, and what a face measures.
//!
//! [`Fonts`] is the collection, and it owns every cache that keys on a
//! face. A style's family, weight, width, slant and axes come down to a
//! [`Face`], one font file's face at one instance; a character the face
//! does not map comes down to the first face that does. [`FaceMetrics`]
//! are a face's measurements at a size.

mod face;
mod fallback;
mod language;
mod matching;
mod metrics;
mod registry;
pub(crate) mod script;
mod sources;

pub use face::{Face, FaceId};
pub use fallback::{FallbackResolver, inherits_face};
pub use metrics::{DecorationLine, FaceMetrics};
pub use registry::Fonts;
pub use sources::FontSources;

#[cfg(test)]
mod tests;
