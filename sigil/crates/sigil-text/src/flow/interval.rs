//! One line slot: a stretch of pen travel a line of text may occupy, and
//! where a pen position on it lands.
//!
//! A line is not a rectangle. An interval is either a straight segment in
//! any direction or a span of a contour, and everything after breaking
//! reads geometry through the one mapping here: a pen position, counted
//! in advance units from where the pen enters the interval, to the
//! baseline point it lands on and the direction it faces there.

use std::f32::consts::TAU;
use std::num::NonZeroU32;
use std::sync::Arc;

use sigil_picture::kurbo::{Point, Vec2};

use crate::flow::Contour;

/// Where a pen position lands: a baseline point and the unit direction the
/// pen travels there. A glyph is anchored at its advance's centre on this
/// point, so accents stay on the curve.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Placement {
    pub point: Point,
    pub tangent: Vec2,
}

/// One stretch of pen travel a line may occupy.
#[derive(Clone, Debug, PartialEq)]
pub enum Interval {
    /// The pen starts at `origin`, a baseline point, and travels along the
    /// unit vector `direction` for at most `length`.
    Straight {
        origin: Point,
        direction: Vec2,
        length: f32,
    },
    /// The pen travels along `contour` from the distance `start`.
    Curved {
        contour: Arc<Contour>,
        /// The distance along the contour where the pen enters it.
        start: f32,
        /// Whether the pen goes round past the contour's ends rather than
        /// stopping at them. A contour that is closed goes round anyway;
        /// this is for one that meets itself without a close, such as an
        /// arc a hair short of a full turn.
        wrap: bool,
        /// Distance along the contour per unit of advance. It compensates
        /// for glyphs whose centres ride at another radius than the
        /// contour; only the mapping from pen to contour is scaled, and
        /// the length, fitting and alignment stay in advance units. A
        /// negative scale walks the contour backwards, which is how a run
        /// reads right way up along the lower half of a ring.
        scale: f32,
        /// The most pen travel the interval offers, in advance units.
        length: f32,
    },
}

impl Interval {
    /// A horizontal line slot: the pen starts at `origin` and runs right.
    pub fn line(origin: Point, length: f32) -> Self {
        Self::Straight {
            origin,
            direction: Vec2::new(1.0, 0.0),
            length,
        }
    }

    /// A column slot: the pen starts at `origin` and runs down.
    pub fn column(origin: Point, length: f32) -> Self {
        Self::Straight {
            origin,
            direction: Vec2::new(0.0, 1.0),
            length,
        }
    }

    /// The whole of `contour` from its start, a unit of advance a unit of
    /// distance.
    pub fn along(contour: Arc<Contour>) -> Self {
        let length = contour.length();
        Self::Curved {
            contour,
            start: 0.0,
            wrap: false,
            scale: 1.0,
            length,
        }
    }

    /// The most pen travel the interval offers, in advance units.
    pub fn length(&self) -> f32 {
        match self {
            Self::Straight { length, .. } | Self::Curved { length, .. } => *length,
        }
    }

    /// Where the pen lands at `pen` advance units into the interval.
    ///
    /// `phase` shifts every position along the interval by a distance,
    /// which runs a marquee without a new layout. `rotation_steps` snaps
    /// the tangent to that many directions round the circle, leaving the
    /// point exact; every distinct rotation is a distinct raster of a
    /// glyph, so a moving curve that does not snap rasterises every glyph
    /// every frame.
    ///
    /// On a contour the position is `start + pen * scale + phase`. It goes
    /// round when the contour is closed or the interval wraps, and is held
    /// at the contour's nearer end otherwise; [`Interval::place_within`]
    /// says when it was held.
    pub fn place(&self, pen: f32, phase: f32, rotation_steps: Option<NonZeroU32>) -> Placement {
        self.locate(pen, phase, rotation_steps).0
    }

    /// Where the pen lands, as [`Interval::place`], or `None` when the pen
    /// fell outside a contour that does not go round, for a caller that
    /// would rather leave a glyph out than pile it on the contour's end. A
    /// straight interval and one that goes round always answer.
    pub fn place_within(&self, pen: f32, phase: f32, rotation_steps: Option<NonZeroU32>) -> Option<Placement> {
        let (placement, inside) = self.locate(pen, phase, rotation_steps);
        inside.then_some(placement)
    }

    /// The placement, and whether the pen stayed on the contour.
    fn locate(&self, pen: f32, phase: f32, rotation_steps: Option<NonZeroU32>) -> (Placement, bool) {
        match self {
            Self::Straight { origin, direction, .. } => {
                // Nothing to run off the end of, so the phase is a plain
                // shift.
                let travel = f64::from(pen + phase);
                let placement = Placement {
                    point: *origin + *direction * travel,
                    tangent: snap(*direction, rotation_steps),
                };
                (placement, true)
            }
            Self::Curved {
                contour,
                start,
                wrap,
                scale,
                ..
            } => {
                let length = contour.length();
                let mut position = start + pen * scale + phase;
                let mut inside = true;
                if contour.closed() || *wrap {
                    position = wrap_around(position, length);
                } else {
                    inside = (0.0..=length).contains(&position);
                    position = position.clamp(0.0, length);
                }
                let mut placement = contour.at(position);
                // Walking backwards faces the other way, turned before the
                // snap so the reversed direction lands on a step.
                if *scale < 0.0 {
                    placement.tangent = -placement.tangent;
                }
                placement.tangent = snap(placement.tangent, rotation_steps);
                (placement, inside)
            }
        }
    }
}

/// `value` brought into `[0, period)` by whole periods.
fn wrap_around(value: f32, period: f32) -> f32 {
    let remainder = value % period;
    if remainder < 0.0 { remainder + period } else { remainder }
}

/// `tangent` snapped to the nearest of `steps` directions evenly round the
/// circle, the first along x; unchanged when there are no steps.
fn snap(tangent: Vec2, steps: Option<NonZeroU32>) -> Vec2 {
    let Some(steps) = steps else {
        return tangent;
    };
    let count = steps.get() as f32;
    let angle = (tangent.y as f32).atan2(tangent.x as f32);
    // Rounds half away from zero, then folds the step count back into
    // [0, steps).
    let index = (angle / TAU * count).round().rem_euclid(count);
    let snapped = index * TAU / count;
    Vec2::new(f64::from(snapped.cos()), f64::from(snapped.sin()))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn steps(count: u32) -> Option<NonZeroU32> {
        NonZeroU32::new(count)
    }

    #[test]
    fn a_straight_pen_travels_its_direction_and_the_phase_shifts_it() {
        let slot = Interval::column(Point::new(10.0, 20.0), 100.0);
        assert_eq!(slot.place(5.0, 2.0, None).point, Point::new(10.0, 27.0));
        assert_eq!(slot.place(500.0, 0.0, None).point, Point::new(10.0, 520.0));
        assert!(slot.place_within(500.0, 0.0, None).is_some());
    }

    #[test]
    fn a_tangent_snaps_to_the_nearest_step_and_a_step_count_of_four_is_square() {
        let table = [
            (Vec2::new(1.0, 0.1), Vec2::new(1.0, 0.0)),
            (Vec2::new(0.1, 1.0), Vec2::new(0.0, 1.0)),
            (Vec2::new(-1.0, -0.2), Vec2::new(-1.0, 0.0)),
            (Vec2::new(0.2, -1.0), Vec2::new(0.0, -1.0)),
        ];
        for (tangent, snapped) in table {
            let given = snap(tangent.normalize(), steps(4));
            assert!((given - snapped).hypot() < 1e-6, "{tangent:?} snapped to {given:?}");
        }
        let exact = Vec2::new(0.6, 0.8);
        assert_eq!(snap(exact, None), exact);
    }

    #[test]
    fn a_wrapped_value_stays_in_one_period() {
        assert_eq!(wrap_around(-40.0, 100.0), 60.0);
        assert_eq!(wrap_around(250.0, 100.0), 50.0);
    }
}
