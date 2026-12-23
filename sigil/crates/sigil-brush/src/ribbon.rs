use kurbo::{BezPath, Point, Vec2};
use sigil_core::{Error, Result};

use crate::drive::{Drive, Input};
use crate::rail::{Rail, Station, turn};
use crate::reading::{Driven, Reading};
use crate::stroke::Stroke;

/// The outline of a band along `path`, to be filled by the nonzero rule.
///
/// `width` is one number for the whole path or a run of them, which stand as
/// what a stroke observes does, and `width_by` multiplies it by what the hand
/// did. The band is square at its ends, comes to a point where its width is
/// nothing, and goes round a corner in an arc. A subpath that is closed is a
/// ring, and each of the others a band of its own.
pub fn ribbon(path: &BezPath, width: &[f64], width_by: &[Drive], stroke: &Stroke) -> Result<BezPath> {
    stroke.check()?;
    if width.is_empty() || !width.iter().all(|width| width.is_finite() && *width >= 0.0) {
        return Err(Error::new("'width' of a ribbon is one number of at least 0 or several"));
    }
    stroke.fits("width", width)?;
    for drive in width_by {
        drive.check("width_by")?;
        if matches!(drive.input, Input::Random | Input::Bristle) {
            return Err(Error::new("a ribbon is one band with neither dabs nor bristles, so 'width_by' reads neither 'random' nor 'bristle'"));
        }
    }
    if !path.is_finite() {
        return Err(Error::new("a ribbon follows a path whose every point is finite"));
    }
    let mut outline = BezPath::new();
    let part = (stroke.part.0.max(0.0), stroke.part.1.min(1.0));
    let varies = width.len() > 1 || !width_by.is_empty();
    for rail in Rail::fine(path) {
        let length = rail.length();
        if part.1 <= part.0 || length == 0.0 {
            continue;
        }
        let speeds = stroke.speeds(length);
        let half = |distance: f64| {
            let reading = Reading::of(stroke, &speeds, 1.0, distance, length);
            stroke.reading(width, 0.0, distance, length) * reading.factor(Driven::Size, width_by, false) / 2.0
        };
        let whole = rail.closed && part == (0.0, 1.0);
        let stations = rail.between(part.0 * length, part.1 * length);
        let mut sides = Sides::default();
        let mut spine: Vec<(Point, f64)> = Vec::with_capacity(stations.len());
        let mut last: Option<Station> = None;
        for station in &stations {
            if let Some(last) = last {
                let gap = station.distance - last.distance;
                // A width that varies along a straight line is followed as closely as a curve is.
                let pieces = if varies { (gap / length * WIDTHS).ceil() } else { 1.0 };
                for piece in 1..pieces as usize {
                    let share = piece as f64 / pieces;
                    let heading = last.heading + turn(last.heading, station.heading) * share;
                    sides.put(last.point.lerp(station.point, share), heading, half(last.distance + gap * share));
                }
                if pieces <= 1.0 {
                    sides.round(last, station.heading, half(station.distance));
                }
            }
            sides.put(station.point, station.heading, half(station.distance));
            spine.push((station.point, half(station.distance)));
            last = Some(*station);
        }
        if whole {
            sides.round(stations[stations.len() - 1], stations[0].heading, half(length));
            sides.fill_false_hole(&spine);
        }
        sides.close(whole, &mut outline);
    }
    Ok(outline)
}

/// How many places a width that varies is read at along the whole of a path, at the least.
const WIDTHS: f64 = 256.0;

/// The most pieces one corner is gone round in, finer than a pixel at any size that is drawn.
const PIECES: f64 = 512.0;

/// The two edges of a band as they are walked.
#[derive(Default)]
struct Sides {
    left: Vec<Point>,
    right: Vec<Point>,
}

impl Sides {
    fn put(&mut self, middle: Point, heading: f64, half: f64) {
        let aside = Vec2::new(-heading.sin(), heading.cos()) * half;
        self.left.push(middle + aside);
        self.right.push(middle - aside);
    }

    /// Goes round a corner, or a bend between two stations, in arcs, so the
    /// side that opens is filled. The side that closes turns inside the band,
    /// where it shows nothing.
    fn round(&mut self, corner: Station, heading: f64, half: f64) {
        let turn = turn(corner.heading, heading);
        // The gap between an arc and its chord goes by the radius and the
        // square of the angle, so steps by the root of the radius keep it alike.
        let steps = (2.0 * turn.abs() * half.max(1.0).sqrt()).ceil().min(PIECES);
        for step in 1..steps as usize {
            self.put(corner.point, corner.heading + turn * step as f64 / steps, half);
        }
    }

    /// Leaves out the inner edge of a ring where the band covers all that it
    /// surrounds. Moved past the middle of the ring an edge comes out on the
    /// other side running the same way about it, and would take away from the
    /// times the outer edge winds round there. `spine` is the middle of the
    /// band and half its width at each station.
    fn fill_false_hole(&mut self, spine: &[(Point, f64)]) {
        let inner = if area(&self.left).abs() < area(&self.right).abs() { &mut self.left } else { &mut self.right };
        let covered = |place: Point| {
            spine.windows(2).any(|pair| {
                let ((from, before), (to, after)) = (pair[0], pair[1]);
                let run = to - from;
                let share = if run.hypot2() > 0.0 { ((place - from).dot(run) / run.hypot2()).clamp(0.0, 1.0) } else { 0.0 };
                place.distance(from.lerp(to, share)) < before + (after - before) * share
            })
        };
        if surrounded(inner).into_iter().all(covered) {
            inner.clear();
        }
    }

    fn close(mut self, ring: bool, outline: &mut BezPath) {
        if self.left == self.right {
            return;
        }
        self.right.reverse();
        if !ring {
            self.left.append(&mut self.right);
        }
        for mut edge in [self.left, self.right] {
            edge.dedup();
            let Some((first, rest)) = edge.split_first() else { continue };
            outline.move_to(*first);
            rest.iter().for_each(|point| outline.line_to(*point));
            outline.close_path();
        }
    }
}

/// Twice the area a polygon surrounds, by the way it goes round.
fn area(polygon: &[Point]) -> f64 {
    let after = polygon.iter().skip(1).chain(polygon.first());
    polygon.iter().zip(after).map(|(from, to)| from.to_vec2().cross(to.to_vec2())).sum()
}

/// Places a polygon surrounds: the middle of each stretch of it on a few level lines.
fn surrounded(polygon: &[Point]) -> Vec<Point> {
    const LINES: usize = 7;
    let (top, bottom) = polygon.iter().fold((f64::INFINITY, f64::NEG_INFINITY), |(top, bottom), point| {
        (top.min(point.y), bottom.max(point.y))
    });
    let mut places = Vec::new();
    for line in 0..LINES {
        let height = top + (bottom - top) * (line as f64 + 0.5) / LINES as f64;
        let after = polygon.iter().skip(1).chain(polygon.first());
        let crossed = polygon.iter().zip(after).filter(|(from, to)| (from.y <= height) != (to.y <= height));
        let mut across: Vec<f64> =
            crossed.map(|(from, to)| from.lerp(*to, (height - from.y) / (to.y - from.y)).x).collect();
        across.sort_by(f64::total_cmp);
        places.extend(across.as_chunks::<2>().0.iter().map(|[left, right]| Point::new(f64::midpoint(*left, *right), height)));
    }
    places
}
