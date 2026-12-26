use kurbo::{BezPath, Cap, Join, ParamCurve, ParamCurveNearest, PathSeg, Point, Rect, Shape, Stroke, StrokeOpts, Vec2};
use peniko::Fill;
use sigil_core::{Error, Result};

use crate::combine::{Operation, combine};

/// How far the moved edge may stand from where it should, as a share of the
/// size of the area and the distance it is moved.
const ACCURACY: f64 = 1e-5;

/// How many edges of a long outline are stroked together.
const STRETCH: usize = 8;

/// How many edges an outline has at the most to be stroked whole.
const FEW: usize = 64;

/// How many bands are united at once.
const TOGETHER: usize = 4;

/// The path round the area `path` fills by the rule `fill`, its edge moved
/// `distance` outward, or inward where that is less than nought.
///
/// `join` is how the edge goes round a corner it opens, as a stroke goes
/// round one, and a mitre longer than `miterlimit` allows is cut to a
/// bevel. A hole closes up as the area grows, and an area no wider than
/// twice the distance goes when it shrinks. The result is as [`combine`]'s.
///
/// Refuses a coordinate or a distance that is not finite, and a mitre limit
/// that is not at least 1.
pub fn offset(path: &BezPath, fill: Fill, distance: f64, join: Join, miterlimit: f64) -> Result<BezPath> {
    if !distance.is_finite() {
        return Err(Error::new(format!("'distance' is a finite number, not {distance}")));
    }
    if !(miterlimit >= 1.0 && miterlimit.is_finite()) {
        return Err(Error::new(format!("'miterlimit' is a finite number of at least 1, not {miterlimit}")));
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
    let stroke = Stroke::new(2.0 * distance.abs()).with_caps(Cap::Butt).with_join(join).with_miter_limit(miterlimit);
    let bounds = area.bounding_box();
    let accuracy = (bounds.width().max(bounds.height()) + distance.abs()) * ACCURACY;
    let mut bands = Vec::new();
    for stretch in stretches(&area) {
        let band = kurbo::stroke(&stretch, &stroke, &StrokeOpts::default(), accuracy);
        bands.push(combine(Operation::Unite, &[(&band, Fill::NonZero)])?);
    }
    // The band of an outline of many corners crosses itself at each corner
    // as often as it has others within the distance. United a few at a time
    // with their neighbours, its stretches lose those crossings while there
    // are few of them.
    while bands.len() > 1 {
        let united = bands.chunks(TOGETHER).map(|bands| {
            let bands: Vec<_> = bands.iter().map(|band| (band, Fill::NonZero)).collect();
            combine(Operation::Unite, &bands)
        });
        bands = united.collect::<Result<_>>()?;
    }
    let band = without_false_holes(&bands.pop().unwrap_or_default(), &area, distance.abs());
    let operation = if distance > 0.0 { Operation::Unite } else { Operation::Subtract };
    combine(operation, &[(&area, Fill::NonZero), (&band, Fill::NonZero)])
}

/// The outline of `area` in stretches of a few edges. Each goes on over the
/// first edge of the one after it, so that the corner between them is a
/// corner of one and neither end shows. An outline of [`FEW`] edges stays
/// whole.
fn stretches(area: &BezPath) -> Vec<BezPath> {
    let mut stretches = Vec::new();
    for outline in sigil_picture::subpaths(area) {
        let edges: Vec<PathSeg> = outline.segments().collect();
        if edges.len() <= FEW {
            stretches.push(outline);
            continue;
        }
        for first in (0..edges.len()).step_by(STRETCH) {
            let last = (first + STRETCH).min(edges.len());
            stretches.push(BezPath::from_path_segments((first..=last).map(|edge| edges[edge % edges.len()])));
        }
    }
    stretches
}

/// The places within `distance` of the edge of `area`, from the `band` a
/// stroke of that edge fills, as [`combine`] answers it.
///
/// Moved past the middle of a bend, an edge comes out on the other side
/// running the same way about it, and takes away from the times the band
/// winds round a place what another part of it adds. Where nothing is left
/// the band has a hole that the stroke covers all the same.
fn without_false_holes(band: &BezPath, area: &BezPath, distance: f64) -> BezPath {
    let edges: Vec<(Rect, PathSeg)> = area.segments().map(|edge| (edge.bounding_box(), edge)).collect();
    let contours = sigil_picture::subpaths(band);
    let sides: Vec<(usize, Rect, PathSeg)> = contours
        .iter()
        .enumerate()
        .flat_map(|(index, contour)| contour.segments().map(move |side| (index, side.bounding_box(), side)))
        .collect();
    let mut whole = BezPath::new();
    for (index, contour) in contours.iter().enumerate() {
        let covered = || {
            let place = inside(index, contour.bounding_box(), &sides)?;
            Some(edges.iter().any(|(bounds, edge)| {
                // No nearer than the box round it is, which is quicker to ask.
                let apart = Vec2::new(
                    (bounds.x0 - place.x).max(place.x - bounds.x1).max(0.0),
                    (bounds.y0 - place.y).max(place.y - bounds.y1).max(0.0),
                );
                apart.hypot() < distance && edge.nearest(place, distance * ACCURACY).distance_sq < distance * distance
            }))
        };
        if contour.area() < 0.0 && covered() == Some(true) {
            continue;
        }
        whole.extend(contour);
    }
    whole
}

/// A place in the hole whose edge is the contour numbered `hole`, which has
/// these `bounds`, in the middle of the widest stretch of it at half their
/// height. `sides` are those of every contour of the band, each with the
/// number of its own.
///
/// A hole may hold parts of the band, as that inside the outline of an 8
/// holds the bands of its two counters, and they are no part of it. No two
/// contours cross, so what lies beside the edge of the hole, as far as the
/// next side of any of them, is in it.
fn inside(hole: usize, bounds: Rect, sides: &[(usize, Rect, PathSeg)]) -> Option<Point> {
    let height = bounds.center().y;
    let mut across: Vec<(f64, bool)> = Vec::new();
    for (contour, reach, side) in sides {
        if reach.y0 > height || reach.y1 < height || reach.x1 < bounds.x0 || reach.x0 > bounds.x1 {
            continue;
        }
        let mut lines = BezPath::new();
        kurbo::flatten(side.path_elements(0.0), bounds.width().max(bounds.height()) * ACCURACY, |line| lines.push(line));
        for line in lines.segments().filter(|line| (line.start().y <= height) != (line.end().y <= height)) {
            let share = (height - line.start().y) / (line.end().y - line.start().y);
            across.push((line.start().lerp(line.end(), share).x, *contour == hole));
        }
    }
    across.sort_by(|one, other| one.0.total_cmp(&other.0));
    let mut within = false;
    let mut widest: Option<(f64, f64)> = None;
    for pair in across.windows(2) {
        let [(left, starts), (right, ends)] = [pair[0], pair[1]];
        within ^= starts;
        if within && (starts || ends) && widest.is_none_or(|(from, to)| right - left > to - from) {
            widest = Some((left, right));
        }
    }
    widest.map(|(left, right)| Point::new(f64::midpoint(left, right), height))
}

#[cfg(test)]
mod tests {
    use std::f64::consts::PI;

    use kurbo::Affine;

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
            for share in [0.5, -0.5, -0.9, 1.0, 1.5, 2.0, 3.0, 10.0, 100.0] {
                let moved = moved(&ellipse(0.0, 0.0, size), size * share, Join::Miter);
                for segment in moved.segments() {
                    for step in 0..8 {
                        let place = kurbo::ParamCurve::eval(&segment, f64::from(step) / 8.0).to_vec2().hypot() / size;
                        near(place, 1.0 + share, 1e-3 * (1.0 + share.abs()));
                    }
                }
            }
        }
    }

    #[test]
    fn an_area_moved_inward_past_its_middle_is_gone_however_far() {
        let circle = ellipse(0.0, 0.0, 1.0);
        let flat = Affine::scale_non_uniform(50.0, 20.0) * circle.clone();
        let mut two = ellipse(0.0, 0.0, 20.0);
        two.extend(ellipse(60.0, 0.0, 20.0));
        for share in [-1.01, -1.2, -1.5, -2.0, -3.0, -10.0] {
            for (shape, reach) in [(&circle, 1.0), (&flat, 20.0), (&two, 20.0)] {
                assert_eq!(moved(shape, reach * share, Join::Round), BezPath::new(), "{share} of {reach}");
            }
        }
    }

    #[test]
    fn an_area_moved_outward_further_than_its_holes_and_gaps_reach_is_one() {
        let mut ring = ellipse(0.0, 0.0, 50.0);
        ring.extend(ellipse(0.0, 0.0, 30.0).reverse_subpaths());
        for distance in [31.0, 45.0, 70.0, 200.0] {
            let grown = moved(&ring, distance, Join::Round);
            assert_eq!(sigil_picture::subpaths(&grown).len(), 1);
            near(grown.area(), PI * (50.0 + distance).powi(2), distance);
        }
        let mut two = ellipse(0.0, 0.0, 20.0);
        two.extend(ellipse(60.0, 0.0, 20.0));
        assert_eq!(sigil_picture::subpaths(&moved(&two, 70.0, Join::Round)).len(), 1);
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

    /// A star of `teeth` points, whose inner corners are a share as far out.
    fn toothed(teeth: usize, share: f64) -> BezPath {
        let mut star = BezPath::new();
        for step in 0..2 * teeth {
            let radius = if step % 2 == 0 { 100.0 } else { 100.0 * share };
            let point = Point::ORIGIN + Vec2::from_angle(PI * step as f64 / teeth as f64) * radius;
            if step == 0 { star.move_to(point) } else { star.line_to(point) }
        }
        star.close_path();
        star
    }

    #[test]
    fn an_outline_of_many_edges_moves_as_one_of_few_does() {
        // Curves and lines, corners that open and corners that close.
        let petals: Vec<BezPath> = (0..30)
            .map(|petal| (Vec2::from_angle(f64::from(petal) * PI / 15.0) * 80.0).to_point())
            .map(|center| ellipse(center.x, center.y, 12.0))
            .collect();
        let petals: Vec<_> = petals.iter().map(|petal| (petal, Fill::NonZero)).collect();
        let flower = combine(Operation::Unite, &petals).unwrap();
        for shape in [flower, toothed(40, 0.8)] {
            let edges: Vec<PathSeg> = combine(Operation::Unite, &[(&shape, Fill::NonZero)]).unwrap().segments().collect();
            assert!(edges.len() > FEW);
            for distance in [3.0, -3.0, 25.0] {
                let moved = moved(&shape, distance, Join::Round);
                assert!(!moved.is_empty());
                for segment in moved.segments() {
                    for step in 0..8 {
                        let place = segment.eval(f64::from(step) / 8.0);
                        let apart = edges.iter().map(|edge| edge.nearest(place, 1e-6).distance_sq);
                        near(apart.fold(f64::INFINITY, f64::min).sqrt(), distance.abs(), 0.02);
                    }
                }
            }
        }
    }

    #[test]
    fn four_times_the_corners_are_four_times_the_work() {
        // A band is put together from one stretch by looking at every pair of its edges.
        let pairs = |teeth: usize| {
            let star = toothed(teeth, 0.9);
            assert_eq!(sigil_picture::subpaths(&moved(&star, 1.0, Join::Miter)).len(), 1);
            stretches(&star).iter().map(|stretch| stretch.segments().count().pow(2)).sum::<usize>()
        };
        let (few, many) = (pairs(500), pairs(2000));
        assert!(many <= few * 9 / 2, "{few} pairs for 1000 corners and {many} for 4000");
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
    fn an_outline_with_two_counters_keeps_both() {
        // An 8, whose counters lie one over the other, and an ampersand, whose crossing strokes part them on a slope.
        let eight = svg(
            "M36 39 Q52 45 52 59 Q52 80 28 80 Q4 80 4 59 Q4 45 20 39 Q7 33 7 21 Q7 3 28 3 Q49 3 49 21 Q49 33 36 39 Z \
             M28 12 Q16 12 16 22 Q16 34 28 35 Q40 34 40 22 Q40 12 28 12 Z M28 43 Q13 44 13 58 Q13 71 28 71 Q43 71 43 58 Q43 44 28 43 Z",
        );
        let ampersand = svg(
            "M54 80 L46 70 Q38 80 25 80 Q5 80 5 60 Q5 46 22 37 Q13 27 13 18 Q13 3 29 3 Q44 3 44 17 Q44 29 31 37 L46 56 Q50 50 50 42 \
             L58 42 Q58 54 51 63 L64 80 Z M26 32 Q36 26 36 17 Q36 10 29 10 Q21 10 21 18 Q21 25 26 32 Z \
             M26 43 Q13 50 13 60 Q13 73 26 73 Q35 73 41 64 Z",
        );
        for (name, letter) in [("an 8", eight), ("an ampersand", ampersand)] {
            let area = combine(Operation::Unite, &[(&letter, Fill::NonZero)]).unwrap();
            let edge = sigil_picture::length(&area);
            for distance in [0.5, 1.0, 1.5, 2.5, -0.5, -1.0, -1.5, -2.5] {
                for turned in [0.0, 0.4, PI / 2.0, 2.0] {
                    let moved = moved(&(Affine::rotate(turned) * &letter), distance, Join::Round);
                    let areas: Vec<f64> = sigil_picture::subpaths(&moved).iter().map(Shape::area).collect();
                    assert_eq!(areas.len(), 3, "{name} turned {turned} and moved {distance}: {areas:?}");
                    assert_eq!(areas.iter().filter(|area| **area < 0.0).count(), 2);
                    // The area grows by the length of its edge, but for what the corners make of it.
                    near(moved.area(), area.area() + edge * distance, 8.0 * distance * distance);
                }
            }
        }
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
        assert!(refusal(1.0, 0.5).message().contains("'miterlimit'"));
        assert!(offset(&square, Fill::NonZero, f64::MAX, Join::Miter, 4.0).is_err());
        assert_eq!(offset(&BezPath::new(), Fill::NonZero, 3.0, Join::Miter, 4.0).unwrap(), BezPath::new());
    }
}
