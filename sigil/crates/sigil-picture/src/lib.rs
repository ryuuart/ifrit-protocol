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

mod compare;
pub mod cpu;
#[cfg(feature = "gpu")]
pub mod gpu;
mod image;
mod ink;
mod op;
mod picture;
mod replay;
mod transcript;

pub use compare::{Bucket, Comparison, compare};
pub use image::{Image, WeakImage};
pub use op::{Filter, Font, Glyph, GlyphRun, Layer, Op, Paint};
pub use picture::Picture;

pub use kurbo;
pub use peniko;

pub use kurbo::{Affine, BezPath, Cap, Join, Point, Rect, Shape, Stroke, Vec2};
pub use peniko::{BlendMode, Compose, Extend, Fill, Gradient, Mix};
