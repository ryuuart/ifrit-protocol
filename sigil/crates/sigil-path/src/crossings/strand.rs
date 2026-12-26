use kurbo::{BezPath, ParamCurve, PathEl, PathSeg, Point, Shape, Vec2};

/// How far the lines that stand for a curve are from it, as a share of the
/// length of that curve alone, so nothing else given moves its crossings.
const FLATNESS: f64 = 1e-5;

/// How near two places are to be one, as a share of the size of a strand.
const SAME: f64 = 1e-9;

/// How far a strand's points are moved, as a share of its farthest
/// coordinate: far above what a coordinate is rounded by, and far below
/// [`SAME`] of a strand that is not much smaller than it is far away.
const NUDGE: f64 = 1e-11;

/// How nearly a strand turns back the way it came, in radians, to be given
/// two points there.
const SHARP: f64 = 0.01;

/// One subpath, as its curves and as the lines that stand for them.
///
/// Each point of the lines is moved by a hair, a different way for each. So
/// no point of one strand lies on a line of another, no two lines run along
/// each other, and no three meet in one place: strands cross in the open or
/// not at all, and two closed ones cross an even number of times.
pub(super) struct Strand {
    pub path: usize,
    /// How far along the path the strand begins.
    pub start: f64,
    /// Each segment, how far along the strand it begins, and its length.
    segments: Vec<(PathSeg, f64, f64)>,
    pub length: f64,
    pub closed: bool,
    pub points: Vec<Point>,
    /// The points as they are before any is moved.
    pub given: Vec<Point>,
    /// How far along the strand each of `points` is.
    pub along: Vec<f64>,
    /// How far each line may be from the curve it stands for.
    loose: Vec<f64>,
    /// How near two places on the strand are to be one.
    pub same: f64,
    /// How far a point may have been moved, either way.
    nudge: f64,
}

/// The strands of the path given at `index`.
pub(super) fn strands(index: usize, path: &BezPath) -> Vec<Strand> {
    let mut start = 0.0;
    let mut strands = Vec::new();
    for (place, subpath) in sigil_picture::subpaths(path).into_iter().enumerate() {
        let bounds = subpath.bounding_box();
        let far = [bounds.x0, bounds.y0, bounds.x1, bounds.y1].iter().fold(0.0_f64, |far, edge| far.max(edge.abs()));
        let nudge = far * NUDGE;
        let mut strand = Strand {
            path: index,
            start,
            segments: Vec::new(),
            length: 0.0,
            closed: sigil_picture::is_closed(&subpath),
            points: Vec::new(),
            given: Vec::new(),
            along: Vec::new(),
            loose: Vec::new(),
            same: bounds.width().max(bounds.height()) * SAME + 64.0 * nudge,
            nudge,
        };
        for segment in subpath.segments() {
            strand.push(segment);
        }
        start += strand.length;
        if strand.points.len() > 1 {
            strand.blunt();
            strand.unsettle((index as u64) << 32 | place as u64);
            strands.push(strand);
        }
    }
    strands
}

impl Strand {
    fn push(&mut self, segment: PathSeg) {
        let length = sigil_picture::segment_length(segment, self.same);
        if length <= self.same {
            return;
        }
        let mut lines = vec![segment.start()];
        kurbo::flatten([PathEl::MoveTo(segment.start()), segment.as_path_el()], length * FLATNESS, |element| {
            if let PathEl::LineTo(point) = element {
                lines.push(point);
            }
        });
        lines.dedup_by(|next, before| (*next - *before).hypot() <= self.same);
        let drawn: f64 = lines.windows(2).map(|line| (line[1] - line[0]).hypot()).sum();
        if self.points.is_empty() {
            self.points.push(segment.start());
            self.along.push(0.0);
        }
        let loose = if matches!(segment, PathSeg::Line(_)) { 0.0 } else { 2.0 * length * FLATNESS };
        // The lines are a little shorter than the curve, and their lengths
        // are shared out so that both come to the segment's end together.
        let mut distance = self.length;
        for line in lines.windows(2) {
            distance += (line[1] - line[0]).hypot() * length / drawn;
            self.points.push(line[1]);
            self.along.push(distance);
            self.loose.push(loose);
        }
        self.segments.push((segment, self.length, length));
        self.length += length;
    }

    /// Gives the strand two points where it turns back on itself. Its lines
    /// on either side would otherwise come so near each other at the point
    /// they share that which of them another strand comes to first is lost
    /// in rounding. Moved each its own way, two points hold them apart.
    fn blunt(&mut self) {
        let last = self.points.len() - 1;
        for index in (1..=last).rev() {
            let after = match index {
                index if index < last => index + 1,
                _ if self.closed => 1,
                _ => continue,
            };
            let (came, goes) = (self.points[index] - self.points[index - 1], self.points[after] - self.points[index]);
            if came.dot(goes) < 0.0 && came.cross(goes).abs() < SHARP * came.hypot() * goes.hypot() {
                self.points.insert(index, self.points[index]);
                self.along.insert(index, self.along[index] - self.nudge);
                self.loose.insert(index, self.loose[index - 1]);
            }
        }
    }

    /// Moves every point by a hair, the same on every run.
    fn unsettle(&mut self, seed: u64) {
        let mut state = seed.wrapping_add(1).wrapping_mul(0x9e37_79b9_7f4a_7c15);
        let mut next = || {
            state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
            let mixed = (state ^ state >> 30).wrapping_mul(0xbf58_476d_1ce4_e5b9);
            let mixed = (mixed ^ mixed >> 27).wrapping_mul(0x94d0_49bb_1331_11eb);
            ((mixed ^ mixed >> 31) >> 11) as f64 / (1_u64 << 52) as f64 - 1.0
        };
        self.given.clone_from(&self.points);
        for point in &mut self.points {
            *point += Vec2::new(next(), next()) * self.nudge;
        }
        if self.closed
            && let Some(last) = self.points.len().checked_sub(1)
        {
            self.points[last] = self.points[0];
        }
    }

    /// How far it is from one place on the strand to another, going forward
    /// or backward, and round past the start of a closed strand.
    pub fn ahead(&self, from: f64, to: f64, forward: bool) -> f64 {
        let ahead = if forward { to - from } else { from - to };
        if self.closed && ahead < 0.0 { ahead + self.length } else { ahead }
    }

    /// The point `distance` along the strand, on the lines that stand for it.
    /// Before the start of a closed strand is the end of it.
    pub fn at(&self, distance: f64) -> Point {
        let distance = if self.closed { distance.rem_euclid(self.length) } else { distance.clamp(0.0, self.length) };
        let line = self.along.partition_point(|along| *along <= distance).clamp(1, self.points.len() - 1) - 1;
        let (from, to) = (self.along[line], self.along[line + 1]);
        self.points[line].lerp(self.points[line + 1], ((distance - from) / (to - from)).clamp(0.0, 1.0))
    }

    /// How near a place on the strand is to one on `other` to be the same.
    pub fn near(&self, other: &Self) -> f64 {
        self.same.min(other.same) + 4.0 * (self.nudge + other.nudge)
    }

    /// The part of the strand between two distances along it, which on a
    /// closed one may run past its start.
    pub fn stretch(&self, from: f64, to: f64) -> BezPath {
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
                    distance => sigil_picture::segment_parameter(*segment, distance, accuracy),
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

/// A hand moving along the lines of a strand, one way.
pub(super) struct Walk<'a> {
    strand: &'a Strand,
    /// The line it is on, and how far along the strand it is.
    line: usize,
    distance: f64,
    forward: bool,
}

impl<'a> Walk<'a> {
    pub fn from(strand: &'a Strand, distance: f64, forward: bool) -> Self {
        let line = strand.along.partition_point(|along| *along <= distance).clamp(1, strand.points.len() - 1) - 1;
        Self { strand, line, distance, forward }
    }

    fn point(&self) -> Point {
        let Strand { points, along, .. } = self.strand;
        let share = (self.distance - along[self.line]) / (along[self.line + 1] - along[self.line]);
        points[self.line].lerp(points[self.line + 1], share)
    }

    /// How far the end of the line it is on is.
    fn left(&self) -> f64 {
        let along = &self.strand.along;
        if self.forward { along[self.line + 1] - self.distance } else { self.distance - along[self.line] }.max(0.0)
    }

    /// Moves on, no further than the end of the line it is on.
    fn advance(&mut self, by: f64) {
        self.distance += if self.forward { by } else { -by };
    }

    /// Goes over to the next line where it stands at the end of one.
    fn turn(&mut self) {
        let count = self.strand.points.len() - 1;
        self.line = if self.forward { self.line + 1 } else { self.line + count - 1 } % count;
        self.distance = self.strand.along[self.line + usize::from(!self.forward)];
    }

    /// Moves two hands on by `by`, and answers whether they were nowhere
    /// further apart than the lines are from the curves they stand for.
    pub fn together(one: &mut Self, other: &mut Self, by: f64) -> bool {
        let same = one.strand.near(other.strand);
        let mut left = by;
        loop {
            let step = left.min(one.left()).min(other.left());
            let ends = (step >= one.left(), step >= other.left());
            one.advance(step);
            other.advance(step);
            left -= step;
            // Both go straight between two such stops, so they are furthest
            // apart at one of them.
            let near = same + one.strand.loose[one.line] + other.strand.loose[other.line];
            if (one.point() - other.point()).hypot() > near {
                return false;
            }
            if left <= same * 1e-3 {
                return true;
            }
            if ends.0 {
                one.turn();
            }
            if ends.1 {
                other.turn();
            }
        }
    }
}
