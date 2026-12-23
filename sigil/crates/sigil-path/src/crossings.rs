mod meetings;
mod reaches;
mod strand;

use std::collections::VecDeque;

use kurbo::{BezPath, Point};
use sigil_core::{Error, Result};

use crate::combine::check_finite;
use meetings::{Stop, meetings};
use reaches::Reaches;
use strand::{Strand, strands};

/// A place where two strands pass one another, or one strand passes itself.
#[derive(Clone, Debug, PartialEq)]
pub struct Crossing {
    /// Its place in the order [`crossings`] answers them in.
    pub index: usize,
    pub point: Point,
    /// The pass of the strand given first and then the other's. Of a strand
    /// that crosses itself, the pass it comes to first.
    pub passes: [Pass; 2],
    /// Whether the first of the two goes over.
    pub first_over: bool,
    /// Its place in the order to draw the crossings again in, each strand
    /// that goes over inside the area of the one it goes over. Where three
    /// strands meet, what lies on top is drawn last. Until every crossing
    /// is decided it is `index`.
    pub turn: usize,
}

/// One of the two strands at a [`Crossing`].
#[derive(Clone, Debug, PartialEq)]
pub struct Pass {
    /// The path the strand belongs to, by its place among those given.
    pub path: usize,
    /// How far along that path the crossing is, every subpath end to end.
    /// Where strands share a stretch that others cross it may be a little
    /// off, though its order among the passes of that path is right.
    pub distance: f64,
    /// The same as a share of the length of the path, from 0 to 1.
    pub share: f64,
    /// The stretch of the strand to draw again to put it on top here. It
    /// runs past both ends of the other strand's `area`.
    pub patch: BezPath,
    /// The area the strand's own line covers where the two meet, a little
    /// wider than it. The other strand's patch, drawn nowhere but inside it
    /// by the nonzero rule, goes over this one here and nowhere else.
    pub area: BezPath,
}

/// Every place where the strands of `paths` cross, ordered by the first of
/// the two strands and then along it, as a hand following each path in turn
/// comes to them. A strand is a subpath, and it may cross itself.
///
/// `rule` is asked of each crossing in that order whether the first of its
/// passes goes over. The crossing it is shown is decided already as strands
/// go that pass over and under in turn: the first crossing's first pass
/// goes over, and from there each strand goes over and under. Closed
/// strands always can. Where open ones leave no way to, two neighbouring
/// crossings are alike somewhere. `|crossing| crossing.first_over` leaves
/// it so.
///
/// `widths` is that of the widest line each path is drawn with, one for each
/// or one for all of them, and says how far a patch reaches and how wide an
/// area is.
///
/// Strands cross where one goes from one side of the other to the other
/// side, and there once: at a corner of either, and somewhere along a
/// stretch they share when they part on the other side from the one they
/// met on. Strands that touch and turn back, that part on the side they met
/// on, or that end on one another do not cross. So two closed strands cross
/// an even number of times. Where more than two pass through one place,
/// each pair of them is a crossing.
///
/// Refuses a coordinate that is not finite, a width that is not more than
/// nought, and widths that are neither one nor as many as the paths.
pub fn crossings(paths: &[&BezPath], widths: &[f64], mut rule: impl FnMut(&Crossing) -> bool) -> Result<Vec<Crossing>> {
    if let Some(width) = widths.iter().find(|width| !(width.is_finite() && **width > 0.0)) {
        return Err(Error::new(format!("'width' is a finite number of more than 0, not {width}")));
    }
    if widths.len() != 1 && widths.len() != paths.len() {
        let (paths, widths) = (paths.len(), widths.len());
        return Err(Error::new(format!("'width' is one number, or one for each of the {paths} paths, not {widths}")));
    }
    for path in paths {
        check_finite(path)?;
    }
    let strands: Vec<Strand> = paths.iter().enumerate().flat_map(|(index, path)| strands(index, path)).collect();
    let mut lengths = vec![0.0; paths.len()];
    for strand in &strands {
        lengths[strand.path] += strand.length;
    }
    let (meetings, stops) = meetings(&strands);
    let in_turn = in_turn(&stops, meetings.len());
    let widths: Vec<f64> = strands.iter().map(|strand| widths[if widths.len() == 1 { 0 } else { strand.path }]).collect();
    let reaches = Reaches::new(&strands, &meetings, &stops, &widths);
    let mut crossings: Vec<Crossing> = meetings
        .iter()
        .enumerate()
        .map(|(index, meeting)| {
            let pass = |side: usize| {
                let (strand, distance) = meeting.places[side];
                let path = strands[strand].path;
                let distance = strands[strand].start + distance;
                Pass {
                    path,
                    distance,
                    share: (distance / lengths[path]).min(1.0),
                    patch: reaches.patch(index, side),
                    area: reaches.area(index, side),
                }
            };
            let passes = [pass(0), pass(1)];
            Crossing { index, point: meeting.point, passes, first_over: in_turn[index], turn: index }
        })
        .collect();
    for crossing in &mut crossings {
        crossing.first_over = rule(crossing);
    }
    let over: Vec<bool> = crossings.iter().map(|crossing| crossing.first_over).collect();
    for (turn, index) in reaches.turns(&over).into_iter().enumerate() {
        crossings[index].turn = turn;
    }
    Ok(crossings)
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

#[cfg(test)]
mod tests;
