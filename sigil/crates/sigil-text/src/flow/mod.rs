//! Where lines may go.
//!
//! A line is not a rectangle. A [`Flow`] is asked, one [`Band`] at a time,
//! which [`Interval`]s of that band text may fill, and each interval is one
//! line slot: a straight stretch in any direction, or a span of a
//! [`Contour`]. The ready-made flows are a rectangle of lines
//! ([`kurbo::Rect`](sigil_picture::kurbo::Rect)), a rectangle of
//! [`Columns`], a rectangle with shapes cut out of it ([`Exclusions`]),
//! slots given outright ([`LineSet`]) and the contours of a path
//! ([`Outline`]). The shapes an exclusion cuts out implement [`FlowShape`];
//! a rectangle, a circle, a filled outline ([`Filled`]) and an image's
//! alpha ([`Coverage`]) are ready-made.

mod axis;
mod band;
mod band_scan;
mod contour;
mod coverage;
mod distance_field;
mod exclusions;
mod filled;
mod interval;
mod line_set;
mod outline;
mod rectangle;
mod shape;
mod swept_edge;

#[cfg(test)]
mod tests;

pub use axis::Axis;
pub use band::{Band, Flow};
pub use contour::{Contour, MEASURE_TOLERANCE};
pub use coverage::{Coverage, LARGEST_RASTER};
pub use exclusions::{Exclusion, Exclusions};
pub use filled::{FLATTEN_TOLERANCE, Filled, ellipse};
pub use interval::{Interval, Placement};
pub use line_set::LineSet;
pub use outline::Outline;
pub use rectangle::Columns;
pub use shape::FlowShape;
