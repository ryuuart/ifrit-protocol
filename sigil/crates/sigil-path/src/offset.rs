use kurbo::{BezPath, Cap, Join, Shape, Stroke, StrokeOpts};
use peniko::Fill;
use sigil_core::{Error, Result};

use crate::combine::{Operation, combine};

/// How far the moved edge may stand from where it should, as a share of the
/// size of the area and the distance it is moved.
const ACCURACY: f64 = 1e-5;

/// The path round the area `path` fills by the rule `fill`, its edge moved
/// `distance` outward, or inward where that is less than nought.
///
/// `join` is how the edge goes round a corner it opens, as a stroke goes
/// round one, and a mitre longer than `miter_limit` allows is cut to a
/// bevel. A hole closes up as the area grows, and an area no wider than
/// twice the distance goes when it shrinks. The result is as [`combine`]'s.
///
/// Refuses a coordinate or a distance that is not finite, and a mitre limit
/// that is not at least 1.
pub fn offset(path: &BezPath, fill: Fill, distance: f64, join: Join, miter_limit: f64) -> Result<BezPath> {
    if !distance.is_finite() {
        return Err(Error::new(format!("'distance' is a finite number, not {distance}")));
    }
    if !(miter_limit >= 1.0 && miter_limit.is_finite()) {
        return Err(Error::new(format!("'miter_limit' is a finite number of at least 1, not {miter_limit}")));
    }
    // Only the edge of the area is moved: a line the path draws inside
    // itself is no edge.
    let area = combine(Operation::Unite, &[(path, fill)])?;
    if distance == 0.0 || area.is_empty() {
        return Ok(area);
    }
    // kurbo's expand_path moves each curve sideways by itself and leaves the
    // loops it makes at an inward corner and past a tight bend. The band a
    // stroke covers has no such loops once it is filled, and is added to the
    // area or taken off it.
    let stroke = Stroke::new(2.0 * distance.abs()).with_caps(Cap::Butt).with_join(join).with_miter_limit(miter_limit);
    let bounds = area.bounding_box();
    let accuracy = (bounds.width().max(bounds.height()) + distance.abs()) * ACCURACY;
    let band = kurbo::stroke(&area, &stroke, &StrokeOpts::default(), accuracy);
    let operation = if distance > 0.0 { Operation::Unite } else { Operation::Subtract };
    combine(operation, &[(&area, Fill::NonZero), (&band, Fill::NonZero)])
}

#[cfg(test)]
mod tests {
    use std::f64::consts::PI;

    use super::*;
    use crate::testing::{ellipse, near, square, svg};

    fn moved(path: &BezPath, distance: f64, join: Join) -> BezPath {
        offset(path, Fill::NonZero, distance, join, 4.0).unwrap()
    }

    #[test]
    fn a_square_grows_by_its_join_and_shrinks_to_a_square() {
        let square = square(0.0, 0.0, 10.0);
        near(moved(&square, 1.0, Join::Miter).area(), 144.0, 1e-4);
        near(moved(&square, 1.0, Join::Round).area(), 140.0 + PI, 1e-2);
        near(moved(&square, 1.0, Join::Bevel).area(), 142.0, 1e-4);
        for join in [Join::Miter, Join::Round, Join::Bevel] {
            near(moved(&square, -1.0, join).area(), 64.0, 1e-4);
        }
        assert_eq!(moved(&square, -5.5, Join::Miter), BezPath::new());
        near(moved(&square, 0.0, Join::Miter).area(), 100.0, 1e-9);
    }

    #[test]
    fn a_circle_moves_to_another_circle_at_any_size() {
        for size in [1e-3, 1.0, 50.0, 1e5] {
            for share in [0.5, -0.5, -0.9] {
                let moved = moved(&ellipse(0.0, 0.0, size), size * share, Join::Miter);
                for segment in moved.segments() {
                    for step in 0..8 {
                        let place = kurbo::ParamCurve::eval(&segment, f64::from(step) / 8.0).to_vec2().hypot() / size;
                        near(place, 1.0 + share, 1e-3);
                    }
                }
            }
        }
    }

    #[test]
    fn every_place_on_a_rounded_offset_is_the_distance_away() {
        let waisted = svg("M0 0 C40 -30 60 30 100 0 C130 40 70 50 100 100 C60 70 40 130 0 100 L30 50 Z");
        let mut lines = BezPath::new();
        kurbo::flatten(waisted.elements().iter().copied(), 1e-3, |element| lines.push(element));
        for distance in [12.0, -8.0, 40.0] {
            let moved = moved(&waisted, distance, Join::Round);
            assert!(!moved.is_empty());
            for segment in moved.segments() {
                for step in 0..8 {
                    let place = kurbo::ParamCurve::eval(&segment, f64::from(step) / 8.0);
                    let apart = lines.segments().map(|line| kurbo::ParamCurveNearest::nearest(&line, place, 1e-6).distance_sq);
                    near(apart.fold(f64::INFINITY, f64::min).sqrt(), distance.abs(), 0.05);
                }
            }
        }
    }

    #[test]
    fn a_ring_grows_into_its_hole() {
        let mut ring = square(0.0, 0.0, 30.0);
        ring.extend(square(10.0, 10.0, 10.0).reverse_subpaths());
        near(moved(&ring, 2.0, Join::Miter).area(), 34.0 * 34.0 - 36.0, 1e-4);
        near(moved(&ring, -2.0, Join::Miter).area(), 26.0 * 26.0 - 14.0 * 14.0, 1e-4);
        near(moved(&ring, 6.0, Join::Miter).area(), 42.0 * 42.0, 1e-4);
    }

    #[test]
    fn the_lines_a_star_draws_inside_itself_are_no_edge() {
        let star = svg("M50 0 L79 91 L2 35 L98 35 L21 91 Z");
        let inward = moved(&star, -5.0, Join::Miter);
        assert_eq!(sigil_picture::subpaths(&inward).len(), 1);
        // By the other rule its middle is a hole, and each arm shrinks apart.
        let arms = offset(&star, Fill::EvenOdd, -2.0, Join::Miter, 4.0).unwrap();
        assert_eq!(sigil_picture::subpaths(&arms).len(), 5);
    }

    #[test]
    fn numbers_that_cannot_serve_are_refused_by_name() {
        let square = square(0.0, 0.0, 10.0);
        let refusal = |distance, limit| offset(&square, Fill::NonZero, distance, Join::Miter, limit).unwrap_err();
        assert!(refusal(f64::NAN, 4.0).message().contains("'distance'"));
        assert!(refusal(1.0, 0.5).message().contains("'miter_limit'"));
        assert!(offset(&square, Fill::NonZero, f64::MAX, Join::Miter, 4.0).is_err());
        assert_eq!(offset(&BezPath::new(), Fill::NonZero, 3.0, Join::Miter, 4.0).unwrap(), BezPath::new());
    }
}
