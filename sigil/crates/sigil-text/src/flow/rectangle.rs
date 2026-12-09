//! A rectangle filled with lines, and a rectangle filled with columns.
//!
//! These are the block a paragraph is classically set in: every band one
//! interval the full measure, until a band would pass the far edge.

use sigil_picture::kurbo::{Point, Rect};

use crate::flow::band_scan::BAND_EPSILON;
use crate::flow::{Band, Flow, Interval};

/// Horizontal lines stacked down the rectangle, each the rectangle's full
/// width, the pen on a baseline `ascent` below the band's top. The flow
/// ends at the first band that would pass the bottom; a rectangle with an
/// infinite bottom never ends, which is an unbounded column.
impl Flow for Rect {
    fn band(&self, band: &Band) -> Option<Vec<Interval>> {
        let top = self.y0 + f64::from(band.start);
        if top + f64::from(band.depth) > self.y1 + BAND_EPSILON {
            return None;
        }
        let origin = Point::new(self.x0, top + f64::from(band.ascent));
        Some(vec![Interval::line(origin, self.width() as f32)])
    }

    fn uniform(&self) -> bool {
        true
    }
}

/// Top-to-bottom columns in a rectangle, advancing right to left from its
/// right edge, as a book set vertically is. Each band is one column the
/// rectangle's full height; the band's depth is the column's width, and
/// the pen runs down the column's central axis, which is what a glyph
/// shaped for vertical text centres itself on, so the ascent is not read.
/// The flow ends at the first column that would pass the left edge.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Columns(pub Rect);

impl Flow for Columns {
    fn band(&self, band: &Band) -> Option<Vec<Interval>> {
        let Self(bounds) = self;
        let depth = f64::from(band.depth);
        let right = bounds.x1 - f64::from(band.start);
        if right - depth < bounds.x0 - BAND_EPSILON {
            return None;
        }
        let origin = Point::new(right - depth * 0.5, bounds.y0);
        Some(vec![Interval::column(origin, bounds.height() as f32)])
    }

    fn uniform(&self) -> bool {
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_endless_rectangle_never_runs_out() {
        let column = Rect::new(0.0, 0.0, 200.0, f64::INFINITY);
        let far = column.band(&Band::uniform(100_000, 20.0, 15.0)).unwrap();
        assert_eq!(far, [Interval::line(Point::new(0.0, 2_000_015.0), 200.0)]);
    }

    #[test]
    fn columns_run_down_their_axes_from_the_right_until_the_left_edge() {
        let flow = Columns(Rect::new(10.0, 20.0, 110.0, 320.0));
        let first = flow.band(&Band::uniform(0, 20.0, 0.0)).unwrap();
        assert_eq!(first, [Interval::column(Point::new(100.0, 20.0), 300.0)]);
        let fifth = flow.band(&Band::uniform(4, 20.0, 0.0)).unwrap();
        assert_eq!(fifth, [Interval::column(Point::new(20.0, 20.0), 300.0)]);
        assert_eq!(flow.band(&Band::uniform(5, 20.0, 0.0)), None);
        assert!(flow.uniform());
    }
}
