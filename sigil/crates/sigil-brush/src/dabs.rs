use std::f64::consts::{FRAC_PI_2, TAU};

use kurbo::{BezPath, Point, Vec2};
use sigil_core::{Error, Result};

use crate::between::along;
use crate::brush::{Brush, ScatterOver, Spacing};
use crate::rail::Rail;
use crate::reading::{Draw, Driven, Reading};
use crate::stroke::Stroke;

/// The most dabs one call lays, landed or not.
pub const MOST: usize = 1_000_000;

/// The least a pressed-down brush closes its dabs up, as a share of their
/// spacing at full size: a brush lifted to nothing would otherwise lay
/// endless dabs of no size.
const CLOSEST: f64 = 0.125;

/// Every dab of a stroke, a list for each thing said of it, in the order they are laid.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Dabs {
    /// Where the middle of each stands.
    pub positions: Vec<[f64; 2]>,
    /// How each is turned, in radians.
    pub rotations: Vec<f64>,
    /// How wide and how tall each is, before it is turned.
    pub scales: Vec<[f64; 2]>,
    /// How much of what is beneath each covers, from 0 to 1.
    pub opacities: Vec<f32>,
}

impl Dabs {
    pub fn len(&self) -> usize {
        self.positions.len()
    }

    pub fn is_empty(&self) -> bool {
        self.positions.is_empty()
    }

    /// Lays one dab of a brush pressed to a width, where its rail is at a
    /// point and runs a way, unless it would cover nothing.
    fn put(&mut self, brush: &Brush, reading: &Reading, width: f64, (point, heading): (Point, f64)) {
        let grown = reading.factor(Driven::Size, &brush.size_by, true) * reading.factor(Driven::Dab, &brush.dab_by, true);
        let across = brush.dab * brush.size * grown;
        let opacity = (brush.flow * reading.factor(Driven::Flow, &brush.flow_by, true)).min(1.0);
        if across <= 0.0 || opacity <= 0.0 {
            return;
        }
        let lane = match brush.bristles {
            1 => 0.0,
            many => (reading.bristle as f64 / (many - 1) as f64 - 0.5) * (width * (1.0 - brush.dab)).max(0.0),
        };
        let bearing = reading.draw(Draw::Bearing as u64) * TAU;
        let out = reading.draw(Draw::Reach as u64);
        let out = match brush.scatter_over {
            ScatterOver::Radius => out,
            // A round holds as much within the root of a share of its radius as the share itself.
            ScatterOver::Area => out.sqrt(),
        };
        let reach = brush.scatter * reading.factor(Driven::Scatter, &brush.scatter_by, true) * width * out;
        let mut place =
            point + Vec2::from_angle(heading + FRAC_PI_2) * lane + Vec2::from_angle(bearing) * reach;
        if brush.offset != 0.0 {
            let aside = brush.offset * width * reading.factor(Driven::Offset, &brush.offset_by, true);
            place += Vec2::from_angle(reading.azimuth) * aside;
        }
        let turned: f64 = reading.answers(Driven::Rotate, &brush.rotate_by, true).sum();
        let down = across * brush.roundness * reading.factor(Driven::Roundness, &brush.roundness_by, true);
        self.positions.push([place.x, place.y]);
        self.rotations.push(brush.rotate + turned + if brush.follow { heading } else { 0.0 });
        self.scales.push([across, down]);
        self.opacities.push(opacity as f32);
    }
}

/// The dabs `brush` lays along `path` as `stroke` moves it. Each subpath is
/// a stroke of its own, and the same arguments answer the same dabs.
pub fn lay(path: &BezPath, brush: &Brush, stroke: &Stroke) -> Result<Dabs> {
    brush.check()?;
    stroke.check()?;
    if !path.is_finite() {
        return Err(Error::new("a brush follows a path whose every point is finite"));
    }
    let mut dabs = Dabs::default();
    // A part that ends where it starts, or before, holds nothing.
    let part = (stroke.part.0.max(0.0), stroke.part.1.min(1.0));
    if part.1 <= part.0 {
        return Ok(dabs);
    }
    let mut tried = 0;
    for (subpath, rail) in Rail::of(path).iter().enumerate() {
        let length = rail.length();
        let speeds = stroke.speeds(length);
        let (from, to) = (part.0 * length, part.1 * length);
        let mut distance = 0.0;
        for step in 0.. {
            if distance > to {
                break;
            }
            let mut reading = Reading {
                seed: stroke.seed,
                subpath: subpath as u64,
                step,
                bristle: 0,
                copy: 0,
                pressure: 0.0,
                speed: stroke.reading(&speeds, 0.0, distance, length),
                tilt: stroke.reading(&stroke.tilt, 0.0, distance, length),
                azimuth: stroke.reading(&stroke.azimuth, 0.0, distance, length),
                twist: stroke.reading(&stroke.twist, 0.0, distance, length),
                distance,
                progress: if length > 0.0 { distance / length } else { 0.0 },
            };
            let own = along(&brush.pressure, reading.progress);
            reading.pressure = stroke.reading(&stroke.pressure, own, distance, length);
            let pressed = reading.factor(Driven::Size, &brush.size_by, false);
            let width = brush.size * pressed;

            let spaced = reading.factor(Driven::Spacing, &brush.spacing_by, false);
            let advance = match brush.spacing {
                Spacing::Share(share) => share * brush.dab * brush.size * (pressed * spaced).max(CLOSEST),
                Spacing::Units(units) => units * spaced.max(CLOSEST),
            };

            tried = brush.bristles.saturating_mul(brush.count).saturating_add(tried);
            if tried > MOST {
                return Err(Error::new(format!(
                    "a stroke is at most {MOST} dabs, and this one has more: widen the 'spacing', 'dab' or 'size' of its \
                     brush, or give it fewer 'bristles' or a lower 'count'"
                )));
            }
            if distance >= from && width > 0.0 {
                let place = rail.at(distance);
                for dab in 0..brush.bristles * brush.count {
                    reading.bristle = (dab / brush.count) as u64;
                    reading.copy = (dab % brush.count) as u64;
                    if lands(brush, &reading) {
                        let place = if brush.jitter > 0.0 {
                            let aside = brush.jitter * (2.0 * reading.draw(Draw::Jitter as u64) - 1.0);
                            rail.at(distance + aside * advance)
                        } else {
                            place
                        };
                        dabs.put(brush, &reading, width, place);
                    }
                }
            }
            if length == 0.0 {
                break;
            }
            distance += advance;
        }
    }
    Ok(dabs)
}

/// Whether a bristle touches the surface here. The draw is one for each
/// dab, or one for each streak, whose ends no two bristles share.
fn lands(brush: &Brush, reading: &Reading) -> bool {
    let density = brush.density * reading.factor(Driven::Density, &brush.density_by, true);
    if density >= 1.0 {
        return true;
    }
    let streak = brush.streak * brush.size;
    if streak > 0.0 {
        let place = (reading.distance / streak + reading.keep(Draw::Phase, 0)) as u64;
        reading.keep(Draw::Landing, place) < density
    } else {
        reading.draw(Draw::Landing as u64) < density
    }
}
