//! An outline read rather than drawn: the subpaths it is made of, the
//! straight lines that stand for its curves, and the place a distance along
//! it comes to.

use kurbo::{BezPath, Ellipse, ParamCurve, ParamCurveArclen, ParamCurveDeriv, PathEl, PathSeg, Point, Shape, Vec2};

use crate::outline_tolerance;

/// The accuracy arc lengths along an outline are measured to, in its units.
const ARCLEN_ACCURACY: f64 = 1e-3;

/// How much shorter than a segment's longest leg a difference is when it
/// says nothing of where the segment heads.
const NO_HEADING: f64 = 1e-9;

/// An ellipse about `center`, closed.
///
/// workaround: kurbo writes an ellipse as an arc once round, which comes
/// back to where it began and is left open there, so a stroke of it has two
/// ends and no join.
pub fn ellipse(center: Point, radii: Vec2) -> BezPath {
    let ellipse = Ellipse::new(center, radii, 0.0);
    let mut path = ellipse.to_path(outline_tolerance(ellipse.bounding_box()));
    path.close_path();
    path
}

/// The subpaths of `path`, each an outline of its own that begins with a
/// move. What follows a closed subpath with no move of its own goes on from
/// where that one began.
pub fn subpaths(path: &BezPath) -> Vec<BezPath> {
    let mut subpaths: Vec<Vec<PathEl>> = Vec::new();
    let mut start = Point::ORIGIN;
    let mut open = false;
    for element in path.elements() {
        if let PathEl::MoveTo(point) = element {
            start = *point;
        } else if !open {
            subpaths.push(vec![PathEl::MoveTo(start)]);
        }
        match (element, subpaths.last_mut()) {
            (PathEl::MoveTo(_), _) | (_, None) => subpaths.push(vec![*element]),
            (_, Some(subpath)) => subpath.push(*element),
        }
        open = !matches!(element, PathEl::ClosePath);
    }
    subpaths.into_iter().map(BezPath::from_vec).collect()
}

/// Whether every subpath of `path` is closed. One with no subpath is not.
pub fn is_closed(path: &BezPath) -> bool {
    let subpaths = subpaths(path);
    !subpaths.is_empty() && subpaths.iter().all(|subpath| subpath.elements().last() == Some(&PathEl::ClosePath))
}

/// The points of the straight lines that stand for `path`, no further from
/// its curves than about `tolerance`. A closed subpath does not say the
/// point it began at again.
pub fn points(path: &BezPath, tolerance: f64) -> Vec<Point> {
    let mut points = Vec::new();
    for subpath in subpaths(path) {
        let first = points.len();
        kurbo::flatten(&subpath, tolerance, |element| match element {
            PathEl::MoveTo(point) | PathEl::LineTo(point) => points.push(point),
            PathEl::ClosePath if points.len() > first + 1 && points.last() == points.get(first) => {
                points.pop();
            }
            _ => {}
        });
    }
    points
}

/// The length of `path`, every subpath end to end.
pub fn length(path: &BezPath) -> f64 {
    path.segments().map(|segment| segment.arclen(ARCLEN_ACCURACY)).sum()
}

/// The point `distance` along `path` and the direction it heads in there,
/// in radians. A distance before the start or past the end is held at that
/// end.
///
/// A segment of no length has no direction, so the heading is that of the
/// segment that ends there, and at the start of the one that begins there. A
/// path that goes nowhere is at its one point, heading along the x axis.
/// `None` for an outline with no point at all.
pub fn sample(path: &BezPath, distance: f64) -> Option<(Point, f64)> {
    let mut remaining = distance.max(0.0);
    let mut last = None;
    for segment in path.segments() {
        let length = segment.arclen(ARCLEN_ACCURACY);
        if length.is_nan() || length <= 0.0 {
            continue;
        }
        if remaining <= length {
            let parameter = segment.inv_arclen(remaining, ARCLEN_ACCURACY);
            return Some((segment.eval(parameter), heading(segment, parameter)));
        }
        remaining -= length;
        last = Some(segment);
    }
    if let Some(segment) = last {
        return Some((segment.end(), heading(segment, 1.0)));
    }
    match path.elements().first() {
        Some(PathEl::MoveTo(point)) => Some((*point, 0.0)),
        _ => None,
    }
}

/// The direction `segment` heads in at `parameter`, in radians.
///
/// Where a control point lies on an end the curve starts or stops there with
/// no speed, and heads as it does beside that end. Along the x axis for a
/// segment that goes nowhere.
pub fn heading(segment: PathSeg, parameter: f64) -> f64 {
    let cubic = segment.to_cubic();
    let velocity = cubic.deriv();
    let change = velocity.deriv();
    let legs = [cubic.p1 - cubic.p0, cubic.p2 - cubic.p1, cubic.p3 - cubic.p2];
    let least = legs.iter().fold(0.0_f64, |longest, leg| longest.max(leg.hypot())) * NO_HEADING;
    // Beside a place where the first differences vanish a curve heads along
    // the next that does not. Going into the place those of even order
    // point the other way.
    let into = if parameter > 0.0 { -1.0 } else { 1.0 };
    [
        velocity.eval(parameter).to_vec2(),
        change.eval(parameter).to_vec2() * into,
        change.p1 - change.p0,
    ]
    .into_iter()
    .find(|difference| difference.hypot() > least)
    .map_or(0.0, Vec2::atan2)
}

#[cfg(test)]
mod tests {
    use std::f64::consts::{FRAC_PI_2, PI};

    use super::*;

    fn path(data: &str) -> BezPath {
        BezPath::from_svg(data).unwrap()
    }

    #[test]
    fn an_ellipse_is_closed_as_a_circle_is() {
        let ellipse = ellipse(Point::new(10.0, 20.0), Vec2::new(5.0, 2.0));
        assert!(is_closed(&ellipse));
        assert_eq!(subpaths(&ellipse).len(), 1);
        assert!((ellipse.area() - 10.0 * PI).abs() < 0.05);
    }

    #[test]
    fn a_path_comes_apart_into_subpaths_that_each_begin_with_a_move() {
        let parts = subpaths(&path("M0 0 L10 0 L10 10 Z L-5 -5 M20 20 L30 20 Z"));
        let written: Vec<String> = parts.iter().map(BezPath::to_svg).collect();
        assert_eq!(written, ["M0,0 L10,0 L10,10 Z", "M0,0 L-5,-5", "M20,20 L30,20 Z"]);
        assert_eq!(parts.iter().map(is_closed).collect::<Vec<_>>(), [true, false, true]);
        assert!(!is_closed(&path("M0 0 L1 0 Z M2 0 L3 0")));
        assert!(!is_closed(&BezPath::new()));
    }

    #[test]
    fn the_points_of_a_path_stand_no_further_from_it_than_the_tolerance() {
        let square = path("M0 0 L10 0 L10 10 L0 10 L0 0 Z M20 0 L30 0");
        assert_eq!(
            points(&square, 0.1).iter().map(|point| (point.x, point.y)).collect::<Vec<_>>(),
            [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0), (20.0, 0.0), (30.0, 0.0)]
        );
        let round = ellipse(Point::ORIGIN, Vec2::new(100.0, 100.0));
        let (coarse, fine) = (points(&round, 1.0), points(&round, 0.01));
        assert!(coarse.len() < fine.len());
        for (points, tolerance) in [(coarse, 1.0), (fine, 0.01)] {
            for (index, point) in points.iter().enumerate() {
                let middle = point.midpoint(points[(index + 1) % points.len()]);
                assert!(100.0 - middle.to_vec2().hypot() < tolerance * 1.2 + 0.02);
            }
        }
    }

    #[test]
    fn a_place_heads_as_the_nearest_part_that_goes_somewhere() {
        for (what, data, distance, expected) in [
            ("a line of no length first", "M5 5 L5 5 L5 15", 0.0, (5.0, 5.0, FRAC_PI_2)),
            ("one between two others", "M0 0 L10 0 L10 0 L10 10", 10.0, (10.0, 0.0, 0.0)),
            ("one last", "M0 0 L0 10 L0 10", 99.0, (0.0, 10.0, FRAC_PI_2)),
            ("a handle on the start", "M0 0 C0 0 0 10 10 10", 0.0, (0.0, 0.0, FRAC_PI_2)),
            ("a handle on the end", "M0 0 C0 10 5 5 5 5", 99.0, (5.0, 5.0, -FRAC_PI_2 / 2.0)),
            ("both handles on the start", "M0 0 C0 0 0 0 0 10", 0.0, (0.0, 0.0, FRAC_PI_2)),
            ("both handles on the end", "M0 0 C0 10 0 10 0 10", 99.0, (0.0, 10.0, FRAC_PI_2)),
            ("a quadratic's on the start", "M0 0 Q0 0 0 10", 0.0, (0.0, 0.0, FRAC_PI_2)),
            ("a quadratic's on the end", "M0 0 Q0 10 0 10", 99.0, (0.0, 10.0, FRAC_PI_2)),
            ("nothing but a point", "M3 4", 7.0, (3.0, 4.0, 0.0)),
            ("a point closed", "M3 4 Z", 0.0, (3.0, 4.0, 0.0)),
        ] {
            let (point, heading) = sample(&path(data), distance).unwrap();
            let (x, y, along) = expected;
            assert!((point - Point::new(x, y)).hypot() < 1e-6, "{what}: {point:?}");
            assert!((heading - along).abs() < 1e-6, "{what}: {heading}");
        }
        assert_eq!(sample(&BezPath::new(), 0.0), None);
    }
}
