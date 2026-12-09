//! One sub-path addressed by distance along it.
//!
//! Text set on a curve asks, glyph by glyph, where the curve is a given
//! distance from its start and which way it heads there. A contour answers
//! that from a table made once: every curve cut into short chords, each
//! chord's end recorded with its distance from the start, so a lookup is a
//! binary search and an evaluation of one curve, never a walk of the path.

use std::fmt;

use sigil_picture::kurbo::{
    BezPath, CubicBez, Line, ParamCurve, ParamCurveDeriv, PathEl, PathSeg, Point, QuadBez, Vec2,
};

use crate::flow::Placement;

/// How far a curve's control points may stand from the matching points of
/// the chord that measures it, along either axis: half a unit. A curve is
/// halved until each piece is that flat, and the sum of the pieces'
/// chords is its length.
pub const MEASURE_TOLERANCE: f64 = 0.5;

/// The most times one segment is halved: past this a piece is a
/// millionth of the segment, and a curve that is still not flat there is
/// measured by the chords it has.
const MOST_HALVINGS: u32 = 20;

/// One sub-path of a path, measured once and addressed by distance along
/// it.
///
/// A point is always evaluated on the curve itself; only the distance it
/// is found at comes from the chords. A contour is never empty: one of no
/// length is not made.
#[derive(Clone, PartialEq)]
pub struct Contour {
    segments: Vec<PathSeg>,
    /// The end of every chord in order: its distance from the contour's
    /// start, the segment it lies on, and its parameter on that segment.
    chords: Vec<Chord>,
    closed: bool,
}

#[derive(Clone, Copy, Debug, PartialEq)]
struct Chord {
    distance: f64,
    segment: usize,
    parameter: f64,
}

impl Contour {
    /// Every sub-path of `path` with some length, in path order. A
    /// sub-path is closed when it ends in a close; its closing edge is
    /// then part of it.
    pub fn of(path: &BezPath) -> Vec<Contour> {
        let mut contours = Vec::new();
        let mut segments = Vec::new();
        let mut start = Point::ZERO;
        let mut last = Point::ZERO;
        for element in path.elements() {
            match *element {
                PathEl::MoveTo(point) => {
                    contours.extend(Self::measure(std::mem::take(&mut segments), false));
                    start = point;
                    last = point;
                }
                PathEl::LineTo(point) => {
                    segments.push(PathSeg::Line(Line::new(last, point)));
                    last = point;
                }
                PathEl::QuadTo(control, point) => {
                    segments.push(PathSeg::Quad(QuadBez::new(last, control, point)));
                    last = point;
                }
                PathEl::CurveTo(first, second, point) => {
                    segments.push(PathSeg::Cubic(CubicBez::new(last, first, second, point)));
                    last = point;
                }
                PathEl::ClosePath => {
                    if last != start {
                        segments.push(PathSeg::Line(Line::new(last, start)));
                    }
                    contours.extend(Self::measure(std::mem::take(&mut segments), true));
                    last = start;
                }
            }
        }
        contours.extend(Self::measure(segments, false));
        contours
    }

    /// The chord table of one sub-path's segments, or nothing when they
    /// have no length.
    fn measure(segments: Vec<PathSeg>, closed: bool) -> Option<Contour> {
        let mut chords = Vec::new();
        let mut distance = 0.0;
        for (index, segment) in segments.iter().enumerate() {
            let mut ends = Vec::new();
            halve(segment, 0.0..1.0, 0, &mut ends);
            let mut from = segment.start();
            for parameter in ends {
                let to = segment.eval(parameter);
                distance += (to - from).hypot();
                from = to;
                chords.push(Chord {
                    distance,
                    segment: index,
                    parameter,
                });
            }
        }
        (distance > 0.0).then_some(Contour {
            segments,
            chords,
            closed,
        })
    }

    /// The distance from the start to the end, measured along the chords.
    pub fn length(&self) -> f32 {
        self.total() as f32
    }

    fn total(&self) -> f64 {
        self.chords.last().map_or(0.0, |chord| chord.distance)
    }

    /// Whether the sub-path ended in a close, so that walking past its end
    /// comes round to its start.
    pub fn closed(&self) -> bool {
        self.closed
    }

    /// Where the contour is `distance` from its start, clamped to its
    /// ends, and its unit tangent there.
    pub fn at(&self, distance: f32) -> Placement {
        let distance = f64::from(distance).clamp(0.0, self.total());
        // 1. Find the chord the distance falls on: the first whose end is
        //    at or past it.
        let index = self
            .chords
            .partition_point(|chord| chord.distance < distance)
            .min(self.chords.len() - 1);
        let chord = self.chords[index];
        // 2. The chord starts where the one before it ended, or at the
        //    start of its segment when it is the segment's first.
        let (from_distance, from_parameter) = match index.checked_sub(1).map(|before| self.chords[before]) {
            Some(before) if before.segment == chord.segment => (before.distance, before.parameter),
            Some(before) => (before.distance, 0.0),
            None => (0.0, 0.0),
        };
        // 3. Read the parameter off the chord in proportion to the
        //    distance, and evaluate the curve itself there.
        let span = chord.distance - from_distance;
        let fraction = if span > 0.0 {
            (distance - from_distance) / span
        } else {
            1.0
        };
        let parameter = from_parameter + (chord.parameter - from_parameter) * fraction;
        let segment = &self.segments[chord.segment];
        Placement {
            point: segment.eval(parameter),
            tangent: tangent(segment, parameter),
        }
    }
}

/// The parameters where the chords of `segment` between `range` end, in
/// order: the range itself when that piece is flat enough or has been
/// halved [`MOST_HALVINGS`] times, else each half's.
fn halve(segment: &PathSeg, range: std::ops::Range<f64>, halvings: u32, ends: &mut Vec<f64>) {
    if halvings < MOST_HALVINGS && !flat(&segment.subsegment(range.clone())) {
        let middle = (range.start + range.end) * 0.5;
        halve(segment, range.start..middle, halvings + 1, ends);
        halve(segment, middle..range.end, halvings + 1, ends);
    } else {
        ends.push(range.end);
    }
}

/// Whether a piece of curve is flat enough to be measured by its chord:
/// a quadratic's midpoint, or each of a cubic's control points, within
/// [`MEASURE_TOLERANCE`] along both axes of the matching point of the
/// chord.
fn flat(piece: &PathSeg) -> bool {
    let near = |point: Point, chord: Point| {
        (point.x - chord.x).abs() <= MEASURE_TOLERANCE && (point.y - chord.y).abs() <= MEASURE_TOLERANCE
    };
    match piece {
        PathSeg::Line(_) => true,
        PathSeg::Quad(quad) => near(quad.eval(0.5), quad.p0.midpoint(quad.p2)),
        PathSeg::Cubic(cubic) => {
            near(cubic.p1, cubic.p0.lerp(cubic.p3, 1.0 / 3.0)) && near(cubic.p2, cubic.p0.lerp(cubic.p3, 2.0 / 3.0))
        }
    }
}

/// The unit direction of travel along `segment` at `parameter`. Where the
/// derivative vanishes (a control point on its end point), the direction
/// is the one towards the segment's end, then the chord's, then along x.
fn tangent(segment: &PathSeg, parameter: f64) -> Vec2 {
    let derivative = match segment {
        PathSeg::Line(line) => line.p1 - line.p0,
        PathSeg::Quad(quad) => quad.deriv().eval(parameter).to_vec2(),
        PathSeg::Cubic(cubic) => cubic.deriv().eval(parameter).to_vec2(),
    };
    [
        derivative,
        segment.end() - segment.eval(parameter),
        segment.end() - segment.start(),
    ]
    .into_iter()
    .find(|direction| direction.hypot() > 1e-12)
    .map_or(Vec2::new(1.0, 0.0), Vec2::normalize)
}

impl fmt::Debug for Contour {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Contour")
            .field("length", &self.length())
            .field("closed", &self.closed)
            .field("segments", &self.segments.len())
            .finish()
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Shape};

    use super::*;

    #[test]
    fn each_sub_path_is_a_contour_and_one_of_no_length_is_none() {
        let mut path = BezPath::new();
        path.move_to((0.0, 0.0));
        path.line_to((30.0, 0.0));
        path.line_to((30.0, 40.0));
        path.close_path();
        path.move_to((100.0, 100.0));
        path.move_to((200.0, 0.0));
        path.line_to((200.0, 10.0));
        let contours = Contour::of(&path);
        assert_eq!(contours.len(), 2);
        assert!(contours[0].closed() && !contours[1].closed());
        assert_eq!(contours[0].length(), 120.0);
        assert_eq!(contours[1].length(), 10.0);
    }

    #[test]
    fn a_point_on_a_circle_lies_on_the_circle_and_heads_round_it() {
        let ring = &Contour::of(&Circle::new((0.0, 0.0), 150.0).to_path(1e-3))[0];
        // Chords measure a curve a little short.
        assert!((f64::from(ring.length()) - 300.0 * std::f64::consts::PI).abs() < 0.5);
        for step in 0..40 {
            let placed = ring.at(step as f32 * 23.7);
            assert!((placed.point.to_vec2().hypot() - 150.0).abs() < 1e-3, "{placed:?}");
            // The tangent of a circle is square to its radius.
            assert!(placed.point.to_vec2().dot(placed.tangent).abs() < 1e-2, "{placed:?}");
            assert!((placed.tangent.hypot() - 1.0).abs() < 1e-9);
        }
    }

    #[test]
    fn a_distance_past_either_end_is_held_at_that_end() {
        let line = &Contour::of(&Line::new((0.0, 0.0), (0.0, 10.0)).to_path(0.1))[0];
        assert_eq!(line.at(-5.0).point, Point::new(0.0, 0.0));
        assert_eq!(line.at(15.0).point, Point::new(0.0, 10.0));
        assert_eq!(line.at(4.0).point, Point::new(0.0, 4.0));
        assert_eq!(line.at(4.0).tangent, Vec2::new(0.0, 1.0));
    }
}
