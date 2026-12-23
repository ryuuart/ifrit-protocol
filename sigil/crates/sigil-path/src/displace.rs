use std::f64::consts::PI;

use kurbo::{BezPath, ParamCurve, ParamCurveArclen, PathSeg, Point, Vec2};
use sigil_core::{Error, Result};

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
    let subpaths = sigil_picture::subpaths(path);
    let mut length = 0.0;
    let mut measured: Vec<Vec<Piece>> = Vec::new();
    for subpath in &subpaths {
        let mut pieces = Vec::new();
        let accuracy = size * SAME;
        for segment in subpath.segments().flat_map(|segment| parted(segment, accuracy)) {
            let piece = Piece { segment, start: length, length: segment.arclen(accuracy), accuracy };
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
        let points = straightened(sides_joined(pieces, &sway, closed), size * SAME, closed);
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
                self.segment.inv_arclen(along, self.accuracy)
            };
            let sideways = left(sigil_picture::heading(self.segment, share)) * sway.at(self.start + along);
            (self.start + along, self.segment.eval(share) + sideways)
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
        let way = |along: f64| sigil_picture::heading(self.segment, self.segment.inv_arclen(along, self.accuracy));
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

/// How far along the path a point is, and where it was moved to.
type Place = (f64, Point);

/// One unit to the left of a way, where the y axis points down.
fn left(heading: f64) -> Vec2 {
    Vec2::new(heading.sin(), -heading.cos())
}

/// The points of one subpath moved, its corners rounded and cut off.
fn sides_joined(pieces: &[Piece], sway: &Sway, closed: bool) -> Vec<Point> {
    // The sides between two corners, each with the piece it begins and ends with.
    let mut sides: Vec<(Vec<Place>, usize, usize)> = Vec::new();
    for (index, piece) in pieces.iter().enumerate() {
        let points = piece.moved(sway);
        match sides.last_mut() {
            Some((side, _, last)) if turn(&pieces[*last], piece).abs() <= CORNER => {
                side.extend(points);
                *last = index;
            }
            _ => sides.push((points, index, index)),
        }
    }
    let count = sides.len();
    let mut arcs: Vec<Vec<Point>> = vec![Vec::new(); count];
    for index in 0..if closed { count } else { count.saturating_sub(1) } {
        let next = (index + 1) % count;
        let (before, after) = (&pieces[sides[index].2], &pieces[sides[next].1]);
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
        // How many points each side keeps back from the corner, and where the two then meet.
        let cut = meet(&sides[index].0, &sides[next].0).or_else(|| {
            let across = f64::midpoint(leaves, enters);
            let back = across.abs() * (turned / 2.0).abs().tan();
            let (end, start) = (before.start + before.length, after.start);
            let (one, other) = (&sides[index].0, &sides[next].0);
            // A side shorter than that has nothing left to join to.
            let kept = one.iter().rposition(|(distance, _)| end - distance >= back)?;
            let dropped = other.iter().position(|(distance, _)| distance - start >= back)?;
            let mitre = left(before.heading(true) + turned / 2.0) * (across / (turned / 2.0).cos());
            Some((kept + 1, dropped, after.segment.start() + mitre))
        });
        if let Some((kept, dropped, point)) = cut {
            sides[index].0.truncate(kept);
            arcs[index].push(point);
            let after = &mut sides[next].0;
            // A side alone that joins itself has lost its end just now.
            after.drain(..dropped.min(after.len()));
        }
    }
    sides.into_iter().zip(arcs).flat_map(|((side, ..), arc)| side.into_iter().map(|(_, point)| point).chain(arc)).collect()
}

/// How far the path turns from one piece into another, clockwise above nought.
fn turn(before: &Piece, after: &Piece) -> f64 {
    least_turn(after.heading(false) - before.heading(true))
}

/// A turn as the shorter of the two ways round it.
fn least_turn(turned: f64) -> f64 {
    turned - (turned / (2.0 * PI)).round() * 2.0 * PI
}

/// Where the end of one side first crosses the beginning of the next, going
/// out from the corner between them: how many points of the first come
/// before it, how many of the second do, and where it is.
fn meet(before: &[Place], after: &[Place]) -> Option<(usize, usize, Point)> {
    let (one, other) = ((before.len() - 1).min(BESIDE), (after.len() - 1).min(BESIDE));
    for out in 0..(one + other).saturating_sub(1) {
        for on in out.saturating_sub(one - 1)..=out.min(other - 1) {
            let back = before.len() - 2 - (out - on);
            let ((start, end), (other_start, other_end)) = ((before[back].1, before[back + 1].1), (after[on].1, after[on + 1].1));
            let (ahead, across) = (end - start, other_end - other_start);
            let between = ahead.cross(across);
            let (share, other_share) = ((other_start - start).cross(across) / between, (other_start - start).cross(ahead) / between);
            if (0.0..=1.0).contains(&share) && (0.0..=1.0).contains(&other_share) {
                return Some((back + 1, on + 1, start.lerp(end, share)));
            }
        }
    }
    None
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
    use kurbo::{ParamCurveNearest, Shape};

    use super::*;
    use crate::testing::{ellipse, near, square, svg};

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

    #[test]
    fn nothing_moves_to_nothing_and_what_cannot_serve_is_refused() {
        assert_eq!(displace(&BezPath::new(), &[1.0]).unwrap(), BezPath::new());
        assert_eq!(displace(&svg("M3 3 L3 3"), &[1.0]).unwrap(), BezPath::new());
        for across in [&[][..], &[f64::NAN], &[0.0, f64::INFINITY]] {
            assert!(displace(&svg("M0 0 L1 0"), across).unwrap_err().message().contains("'across'"));
        }
    }
}
