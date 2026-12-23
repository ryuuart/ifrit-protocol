use std::cell::Cell;

use kurbo::{Point, Vec2};

use super::strand::{Strand, Walk};

/// Two strands passing one another, before it is known which goes over.
pub(super) struct Meeting {
    pub point: Point,
    /// Each pass's strand and how far along it, the one come to first first.
    pub places: [(usize, f64); 2],
    /// How far either way of the crossing a line has to be drawn again to
    /// cover another, both one unit wide.
    pub reach: f64,
}

/// A pass along a strand: how far along, which meeting, and which of its two.
pub(super) type Stop = (f64, usize, usize);

/// Where `strands` pass one another, in the order a hand following each in
/// turn comes to them, and the passes along each strand in the order the
/// strand comes to them.
pub(super) fn meetings(strands: &[Strand]) -> (Vec<Meeting>, Vec<Vec<Stop>>) {
    let mut tangle = Tangle::new(strands, met(strands));
    tangle.loosen();
    tangle.listed()
}

/// Every place where a line of one strand passes a line of another or of
/// its own.
fn met(strands: &[Strand]) -> Vec<Meeting> {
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
                left: start.x.min(end.x),
                right: start.x.max(end.x),
                top: start.y.min(end.y),
                bottom: start.y.max(end.y),
            });
        }
    }
    sides.sort_by(|one, other| one.left.total_cmp(&other.left));
    let mut found: Vec<Meeting> = Vec::new();
    for (index, one) in sides.iter().enumerate() {
        for other in sides[index + 1..].iter().take_while(|other| other.left <= one.right) {
            if other.top <= one.bottom && one.top <= other.bottom {
                found.extend(meeting(strands, (one.strand, one.line), (other.strand, other.line)));
            }
        }
    }
    found
}

/// Where one line of a strand passes one of another's, or another of its own.
fn meeting(strands: &[Strand], one: (usize, usize), other: (usize, usize)) -> Option<Meeting> {
    if one.0 == other.0 {
        // Lines one after the other share a point, and no more.
        let apart = one.1.abs_diff(other.1);
        if apart == 1 || strands[one.0].closed && apart == strands[one.0].points.len() - 2 {
            return None;
        }
    }
    let line = |(strand, line): (usize, usize)| (strands[strand].points[line], strands[strand].points[line + 1]);
    let ((start, end), (other_start, other_end)) = (line(one), line(other));
    // Which side of a line a point is on is asked in one way only, so the
    // two lines that share the point hear the same answer.
    let side = |from: Point, to: Point, point: Point| (to - from).cross(point - from);
    let (enters, leaves) = (side(start, end, other_start), side(start, end, other_end));
    let (other_enters, other_leaves) = (side(other_start, other_end, start), side(other_start, other_end, end));
    if (enters > 0.0) == (leaves > 0.0) || (other_enters > 0.0) == (other_leaves > 0.0) {
        return None;
    }
    let distance = |(strand, line): (usize, usize), share: f64| {
        let along = &strands[strand].along;
        along[line] + share * (along[line + 1] - along[line])
    };
    let share = other_enters / (other_enters - other_leaves);
    let point = start.lerp(end, share);
    // Where the lines are all but one, how far along each the crossing is
    // can be told only loosely, so the second is the place of the first.
    let across_share = (point - other_start).dot(other_end - other_start) / (other_end - other_start).hypot2();
    // Two lines one unit wide cover a parallelogram between them, and this
    // is how far its farthest corner is from the crossing along either.
    let (ahead, across): (Vec2, Vec2) = (end - start, other_end - other_start);
    let lengths = ahead.hypot() * across.hypot();
    let (sine, cosine) = (ahead.cross(across).abs() / lengths, ahead.dot(across).abs() / lengths);
    Some(Meeting {
        point: given(strands, one, other).filter(|given| (*given - point).hypot() <= strands[one.0].near(&strands[other.0])).unwrap_or(point),
        places: [(one.0, distance(one, share)), (other.0, distance(other, across_share.clamp(0.0, 1.0)))],
        reach: 0.5 * (1.0 + cosine) / sine,
    })
}

/// Where two lines cross as they were given, before their points were moved.
/// `None` where they run along each other.
fn given(strands: &[Strand], one: (usize, usize), other: (usize, usize)) -> Option<Point> {
    let line = |(strand, line): (usize, usize)| (strands[strand].given[line], strands[strand].given[line + 1]);
    let ((start, end), (other_start, other_end)) = (line(one), line(other));
    let (ahead, across) = (end - start, other_end - other_start);
    let share = (other_start - start).cross(across) / ahead.cross(across);
    share.is_finite().then(|| start.lerp(end, share.clamp(0.0, 1.0)))
}

/// How many strands through one place are told apart. Where more pass
/// through a place at which two others touch, those may be left crossing
/// and crossing back.
const THROUGH: usize = 16;

/// How many crossings of other strands are moved out of the way of one pair.
const CLEARED: usize = 32;

/// How many knots are looked at for each meeting, taken together, and how
/// many whatever their number, before what is left is left as it lies.
/// Only many strands along one line come near it.
const PATIENCE: (usize, usize) = (300, 1_000_000);

/// A pass, written as twice its meeting and which of the meeting's two it is.
type Knot = usize;

/// The strands as the passes each comes to, one after another.
///
/// Where strands touch or run along each other, the hair each point is moved
/// by makes them cross and cross back. [`Tangle::loosen`] takes out what
/// would come out of real string laid so: two passes with nothing between,
/// a loop folded flat, a loose end lying over another strand.
struct Tangle<'a> {
    strands: &'a [Strand],
    meetings: Vec<Meeting>,
    /// The knot after each and the one before it on its strand, round past
    /// the start of a closed one.
    after: Vec<Option<Knot>>,
    before: Vec<Option<Knot>>,
    /// Whether each meeting has been taken out.
    gone: Vec<bool>,
    /// A knot on each strand that still has one.
    any: Vec<Option<Knot>>,
    /// How many more knots may be looked at.
    patience: Cell<usize>,
}

/// What the two strands of a meeting come to, going from it side by side
/// too near each other to be told apart.
#[derive(Clone, Copy)]
enum Fate {
    /// They meet again, at these two knots.
    Meets(Knot, Knot),
    /// They are one strand, folded flat, and come to the fold.
    Folds,
    /// The first of the two, or the second, is an open one and ends.
    Ends(usize),
}

/// What came of an attempt to take a meeting out.
enum Drawn {
    /// It is out, and these lay beside it.
    Out(Vec<usize>),
    /// Strands lie across it.
    Held,
    /// It is a crossing.
    Fast,
}

/// The other pass of a knot's meeting.
fn partner(knot: Knot) -> Knot {
    knot ^ 1
}

impl<'a> Tangle<'a> {
    fn new(strands: &'a [Strand], meetings: Vec<Meeting>) -> Self {
        let count = meetings.len() * 2;
        let mut along: Vec<Vec<(f64, Knot)>> = strands.iter().map(|_| Vec::new()).collect();
        for (index, meeting) in meetings.iter().enumerate() {
            for (side, (strand, distance)) in meeting.places.iter().enumerate() {
                along[*strand].push((*distance, 2 * index + side));
            }
        }
        let mut tangle = Self {
            strands,
            gone: vec![false; meetings.len()],
            after: vec![None; count],
            before: vec![None; count],
            any: Vec::new(),
            patience: Cell::new(PATIENCE.0 * meetings.len() + PATIENCE.1),
            meetings,
        };
        for (strand, mut along) in strands.iter().zip(along) {
            along.sort_by(|one, other| one.0.total_cmp(&other.0).then(one.1.cmp(&other.1)));
            tangle.any.push(along.first().map(|(_, knot)| *knot));
            for pair in along.windows(2) {
                tangle.join(Some(pair[0].1), Some(pair[1].1));
            }
            if let (true, Some(first), Some(last)) = (strand.closed, along.first(), along.last()) {
                tangle.join(Some(last.1), Some(first.1));
            }
        }
        tangle
    }

    fn join(&mut self, before: Option<Knot>, after: Option<Knot>) {
        if let Some(before) = before {
            self.after[before] = after;
        }
        if let Some(after) = after {
            self.before[after] = before;
        }
    }

    fn next(&self, knot: Knot, forward: bool) -> Option<Knot> {
        if forward { self.after[knot] } else { self.before[knot] }
    }

    fn place(&self, knot: Knot) -> (usize, f64) {
        self.meetings[knot / 2].places[knot % 2]
    }

    fn strand(&self, knot: Knot) -> &'a Strand {
        &self.strands[self.place(knot).0]
    }

    /// How far it is from one knot to another on the same strand.
    fn ahead(&self, from: Knot, to: Knot, forward: bool) -> f64 {
        let strand = self.strand(from);
        let ahead = strand.ahead(self.place(from).1, self.place(to).1, forward);
        // Two in one place may be written a last digit out of their order.
        if strand.closed && strand.length - ahead < strand.same * 1e-6 { 0.0 } else { ahead }
    }

    fn loosen(&mut self) {
        let mut waiting: Vec<usize> = (0..self.meetings.len()).rev().collect();
        // What is taken out past other strands waits until nothing comes
        // out by itself, which leaves the least to slide past.
        let mut held: Vec<usize> = Vec::new();
        loop {
            while let Some(meeting) = waiting.pop() {
                match self.drawn_out(meeting, false) {
                    Drawn::Out(beside) => waiting.extend(beside),
                    Drawn::Held => held.push(meeting),
                    Drawn::Fast => {}
                }
            }
            for meeting in std::mem::take(&mut held) {
                match self.drawn_out(meeting, true) {
                    Drawn::Out(beside) => waiting.extend(beside),
                    Drawn::Held => held.push(meeting),
                    Drawn::Fast => {}
                }
            }
            if waiting.is_empty() || self.patience.get() == 0 {
                return;
            }
        }
    }

    /// Counts one more knot looked at, and answers whether it may be.
    fn patient(&self) -> bool {
        self.patience.set(self.patience.get().saturating_sub(1));
        self.patience.get() > 0
    }

    /// Takes `meeting` out if its strands come to where it can be, and past
    /// strands that lie across both only where `past` says so.
    fn drawn_out(&mut self, meeting: usize, past: bool) -> Drawn {
        let mut held = false;
        for ways in [(true, true), (true, false), (false, true), (false, false)] {
            if self.gone[meeting] {
                return Drawn::Fast;
            }
            let Some((fate, reach)) = self.fate(meeting, ways) else { continue };
            held = true;
            if !past && !self.arrived(meeting, ways, fate) {
                continue;
            }
            // What was on either side of a pair taken out now lies side by
            // side, and may be a pair itself.
            let knots = [2 * meeting, 2 * meeting + 1];
            let mut beside: Vec<Knot> = knots.iter().flat_map(|knot| [self.before[*knot], self.after[*knot]]).flatten().collect();
            if let Fate::Meets(knot, across) = fate {
                beside.extend([knot, across].iter().flat_map(|knot| [self.before[*knot], self.after[*knot]]).flatten());
            }
            if self.slide(meeting, ways, fate, reach) {
                return Drawn::Out(beside.into_iter().map(|knot| knot / 2).collect());
            }
        }
        if held { Drawn::Held } else { Drawn::Fast }
    }

    /// Where the strands of `meeting` come to when each is followed the way
    /// given for it, and how far that is. `None` where they part first.
    fn fate(&self, meeting: usize, ways: (bool, bool)) -> Option<(Fate, f64)> {
        let (one, other) = (2 * meeting, 2 * meeting + 1);
        let (strand, other_strand) = (self.strand(one), self.strand(other));
        let left = |strand: &Strand, knot: Knot, forward: bool| match (strand.closed, forward) {
            (true, _) => strand.length,
            (false, true) => strand.length - self.place(knot).1,
            (false, false) => self.place(knot).1,
        };
        let (ends, other_ends) = (left(strand, one, ways.0), left(other_strand, other, ways.1));
        // A strand that goes to meet itself folds half way there.
        let own = self.place(one).0 == self.place(other).0;
        let folds = Some(self.ahead(one, other, ways.0) / 2.0).filter(|half| own && ways.0 != ways.1 && *half >= 0.0);
        let near = strand.near(other_strand);
        let mut walk = (Walk::from(strand, self.place(one).1, ways.0), Walk::from(other_strand, self.place(other).1, ways.1));
        let (mut walked, mut knot) = (0.0, one);
        while self.patient() {
            let next = self.next(knot, ways.0).filter(|next| *next != one);
            let comes = next.map_or(f64::INFINITY, |next| self.ahead(one, next, ways.0));
            let stop = comes.min(ends).min(other_ends).min(folds.unwrap_or(f64::INFINITY));
            if !Walk::together(&mut walk.0, &mut walk.1, (stop - walked).max(0.0)) {
                return None;
            }
            walked = f64::max(walked, stop);
            if folds.is_some_and(|half| half <= stop) {
                return Some((Fate::Folds, walked + near));
            }
            if ends <= stop {
                return (!strand.closed).then_some((Fate::Ends(0), walked + near));
            }
            if other_ends <= stop {
                return (!other_strand.closed).then_some((Fate::Ends(1), walked + near));
            }
            knot = next?;
            let across = partner(knot);
            if across != one
                && across != other
                && self.place(across).0 == self.place(other).0
                && (self.ahead(other, across, ways.1) - walked).abs() <= near
            {
                let reach = walked + near;
                // Where the second strand meets the first in between, that is
                // the nearer pair.
                let mut between = self.next(other, ways.1);
                while let Some(here) = between.filter(|here| *here != across && self.patient()) {
                    let crossed = partner(here);
                    if self.place(crossed).0 == self.place(one).0 && self.ahead(one, crossed, ways.0) <= reach {
                        return None;
                    }
                    between = self.next(here, ways.1);
                }
                return Some((Fate::Meets(knot, across), reach));
            }
        }
        None
    }

    /// Whether nothing lies between `meeting` and where its strands come to.
    fn arrived(&self, meeting: usize, ways: (bool, bool), fate: Fate) -> bool {
        let next = (self.next(2 * meeting, ways.0), self.next(2 * meeting + 1, ways.1));
        match fate {
            Fate::Meets(knot, across) => next == (Some(knot), Some(across)),
            Fate::Folds => next.0 == Some(2 * meeting + 1),
            Fate::Ends(0) => next.0.is_none(),
            Fate::Ends(_) => next.1.is_none(),
        }
    }

    /// Slides `meeting` along its two strands to where they come to, past
    /// every strand that lies across both on the way, and takes it out
    /// there. Answers whether it could.
    fn slide(&mut self, meeting: usize, ways: (bool, bool), fate: Fate, reach: f64) -> bool {
        let (one, other) = (2 * meeting, 2 * meeting + 1);
        let near_enough = self.strand(one).near(self.strand(other));
        // Crossings of other strands moved out of the way so far.
        let mut cleared = 0;
        // How far it has slid.
        let mut slid = 0.0;
        // It passes each strand once, and no strand lies across more often.
        for _ in 0..self.meetings.len() {
            if self.arrived(meeting, ways, fate) {
                self.take_out(meeting);
                if let Fate::Meets(knot, _) = fate {
                    self.take_out(knot / 2);
                }
                return true;
            }
            let (Some(knot), Some(across)) = (self.next(one, ways.0), self.next(other, ways.1)) else { return false };
            let gone = (self.ahead(one, knot, ways.0), self.ahead(other, across, ways.1));
            if slid + gone.0.max(gone.1) > reach + near_enough {
                return false;
            }
            let near = 2.0 * near_enough + (gone.0 - gone.1).abs();
            if self.beside(partner(knot), partner(across), near) {
                if !self.turn_over([(one, knot), (other, across), (partner(knot), partner(across))]) {
                    return false;
                }
                slid += gone.0.min(gone.1);
            } else if self.patient() && cleared < CLEARED && (self.clear(one, knot, ways.0, reach) || self.clear(other, across, ways.1, reach)) {
                cleared += 1;
            } else {
                return false;
            }
        }
        false
    }

    /// Moves one place where two other strands cross, between the strands
    /// that slide along each other, out over the one `knot` follows from
    /// `start` on and none of whose sides is longer than `reach`. Answers
    /// whether there was one.
    fn clear(&mut self, start: Knot, knot: Knot, forward: bool, reach: f64) -> bool {
        let (strand, across) = (self.place(start).0, self.place(partner(start)).0);
        let mut knot = knot;
        for _ in 0..THROUGH {
            let Some(next) = self.next(knot, forward).filter(|next| *next != start) else { return false };
            for way in [true, false] {
                let Some(inner) = self.next(partner(knot), way) else { continue };
                let other_inner = partner(inner);
                if !self.beside(partner(knot), inner, reach) || !self.beside(partner(next), other_inner, reach) {
                    continue;
                }
                // It is between them if this strand goes on from there to
                // the other of the two.
                let mut on = Some(inner);
                let mut between = false;
                for _ in 0..THROUGH {
                    self.patient();
                    on = on.and_then(|on| self.next(on, way));
                    let Some(on) = on else { break };
                    let crossed = self.place(partner(on)).0;
                    if crossed == across || crossed == strand {
                        between = crossed == across && partner(on) != knot;
                        break;
                    }
                }
                if between && self.turn_over([(partner(knot), inner), (partner(next), other_inner), (knot, next)]) {
                    return true;
                }
            }
            knot = next;
        }
        false
    }

    /// Whether two knots are one after the other on a strand, no further
    /// apart than `near`.
    fn beside(&self, one: Knot, other: Knot, near: f64) -> bool {
        let after = |one: Knot, other: Knot| self.after[one] == Some(other) && self.ahead(one, other, true) <= near;
        one != other && (after(one, other) || after(other, one))
    }

    /// Turns over the triangle three strands make: the two passes along each
    /// change places, all where the middle one of the three was. Answers
    /// whether the passes were six, which is a triangle.
    fn turn_over(&mut self, mut sides: [(Knot, Knot); 3]) -> bool {
        let [(one, other), (second, third), (fourth, fifth)] = sides;
        let mut knots = [one, other, second, third, fourth, fifth];
        knots.sort_unstable();
        if knots.windows(2).any(|pair| pair[0] == pair[1]) {
            return false;
        }
        for side in &mut sides {
            if self.after[side.0] != Some(side.1) {
                *side = (side.1, side.0);
            }
        }
        let mut sides = sides.map(|(first, second)| (first, second, self.ahead(first, second, true)));
        sides.sort_by(|one, other| one.2.total_cmp(&other.2));
        let [near, nearer, far] = sides;
        // The middle meeting is the one the longest side does not come to.
        let middle = [near.0, near.1].into_iter().find(|knot| ![far.0 / 2, far.1 / 2].contains(&(knot / 2)));
        let Some(middle) = middle.map(|knot| knot / 2) else { return false };
        let share = if near.0 / 2 == far.0 / 2 || near.1 / 2 == far.0 / 2 { near.2 } else { nearer.2 };
        let point = self.meetings[middle].point;
        for (first, second, _) in [near, nearer] {
            let distance = self.place(if first / 2 == middle { first } else { second }).1;
            self.swap(first, second, distance);
        }
        let (from, length) = (self.place(far.0).1, self.strand(far.0).length);
        let distance = from + share.min(far.2);
        self.swap(far.0, far.1, if distance > length { distance - length } else { distance });
        for (first, second, _) in [near, nearer, far] {
            self.meetings[first / 2].point = point;
            self.meetings[second / 2].point = point;
        }
        true
    }

    /// Makes a knot and the one after it change places, both at `distance`.
    fn swap(&mut self, first: Knot, second: Knot, distance: f64) {
        let (outer, further) = (self.before[first], self.after[second]);
        // Two alone on a closed strand are each after the other already.
        if outer != Some(second) {
            self.join(outer, Some(second));
            self.join(Some(second), Some(first));
            self.join(Some(first), further);
        }
        for knot in [first, second] {
            self.meetings[knot / 2].places[knot % 2].1 = distance;
        }
    }

    fn take_out(&mut self, meeting: usize) {
        self.gone[meeting] = true;
        for knot in [2 * meeting, 2 * meeting + 1] {
            let strand = self.place(knot).0;
            let (before, after) = (self.before[knot], self.after[knot]);
            if self.any[strand] == Some(knot) {
                self.any[strand] = after.or(before).filter(|beside| *beside != knot);
            }
            self.join(before, after);
        }
    }

    /// The first knot on a strand: of an open one the end of the row, and of
    /// a closed one where the distances start again.
    fn first(&self, strand: usize) -> Option<Knot> {
        let any = self.any[strand]?;
        let mut first = (any, f64::NEG_INFINITY);
        let mut knot = any;
        loop {
            let Some(before) = self.before[knot] else { return Some(knot) };
            let drop = self.place(before).1 - self.place(knot).1;
            if drop > first.1 {
                first = (knot, drop);
            }
            if before == any {
                return Some(first.0);
            }
            knot = before;
        }
    }

    /// What is left, in the order a hand following each strand in turn comes
    /// to it.
    fn listed(self) -> (Vec<Meeting>, Vec<Vec<Stop>>) {
        let mut orders: Vec<Vec<(f64, Knot)>> = Vec::new();
        for (index, strand) in self.strands.iter().enumerate() {
            let mut order: Vec<(f64, Knot)> = Vec::new();
            let first = self.first(index);
            let mut knot = first;
            while let Some(here) = knot {
                order.push((self.place(here).1, here));
                knot = self.after[here].filter(|after| Some(*after) != first);
            }
            if strand.closed {
                at_the_start(&mut order, strand.length, strand.same);
            }
            // No two are at one distance, so their order can be told from it.
            let mut least = 0.0;
            for (distance, _) in &mut order {
                *distance = distance.max(least);
                least = distance.next_up();
            }
            orders.push(order);
        }
        let mut meetings: Vec<Option<Meeting>> = self.meetings.into_iter().map(Some).collect();
        let mut places: Vec<Option<usize>> = vec![None; meetings.len()];
        let mut listed: Vec<Meeting> = Vec::new();
        let mut stops: Vec<Vec<Stop>> = Vec::new();
        for (strand, order) in orders.into_iter().enumerate() {
            let mut along = Vec::new();
            for (distance, knot) in order {
                let side = if let Some(meeting) = meetings[knot / 2].take() {
                    places[knot / 2] = Some(listed.len());
                    listed.push(Meeting { places: [(strand, distance); 2], ..meeting });
                    0
                } else {
                    1
                };
                let Some(index) = places[knot / 2] else { continue };
                listed[index].places[side] = (strand, distance);
                along.push((distance, index, side));
            }
            stops.push(along);
        }
        (listed, stops)
    }
}

/// Counts the passes of a closed strand that are the hair a point was moved
/// by short of its end from its start, where what goes through its first
/// point belongs.
fn at_the_start(order: &mut [(f64, Knot)], length: f64, same: f64) {
    let short = order.iter().rev().take_while(|(distance, _)| length - distance <= same).count();
    order.rotate_right(short);
    let Some(lead) = order[..short].first().map(|(distance, _)| length - distance) else { return };
    for (place, (distance, _)) in order.iter_mut().enumerate() {
        if place < short {
            *distance = (*distance - length + lead).max(0.0);
        } else if *distance <= same {
            *distance += lead;
        }
    }
}
