use std::cmp::Ordering;
use std::collections::VecDeque;
use std::f64::consts::TAU;

use kurbo::{BezPath, ParamCurve, ParamCurveArclen, PathEl, PathSeg, Point, Vec2};
use sigil_core::{Error, Result};

use crate::combine::check_finite;

/// A place where two strands pass one another, or one strand passes itself.
#[derive(Clone, Debug, PartialEq)]
pub struct Crossing {
    pub point: Point,
    /// The pass that goes over, where every strand goes over and under in turn.
    pub over: Pass,
    /// The pass that goes under.
    pub under: Pass,
}

/// One of the two strands at a [`Crossing`].
#[derive(Clone, Debug, PartialEq)]
pub struct Pass {
    /// The path the strand belongs to, by its place among those given.
    pub path: usize,
    /// How far along that path the crossing is, every subpath end to end.
    pub distance: f64,
    /// The stretch of the strand to draw again to put it on top here. It
    /// reaches past the other strand's edges, and no further than half way
    /// to the crossing before or after.
    pub patch: BezPath,
}

/// How far the lines that stand for a curve are from it, as a share of the
/// length of that curve alone, so nothing else given moves its crossings.
const FLATNESS: f64 = 1e-5;

/// How near two places are to be one, as a share of the same size.
const SAME: f64 = 1e-9;

/// How nearly two directions agree, in radians, to be one.
const ALONGSIDE: f64 = 1e-7;

/// How much further than the other strand's edge a patch reaches, as a
/// share of the way there, so that its own ends are clear of the edge.
const MARGIN: f64 = 1.125;

/// Every place where the strands of `paths` cross, in the order a hand
/// following each path in turn comes to them. A strand is a subpath, and it
/// may cross itself.
///
/// The first crossing's first pass goes over. From there each strand goes
/// over and under in turn, which closed strands always can. Where open ones
/// leave no way to, two neighbouring crossings are alike somewhere.
///
/// `width` is that of the widest line the strands are drawn with, and says
/// how long a patch is. Strands that touch without passing, run along each
/// other or end on one another do not cross there.
///
/// Refuses a coordinate that is not finite, and a width that is not more
/// than nought.
pub fn crossings(paths: &[&BezPath], width: f64) -> Result<Vec<Crossing>> {
    if !(width.is_finite() && width > 0.0) {
        return Err(Error::new(format!("'width' is a finite number of more than 0, not {width}")));
    }
    for path in paths {
        check_finite(path)?;
    }
    let bounds = paths.iter().filter(|path| !path.is_empty()).map(|path| path.control_box()).reduce(|all, one| all.union(one));
    let size = bounds.map_or(0.0, |bounds| bounds.width().max(bounds.height()));
    if size == 0.0 || !size.is_finite() {
        return Ok(Vec::new());
    }
    let strands: Vec<Strand> = paths.iter().enumerate().flat_map(|(index, path)| strands(index, path, size)).collect();
    let meetings = meetings(&strands, size * SAME);
    let stops = stops(&strands, &meetings);
    let over = in_turn(&stops, meetings.len());
    Ok(meetings
        .iter()
        .enumerate()
        .map(|(index, meeting)| {
            let pass = |side: usize| {
                let (strand, distance) = meeting.places[side];
                let room = room(&strands[strand], &stops[strand], distance, size * SAME);
                let reach = (meeting.reach * width).min(room);
                Pass {
                    path: strands[strand].path,
                    distance: strands[strand].start + distance,
                    patch: strands[strand].stretch(distance - reach, distance + reach),
                }
            };
            let upper = usize::from(!over[index]);
            Crossing { point: meeting.point, over: pass(upper), under: pass(1 - upper) }
        })
        .collect())
}

/// One subpath, as its curves and as the lines that stand for them.
struct Strand {
    path: usize,
    /// How far along the path the strand begins.
    start: f64,
    /// Each segment, how far along the strand it begins, and its length.
    segments: Vec<(PathSeg, f64, f64)>,
    length: f64,
    closed: bool,
    points: Vec<Point>,
    /// How far along the strand each of `points` is.
    along: Vec<f64>,
}

/// The strands of the path given at `index`.
fn strands(index: usize, path: &BezPath, size: f64) -> Vec<Strand> {
    let mut start = 0.0;
    let mut strands = Vec::new();
    for subpath in sigil_picture::subpaths(path) {
        let mut strand = Strand {
            path: index,
            start,
            segments: Vec::new(),
            length: 0.0,
            closed: sigil_picture::is_closed(&subpath),
            points: Vec::new(),
            along: Vec::new(),
        };
        for segment in subpath.segments() {
            strand.push(segment, size);
        }
        start += strand.length;
        if strand.points.len() > 1 {
            strands.push(strand);
        }
    }
    strands
}

impl Strand {
    fn push(&mut self, segment: PathSeg, size: f64) {
        let length = segment.arclen(size * SAME);
        if length <= size * SAME {
            return;
        }
        let mut lines = vec![segment.start()];
        kurbo::flatten([PathEl::MoveTo(segment.start()), segment.as_path_el()], length * FLATNESS, |element| {
            if let PathEl::LineTo(point) = element {
                lines.push(point);
            }
        });
        lines.dedup_by(|next, before| (*next - *before).hypot() <= size * SAME);
        let drawn: f64 = lines.windows(2).map(|line| (line[1] - line[0]).hypot()).sum();
        if self.points.is_empty() {
            self.points.push(segment.start());
            self.along.push(0.0);
        }
        // The lines are a little shorter than the curve, and their lengths
        // are shared out so that both come to the segment's end together.
        let mut distance = self.length;
        for line in lines.windows(2) {
            distance += (line[1] - line[0]).hypot() * length / drawn;
            self.points.push(line[1]);
            self.along.push(distance);
        }
        self.segments.push((segment, self.length, length));
        self.length += length;
    }

    /// The place a share of the way along one of the strand's lines: how far
    /// along the strand it is, and the way the strand leaves it backward and
    /// forward. `None` at an end of an open strand, which has only one.
    fn place(&self, line: usize, share: f64, same: f64) -> Option<(f64, Vec2, Vec2)> {
        let (start, end) = (self.points[line], self.points[line + 1]);
        let ahead = end - start;
        let last = self.points.len() - 1;
        let vertex = if share * ahead.hypot() <= same {
            line
        } else if (1.0 - share) * ahead.hypot() <= same {
            line + 1
        } else {
            return Some((self.along[line] + share * (self.along[line + 1] - self.along[line]), -ahead, ahead));
        };
        let (before, after) = match vertex {
            0 if self.closed => (last - 1, 1),
            vertex if vertex == last && self.closed => (last - 1, 1),
            0 => return None,
            vertex if vertex == last => return None,
            vertex => (vertex - 1, vertex + 1),
        };
        let here = self.points[vertex];
        let distance = if vertex == last { 0.0 } else { self.along[vertex] };
        Some((distance, self.points[before] - here, self.points[after] - here))
    }

    /// The part of the strand between two distances along it, which on a
    /// closed one may run past its start.
    fn stretch(&self, from: f64, to: f64) -> BezPath {
        let mut path = BezPath::new();
        let laps: &[f64] = if self.closed { &[-1.0, 0.0, 1.0] } else { &[0.0] };
        for lap in laps {
            for (segment, start, length) in &self.segments {
                let start = start + lap * self.length;
                let (enter, leave) = ((from - start).max(0.0), (to - start).min(*length));
                if leave - enter <= self.length * SAME {
                    continue;
                }
                let accuracy = length * SAME;
                let parameter = |distance: f64| match distance {
                    distance if distance <= 0.0 => 0.0,
                    distance if distance >= *length => 1.0,
                    distance => segment.inv_arclen(distance, accuracy),
                };
                let part = segment.subsegment(parameter(enter)..parameter(leave));
                if path.is_empty() {
                    path.move_to(part.start());
                }
                path.push(part.as_path_el());
            }
        }
        path
    }
}

/// Two strands passing one another, before it is known which goes over.
struct Meeting {
    point: Point,
    /// Each pass's strand and how far along it, the earlier first.
    places: [(usize, f64); 2],
    /// How far either way of the crossing a line has to be drawn again to
    /// cover another, both one unit wide.
    reach: f64,
}

/// Where the lines that stand for `strands` pass one another, in order.
fn meetings(strands: &[Strand], same: f64) -> Vec<Meeting> {
    struct Side {
        strand: usize,
        line: usize,
        left: f64,
        right: f64,
        top: f64,
        bottom: f64,
    }
    let mut sides: Vec<Side> = Vec::new();
    for (strand, Strand { points, .. }) in strands.iter().enumerate() {
        for (line, ends) in points.windows(2).enumerate() {
            let (start, end) = (ends[0], ends[1]);
            sides.push(Side {
                strand,
                line,
                left: start.x.min(end.x) - same,
                right: start.x.max(end.x) + same,
                top: start.y.min(end.y) - same,
                bottom: start.y.max(end.y) + same,
            });
        }
    }
    sides.sort_by(|one, other| one.left.total_cmp(&other.left));
    let mut found: Vec<Meeting> = Vec::new();
    for (index, one) in sides.iter().enumerate() {
        for other in sides[index + 1..].iter().take_while(|other| other.left <= one.right) {
            if other.top <= one.bottom && one.top <= other.bottom {
                found.extend(meeting(strands, (one.strand, one.line), (other.strand, other.line), same));
            }
        }
    }
    found.sort_by(|one, other| {
        let [(strand, distance), (across, there)] = one.places;
        let [(other_strand, other_distance), (other_across, other_there)] = other.places;
        strand
            .cmp(&other_strand)
            .then(distance.total_cmp(&other_distance))
            .then(across.cmp(&other_across))
            .then(there.total_cmp(&other_there))
    });
    // A crossing at the end of a line is found again at the start of the next.
    let mut kept: Vec<Meeting> = Vec::new();
    for meeting in found {
        let repeated = kept
            .iter()
            .rev()
            .take_while(|before| {
                before.places[0].0 == meeting.places[0].0 && meeting.places[0].1 - before.places[0].1 <= 4.0 * same
            })
            .any(|before| {
                before.places[1].0 == meeting.places[1].0 && (before.places[1].1 - meeting.places[1].1).abs() <= 4.0 * same
            });
        if !repeated {
            kept.push(meeting);
        }
    }
    kept
}

/// Where one line of a strand passes one of another's, or another of its own.
fn meeting(strands: &[Strand], one: (usize, usize), other: (usize, usize), same: f64) -> Option<Meeting> {
    let line = |(strand, line): (usize, usize)| (strands[strand].points[line], strands[strand].points[line + 1]);
    let ((start, end), (other_start, other_end)) = (line(one), line(other));
    let (ahead, across) = (end - start, other_end - other_start);
    let turned = ahead.cross(across);
    if turned.abs() <= ahead.hypot() * across.hypot() * ALONGSIDE {
        return None;
    }
    let between = other_start - start;
    let share = between.cross(across) / turned;
    let other_share = between.cross(ahead) / turned;
    let within = |share: f64, length: f64| share * length >= -same && (share - 1.0) * length <= same;
    if !within(share, ahead.hypot()) || !within(other_share, across.hypot()) {
        return None;
    }
    let (distance, back, forward) = strands[one.0].place(one.1, share, same)?;
    let (other_distance, other_back, other_forward) = strands[other.0].place(other.1, other_share, same)?;
    // The strands pass where one leaves on either side of the other. A
    // strand that turns away again on the side it came from only touches.
    let from = |direction: Vec2| forward.cross(direction).atan2(forward.dot(direction)).rem_euclid(TAU);
    let (behind, leaves, came) = (from(back), from(other_forward), from(other_back));
    let along = |angle: f64| {
        angle < ALONGSIDE || TAU - angle < ALONGSIDE || (angle - behind).abs() < ALONGSIDE
    };
    if along(leaves) || along(came) || (leaves < behind) == (came < behind) {
        return None;
    }
    let mut places = [(one.0, distance), (other.0, other_distance)];
    places.sort_by(|one, other| one.0.cmp(&other.0).then(one.1.total_cmp(&other.1)));
    // Two lines one unit wide cover a parallelogram between them, and this
    // is how far its farthest corner is from the crossing along either.
    let (sine, cosine) = (turned.abs() / (ahead.hypot() * across.hypot()), ahead.dot(across).abs() / (ahead.hypot() * across.hypot()));
    Some(Meeting { point: start + ahead * share, places, reach: MARGIN * 0.5 * (1.0 + cosine) / sine })
}

/// A pass along a strand: how far along, which meeting, and which of its two.
type Stop = (f64, usize, usize);

/// The passes along each strand, in the order the strand comes to them.
fn stops(strands: &[Strand], meetings: &[Meeting]) -> Vec<Vec<Stop>> {
    let mut stops: Vec<Vec<Stop>> = strands.iter().map(|_| Vec::new()).collect();
    for (index, meeting) in meetings.iter().enumerate() {
        for (side, (strand, distance)) in meeting.places.iter().enumerate() {
            stops[*strand].push((*distance, index, side));
        }
    }
    for along in &mut stops {
        along.sort_by(|one, other| one.partial_cmp(other).unwrap_or(Ordering::Equal));
    }
    stops
}

/// Whether the first pass of each meeting goes over, so that along every
/// strand one that goes over is followed by one that goes under.
fn in_turn(stops: &[Vec<Stop>], count: usize) -> Vec<bool> {
    let mut beside: Vec<Vec<(usize, bool)>> = vec![Vec::new(); count];
    for along in stops {
        for pair in along.windows(2) {
            let ((_, one, side), (_, other, other_side)) = (pair[0], pair[1]);
            // Two passes on the same side of their meetings are told apart
            // by the meetings being decided differently.
            let differ = side == other_side;
            beside[one].push((other, differ));
            beside[other].push((one, differ));
        }
    }
    let mut decided: Vec<Option<bool>> = vec![None; count];
    for first in 0..count {
        if decided[first].is_some() {
            continue;
        }
        decided[first] = Some(true);
        let mut waiting = VecDeque::from([first]);
        while let Some(meeting) = waiting.pop_front() {
            let over = decided[meeting] == Some(true);
            for &(next, differ) in &beside[meeting] {
                if decided[next].is_none() {
                    decided[next] = Some(over != differ);
                    waiting.push_back(next);
                }
            }
        }
    }
    decided.into_iter().map(|over| over == Some(true)).collect()
}

/// How far a patch about `distance` may reach along `strand`: half way to
/// the nearest pass before or after it, and no further than the strand.
/// `stops` are the strand's own, in order.
fn room(strand: &Strand, stops: &[Stop], distance: f64, same: f64) -> f64 {
    let apart = |other: f64| {
        let direct = (other - distance).abs();
        if strand.closed { direct.min(strand.length - direct) } else { direct }
    };
    let further = |stop: &Stop| Some(apart(stop.0)).filter(|apart| *apart > 4.0 * same);
    let (before, after) = stops.split_at(stops.partition_point(|stop| stop.0 < distance));
    // A closed strand goes on from its last pass to its first.
    let (first, last) = if strand.closed { (before, after) } else { (&[][..], &[][..]) };
    let back = before.iter().rev().chain(last.iter().rev()).find_map(further);
    let on = after.iter().chain(first).find_map(further);
    [back, on].into_iter().flatten().fold(strand.length, f64::min) / 2.0
}

#[cfg(test)]
mod tests;
