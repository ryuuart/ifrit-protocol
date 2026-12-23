use std::cmp::Reverse;
use std::collections::BinaryHeap;

use kurbo::{BezPath, Cap, Join, ParamCurveNearest, Stroke, StrokeOpts};

use super::meetings::{Meeting, Stop};
use super::strand::Strand;

/// How wide an area is for the width of its strand's line, so that its edges
/// are clear of the line's own.
const AREA: f64 = 1.25;

/// How far apart two strands stand where they no longer meet, for half the
/// width of the line of each together. A patch cut off there ends outside the
/// other strand's area.
const APART: f64 = 1.25;

/// How long the steps are that two strands are followed in, for half the
/// width of the line of each together, and the most steps there are one way.
const STEP: f64 = 0.125;
const STEPS: f64 = 65536.0;

/// How many steps along the other strand, either way of the place last
/// nearest, the nearest is looked for in.
const AROUND: i64 = 16;

/// How many passes beside each are looked at for one its area may run into.
const BESIDE: usize = 64;

/// How far a meeting goes on along one of its strands, one way.
#[derive(Clone, Copy)]
struct Reach {
    /// Where the other strand is clear of this one, or this one ends.
    /// Where the two cross again before that, a little beyond the place.
    far: f64,
    /// The meeting they come to while still side by side, and how far off.
    again: Option<(usize, f64)>,
    /// Whether the strand ends there.
    ends: bool,
}

/// How far each meeting goes on along both its strands.
pub(super) struct Reaches<'a> {
    strands: &'a [Strand],
    meetings: &'a [Meeting],
    stops: &'a [Vec<Stop>],
    /// How wide the line of each strand is.
    widths: &'a [f64],
    /// Of each meeting, along each of its two, backward and forward.
    reaches: Vec<[[Reach; 2]; 2]>,
}

impl<'a> Reaches<'a> {
    pub fn new(strands: &'a [Strand], meetings: &'a [Meeting], stops: &'a [Vec<Stop>], widths: &'a [f64]) -> Self {
        let mut reaches = Self { strands, meetings, stops, widths, reaches: Vec::new() };
        // Where along its strand each pass comes in the order of that strand.
        let mut ranks = vec![[0; 2]; meetings.len()];
        for along in stops {
            for (rank, (_, meeting, side)) in along.iter().enumerate() {
                ranks[*meeting][*side] = rank;
            }
        }
        reaches.reaches = (0..meetings.len())
            .map(|index| [0, 1].map(|side| [false, true].map(|forward| reaches.follow(index, side, ranks[index][side], forward))))
            .collect();
        reaches
    }

    /// How far along the strand of a pass there is anything of it to follow.
    /// A strand that crosses itself is followed half way to its other pass.
    fn limit(&self, index: usize, side: usize, forward: bool) -> f64 {
        let places = self.meetings[index].places;
        let (strand, distance) = places[side];
        let (other, other_distance) = places[1 - side];
        let strand = &self.strands[strand];
        let whole = match (strand.closed, forward) {
            (true, _) => strand.length,
            (false, true) => strand.length - distance,
            (false, false) => distance,
        };
        let ahead = strand.ahead(distance, other_distance, forward);
        if other == places[side].0 && ahead >= 0.0 { whole.min(ahead / 2.0) } else { whole }
    }

    /// Follows one strand of a meeting one way until the other is clear of it.
    fn follow(&self, index: usize, side: usize, rank: usize, forward: bool) -> Reach {
        let places = self.meetings[index].places;
        let (one, distance) = places[side];
        let (other, other_distance) = places[1 - side];
        let (strand, other_strand) = (&self.strands[one], &self.strands[other]);
        let limit = self.limit(index, side, forward);
        let width = f64::midpoint(self.widths[one], self.widths[other]);
        let step = (width * STEP).max(limit / STEPS);
        let apart = width * APART;
        #[expect(clippy::cast_possible_truncation, reason = "no more steps than the longest strand has")]
        let ways = [false, true].map(|forward| (self.limit(index, 1 - side, forward) / step).ceil().min(1e9) as i64);
        // The places where the two strands cross again, the nearest first.
        let stops = &self.stops[one];
        let mut next = (1..stops.len())
            .map_while(|on| {
                let place = if forward { rank + on } else { rank + stops.len() - on };
                (strand.closed || (place < stops.len()) == forward).then(|| stops[place % stops.len()])
            })
            .map(|(at, meeting, side)| (strand.ahead(distance, at, forward), meeting, self.meetings[meeting].places[1 - side]))
            .filter(|(_, _, (crossed, _))| *crossed == other)
            .peekable();
        let (least, most) = (-self.limit(index, 1 - side, false), self.limit(index, 1 - side, true));
        #[expect(clippy::cast_precision_loss, reason = "a count of steps")]
        let other_along = |steps: i64| other_distance + (steps as f64 * step).clamp(least, most);
        // The other strand a step at a time from the crossing, backward and forward, as far as it has been asked for.
        let mut stepped = [vec![other_strand.at(other_distance)], vec![other_strand.at(other_distance)]];
        let mut other_at = |steps: i64| {
            let way = &mut stepped[usize::from(steps > 0)];
            while way.len() as u64 <= steps.unsigned_abs() {
                way.push(other_strand.at(other_along(way.len().cast_signed() as i64 * steps.signum())));
            }
            way[steps.unsigned_abs() as usize]
        };
        let (mut walked, mut nearest) = (0.0, 0_i64);
        while walked < limit {
            walked = f64::min(walked + step, limit);
            let here = strand.at(if forward { distance + walked } else { distance - walked });
            let mut best = (f64::INFINITY, nearest);
            let (from, to) = ((nearest - AROUND).max(-ways[0]), (nearest + AROUND).min(ways[1]));
            let mut before = other_at(from);
            for steps in from + 1..=to.max(from + 1) {
                let after = other_at(steps);
                let gap = kurbo::Line::new(before, after).nearest(here, 0.0).distance_sq;
                if gap < best.0 {
                    best = (gap, steps);
                }
                before = after;
            }
            nearest = best.1;
            while let Some((away, meeting, (_, crossed))) = next.next_if(|(away, ..)| *away <= walked) {
                let gap = (other_along(nearest) - crossed).abs();
                let gap = if other_strand.closed { gap.min((other_strand.length - gap).abs()) } else { gap };
                if gap <= apart + 2.0 * step {
                    return Reach { far: (away + apart).min(limit), again: Some((meeting, away)), ends: false };
                }
            }
            if best.0.sqrt() >= apart {
                return Reach { far: walked, again: None, ends: false };
            }
        }
        if strand.closed {
            // Side by side all the way round: half of it one way, half the other.
            return Reach { far: limit.min(strand.length / 2.0), again: None, ends: false };
        }
        let ends = if forward { distance + limit >= strand.length } else { limit >= distance };
        Reach { far: limit, again: None, ends }
    }

    /// The stretch of a pass's strand to draw again to put it on top.
    pub fn patch(&self, index: usize, side: usize) -> BezPath {
        let (strand, distance) = self.meetings[index].places[side];
        let [back, on] = self.reaches[index][side];
        self.strands[strand].stretch(distance - back.far, distance + on.far)
    }

    /// The area a pass's strand covers where the other is not clear of it,
    /// and no further than a little past half way to where they cross again.
    pub fn area(&self, index: usize, side: usize) -> BezPath {
        let (strand, distance) = self.meetings[index].places[side];
        let ways = self.reaches[index][side];
        let width = self.widths[strand];
        // Two areas that share an end lie a little over one another there,
        // so that no line of what is beneath shows between them.
        let [back, on] = ways.map(|way| match way.again {
            Some((_, away)) => away / 2.0 + (width * STEP).min(away / 4.0),
            None => way.far,
        });
        // A line may have a cap where its strand ends.
        let [start, end] = ways.map(|way| if way.ends { Cap::Square } else { Cap::Butt });
        let stretch = self.strands[strand].stretch(distance - back, distance + on);
        let line = Stroke::new(width * AREA).with_start_cap(start).with_end_cap(end).with_join(Join::Miter);
        kurbo::stroke(&stretch, &line, &StrokeOpts::default(), width * 0.01)
    }

    /// The order to draw the crossings again in, by whether the first pass
    /// of each goes over: one that a strand goes over at before one beside
    /// it that the same strand goes under at, which puts what lies on top
    /// of three strands last. Where that leads round in a circle, the
    /// crossing that lies least on what should come before it is drawn.
    pub fn turns(&self, first_over: &[bool]) -> Vec<usize> {
        let count = first_over.len();
        let mut after: Vec<Vec<(usize, f64)>> = vec![Vec::new(); count];
        let mut before = vec![(0_usize, 0.0_f64); count];
        for (strand, stops) in self.strands.iter().zip(self.stops) {
            for (rank, &(distance, one, side)) in stops.iter().enumerate() {
                let ahead = if strand.closed { stops.len() - 1 } else { stops.len() - 1 - rank };
                for on in 1..=ahead.min(BESIDE) {
                    let (at, other, other_side) = stops[(rank + on) % stops.len()];
                    let (reach, back) = (self.reaches[one][side][1], self.reaches[other][other_side][0]);
                    let over = (first_over[one] == (side == 0), first_over[other] == (other_side == 0));
                    let again = reach.again.is_some_and(|(meeting, _)| meeting == other);
                    let shared = reach.far + back.far - strand.ahead(distance, at, true);
                    if one == other || again || over.0 == over.1 || shared <= 0.0 {
                        continue;
                    }
                    let (lower, upper) = if over.0 { (one, other) } else { (other, one) };
                    after[lower].push((upper, shared));
                    before[upper].0 += 1;
                    before[upper].1 += shared;
                }
            }
        }
        // Those with nothing left to come before them weigh nought and are
        // the lightest. One whose weight changes is put in again, and what
        // was put in for it before is passed over. The bits of numbers not
        // below nought are in the order of the numbers.
        let mut waiting: BinaryHeap<Reverse<(u64, usize)>> =
            before.iter().enumerate().map(|(index, (_, weight))| Reverse((weight.to_bits(), index))).collect();
        let mut drawn = vec![false; count];
        let mut order = Vec::with_capacity(count);
        while let Some(Reverse((weight, index))) = waiting.pop() {
            if drawn[index] || weight != before[index].1.to_bits() {
                continue;
            }
            drawn[index] = true;
            order.push(index);
            for (upper, shared) in std::mem::take(&mut after[index]) {
                let (left, weight) = &mut before[upper];
                *left -= 1;
                *weight = if *left == 0 { 0.0 } else { (*weight - shared).max(0.0) };
                waiting.push(Reverse((weight.to_bits(), upper)));
            }
        }
        order
    }
}
