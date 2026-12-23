//! The dabs a natural-media brush lays along a path.
//!
//! A mark of a pencil, a marker or a spray can is one small tip put down
//! many times along a line. A [`Brush`] says how: how large, how close
//! together, in how many bristles, how far off the line, and how each of
//! those answers the hand, by a [`Drive`] over an [`Input`]. A [`Stroke`]
//! says how the hand moved. [`lay`] takes a path and the two of them and
//! answers the [`Dabs`]: where each tip stands, how it is turned, how large
//! it is and how much it covers.
//!
//! Two paths are made for a brush or beside one. [`hatch`] answers the lines
//! of a [`Hatch`] cut to a region, each a stroke for [`lay`], and [`ribbon`]
//! the outline of a band along a path whose width answers the hand as a
//! brush does. Nothing here draws.

mod between;
mod brush;
mod chance;
mod dabs;
mod drive;
mod hatch;
mod rail;
mod reading;
mod ribbon;
mod stroke;

pub use kurbo;

pub use brush::{Brush, ScatterOver, Spacing};
pub use dabs::{Dabs, MOST, lay};
pub use drive::{Drive, Input};
pub use hatch::{Hatch, MOST_LINES, hatch};
pub use ribbon::ribbon;
pub use stroke::Stroke;
