use std::f64::consts::PI;

use kurbo::{BezPath, Line, ParamCurve, ParamCurveNearest, PathSeg, Point, Vec2};
use sigil_core::{Error, Result};
use sigil_picture::{segment_length, segment_parameter};

use crate::combine::check_finite;

/// How many places a path is moved at, or more.
const PLACES: usize = 1024;

/// How many places each of its curves is moved at, or more.
const CURVE: usize = 32;

/// How far a path turns between two segments, in radians, to have a corner there.
const CORNER: f64 = 1e-3;

/// How far one line of the arc round a corner turns, at most.
const ARC: f64 = PI / 32.0;

/// How far a curve turns over a thirty-second of itself, in radians, to be
/// looked at for a place where it turns back.
const BEND: f64 = 0.5;

/// How near a point is to the line past it to be left out, and how
/// accurately lengths are measured, as a share of the length of the path.
const SAME: f64 = 1e-9;

/// How many lines either way from a corner the two sides of it are looked
/// at for where they cross.
const BESIDE: usize = 512;

/// How many times further than it was moved a place may stand from the other
/// side of a corner to be cut off there. Where the distance is one number,
/// what a corner cuts off is no further than that from the other side.
const ROOM: f64 = 1.5;

/// How many places of what a corner would cut off are looked at.
const LOOKED: usize = 16;

/// How far a coordinate may stand from where it was meant for rounding alone,
/// as a share of it.
const ROUNDING: f64 = 1e-15;

/// `path` with every point of it moved sideways, by a distance that may
/// change along the way.
///
/// `across` is spread evenly along the whole of the path, every subpath end
/// to end, from its start to its end, with straight lines between: one
/// number moves all of it alike. A distance of more than nought moves to
/// the left of the way the path goes, which is outward from one that runs
/// clockwise on a page whose y axis points down.
///
/// At a corner, and where a curve turns back on itself in one place, the
/// outer side goes round in an arc about it, and the inner
/// ones are cut off where they meet, or at the point of the mitre where the
/// distance changes so fast that they do not. Where the path bends on the inner side
/// more tightly than it is moved, it crosses itself.
///
/// The result is made of straight lines, and a closed subpath stays closed.
///
/// Refuses a coordinate or a distance that is not finite, and no distance.
pub fn displace(path: &BezPath, across: &[f64]) -> Result<BezPath> {
    check_finite(path)?;
    if across.is_empty() || across.iter().any(|across| !across.is_finite()) {
        return Err(Error::new("'across' is one finite number or more".to_string()));
    }
    let bounds = path.control_box();
    let size = bounds.width().max(bounds.height());
    // Nothing is told apart nearer than the coordinates themselves are.
    let farthest = [bounds.x0, bounds.y0, bounds.x1, bounds.y1].iter().fold(0.0_f64, |farthest, edge| farthest.max(edge.abs()));
    let accuracy = (size * SAME).max(farthest * ROUNDING);
    let subpaths = sigil_picture::subpaths(path);
    let mut length = 0.0;
    let mut measured: Vec<Vec<Piece>> = Vec::new();
    for subpath in &subpaths {
        let mut pieces = Vec::new();
        let goes = |segment: &PathSeg| control_length(*segment) > accuracy;
        for segment in subpath.segments().filter(goes).flat_map(|segment| parted(segment, accuracy)) {
            let piece = Piece { segment, start: length, length: segment_length(segment, accuracy), accuracy };
            if piece.length > accuracy {
                length += piece.length;
                pieces.push(piece);
            }
        }
        measured.push(pieces);
    }
    let sway = Sway { across, length };
    let mut moved = BezPath::new();
    for (subpath, pieces) in subpaths.iter().zip(&measured) {
        let closed = sigil_picture::is_closed(subpath);
        let points = straightened(sides_joined(pieces, &sway, closed), accuracy, closed);
        if let [first, rest @ ..] = &points[..] {
            moved.move_to(*first);
            rest.iter().for_each(|point| moved.line_to(*point));
            if closed {
                moved.close_path();
            }
        }
    }
    Ok(moved)
}

/// How far a path is moved at each place along it.
struct Sway<'a> {
    across: &'a [f64],
    length: f64,
}

impl Sway<'_> {
    fn at(&self, distance: f64) -> f64 {
        let last = self.across.len() - 1;
        let place = (distance / self.length).clamp(0.0, 1.0) * last as f64;
        let before = (place.floor() as usize).min(last);
        let after = (before + 1).min(last);
        self.across[before] + (self.across[after] - self.across[before]) * (place - before as f64)
    }

    /// How far apart the places are that a path is moved at, among them that
    /// of every number given.
    fn step(&self) -> f64 {
        let gaps = (self.across.len() - 1).max(1);
        self.length / (gaps * PLACES.div_ceil(gaps)) as f64
    }
}

/// A segment of the path, how far along the path it begins, and its length.
struct Piece {
    segment: PathSeg,
    start: f64,
    length: f64,
    accuracy: f64,
}

impl Piece {
    /// The way the path heads where the segment starts, or where it ends.
    fn heading(&self, end: bool) -> f64 {
        sigil_picture::heading(self.segment, if end { 1.0 } else { 0.0 })
    }

    /// The points of the segment moved, from its start to its end, and how
    /// far along the path each is.
    fn moved(&self, sway: &Sway) -> Vec<Place> {
        let step = sway.step();
        let mut places = vec![0.0];
        let first = (self.start / step).floor() as usize + 1;
        places.extend((first..).map(|index| index as f64 * step - self.start).take_while(|place| *place < self.length));
        places.push(self.length);
        let straight = matches!(self.segment, PathSeg::Line(_));
        let parts = if straight { 1 } else { CURVE.div_ceil(places.len() - 1) };
        let place = |along: f64| {
            let share = if along <= 0.0 {
                0.0
            } else if along >= self.length {
                1.0
            } else if straight {
                along / self.length
            } else {
                segment_parameter(self.segment, along, self.accuracy)
            };
            let across = sway.at(self.start + along);
            let from = self.segment.eval(share);
            Place { distance: self.start + along, from, across, point: from + left(sigil_picture::heading(self.segment, share)) * across }
        };
        let mut points = vec![place(0.0)];
        let mut last = 0.0;
        for pair in places.windows(2) {
            for part in 1..=parts {
                let along = pair[0] + (pair[1] - pair[0]) * part as f64 / parts as f64;
                if !straight {
                    self.bend(last, along, &mut |between| points.push(place(between)));
                }
                points.push(place(along));
                last = along;
            }
        }
        points
    }

    /// Tells the places between two of the segment that it bends too tightly
    /// from the one to the other to be left without.
    fn bend(&self, from: f64, to: f64, tell: &mut impl FnMut(f64)) {
        let way = |along: f64| sigil_picture::heading(self.segment, segment_parameter(self.segment, along, self.accuracy));
        let middle = f64::midpoint(from, to);
        if to - from > self.accuracy && least_turn(way(to) - way(from)).abs() > ARC {
            self.bend(from, middle, tell);
            tell(middle);
            self.bend(middle, to, tell);
        }
    }
}

/// A segment as the parts either side of a place no longer than `near` where
/// it turns back on itself, or whole where there is none.
fn parted(segment: PathSeg, near: f64) -> Vec<PathSeg> {
    if matches!(segment, PathSeg::Line(_)) {
        return vec![segment];
    }
    let bent = |(from, to): (f64, f64)| {
        least_turn(sigil_picture::heading(segment, to) - sigil_picture::heading(segment, from)).abs()
    };
    for step in 0..CURVE {
        let mut place = (step as f64 / CURVE as f64, (step + 1) as f64 / CURVE as f64);
        while bent(place) > BEND {
            let middle = f64::midpoint(place.0, place.1);
            let [start, between, end] = [place.0, middle, place.1].map(|share| segment.eval(share));
            if (between - start).hypot() + (end - between).hypot() <= near || middle <= place.0 || middle >= place.1 {
                return vec![segment.subsegment(0.0..place.0), segment.subsegment(place.1..1.0)];
            }
            let halves = [(place.0, middle), (middle, place.1)];
            place = if bent(halves[0]) > bent(halves[1]) { halves[0] } else { halves[1] };
        }
    }
    vec![segment]
}

/// The length of the lines from each point a segment is written with to the
/// next, which it is no longer than.
fn control_length(segment: PathSeg) -> f64 {
    let cubic = segment.to_cubic();
    (cubic.p1 - cubic.p0).hypot() + (cubic.p2 - cubic.p1).hypot() + (cubic.p3 - cubic.p2).hypot()
}

/// A place on the path: how far along it is, where, how far it was moved to
/// the left, and where to.
#[derive(Clone, Copy)]
struct Place {
    distance: f64,
    from: Point,
    across: f64,
    point: Point,
}

/// One unit to the left of a way, where the y axis points down.
fn left(heading: f64) -> Vec2 {
    Vec2::new(heading.sin(), -heading.cos())
}

/// A stretch of one subpath between two corners, moved.
struct Side {
    places: Vec<Place>,
    /// The piece it begins with, and the one it ends with.
    first: usize,
    last: usize,
}

/// What a corner takes off the two sides that meet at it: how many places of
/// the first come before it, how many of the second it drops, and where the
/// two then meet.
struct Cut {
    kept: usize,
    dropped: usize,
    point: Point,
}

/// The points of one subpath moved, its corners rounded and cut off.
///
/// Every cut is found on sides that are whole. A side too short for the cuts
/// at both of its ends is the line from the one to the other.
fn sides_joined(pieces: &[Piece], sway: &Sway, closed: bool) -> Vec<Point> {
    let mut sides: Vec<Side> = Vec::new();
    for (index, piece) in pieces.iter().enumerate() {
        let places = piece.moved(sway);
        match sides.last_mut() {
            Some(side) if turn(&pieces[side.last], piece).abs() <= CORNER => {
                side.places.extend(places);
                side.last = index;
            }
            _ => sides.push(Side { places, first: index, last: index }),
        }
    }
    let [Some(start), Some(end)] = [pieces.first(), pieces.last()] else {
        return Vec::new();
    };
    // A closed subpath that begins where it does not turn has no corner
    // there: the side it ends with goes on into the one it begins with.
    let smooth = closed && turn(end, start).abs() <= CORNER;
    let mut begins = 0;
    if smooth && let [first, .., last] = &mut sides[..] {
        begins = last.places.len();
        let round = end.start + end.length - start.start;
        last.places.extend(first.places.iter().map(|place| Place { distance: place.distance + round, ..*place }));
        (first.places, first.first) = (std::mem::take(&mut last.places), last.first);
        sides.pop();
    }
    let count = sides.len();
    let corners = if !closed || smooth && count == 1 { count - 1 } else { count };
    // What of each side is left between the cuts at its ends.
    let mut left_of: Vec<(usize, usize)> = sides.iter().map(|side| (0, side.places.len())).collect();
    let mut arcs: Vec<Vec<Point>> = vec![Vec::new(); count];
    let mut cut_off = vec![false; count];
    for index in 0..corners {
        let next = (index + 1) % count;
        let (before, after) = (&pieces[sides[index].last], &pieces[sides[next].first]);
        let (leaves, enters) = (sway.at(before.start + before.length), sway.at(after.start));
        // Either side of a path that goes back the way it came is the outer one.
        let turned = turn(before, after);
        let turned = if turned.abs() > PI - CORNER { turned.copysign(leaves + enters) } else { turned };
        if (leaves + enters) * turned > 0.0 {
            let (corner, heading) = (after.segment.start(), before.heading(true));
            let lines = (turned.abs() / ARC).ceil();
            arcs[index] = (1..lines as usize)
                .map(|line| line as f64 / lines)
                .map(|share| corner + left(heading + turned * share) * (leaves + (enters - leaves) * share))
                .collect();
            continue;
        }
        let (one, other) = (&sides[index].places, &sides[next].places);
        // Two sides that meet at both their ends are cut no further than half way to the other.
        let share = if closed && count <= 2 { 0.5 } else { 1.0 };
        let most = [one, other].map(|places| (places[places.len() - 1].distance - places[0].distance) * share);
        let cut = meet(one, other, index == next, most).or_else(|| {
            let across = f64::midpoint(leaves, enters);
            let back = across.abs() * (turned / 2.0).abs().tan();
            let (end, start) = (one[one.len() - 1].distance, other[0].distance);
            // A side shorter than that has nothing left to join to.
            let kept = one.iter().rposition(|place| end - place.distance >= back)?;
            let dropped = other.iter().position(|place| place.distance - start >= back)?;
            let mitre = left(before.heading(true) + turned / 2.0) * (across / (turned / 2.0).cos());
            Some(Cut { kept: kept + 1, dropped, point: after.segment.start() + mitre })
        });
        if let Some(Cut { kept, dropped, point }) = cut {
            (left_of[index].1, left_of[next].0) = (kept, dropped);
            arcs[index].push(point);
            cut_off[index] = true;
        }
    }
    let outline = |left_of: &[(usize, usize)], arcs: &[Vec<Point>]| {
        let mut points: Vec<Point> = Vec::new();
        for ((side, (from, to)), arc) in sides.iter().zip(left_of).zip(arcs) {
            points.extend(side.places[*from.min(to)..*to].iter().map(|place| place.point));
            points.extend(arc);
        }
        points
    };
    let mut points = outline(&left_of, &arcs);
    let near = pieces[0].accuracy;
    // Corners that between them cut off all there is are not cut.
    if points.iter().all(|point| (*point - points[0]).hypot() <= near) {
        left_of = sides.iter().map(|side| (0, side.places.len())).collect();
        arcs.iter_mut().zip(&cut_off).filter(|(_, cut)| **cut).for_each(|(arc, _)| arc.clear());
        points = outline(&left_of, &arcs);
    }
    // The subpath begins where it began, part of the way along its first side.
    if let Some((from, to)) = left_of.first() {
        points.rotate_left(begins.clamp(*from.min(to), *to) - from.min(to));
    }
    points
}

/// How far the path turns from one piece into another, clockwise above nought.
fn turn(before: &Piece, after: &Piece) -> f64 {
    least_turn(after.heading(false) - before.heading(true))
}

/// A turn as the shorter of the two ways round it.
fn least_turn(turned: f64) -> f64 {
    turned - (turned / (2.0 * PI)).round() * 2.0 * PI
}

/// The cut where the end of one side first crosses the beginning of the
/// next, going out from the corner between them. `alone` says that the two
/// are one side, whose lines are then not looked at beside themselves.
///
/// Sides may cross again far from the corner, where they come to another one
/// or the path crosses itself, and cut off there would leave out all that lies
/// between. So neither is cut further from the corner than `most` says of it,
/// nor where that would leave out what the other side does not reach.
fn meet(before: &[Place], after: &[Place], alone: bool, most: [f64; 2]) -> Option<Cut> {
    let (one, other) = ((before.len() - 1).min(BESIDE), (after.len() - 1).min(BESIDE));
    for out in 0..(one + other).saturating_sub(1) {
        for on in out.saturating_sub(one - 1)..=out.min(other - 1) {
            let back = before.len() - 2 - (out - on);
            if alone && back <= on + 1 {
                break;
            }
            let (line, other_line) = ([before[back], before[back + 1]], [after[on], after[on + 1]]);
            let ([start, end], [other_start, other_end]) = (line.map(|place| place.point), other_line.map(|place| place.point));
            let (ahead, across) = (end - start, other_end - other_start);
            let between = ahead.cross(across);
            let (share, other_share) = ((other_start - start).cross(across) / between, (other_start - start).cross(ahead) / between);
            if !(0.0..=1.0).contains(&share) || !(0.0..=1.0).contains(&other_share) {
                continue;
            }
            let along = |line: [Place; 2], share: f64| line[0].distance + (line[1].distance - line[0].distance) * share;
            let gone = [before[before.len() - 1].distance - along(line, share), along(other_line, other_share) - after[0].distance];
            let (cut_off, other_cut_off) = (&before[back + 1..], &after[..=on]);
            let covered = || covers(&after[..=on + 1], cut_off) && covers(&before[back..], other_cut_off);
            if gone[0] <= most[0] && gone[1] <= most[1] && covered() {
                return Some(Cut { kept: back + 1, dropped: on + 1, point: start.lerp(end, share) });
            }
        }
    }
    None
}

/// Whether every one of the places `moved` stands no further from the line
/// that `side` was moved from than the two were moved, with some [`ROOM`].
fn covers(side: &[Place], moved: &[Place]) -> bool {
    let far = side.iter().chain(moved).fold(0.0_f64, |far, place| far.max(place.across.abs()));
    moved.iter().step_by(moved.len().div_ceil(LOOKED)).all(|place| {
        side.windows(2).any(|line| {
            let line = Line::new(line[0].from, line[1].from);
            line.nearest(place.point, 0.0).distance_sq <= (ROOM * far).powi(2)
        })
    })
}

/// `points` without those that lie on the line between their neighbours or
/// on one of them, to within `near`.
fn straightened(points: Vec<Point>, near: f64, closed: bool) -> Vec<Point> {
    let mut kept: Vec<Point> = Vec::new();
    for point in points {
        while let [.., last] = kept[..]
            && (point - last).hypot() <= near
        {
            kept.pop();
        }
        while let [.., before, last] = kept[..]
            && on_the_way(before, last, point, near)
        {
            kept.pop();
        }
        kept.push(point);
    }
    if closed {
        while kept.len() > 1 && (kept[0] - kept[kept.len() - 1]).hypot() <= near {
            kept.pop();
        }
        while kept.len() > 3 && on_the_way(kept[kept.len() - 1], kept[0], kept[1], near) {
            kept.remove(0);
        }
    }
    kept
}

fn on_the_way(from: Point, point: Point, to: Point, near: f64) -> bool {
    let (ahead, there) = (to - from, point - from);
    ahead.cross(there).abs() <= near * ahead.hypot() && there.dot(to - point) >= 0.0
}

#[cfg(test)]
mod tests {
    use kurbo::{Join, Shape};
    use peniko::Fill;

    use super::*;
    use crate::testing::{Scatter, ellipse, near, square, svg};

    fn corners(path: &BezPath) -> Vec<Point> {
        sigil_picture::points(path, 0.01)
    }

    #[test]
    fn a_square_moved_inward_is_cut_off_at_its_corners_and_outward_goes_round_them() {
        let inner = displace(&square(0.0, 0.0, 10.0), &[-2.0]).unwrap();
        assert!(sigil_picture::is_closed(&inner));
        let found = corners(&inner);
        assert_eq!(found.len(), 4, "{found:?}");
        for corner in [(2.0, 2.0), (8.0, 2.0), (8.0, 8.0), (2.0, 8.0)] {
            assert!(found.iter().any(|point| (*point - Point::from(corner)).hypot() < 1e-6), "{found:?}");
        }
        let outer = displace(&square(0.0, 0.0, 10.0), &[2.0]).unwrap();
        near(outer.area(), 100.0 + 80.0 + 4.0 * PI, 0.05);
        for point in corners(&outer) {
            let gap = (point - Point::new(point.x.clamp(0.0, 10.0), point.y.clamp(0.0, 10.0))).hypot();
            near(gap, 2.0, 1e-9);
        }
    }

    #[test]
    fn a_line_goes_to_its_left_by_what_is_said_at_each_place() {
        let moved = displace(&svg("M0 0 L10 0"), &[0.0, 4.0, 0.0]).unwrap();
        assert_eq!(corners(&moved), [Point::new(0.0, 0.0), Point::new(5.0, -4.0), Point::new(10.0, 0.0)]);
        assert_eq!(displace(&svg("M0 0 L10 0"), &[0.0]).unwrap(), svg("M0 0 L10 0"));
        // The two subpaths share the numbers out by their lengths.
        let two = displace(&svg("M0 0 L30 0 M0 9 L10 9"), &[0.0, 4.0]).unwrap();
        assert_eq!(corners(&two), [(0.0, 0.0), (30.0, -3.0), (0.0, 6.0), (10.0, 5.0)].map(Point::from));
    }

    #[test]
    fn a_circle_moved_is_a_circle() {
        for across in [-20.0, 5.0] {
            let moved = displace(&ellipse(3.0, 4.0, 50.0), &[across]).unwrap();
            for point in corners(&moved) {
                near((point - Point::new(3.0, 4.0)).hypot(), 50.0 + across, 0.02);
            }
        }
        // One as small as a hundredth of the path it is part of has as many places.
        let mut both = ellipse(0.0, 0.0, 1.0);
        both.extend(svg("M0 0 L10000 0"));
        assert!(corners(&displace(&both, &[1.0]).unwrap()).len() > 100);
    }

    #[test]
    fn the_tip_of_a_curve_that_turns_back_is_gone_round_as_a_corner_is() {
        // A cusp, one that all but is, a curve back along itself, and a line
        // back along itself, each with its tip, the way it points, and the
        // sides that go round it.
        let both = &[20.0, -20.0][..];
        for (path, tip, ahead, sides) in [
            ("M80 200 C220 60 80 60 220 200", (150.0, 95.0), -PI / 2.0, both),
            ("M80 200 C219.5 60 80.5 60 220 200", (150.0, 95.0), -PI / 2.0, &both[..1]),
            ("M80 200 C220.5 60 79.5 60 220 200", (150.0, 95.0), -PI / 2.0, &both[1..]),
            ("M0 0 Q100 0 20 0", (500.0 / 9.0, 0.0), 0.0, both),
            ("M0 0 L60 0 L0 0", (60.0, 0.0), 0.0, both),
        ] {
            for &across in sides {
                let moved = displace(&svg(path), &[across]).unwrap();
                for step in -8..=8 {
                    let round = Point::from(tip) + 20.0 * Vec2::from_angle(ahead + f64::from(step) * PI / 18.0);
                    let gap = moved.segments().map(|line| line.nearest(round, 1e-9).distance_sq.sqrt()).fold(f64::INFINITY, f64::min);
                    assert!(gap < 0.05, "{gap} from {round:?}, {path} moved {across}");
                }
            }
        }
    }

    #[test]
    fn a_wave_round_a_corner_neither_crosses_itself_nor_turns_back() {
        // A square, and one whose corners are cut off, whose waves come at the corners in every phase.
        let cut = svg("M18 0 L150 0 L168 18 L168 150 L150 168 L18 168 L0 150 L0 18 Z");
        for (path, waves, far) in [(square(0.0, 0.0, 100.0), 10.0, 3.0), (cut, 12.0, 10.0)] {
            for phase in 0..24 {
                let turn = |place: i32| (f64::from(place) / 1000.0 * waves + f64::from(phase) / 24.0) * 2.0 * PI;
                let across: Vec<f64> = (0..=1000).map(|place| far * turn(place).sin()).collect();
                let moved = displace(&path, &across).unwrap();
                let itself = crate::crossings(&[&moved], &[1.0], |crossing| crossing.first_over).unwrap();
                assert_eq!(itself, [], "{phase}");
                // No line of it turns back on the one before.
                let points = corners(&moved);
                for index in 0..points.len() {
                    let [one, other, third] = [0, 1, 2].map(|on| points[(index + on) % points.len()]);
                    let (came, goes) = ((other - one).normalize(), (third - other).normalize());
                    assert!(came.dot(goes) > -0.75, "phase {phase} turns back at {other:?}");
                }
            }
        }
    }

    /// `path` as a closed polygon of so many places, evenly along it.
    fn even(path: &BezPath, count: usize) -> BezPath {
        let length = sigil_picture::length(path);
        polygon((0..count).map(|place| sigil_picture::sample(path, length * place as f64 / count as f64).unwrap().0))
    }

    fn polygon(corners: impl IntoIterator<Item = Point>) -> BezPath {
        let mut path = BezPath::new();
        for corner in corners {
            if path.elements().is_empty() { path.move_to(corner) } else { path.line_to(corner) }
        }
        path.close_path();
        path
    }

    /// Distances that swing `far` to either side so many `times` along a path.
    fn wave(far: f64, times: f64) -> Vec<f64> {
        (0..=1024).map(|place| far * (f64::from(place) / 1024.0 * times * 2.0 * PI).sin()).collect()
    }

    fn filled(path: &BezPath) -> f64 {
        crate::combine(crate::Operation::Unite, &[(path, Fill::NonZero)]).unwrap().area()
    }

    #[test]
    fn sides_shorter_than_their_corners_cut_off_keep_the_outline() {
        let waved = displace(&ellipse(0.0, 0.0, 80.0), &wave(6.0, 12.0)).unwrap();
        // Two bowls that meet at a waist, a stem with a shoulder, and teeth a unit wide.
        let bowls = svg("M43 39 Q52 42 52 57 Q52 79 27 79 Q3 79 3 57 Q3 42 13 39 Q5 34 5 24 Q5 6 27 6 Q50 6 50 24 Q50 34 43 39 Z");
        let stem = svg(
            "M33 37 Q25 37 22 42 Q20 45 20 52 L20 77 L6 77 L6 24 L19.6 24 L19.6 33 Q23 28 25 26 Q29 22.5 35.4 22.5 L37.3 22.6 L37.3 37 Q35 36.7 33 37 Z",
        );
        let teeth = |high: f64| {
            let teeth = (0..=40).map(|tooth| Point::new(f64::from(tooth), if tooth % 2 == 0 { 0.0 } else { high }));
            polygon(teeth.chain([Point::new(40.0, 20.0), Point::new(0.0, 20.0)]))
        };
        // Each with how far inward it can be moved before it crosses itself.
        for (name, path, inward) in [
            ("a waved circle", waved, -5.0),
            ("two bowls", even(&bowls, 100), -5.0),
            ("two bowls finely", even(&bowls, 200), -5.0),
            ("a stem", stem, -2.0),
            ("teeth out", teeth(-6.0), 0.0),
            ("teeth in", teeth(6.0), 0.0),
        ] {
            for across in [1.0, -1.0, 2.0, -2.0, -4.0, -5.0] {
                let moved = displace(&path, &[across]).unwrap();
                assert!(sigil_picture::is_closed(&moved), "{name} moved {across}");
                let (found, meant) = (filled(&moved), crate::offset(&path, Fill::NonZero, across, Join::Round, 4.0).unwrap().area());
                assert!(found > 0.999 * meant, "{name} moved {across} fills {found} of {meant}");
                if across >= inward {
                    near(found / meant, 1.0, 1e-3);
                }
            }
            for across in [&wave(2.0, 30.0)[..], &[1.0, -3.0]] {
                let moved = displace(&path, across).unwrap();
                assert!(sigil_picture::is_closed(&moved) && filled(&moved) > 0.7 * filled(&path), "{name} waved");
            }
        }
    }

    #[test]
    fn each_of_several_smooth_outlines_is_moved_as_it_is_alone() {
        let mut ring = ellipse(0.0, 0.0, 50.0);
        ring.extend(ellipse(0.0, 0.0, 30.0).reverse_subpaths());
        let mut apart = ellipse(0.0, 0.0, 50.0);
        apart.extend(ellipse(100.0, 0.0, 20.0));
        for path in [ring, apart] {
            let given = sigil_picture::subpaths(&path);
            for times in [20.0, 20.5] {
                let across = wave(3.0, times);
                let moved = displace(&path, &across).unwrap();
                assert!(sigil_picture::is_closed(&moved));
                let moved = sigil_picture::subpaths(&moved);
                assert_eq!(moved.len(), 2);
                let mut before = 0.0;
                for (given, moved) in given.iter().zip(&moved) {
                    near(moved.area() / given.area(), 1.0, 0.02);
                    // Alone, with the part of the wave that falls to it.
                    let length = sigil_picture::length(given);
                    let sway = Sway { across: &across, length: sigil_picture::length(&path) };
                    let part: Vec<f64> = (0..=4096).map(|place| sway.at(before + length * f64::from(place) / 4096.0)).collect();
                    near(moved.area() / displace(given, &part).unwrap().area(), 1.0, 1e-3);
                    before += length;
                }
            }
        }
    }

    #[test]
    fn a_closed_outline_begins_where_it_began_and_turns_only_where_it_did() {
        let circle = ellipse(0.0, 0.0, 50.0);
        let [began, begins] = [&circle, &displace(&circle, &wave(3.0, 20.0)).unwrap()].map(|path| path.segments().next().unwrap().start());
        assert!((begins - began).hypot() < 1e-6, "{begins:?} is not {began:?}");
        // This begins half way along a side, whose corners are cut off as any others are. Moved past its
        // middle, a square comes out on the other side.
        let path = svg("M50 0 L100 0 L100 100 L0 100 L0 0 Z");
        for (across, area) in [(-60.0, 400.0), (-10.0, 6400.0)] {
            near(displace(&path, &[across]).unwrap().area(), area, 1e-6);
        }
        assert_eq!(corners(&displace(&path, &[-10.0]).unwrap()).len(), 4);
        let drop = svg("M0 0 C60 -40 60 40 0 0 Z");
        for across in [-3.0, 3.0] {
            let meant = crate::offset(&drop, Fill::NonZero, across, Join::Round, 4.0).unwrap().area();
            near(displace(&drop, &[across]).unwrap().area(), meant, 0.05);
        }
    }

    #[test]
    fn whatever_is_moved_keeps_its_outlines() {
        let mut scatter = Scatter(11);
        for round in 0..600 {
            let mut path = BezPath::new();
            for _ in 0..=round % 3 {
                let mut point = || Point::new(scatter.next(), scatter.next());
                path.move_to(point());
                for edge in 0..3 + round % 7 {
                    match (round + edge) % 3 {
                        0 => path.curve_to(point(), point(), point()),
                        1 => path.quad_to(point(), point()),
                        _ => path.line_to(point()),
                    }
                }
                if round % 5 > 0 {
                    path.close_path();
                }
            }
            let across: Vec<f64> = (0..=round % 6).map(|_| scatter.next() / 3.0 - 16.0).collect();
            let moved = displace(&path, &across).unwrap();
            assert!(moved.is_finite());
            assert_eq!(sigil_picture::subpaths(&moved).len(), sigil_picture::subpaths(&path).len(), "round {round}: {}", path.to_svg());
        }
    }

    #[test]
    fn an_outline_of_two_corners_is_kept_whatever_way_its_distance_changes() {
        // Each corner is one of the same two sides, which cross at both. The last has a corner that hardly turns.
        for data in ["M0 0 Q50 -80 100 0 Q50 80 0 0 Z", "M0 0 Q50 -60 100 0 Z", "M0 0 C40 -60 90 -50 100 0 C90.2 50 40 60 0 0 Z"] {
            let drop = svg(data);
            let long = sigil_picture::length(&drop);
            let mut runs = vec![vec![-0.01, -0.01, 0.0], wave(2.0, 10.0), wave(4.0, 16.0)];
            let whole = || (-3..=3).map(|far| f64::from(2 * far));
            runs.extend(whole().flat_map(|one| whole().flat_map(move |two| whole().map(move |three| vec![one, two, three]))));
            for across in runs {
                let left = sigil_picture::length(&displace(&drop, &across).unwrap()) / long;
                assert!(left > 0.5, "{left} of {data} moved {:?}", &across[..3]);
            }
        }
    }

    #[test]
    fn corners_that_cut_off_all_there_is_are_not_cut() {
        // Moved in by as far as its middle is from its sides, each has nothing left between its cuts.
        for (path, across) in [(square(0.0, 0.0, 10.0), -5.0), (svg("M0 0 L30 0 L0 40 Z"), 10.0), (svg("M0 0 L30 0 L0 40 Z"), -10.0)] {
            let moved = displace(&path, &[across]).unwrap();
            assert!(sigil_picture::length(&moved) > 0.5 * sigil_picture::length(&path), "{}", moved.to_svg());
        }
    }

    #[test]
    fn a_corner_does_not_cut_off_the_loop_of_a_line_that_crosses_itself() {
        // Curves that meet in sharp corners and cross one another far from them.
        let path = svg("M16.8 49 C6 2.2 44.8 40.8 70.3 5.1 C40.3 39.7 2.7 96.6 21.9 9.4 C47.5 16.5 62.2 34.6 12.4 5.2 C72.8 27.5 78.8 46.5 93.3 30.1 Z \
             M200 0 L260 80 C320 160 360 20 260 10 L205 90");
        for across in [1.6, -1.6] {
            let moved = displace(&path, &[across]).unwrap();
            for (given, moved) in sigil_picture::subpaths(&path).iter().zip(sigil_picture::subpaths(&moved)) {
                // The points of its sharpest corners are long, and go.
                near(sigil_picture::length(&moved) / sigil_picture::length(given), 1.0, 0.2);
            }
        }
    }

    #[test]
    fn what_is_all_in_one_place_goes_nowhere_and_is_not_measured() {
        // Two thousand curves, any of which would be halved a million times to be measured.
        for place in [Point::ORIGIN, Point::new(5.0, 5.0)] {
            let mut path = svg("M0 0");
            (0..2000).for_each(|_| path.curve_to((0.0, 0.0), (0.0, 0.0), (0.0, 0.0)));
            path.close_path();
            let path = kurbo::Affine::translate(place.to_vec2()) * path;
            assert_eq!(displace(&path, &[1.0, -1.0, 2.0]).unwrap(), BezPath::new());
            // Parted by no more than rounding.
            assert_eq!(displace(&ellipse(place.x, place.y, place.x * 1e-17), &[1.0]).unwrap(), BezPath::new());
        }
    }

    #[test]
    fn nothing_moves_to_nothing_and_what_cannot_serve_is_refused() {
        assert_eq!(displace(&BezPath::new(), &[1.0]).unwrap(), BezPath::new());
        assert_eq!(displace(&svg("M3 3 L3 3"), &[1.0]).unwrap(), BezPath::new());
        for across in [&[][..], &[f64::NAN], &[0.0, f64::INFINITY]] {
            assert!(displace(&svg("M0 0 L1 0"), across).unwrap_err().message().contains("'across'"));
        }
    }
}
