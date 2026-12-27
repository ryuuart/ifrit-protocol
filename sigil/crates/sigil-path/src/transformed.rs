use kurbo::{BezPath, Line, ParamCurve, PathEl, PathSeg, Point, Shape};
use sigil_core::{Error, Result};

use crate::combine::check_finite;

/// How many pieces the larger side of a path's bounds is as long as, where
/// no length is given for one.
const PIECES: f64 = 64.0;

/// How many pieces a path is cut into at the most.
const MOST: f64 = 1e6;

/// How accurately a segment is measured and cut, as a share of the length
/// of a piece.
const ACCURACY: f64 = 1e-3;

/// `path` with its places moved by `rule`, which is handed all of them at
/// once, in the order the path goes, and moves each where it will.
///
/// Every segment longer than `step` is cut first into pieces no longer than
/// that, all of a length, the line that closes a subpath among them. So a
/// straight side bends where the rule bends the plane, in short lines, and
/// a curve stays a curve through the places its own ends and control points
/// are moved to, which stand near enough to it to go where it goes. Until a
/// `step` is given it is a 64th of the larger side of the path's bounds.
///
/// A closed subpath stays closed. One whose last segment ends where it began
/// ends there afterwards too, though a rule answer otherwise for the one
/// place met twice. A path with nothing in it is not asked about.
///
/// kurbo moves a path by an affine map alone, which carries lines to lines
/// and needs none of this.
///
/// Refuses a coordinate that is not finite, given or answered, and a `step`
/// that is not above nought or so short that the pieces are past counting.
pub fn transformed(path: &BezPath, step: Option<f64>, rule: impl FnOnce(&mut [Point])) -> Result<BezPath> {
    check_finite(path)?;
    let step = match step {
        Some(step) if !(step > 0.0 && sigil_picture::length(path) / step <= MOST) => {
            return Err(Error::new(format!("'step' is a distance above 0, and a millionth of the path or more, not {step}")));
        }
        Some(step) => step,
        None => {
            let bounds = path.bounding_box();
            bounds.width().max(bounds.height()) / PIECES
        }
    };
    let mut elements: Vec<PathEl> = Vec::new();
    // The elements that end on the place their subpath began at, each with that of the move there.
    let mut returns = Vec::new();
    for subpath in sigil_picture::subpaths(path) {
        let began = elements.len();
        let (mut start, mut here) = (Point::ORIGIN, Point::ORIGIN);
        for element in subpath.elements() {
            let segment = match *element {
                PathEl::MoveTo(to) => {
                    (start, here) = (to, to);
                    elements.push(*element);
                    continue;
                }
                PathEl::ClosePath => {
                    if here == start {
                        returns.push((elements.len() - 1, began));
                    } else {
                        // Closing draws the last of these.
                        cut(PathSeg::Line(Line::new(here, start)), step, &mut elements);
                        elements.pop();
                    }
                    elements.push(PathEl::ClosePath);
                    continue;
                }
                PathEl::LineTo(to) => PathSeg::Line(Line::new(here, to)),
                PathEl::QuadTo(control, to) => PathSeg::Quad(kurbo::QuadBez::new(here, control, to)),
                PathEl::CurveTo(first, second, to) => PathSeg::Cubic(kurbo::CubicBez::new(here, first, second, to)),
            };
            cut(segment, step, &mut elements);
            here = segment.end();
        }
    }
    let mut places: Vec<Point> = elements.iter_mut().flat_map(points).map(|point| *point).collect();
    if places.is_empty() {
        return Ok(BezPath::new());
    }
    rule(&mut places);
    if places.iter().any(|place| !place.is_finite()) {
        return Err(Error::new("the function moved a place of the path to a coordinate that is not a finite number"));
    }
    elements.iter_mut().flat_map(points).zip(places).for_each(|(point, place)| *point = place);
    for (last, began) in returns {
        let start = points(&mut elements[began]).next().map(|point| *point);
        if let (Some(end), Some(start)) = (points(&mut elements[last]).last(), start) {
            *end = start;
        }
    }
    Ok(BezPath::from_vec(elements))
}

/// Adds `segment` to `elements` in as many pieces of one length as leave
/// none longer than `step`.
fn cut(segment: PathSeg, step: f64, elements: &mut Vec<PathEl>) {
    let accuracy = step * ACCURACY;
    let length = if step > 0.0 { sigil_picture::segment_length(segment, accuracy) } else { 0.0 };
    // Rounding makes no piece more.
    let pieces = (length / step - ACCURACY).ceil().max(1.0);
    let mut from = 0.0;
    for piece in 1..pieces as usize {
        let share = piece as f64 / pieces;
        let to = if matches!(segment, PathSeg::Line(_)) { share } else { sigil_picture::segment_parameter(segment, length * share, accuracy) };
        elements.push(segment.subsegment(from..to).as_path_el());
        from = to;
    }
    let mut last = if from > 0.0 { segment.subsegment(from..1.0) } else { segment }.as_path_el();
    if let Some(end) = points(&mut last).last() {
        *end = segment.end();
    }
    elements.push(last);
}

/// The points an element is written with, its control points before its end.
fn points(element: &mut PathEl) -> impl Iterator<Item = &mut Point> {
    let (first, second, end) = match element {
        PathEl::MoveTo(end) | PathEl::LineTo(end) => (None, None, Some(end)),
        PathEl::QuadTo(control, end) => (Some(control), None, Some(end)),
        PathEl::CurveTo(first, second, end) => (Some(first), Some(second), Some(end)),
        PathEl::ClosePath => (None, None, None),
    };
    first.into_iter().chain(second).chain(end)
}

#[cfg(test)]
mod tests {
    use std::f64::consts::PI;

    use kurbo::{Affine, ParamCurveArclen, Vec2};

    use super::*;
    use crate::testing::{Scatter, ellipse, near, square, svg};

    /// A rule that sends one place to another.
    fn each(rule: impl Fn(Point) -> Point) -> impl FnOnce(&mut [Point]) {
        move |places| places.iter_mut().for_each(|place| *place = rule(*place))
    }

    /// The largest of how far every place on `path` is from where `gap` has it.
    fn farthest(path: &BezPath, gap: impl Fn(Point) -> f64) -> f64 {
        path.segments().flat_map(|segment| (0..=8).map(move |share| segment.eval(f64::from(share) / 8.0))).map(gap).fold(0.0, f64::max)
    }

    /// A turn about the origin that is `turn` radians there and none a hundred units away.
    fn twirl(turn: f64) -> impl Fn(Point) -> Point {
        move |place| (Affine::rotate(turn * (1.0 - place.to_vec2().hypot() / 100.0))) * place
    }

    #[test]
    fn a_straight_side_bends_and_the_side_that_closes_does_too() {
        // The columns of the plane are laid round the origin, so a level side is an arc.
        let bent = each(|place| (Vec2::from_angle(place.x / 100.0) * (100.0 + place.y)).to_point());
        let strip = svg("M0 0 L100 0 L100 20 L0 20 Z");
        let moved = transformed(&strip, None, bent).unwrap();
        assert!(sigil_picture::is_closed(&moved));
        near(moved.area().abs(), (120.0_f64.powi(2) - 100.0_f64.powi(2)) / 2.0, 0.1);
        let off = |place: Point| {
            let (turn, radius) = (place.to_vec2().atan2(), place.to_vec2().hypot());
            [turn.abs() * 100.0, (turn - 1.0).abs() * 100.0, (radius - 100.0).abs(), (radius - 120.0).abs()].into_iter().fold(f64::INFINITY, f64::min)
        };
        assert!(farthest(&moved, off) < 0.01);
        let triangle = transformed(&svg("M0 0 L50 0 L0 80 Z"), Some(10.0), |_| {}).unwrap();
        assert_eq!(triangle.elements().iter().filter(|element| matches!(element, PathEl::LineTo(_))).count(), 5 + 10 + 7);
        near(triangle.area(), 2000.0, 1e-9);
    }

    #[test]
    fn a_curve_goes_where_the_plane_goes_and_is_still_curves() {
        // Each place as far out again as its distance from the origin squared: a circle is another circle,
        // and one off the middle is what the lines that stand for it finely come to.
        let blown = |place: Point| (place.to_vec2() * (place.to_vec2().hypot() / 50.0)).to_point();
        let round = transformed(&ellipse(0.0, 0.0, 80.0), None, each(blown)).unwrap();
        assert!(farthest(&round, |place| (place.to_vec2().hypot() - 128.0).abs()) < 0.03);
        assert!(!round.elements().iter().any(|element| matches!(element, PathEl::LineTo(_))));
        for rule in [Box::new(blown) as Box<dyn Fn(Point) -> Point>, Box::new(twirl(1.5))] {
            let given = ellipse(40.0, 10.0, 30.0);
            let moved = transformed(&given, None, each(&rule)).unwrap();
            let mut fine = BezPath::from_vec(vec![PathEl::MoveTo(rule(given.segments().next().unwrap().start()))]);
            sigil_picture::points(&given, 1e-5).into_iter().skip(1).for_each(|place| fine.line_to(rule(place)));
            fine.close_path();
            near(moved.area(), fine.area(), 0.05);
            near(sigil_picture::length(&moved), sigil_picture::length(&fine), 0.05);
        }
    }

    #[test]
    fn a_rule_that_keeps_lines_straight_answers_what_an_affine_map_does() {
        let map = Affine::new([1.1, 0.3, -0.4, 0.8, 12.0, -7.0]);
        let mut ring = ellipse(0.0, 0.0, 50.0);
        ring.extend(square(-20.0, -20.0, 40.0).reverse_subpaths());
        let (moved, meant) = (transformed(&ring, Some(3.0), each(|place| map * place)).unwrap(), map * ring);
        let areas = |path: &BezPath| sigil_picture::subpaths(path).iter().map(Shape::area).collect::<Vec<_>>();
        assert_eq!(areas(&moved).len(), 2);
        areas(&moved).into_iter().zip(areas(&meant)).for_each(|(found, meant)| near(found, meant, 1e-6));
        near(sigil_picture::length(&moved), sigil_picture::length(&meant), 1e-3);
    }

    #[test]
    fn no_piece_is_longer_than_the_step_and_what_is_short_is_not_cut() {
        let path = svg("M0 0 L30 0 Q60 0 60 40 C60 90 0 90 0 40 M5 5 L6 5");
        for step in [0.5, 7.0, 25.0] {
            let cut = transformed(&path, Some(step), |_| {}).unwrap();
            assert!(cut.segments().all(|piece| piece.arclen(1e-6) <= step * 1.01));
        }
        assert_eq!(transformed(&path, Some(200.0), |_| {}).unwrap(), path);
        // A level side that is just so many steps long is so many pieces.
        assert_eq!(transformed(&svg("M0.1 0 L30.1 0"), Some(0.1), |_| {}).unwrap().segments().count(), 300);
    }

    #[test]
    fn a_closed_outline_closes_even_where_a_rule_answers_by_chance() {
        let mut scatter = Scatter(3);
        for path in [ellipse(0.0, 0.0, 50.0), svg("M0 0 L50 0 L50 50 L0 0 Z L-20 9")] {
            let subpaths = sigil_picture::subpaths(&path);
            let moved = transformed(&path, None, |places| {
                places.iter_mut().for_each(|place| *place += Vec2::new(scatter.next(), scatter.next()) / 50.0);
            });
            let moved = sigil_picture::subpaths(&moved.unwrap());
            assert_eq!(moved.len(), subpaths.len());
            let edge: Vec<PathSeg> = moved[0].segments().collect();
            assert_eq!(moved[0].elements().last(), Some(&PathEl::ClosePath));
            assert_eq!(edge[0].start(), edge[edge.len() - 1].end());
            // The end of the last segment is the start, so closing it draws no line of its own.
            assert_eq!(edge.len(), moved[0].elements().len() - 2);
        }
    }

    #[test]
    fn a_curve_that_goes_back_along_itself_is_as_long_when_nothing_is_moved() {
        for (control, end) in (-6..=6).flat_map(|control| (-6..=6).map(move |end| (control * 20, end * 20))) {
            let path = svg(&format!("M0 0 Q{control} 0 {end} 0"));
            let moved = transformed(&path, None, |_| {}).unwrap();
            near(sigil_picture::length(&moved), sigil_picture::length(&path), 0.01);
            assert!(transformed(&moved, Some(1.0), |_| {}).is_ok());
        }
    }

    #[test]
    fn nothing_is_not_asked_about_and_what_cannot_serve_is_refused() {
        assert_eq!(transformed(&BezPath::new(), None, |_| panic!("there is no place")).unwrap(), BezPath::new());
        let path = square(0.0, 0.0, 10.0);
        for step in [0.0, -1.0, f64::NAN, 1e-9] {
            assert!(transformed(&path, Some(step), |_| {}).unwrap_err().message().contains("'step'"), "{step}");
        }
        assert_eq!(transformed(&path, Some(f64::INFINITY), |_| {}).unwrap(), path);
        assert!(transformed(&path, None, |places| places[3].x = f64::NAN).unwrap_err().message().contains("finite"));
        // All of it in one place, which is no size to cut by.
        assert_eq!(transformed(&svg("M3 3 L3 3 Z"), None, each(|place| place + Vec2::new(PI, 0.0))).unwrap().elements().len(), 3);
    }
}
