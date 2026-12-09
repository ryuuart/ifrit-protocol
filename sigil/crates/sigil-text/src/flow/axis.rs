//! The two ways a flow's lines can run, and the two coordinates each
//! reads a shape in.
//!
//! `along` is the way the pen travels on a line; `across` is the way the
//! bands stack. Lines read x along and y across; columns read y along and
//! x across. That swap is the whole of the difference between wrapping
//! round a shape in lines and wrapping round it in columns, so one band
//! scan and one set of shapes serve both.

use std::ops::Range;

use sigil_picture::kurbo::{Point, Rect};

/// Which way a flow's lines run, and so which way its bands stack.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Axis {
    /// Horizontal lines stacking down the page.
    #[default]
    Lines,
    /// Top-to-bottom columns advancing right to left.
    Columns,
}

impl Axis {
    /// The coordinate of `point` the pen travels in.
    pub fn along(self, point: Point) -> f64 {
        match self {
            Self::Lines => point.x,
            Self::Columns => point.y,
        }
    }

    /// The coordinate of `point` the bands stack in.
    pub fn across(self, point: Point) -> f64 {
        match self {
            Self::Lines => point.y,
            Self::Columns => point.x,
        }
    }

    /// What `rect` covers in the pen's coordinate.
    pub fn along_extent(self, rect: Rect) -> Range<f64> {
        match self {
            Self::Lines => rect.x0..rect.x1,
            Self::Columns => rect.y0..rect.y1,
        }
    }

    /// What `rect` covers in the stacking coordinate.
    pub fn across_extent(self, rect: Rect) -> Range<f64> {
        match self {
            Self::Lines => rect.y0..rect.y1,
            Self::Columns => rect.x0..rect.x1,
        }
    }
}
