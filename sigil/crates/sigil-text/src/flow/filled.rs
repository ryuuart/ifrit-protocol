//! Any filled outline as a shape text stands off: several sub-paths,
//! curves, either fill rule, so holes and concave gaps stay open to text.
//!
//! The outline is flattened once to polygons. A band is answered off the
//! polygons by the band scan, and a margin is answered exactly for those
//! polygons: the points within a margin of a filled polygon are the
//! polygon and the capsule a disc sweeps along each of its edges, so the
//! grown shape's stretch in a band is the polygon's joined with each
//! capsule's. No grown outline is ever built, so a margin that changes
//! every frame costs nothing extra.

use std::ops::Range;
use std::sync::Arc;

use sigil_picture::kurbo::{BezPath, Circle, Ellipse, PathEl, Point, Rect, Shape, flatten};
use sigil_picture::peniko::Fill;

use crate::flow::band_scan::{BAND_EPSILON, band_occupancy, merge};
use crate::flow::swept_edge::swept_edge;
use crate::flow::{Axis, FlowShape};

/// How far the polygons may stand off the outline's curves: half a unit.
/// Standing text off a shape needs a couple of units of fidelity, not the
/// accuracy of drawing it.
pub const FLATTEN_TOLERANCE: f64 = 0.5;

/// How closely an oval's own curves follow the true ellipse before they
/// are flattened.
const ELLIPSE_TOLERANCE: f64 = 0.01;

/// A filled outline, flattened and kept.
///
/// Every sub-path is read as closed: one left open is filled as if its
/// ends were joined, as the fill rule fills it, and its margin runs along
/// that join too.
#[derive(Clone, Debug, PartialEq)]
pub struct Filled {
    polygons: Vec<Vec<Point>>,
    fill: Fill,
    bounds: Rect,
}

impl Filled {
    /// The region `path` encloses under `fill`.
    pub fn new(path: &BezPath, fill: Fill) -> Self {
        let mut polygons = Vec::new();
        let mut polygon: Vec<Point> = Vec::new();
        let mut finish = |polygon: &mut Vec<Point>| {
            let mut points = std::mem::take(polygon);
            if points.len() > 1 && points.first() == points.last() {
                points.pop();
            }
            // Fewer than three points enclose nothing.
            if points.len() >= 3 {
                polygons.push(points);
            }
        };
        flatten(
            path.elements().iter().copied(),
            FLATTEN_TOLERANCE,
            |element| match element {
                PathEl::MoveTo(point) => {
                    finish(&mut polygon);
                    polygon.push(point);
                }
                PathEl::LineTo(point) => polygon.push(point),
                PathEl::ClosePath => finish(&mut polygon),
                PathEl::QuadTo(..) | PathEl::CurveTo(..) => {}
            },
        );
        finish(&mut polygon);
        Self {
            polygons,
            fill,
            bounds: path.bounding_box(),
        }
    }

    /// The oval inscribed in `bounds`. One that is not round is answered
    /// off its outline, because a disc's growth of an oval is not an oval
    /// and scaling the axes to fake one overshoots on one axis and falls
    /// short on the other; a round one is better answered by
    /// [`Circle`], as [`ellipse`]
    /// chooses.
    pub fn oval(bounds: Rect) -> Self {
        Self::new(&Ellipse::from_rect(bounds).to_path(ELLIPSE_TOLERANCE), Fill::NonZero)
    }

    /// The polygons the outline flattened to, each closed from its last
    /// point to its first.
    pub fn polygons(&self) -> &[Vec<Point>] {
        &self.polygons
    }

    pub fn fill(&self) -> Fill {
        self.fill
    }
}

impl FlowShape for Filled {
    fn occupied(&self, axis: Axis, band: Range<f64>, margin: f64) -> Vec<Range<f64>> {
        let mut occupied = band_occupancy(&self.polygons, self.fill, axis, band.clone());
        if margin > 0.0 {
            for polygon in &self.polygons {
                let following = polygon.iter().cycle().skip(1);
                occupied.extend(
                    polygon
                        .iter()
                        .zip(following)
                        .filter_map(|(from, to)| swept_edge(*from, *to, margin, axis, band.clone())),
                );
            }
        }
        merge(occupied)
    }

    fn bounds(&self) -> Rect {
        self.bounds
    }
}

/// The oval inscribed in `bounds` as a shape: a [`Circle`] answered in
/// closed form when it is round to within a hundredth of a unit, and its
/// flattened outline otherwise.
pub fn ellipse(bounds: Rect) -> Arc<dyn FlowShape> {
    let bounds = bounds.abs();
    if (bounds.width() - bounds.height()).abs() <= BAND_EPSILON {
        let radius = bounds.width().min(bounds.height()) * 0.5;
        Arc::new(Circle::new(bounds.center(), radius))
    } else {
        Arc::new(Filled::oval(bounds))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn triangle() -> BezPath {
        let mut path = BezPath::new();
        path.move_to((0.0, 0.0));
        path.line_to((100.0, 0.0));
        path.line_to((0.0, 100.0));
        path
    }

    #[test]
    fn an_open_sub_path_is_filled_and_stood_off_as_if_closed() {
        let shape = Filled::new(&triangle(), Fill::NonZero);
        assert_eq!(shape.polygons().len(), 1);
        // The band [40, 50] meets the hypotenuse x + y = 100 at x = 60
        // at its top.
        assert_eq!(shape.occupied(Axis::Lines, 40.0..50.0, 0.0), [0.0..60.0]);
        // With a margin of ten the hypotenuse's capsule reaches ten root
        // two further along, the join included.
        let grown = shape.occupied(Axis::Lines, 40.0..50.0, 10.0);
        assert_eq!(grown.len(), 1);
        assert!((grown[0].end - (60.0 + 10.0 * 2f64.sqrt())).abs() < 1e-9, "{grown:?}");
        assert!((grown[0].start + 10.0).abs() < 1e-9, "{grown:?}");
    }

    #[test]
    fn a_margin_grows_an_even_odd_ring_outwards_and_shrinks_its_hole() {
        use sigil_picture::kurbo::Circle;
        let mut ring = Circle::new((200.0, 150.0), 100.0).to_path(1e-3);
        ring.extend(Circle::new((200.0, 150.0), 50.0).to_path(1e-3));
        let shape = Filled::new(&ring, Fill::EvenOdd);
        // Through the centre the ring is [100, 150] and [250, 300]; ten of
        // margin takes ten more on every side of each, the hole's included.
        let grown = shape.occupied(Axis::Lines, 149.0..151.0, 10.0);
        let wanted = [90.0..160.0, 240.0..310.0];
        assert_eq!(grown.len(), 2, "{grown:?}");
        for (given, wanted) in grown.iter().zip(wanted) {
            // Within the flattening tolerance and the band's own depth.
            assert!(
                (given.start - wanted.start).abs() <= FLATTEN_TOLERANCE + 0.1
                    && (given.end - wanted.end).abs() <= FLATTEN_TOLERANCE + 0.1,
                "{grown:?}"
            );
        }
    }

    #[test]
    fn a_round_ellipse_is_a_circle_and_a_long_one_is_its_outline() {
        let round = ellipse(Rect::new(0.0, 0.0, 50.0, 50.0));
        assert_eq!(round.occupied(Axis::Lines, 20.0..30.0, 0.0), [0.0..50.0]);
        let long = ellipse(Rect::new(0.0, 0.0, 200.0, 50.0));
        let through = long.occupied(Axis::Lines, 24.0..26.0, 0.0);
        assert!(
            (through[0].start).abs() < 0.5 && (through[0].end - 200.0).abs() < 0.5,
            "{through:?}"
        );
    }
}
