use std::f64::consts::{PI, TAU};

use kurbo::{BezPath, ParamCurve, ParamCurveDeriv, PathEl, PathSeg, Point, Vec2};

/// The fewest and the most places a curve is measured at.
const STEPS: (f64, f64) = (8.0, 1024.0);

/// How far a curve measured finely turns from one station to the next at the
/// most, in radians, unless it turns in one place.
const TURN: f64 = 0.5;

/// How long a stretch of a curve is that is one place, as a share of the curve.
const PLACE: f64 = 1e-6;

/// One measured place of a path.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Station {
    pub(crate) distance: f64,
    pub(crate) point: Point,
    pub(crate) heading: f64,
}

/// How far it is from one heading to another, the shorter way round.
pub(crate) fn turn(from: f64, to: f64) -> f64 {
    (to - from + PI).rem_euclid(TAU) - PI
}

/// One subpath measured by distance: where it is and which way it runs at
/// any length along it.
///
/// Flattening alone would answer one heading for each straight piece, and
/// what stands to the side of the path, as a bristle does, would step from
/// piece to piece. The heading here is the curve's own at each station and
/// turns evenly between two. A corner is two stations in one place.
#[derive(Debug)]
pub(crate) struct Rail {
    stations: Vec<Station>,
    /// Whether it ends where it starts, by closing.
    pub(crate) closed: bool,
}

impl Rail {
    /// A rail for each subpath that has a segment, or that is a point and
    /// closed, which is a line that goes nowhere.
    pub(crate) fn of(path: &BezPath) -> Vec<Self> {
        Self::measured(path, 2.0, false)
    }

    /// The same, measured closely enough that its stations joined by
    /// straight lines read as the curve, and where it turns back on itself
    /// has a station on either side.
    pub(crate) fn fine(path: &BezPath) -> Vec<Self> {
        Self::measured(path, 6.0, true)
    }

    fn measured(path: &BezPath, fineness: f64, bends: bool) -> Vec<Self> {
        let elements = path.elements();
        let starts: Vec<usize> =
            (0..elements.len()).filter(|index| matches!(elements[*index], PathEl::MoveTo(_))).collect();
        let ends = starts.iter().skip(1).copied().chain([elements.len()]);
        starts
            .iter()
            .zip(ends)
            .filter_map(|(start, end)| match elements[*start..end] {
                [PathEl::MoveTo(point), PathEl::ClosePath] => {
                    Some(Self { stations: vec![Station { distance: 0.0, point, heading: 0.0 }], closed: true })
                }
                ref elements => {
                    let closed = matches!(elements.last(), Some(PathEl::ClosePath));
                    Self::through(kurbo::segments(elements.iter().copied()), fineness, bends, closed)
                }
            })
            .collect()
    }

    fn through(segments: impl Iterator<Item = PathSeg>, fineness: f64, bends: bool, closed: bool) -> Option<Self> {
        let mut stations: Vec<Station> = Vec::new();
        for segment in segments {
            let reach = match segment {
                PathSeg::Line(_) => 0.0,
                PathSeg::Quad(quad) => quad.p0.distance(quad.p1) + quad.p1.distance(quad.p2),
                PathSeg::Cubic(cubic) => {
                    cubic.p0.distance(cubic.p1) + cubic.p1.distance(cubic.p2) + cubic.p2.distance(cubic.p3)
                }
            };
            // The gap between an arc and its chord goes by the square of the
            // chord, so steps by the root of the length keep it alike for
            // curves of every size.
            let steps = if reach > 0.0 { (fineness * reach.sqrt()).ceil().clamp(STEPS.0, STEPS.1) as usize } else { 1 };
            let mut last = segment.start();
            let mut distance = stations.last().map_or(0.0, |station| station.distance);
            let mut shares: Vec<f64> = (0..=steps).map(|step| step as f64 / steps as f64).collect();
            if bends {
                shares = shares.windows(2).flat_map(|pair| bent(segment, pair[0], pair[1], reach * PLACE)).chain([1.0]).collect();
            }
            for share in shares {
                let point = segment.eval(share);
                distance += point.distance(last);
                last = point;
                let heading = heading(segment, share).or(stations.last().map(|station| station.heading)).unwrap_or(0.0);
                stations.push(Station { distance, point, heading });
            }
        }
        (!stations.is_empty()).then_some(Self { stations, closed })
    }

    pub(crate) fn length(&self) -> f64 {
        self.stations.last().map_or(0.0, |station| station.distance)
    }

    /// The point and the heading a distance along.
    pub(crate) fn at(&self, distance: f64) -> (Point, f64) {
        let after = self.stations.partition_point(|station| station.distance <= distance);
        if after == 0 {
            return (self.stations[0].point, self.stations[0].heading);
        }
        let before = self.stations[after - 1];
        let Some(next) = self.stations.get(after) else {
            return (before.point, before.heading);
        };
        let share = (distance - before.distance) / (next.distance - before.distance);
        (before.point.lerp(next.point, share), before.heading + turn(before.heading, next.heading) * share)
    }

    /// Every station from one distance to another, and one at each of the two.
    pub(crate) fn between(&self, from: f64, to: f64) -> Vec<Station> {
        let at = |distance| {
            let (point, heading) = self.at(distance);
            Station { distance, point, heading }
        };
        // A stretch that ends in a corner ends the way it came to it.
        let end = self.stations.iter().find(|station| station.distance == to).copied().unwrap_or_else(|| at(to));
        let within = self.stations.iter().filter(|station| station.distance > from && station.distance < to);
        [at(from)].into_iter().chain(within.copied()).chain([end]).collect()
    }
}

/// The shares from `from` to `to` a segment is measured at, all but the last
/// of them, so that it turns by no more than [`TURN`] between two that are
/// further apart than `near`.
fn bent(segment: PathSeg, from: f64, to: f64, near: f64) -> Vec<f64> {
    let turned = match (heading(segment, from), heading(segment, to)) {
        (Some(before), Some(after)) => turn(before, after).abs(),
        _ => 0.0,
    };
    let middle = f64::midpoint(from, to);
    let between = segment.eval(middle);
    let length = between.distance(segment.eval(from)) + between.distance(segment.eval(to));
    if turned <= TURN || length <= near || middle <= from || middle >= to {
        return vec![from];
    }
    [bent(segment, from, middle, near), bent(segment, middle, to, near)].concat()
}

/// Which way a segment runs at a share of it, or `None` where it goes nowhere.
fn heading(segment: PathSeg, share: f64) -> Option<f64> {
    let slope = |share: f64| -> Vec2 {
        match segment {
            PathSeg::Line(line) => line.p1 - line.p0,
            PathSeg::Quad(quad) => quad.deriv().eval(share).to_vec2(),
            PathSeg::Cubic(cubic) => cubic.deriv().eval(share).to_vec2(),
        }
    };
    // A curve whose control point lies on its end stands still there, and
    // runs the way it does a little further in.
    let inward = if share < 0.5 { share + 1e-3 } else { share - 1e-3 };
    [slope(share), slope(inward)].into_iter().find(|slope| slope.hypot2() > 1e-18).map(|slope| slope.atan2())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_circle_is_as_long_as_it_is_and_turns_evenly() {
        let circle = kurbo::Shape::to_path(&kurbo::Circle::new((0.0, 0.0), 50.0), 1e-4);
        let rails = Rail::of(&circle);
        assert_eq!(rails.len(), 1);
        assert!((rails[0].length() - 100.0 * PI).abs() < 0.2);
        let mut last = rails[0].at(0.0).1;
        for step in 1..300 {
            let (point, heading) = rails[0].at(step as f64);
            assert!((point.to_vec2().hypot() - 50.0).abs() < 0.1);
            let turn = (heading - last + PI).rem_euclid(TAU) - PI;
            assert!((turn - 0.02).abs() < 0.004, "{turn} at {step}");
            last = heading;
        }
    }

    #[test]
    fn a_point_has_a_rail_where_it_is_closed_and_none_where_it_is_only_moved_to() {
        let rails = Rail::of(&BezPath::from_svg("M5 6Z M1 1 M7 8 L7 8").unwrap());
        assert_eq!(rails.iter().map(|rail| (rail.length(), rail.at(0.0).0)).collect::<Vec<_>>(), [
            (0.0, Point::new(5.0, 6.0)),
            (0.0, Point::new(7.0, 8.0)),
        ]);
    }

    #[test]
    fn a_corner_turns_at_once_and_each_subpath_is_its_own() {
        let path = BezPath::from_svg("M0 0H10V10 M50 50 L60 50").unwrap();
        let rails = Rail::of(&path);
        assert_eq!(rails.iter().map(Rail::length).collect::<Vec<_>>(), [20.0, 10.0]);
        assert_eq!(rails[0].at(9.99).1, 0.0);
        assert_eq!(rails[0].at(10.01).1, PI / 2.0);
    }
}
