//! A drawing recorded as a value, and the executors that turn one into
//! pixels.
//!
//! A [`Picture`] is a list of drawing operations: fills, strokes, glyph runs,
//! images and layers. It is resolution independent, it compares with `==`,
//! and it prints as a transcript a person can read. Everything upstream — a
//! page laid out by the composer, a pen's strokes — ends as a picture, and
//! everything downstream starts from one.
//!
//! Two executors rasterise the same picture through one replay: [`cpu`] runs
//! anywhere and is the reference; `gpu` (behind the `gpu` feature) runs on a
//! wgpu device, its own or one a host already owns.

mod alone;
mod compare;
pub mod cpu;
mod clip_mark;
mod contents;
mod faces;
mod filters;
mod gradients;
#[cfg(feature = "gpu")]
pub mod gpu;
mod image;
mod ink;
mod instances;
mod op;
mod outlines;
mod picture;
mod reach;
mod recording;
mod replay;
mod strikes;
mod subpaths;
#[cfg(test)]
mod test_extremes;
#[cfg(test)]
mod test_fonts;
#[cfg(test)]
mod test_glyph_edges;
#[cfg(test)]
mod test_sharing;
mod tiers;
mod transcript;

pub use alone::Alone;
pub use compare::{Bucket, Comparison, compare};
pub use gradients::sweep;
pub use image::{Image, WeakImage};
pub use instances::Instances;
pub use op::{Filter, Font, Glyph, GlyphRun, Layer, Op, Paint};
pub use outlines::{check_dashes, outline_tolerance};
pub use picture::Picture;
pub use subpaths::{contains, ellipse, heading, is_closed, joined, length, nearest, points, sample, segment_length, segment_parameter, subpaths};

pub use kurbo;
pub use peniko;

pub use kurbo::{Affine, BezPath, Cap, Join, Point, Rect, Shape, Stroke, Vec2};
pub use peniko::{BlendMode, Compose, Extend, Fill, Gradient, ImageQuality, Mix};
