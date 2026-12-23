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
    let mut whole = BezPath::new();
    for contour in sigil_picture::subpaths(band) {
        let covered = || {
            let place = inside(&contour)?;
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

/// A place in the area one closed `contour` surrounds, as far from its edge
/// as the middle of a line across it is.
fn inside(contour: &BezPath) -> Option<Point> {
    let bounds = contour.bounding_box();
    let mut lines = BezPath::new();
    kurbo::flatten(contour.elements().iter().copied(), bounds.width().max(bounds.height()) * 1e-3, |line| lines.push(line));
    let height = bounds.center().y;
    let mut across: Vec<f64> = lines
        .segments()
        .filter(|line| (line.start().y <= height) != (line.end().y <= height))
        .map(|line| line.start().lerp(line.end(), (height - line.start().y) / (line.end().y - line.start().y)).x)
        .collect();
    across.sort_by(f64::total_cmp);
    let (left, right) = across
        .as_chunks::<2>()
        .0
        .iter()
        .map(|&[left, right]| (left, right))
        .max_by(|one, other| (one.1 - one.0).total_cmp(&(other.1 - other.0)))?;
    Some(Point::new(f64::midpoint(left, right), height))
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
    fn four_times_the_corners_take_no_more_than_a_few_times_as_long() {
        let shortest = |teeth: usize| {
            let star = toothed(teeth, 0.9);
            let taken = (0..3).map(|_| {
                let start = std::time::Instant::now();
                assert_eq!(sigil_picture::subpaths(&moved(&star, 1.0, Join::Miter)).len(), 1);
                start.elapsed().as_secs_f64()
            });
            taken.fold(f64::INFINITY, f64::min)
        };
        let (few, many) = (shortest(500), shortest(2000));
        assert!(many < few * 10.0, "{few} s for 1000 corners and {many} s for 4000");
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
