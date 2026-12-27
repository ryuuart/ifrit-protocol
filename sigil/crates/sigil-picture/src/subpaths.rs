//! An outline read rather than drawn: the subpaths it is made of, the
//! straight lines that stand for its curves, the place a distance along it
//! comes to, and what it is to a point beside it.

use kurbo::{
    BezPath, Ellipse, ParamCurve, ParamCurveArclen, ParamCurveDeriv, ParamCurveExtrema, ParamCurveNearest, PathEl, PathSeg, Point, Shape,
    Vec2,
};
use peniko::Fill;

use crate::outline_tolerance;

/// The accuracy arc lengths along an outline are measured to, in its units.
const ARCLEN_ACCURACY: f64 = 1e-3;

/// How much shorter than a segment's longest leg a difference is when it
/// says nothing of where the segment heads.
const NO_HEADING: f64 = 1e-9;

/// How much shorter than the farthest an outline reaches from its first
/// point two of its points stand apart when only rounding parts them, and
/// the finest its curves are taken for lines to.
const ROUNDING: f64 = 1e-9;

/// How far a quadratic stands from one line where it turns, as a share of how
/// far it bends, to be told from one that goes back along itself.
const STRAIGHT: f64 = 1e-6;

/// An ellipse about `center`, closed.
///
/// workaround: kurbo writes an ellipse as an arc once round, which comes
/// back to where it began and is left open there, so a stroke of it has two
/// ends and no join.
pub fn ellipse(center: Point, radii: Vec2) -> BezPath {
    let ellipse = Ellipse::new(center, radii, 0.0);
    let mut path = ellipse.to_path(outline_tolerance(ellipse.bounding_box()));
    path.close_path();
    joined(path)
}

/// `path` with each closed subpath whose last segment comes back to where
/// it began to within rounding ending there exactly, so that closing it
/// adds no line of its own.
pub fn joined(path: BezPath) -> BezPath {
    let mut elements = path.into_elements();
    let mut began = 0;
    for index in 0..elements.len() {
        match elements[index] {
            PathEl::MoveTo(_) => began = index,
            PathEl::ClosePath if index > began => {
                let (PathEl::MoveTo(start), Some(end)) = (elements[began], elements[index - 1].end_point()) else {
                    continue;
                };
                let reach = extent(elements[began..index].iter().filter_map(PathEl::end_point), start);
                if (end - start).hypot() <= reach * ROUNDING {
                    match &mut elements[index - 1] {
                        PathEl::LineTo(end) | PathEl::QuadTo(_, end) | PathEl::CurveTo(_, _, end) => *end = start,
                        PathEl::MoveTo(_) | PathEl::ClosePath => {}
                    }
                }
            }
            _ => {}
        }
    }
    BezPath::from_vec(elements)
}

/// How far from `start` the farthest of `points` is.
fn extent(points: impl Iterator<Item = Point>, start: Point) -> f64 {
    points.fold(0.0, |farthest: f64, point| farthest.max((point - start).hypot()))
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
/// its curves than about `tolerance`, which is taken as no finer than the
/// lines are told apart from the curve by rounding. A closed subpath does
/// not say the point it began at again.
pub fn points(path: &BezPath, tolerance: f64) -> Vec<Point> {
    let bounds = path.bounding_box();
    let tolerance = tolerance.max(bounds.width().max(bounds.height()) * ROUNDING).max(f64::MIN_POSITIVE);
    let mut points: Vec<Point> = Vec::new();
    for subpath in subpaths(path) {
        let first = points.len();
        for element in subpath.elements() {
            let Some(end) = element.end_point() else {
                if points.len() > first + 1 {
                    let start = points[first];
                    leave_out(&mut points, first + 1, start);
                }
                continue;
            };
            if let (PathEl::QuadTo(..) | PathEl::CurveTo(..), Some(start)) = (element, points.last().copied()) {
                let from = points.len();
                kurbo::flatten([PathEl::MoveTo(start), *element], tolerance, |line| {
                    if let PathEl::LineTo(point) = line {
                        points.push(point);
                    }
                });
                // workaround: kurbo may say the end of a curve twice, the
                // first time as a place on the curve that rounding parts from it.
                points.pop();
                leave_out(&mut points, from, end);
            }
            points.push(end);
        }
    }
    points
}

/// Drops the last of `points`, back to the one at `from`, that only
/// rounding parts from `end`.
fn leave_out(points: &mut Vec<Point>, from: usize, end: Point) {
    let reach = extent(points[from.saturating_sub(1)..].iter().copied(), end);
    while points.len() > from && (points[points.len() - 1] - end).hypot() <= reach * ROUNDING {
        points.pop();
    }
}

/// The length of `path`, every subpath end to end.
pub fn length(path: &BezPath) -> f64 {
    path.segments().map(|segment| segment_length(segment, ARCLEN_ACCURACY)).sum()
}

/// The length of one segment, to within about `accuracy`. A segment whose
/// points all coincide has none.
pub fn segment_length(segment: PathSeg, accuracy: f64) -> f64 {
    measurable(segment).map_or(0.0, |segment| segment.arclen(accuracy))
}

/// The parameter of the place `distance` along `segment`, measured as
/// [`segment_length`] measures it and held between its two ends.
pub fn segment_parameter(segment: PathSeg, distance: f64, accuracy: f64) -> f64 {
    measurable(segment).map_or(0.0, |segment| segment.inv_arclen(distance, accuracy))
}

/// `segment` as kurbo can measure it, or `None` where its points coincide.
///
/// workaround: kurbo measures a quadratic by a formula that, along one line
/// and turning back on itself, comes to the logarithm of nought or less where
/// it turns at an end of what is measured. Of a cubic whose points coincide it
/// asks for ever shorter halves, as deep as it goes. So a quadratic all but
/// straight is measured as the cubic that is the same curve, and one point is
/// not measured.
fn measurable(segment: PathSeg) -> Option<PathSeg> {
    let cubic = segment.to_cubic();
    if [cubic.p1, cubic.p2, cubic.p3].iter().all(|point| *point == cubic.p0) {
        return None;
    }
    let PathSeg::Quad(quad) = segment else {
        return Some(segment);
    };
    let (leaves, bends) = (quad.p1 - quad.p0, (quad.p2 - quad.p1) - (quad.p1 - quad.p0));
    // How sharply it turns at its tightest, which no part of it falls below.
    let straight = leaves.cross(bends).abs() <= STRAIGHT * bends.hypot2();
    Some(if straight { PathSeg::Cubic(cubic) } else { segment })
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
        let length = segment_length(segment, ARCLEN_ACCURACY);
        if length <= 0.0 {
            continue;
        }
        if remaining <= length {
            let parameter = segment_parameter(segment, remaining, ARCLEN_ACCURACY);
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

/// Whether `point` is in the area `path` fills by `rule`, every subpath left
/// open closed by a line as a fill closes it. A point on the edge is inside.
pub fn contains(path: &BezPath, point: Point, rule: Fill) -> bool {
    let mut winding = 0;
    let mut on_edge = false;
    for mut subpath in subpaths(path) {
        if subpath.elements().last() != Some(&PathEl::ClosePath) {
            subpath.close_path();
        }
        let bounds = subpath.bounding_box();
        let close = bounds.width().max(bounds.height()) * ROUNDING;
        if !bounds.inflate(close, close).contains(point) {
            continue;
        }
        winding += subpath.segments().map(|segment| passes(segment, point)).sum::<i32>();
        on_edge |= subpath
            .segments()
            .any(|segment| segment.nearest(point, close.max(f64::MIN_POSITIVE)).distance_sq <= close * close);
    }
    on_edge
        || match rule {
            Fill::NonZero => winding != 0,
            Fill::EvenOdd => winding % 2 != 0,
        }
}

/// How many times more `segment` passes upward to the right of `point` than
/// downward, which over a closed subpath is how often it winds round it.
///
/// workaround: kurbo's own winding solves each curve for the height of the
/// point, and at some heights a cubic it solves so has a root too few.
fn passes(segment: PathSeg, point: Point) -> i32 {
    let along = |from: f64, to: f64| {
        let (mut start, mut end) = (segment.eval(from), segment.eval(to));
        let upward = start.y <= point.y && point.y < end.y;
        if !upward && !(end.y <= point.y && point.y < start.y) {
            return 0;
        }
        // Between two extrema the curve goes one way across and one way
        // down, so half of it at a time is left out until what is left lies
        // to one side of the point.
        let (mut from, mut to) = (from, to);
        while start.x.min(end.x) <= point.x && point.x < start.x.max(end.x) {
            let half = f64::midpoint(from, to);
            if half <= from || half >= to {
                break;
            }
            let middle = segment.eval(half);
            if (middle.y <= point.y) == upward {
                (from, start) = (half, middle);
            } else {
                (to, end) = (half, middle);
            }
        }
        if start.x.max(end.x) <= point.x {
            return 0;
        }
        if upward { 1 } else { -1 }
    };
    if let PathSeg::Line(line) = segment {
        // A line is on one side of the point or the other, whichever its ends say.
        let (start, end) = (line.p0, line.p1);
        let side = (end - start).cross(point - start);
        return i32::from(start.y <= point.y && point.y < end.y && side > 0.0)
            - i32::from(end.y <= point.y && point.y < start.y && side < 0.0);
    }
    segment.extrema_ranges().into_iter().map(|range| along(range.start, range.end)).sum()
}

/// The place on `path` nearest to `point`, and how far along it that is, as
/// [`sample`] counts it. Of places as near, the first. The start of a
/// subpath is as far along as the end of the one before it. `None` for an
/// outline with no point at all.
pub fn nearest(path: &BezPath, point: Point) -> Option<(Point, f64)> {
    let mut best: Option<(f64, usize, f64)> = None;
    for (index, segment) in path.segments().enumerate() {
        let near = segment.nearest(point, ARCLEN_ACCURACY);
        if best.is_none_or(|(distance, ..)| near.distance_sq < distance) {
            best = Some((near.distance_sq, index, near.t));
        }
    }
    let Some((_, index, parameter)) = best else {
        return sample(path, 0.0).map(|(point, _)| (point, 0.0));
    };
    let segment = path.segments().nth(index)?;
    let before: f64 = path.segments().take(index).map(|segment| segment_length(segment, ARCLEN_ACCURACY)).sum();
    Some((segment.eval(parameter), before + segment_length(segment.subsegment(0.0..parameter), ARCLEN_ACCURACY)))
}

/// The direction `segment` heads in at `parameter`, in radians.
///
/// Where a control point lies on an end the curve starts or stops there with
/// no speed, and heads as it does beside that end, at the end and however
/// near it. Along the x axis for a
/// segment that goes nowhere.
pub fn heading(segment: PathSeg, parameter: f64) -> f64 {
    let cubic = segment.to_cubic();
    let velocity = cubic.deriv();
    let change = velocity.deriv();
    let legs = [cubic.p1 - cubic.p0, cubic.p2 - cubic.p1, cubic.p3 - cubic.p2];
    let least = legs.iter().fold(0.0_f64, |longest, leg| longest.max(leg.hypot())) * NO_HEADING;
    // Beside a place where the first differences vanish a curve heads along
    // the next that does not. Going into the place those of even order
    // point the other way, and there is no going into the start. A speed
    // grows from nought no slower than as the square of the parameter, so
    // one that says nothing because the curve starts with none does so
    // within the root of what says nothing.
    let into = if parameter > NO_HEADING.sqrt() { -1.0 } else { 1.0 };
    [
        velocity.eval(parameter).to_vec2(),
        change.eval(parameter).to_vec2() * into,
        change.p1 - change.p0,
    ]
    .into_iter()
    .find(|difference| difference.hypot() > least)
    // A nought turned over is below nought, which would head a way straight
    // back at minus a half turn beside an end and at a half turn elsewhere.
    .map_or(0.0, |difference| (difference + Vec2::ZERO).atan2())
}

#[cfg(test)]
mod tests {
    use std::f64::consts::{FRAC_PI_2, PI, TAU};

    use kurbo::Affine;

    use super::*;

    fn path(data: &str) -> BezPath {
        BezPath::from_svg(data).unwrap()
    }

    #[test]
    fn a_quadratic_along_one_line_is_as_long_as_the_way_it_goes_there_and_back() {
        for (control, end) in (-6..=6).flat_map(|control| (-6..=6).map(move |end| (f64::from(control), f64::from(end)))) {
            let across = |turn: f64| Affine::rotate(turn) * Affine::translate((0.1, 0.0));
            for place in [across(0.0), across(0.7)] {
                let quad = kurbo::QuadBez::new(place * Point::ZERO, place * Point::new(control, 0.0), place * Point::new(end, 0.0));
                // It turns where the way it is going comes to nought.
                let turn = control / (2.0 * control - end);
                let far = if turn > 0.0 && turn < 1.0 { control * turn } else { 0.0 };
                let meant = |from: f64, to: f64, turn: bool| if turn { (far - from).abs() + (to - far).abs() } else { (to - from).abs() };
                let whole = PathSeg::Quad(quad);
                assert!((segment_length(whole, 1e-6) - meant(0.0, end, true)).abs() < 1e-5, "{control} {end}");
                // Its pieces add up to it, whichever way rounding has moved their points.
                let cuts = [0.0, 0.25, turn.clamp(0.0, 1.0), 0.75, 1.0];
                let mut cuts = cuts.map(|cut| if cut.is_finite() { cut } else { 0.5 });
                cuts.sort_by(f64::total_cmp);
                let pieces: f64 = cuts.windows(2).map(|cut| segment_length(whole.subsegment(cut[0]..cut[1]), 1e-6)).sum();
                assert!((pieces - meant(0.0, end, true)).abs() < 1e-5, "{control} {end} in pieces");
                for share in [0.2, 0.5, 0.9] {
                    let distance = meant(0.0, end, true) * share;
                    let parameter = segment_parameter(whole, distance, 1e-6);
                    let place = (control * 2.0 * parameter * (1.0 - parameter)) + end * parameter * parameter;
                    let gone = meant(0.0, place, parameter > turn && turn > 0.0 && turn < 1.0);
                    assert!((gone - distance).abs() < 1e-4, "{control} {end} at {share}");
                }
            }
        }
    }

    #[test]
    fn the_ends_of_every_segment_are_as_far_along_as_they_lead_back_from() {
        let outline = path("M0 0 Q5 1 30 0 L40 0 C40 10 60 10 60 0 Q80 0 70 0 Q70 20 90 20");
        for end in outline.segments().flat_map(|segment| [segment.start(), segment.end()]) {
            let (place, distance) = nearest(&outline, end).unwrap();
            assert!((place - end).hypot() < 1e-3 && distance.is_finite());
            assert!((sample(&outline, distance).unwrap().0 - end).hypot() < 0.05, "{end:?} is not {distance} along");
        }
        assert_eq!(nearest(&path("M0 0 Q5 1 30 0"), Point::new(-1.0, -1.0)), Some((Point::ZERO, 0.0)));
    }

    #[test]
    fn a_curve_all_in_one_place_has_no_length_and_no_place_along_it() {
        // Four hundred of them, each of which would be halved twenty times over.
        let point = "C5 5 5 5 5 5".repeat(400);
        let still = path(&format!("M5 5 {point} L8 5"));
        assert_eq!(length(&still), 3.0);
        assert_eq!(sample(&still, 1.0), Some((Point::new(6.0, 5.0), 0.0)));
        assert_eq!(segment_parameter(still.segments().next().unwrap(), 1.0, 1e-3), 0.0);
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
    fn a_closed_curve_says_the_point_it_began_at_once() {
        for index in 0..200 {
            let step = f64::from(index);
            let center = Point::new(3.3 + step * 7.7, -7.1 - step * 0.37);
            let round = ellipse(center, Vec2::new(12.0 + step * 0.3, 5.0 + step * 0.11));
            let turned = Affine::rotate(step) * joined(kurbo::Circle::new(center, 1.0 + step).to_path(0.01));
            for path in [round, turned] {
                let points = points(&path, 0.1);
                for (place, point) in points.iter().enumerate() {
                    let next = points[(place + 1) % points.len()];
                    assert!((*point - next).hypot() > 1e-6, "{index}: {place} of {}: {point:?} {next:?}", points.len());
                }
                let ends: Vec<Point> = path.elements().iter().filter_map(PathEl::end_point).collect();
                assert_eq!(ends.first(), ends.last(), "{index}");
            }
        }
    }

    #[test]
    fn the_lines_of_a_curve_are_no_finer_than_rounding_tells_them_from_it() {
        let round = ellipse(Point::ORIGIN, Vec2::new(100.0, 100.0));
        assert!(points(&round, 1e-300).len() < 100_000);
        assert_eq!(points(&path("M3 3 Z"), 1e-300).len(), 1);
    }

    #[test]
    fn a_point_is_inside_as_a_fill_by_the_rule_covers_it() {
        let ring = path("M0 0H10V10H0Z M3 3H7V7H3Z");
        for (x, y, non_zero, even_odd) in [
            (1.0, 1.0, true, true),
            (5.0, 5.0, true, false),
            (12.0, 5.0, false, false),
            (0.0, 5.0, true, true),
            (10.0, 10.0, true, true),
            (3.0, 5.0, true, true),
            (10.001, 5.0, false, false),
        ] {
            let at = Point::new(x, y);
            assert_eq!((contains(&ring, at, Fill::NonZero), contains(&ring, at, Fill::EvenOdd)), (non_zero, even_odd), "{at:?}");
        }
        // One left open is closed as a fill closes it, whatever follows.
        let open = path("M0 0 L10 0 L10 10 M20 0 L30 0 L30 10");
        assert!(contains(&open, Point::new(8.0, 4.0), Fill::NonZero) && contains(&open, Point::new(28.0, 4.0), Fill::NonZero));
        assert!(!contains(&open, Point::new(2.0, 8.0), Fill::NonZero) && !contains(&open, Point::new(15.0, 1.0), Fill::NonZero));
        assert!(!contains(&BezPath::new(), Point::ORIGIN, Fill::NonZero));
    }

    #[test]
    fn a_point_beside_a_curve_that_loops_or_turns_back_is_inside_as_the_lines_of_it_have_it() {
        for data in ["M1 1C1 0 8 2 6 7Z", "M0 4C0 0 6 1 5 7Z", "M7 1C2 6 0 8 5 7Z", "M0 0C9 8 0 8 8 0Z", "M3 0Q9 4 0 8Z"] {
            let shape = path(data);
            let mut lines = BezPath::new();
            kurbo::flatten(shape.elements().iter().copied(), 1e-5, |element| lines.push(element));
            for step in 0..6400 {
                let at = Point::new(f64::from(step % 80) / 9.0 - 0.05, f64::from(step / 80) / 9.0 + 0.0125);
                if nearest(&shape, at).unwrap().0.distance(at) < 1e-3 {
                    continue;
                }
                assert_eq!(contains(&shape, at, Fill::NonZero), lines.winding(at) != 0, "{data} {at:?}");
            }
        }
    }

    #[test]
    fn the_nearest_place_is_where_a_sample_that_far_along_is() {
        let shape = path("M0 0 L10 0 Q20 0 20 10 Z M40 0 C40 20 60 20 60 0");
        for (x, y) in [(5.0, -3.0), (21.0, 2.0), (9.0, 6.0), (50.0, 30.0), (38.0, 6.0), (30.0, 5.0)] {
            let from = Point::new(x, y);
            let (place, along) = nearest(&shape, from).unwrap();
            let (sampled, _) = sample(&shape, along).unwrap();
            assert!((place - sampled).hypot() < 5e-3, "{from:?}: {place:?} {sampled:?}");
            let gap = (place - from).hypot();
            let closest = (0..4000).map(|step| {
                let (at, _) = sample(&shape, length(&shape) * f64::from(step) / 4000.0).unwrap();
                (at - from).hypot()
            });
            let closest = closest.fold(f64::INFINITY, f64::min);
            assert!((gap - closest).abs() < 0.02, "{from:?}: {gap} {closest}");
        }
        assert_eq!(nearest(&path("M3 4"), Point::ORIGIN), Some((Point::new(3.0, 4.0), 0.0)));
        assert_eq!(nearest(&BezPath::new(), Point::ORIGIN), None);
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

    #[test]
    fn a_place_a_rounding_past_or_short_of_a_corner_heads_along_a_side_that_meets_there() {
        let heptagon: Vec<PathEl> = (0..7)
            .map(|index| Point::ORIGIN + Vec2::from_angle(TAU * f64::from(index) / 7.0) * 100.0)
            .enumerate()
            .map(|(index, at)| if index == 0 { PathEl::MoveTo(at) } else { PathEl::LineTo(at) })
            .chain([PathEl::ClosePath])
            .collect();
        let bevelled = path("M0 18 L18 0 L150 0 L168 18 L168 150 L150 168 L18 168 L0 150 Z");
        for shape in [BezPath::from_vec(heptagon), bevelled] {
            let sides: Vec<(f64, f64)> = shape
                .segments()
                .map(|side| (side.arclen(ARCLEN_ACCURACY), (side.end() - side.start()).atan2()))
                .collect();
            let mut corner = 0.0;
            for (index, (length, arrives)) in sides.iter().enumerate() {
                corner += length;
                let leaves = sides.get(index + 1).map_or(*arrives, |(_, leaves)| *leaves);
                for off in [-1e-3, -1e-9, -1e-12, -1e-14, 0.0, 1e-14, 1e-12, 1e-9, 1e-3] {
                    let (_, heading) = sample(&shape, corner + off).unwrap();
                    let among = |sides: &[f64]| sides.iter().any(|side| (heading - side).abs() < 1e-9);
                    // Within rounding either side is as good; further off there is one.
                    let meets = if off.abs() < 1e-10 { &[*arrives, leaves][..] } else if off < 0.0 { &[*arrives] } else { &[leaves] };
                    assert!(among(meets), "corner {index} and {off}: {heading} is none of {meets:?}");
                }
            }
        }
    }

    #[test]
    fn a_curve_that_stands_still_at_an_end_heads_onward_beside_it_and_one_with_a_cusp_turns_there() {
        for data in ["M0 0 C0 0 0 10 10 10", "M0 0 C0 0 0 0 0 10", "M0 0 Q0 0 0 10", "M0 0 L0 10", "M0 0 C0 10 0 10 0 10"] {
            let segment = path(data).segments().next().unwrap();
            for parameter in [0.0, 1e-300, 1e-17, 1e-12, 1e-9, 1e-7, 1e-5, 1e-4, 1e-3] {
                let along = heading(segment, parameter);
                assert!((along - FRAC_PI_2).abs() < 2e-2, "{data} at {parameter}: {along}");
            }
        }
        for data in ["M0 0 C0 10 0 10 0 10", "M0 0 L0 10", "M0 0 Q0 10 0 10"] {
            let segment = path(data).segments().next().unwrap();
            for short in [1e-3, 1e-5, 1e-9, 1e-12, 1e-16, 0.0] {
                assert!((heading(segment, 1.0 - short) - FRAC_PI_2).abs() < 1e-9, "{data} short by {short}");
            }
        }
        // Up into the point halfway and down out of it: the way in is what it heads at the point.
        let cusp = path("M0 10 C10 0 0 0 10 10").segments().next().unwrap();
        assert!((heading(cusp, 0.5) + FRAC_PI_2).abs() < 1e-9 && heading(cusp, 0.49) < 0.0 && heading(cusp, 0.51) > 0.0);
    }
}
