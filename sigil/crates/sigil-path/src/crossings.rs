mod meetings;
mod strand;

use std::collections::VecDeque;

use kurbo::{BezPath, Point};
use sigil_core::{Error, Result};

use crate::combine::check_finite;
use meetings::{Meeting, Stop, meetings};
use strand::{Strand, strands};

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
/// how long a patch is.
///
/// Strands cross where one goes from one side of the other to the other
/// side, and there once: at a corner of either, and somewhere along a
/// stretch they share when they part on the other side from the one they
/// met on. Strands that touch and turn back, that part on the side they met
/// on, or that end on one another do not cross. So two closed strands cross
/// an even number of times. Where more than two pass through one place,
/// each pair of them is a crossing.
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
    let strands: Vec<Strand> = paths.iter().enumerate().flat_map(|(index, path)| strands(index, path)).collect();
    let (meetings, stops) = meetings(&strands);
    let over = in_turn(&stops, meetings.len());
    Ok(meetings
        .iter()
        .enumerate()
        .map(|(index, meeting): (usize, &Meeting)| {
            let pass = |side: usize| {
                let (strand, distance) = meeting.places[side];
                let room = room(&strands[strand], &stops[strand], distance);
                let reach = (meeting.reach * MARGIN * width).min(room);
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
fn room(strand: &Strand, stops: &[Stop], distance: f64) -> f64 {
    let apart = |other: f64| {
        let direct = (other - distance).abs();
        if strand.closed { direct.min(strand.length - direct) } else { direct }
    };
    let further = |stop: &Stop| Some(apart(stop.0)).filter(|apart| *apart > 4.0 * strand.same);
    let (before, after) = stops.split_at(stops.partition_point(|stop| stop.0 < distance));
    // A closed strand goes on from its last pass to its first.
    let (first, last) = if strand.closed { (before, after) } else { (&[][..], &[][..]) };
    let back = before.iter().rev().chain(last.iter().rev()).find_map(further);
    let on = after.iter().chain(first).find_map(further);
    [back, on].into_iter().flatten().fold(strand.length, f64::min) / 2.0
}

#[cfg(test)]
mod tests;
