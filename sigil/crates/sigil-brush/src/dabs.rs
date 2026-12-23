use kurbo::{BezPath, Vec2};
use sigil_core::{Error, Result};

use crate::between::along;
use crate::brush::Brush;
use crate::chance::draw;
use crate::drive::{Drive, Input};
use crate::rail::Rail;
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
}

/// What the draws of a dab are for. A drive's own draws come after these.
#[derive(Clone, Copy)]
enum Draw {
    Landing,
    Phase,
    Bearing,
    Reach,
    Bristle,
    Drives,
}

/// The settings that have drives, as the draws of their drives are numbered.
#[derive(Clone, Copy)]
enum Driven {
    Size,
    Scatter,
    Density,
    Flow,
    Roundness,
    Rotate,
}

/// What the drives of a dab read.
struct Reading {
    seed: u64,
    subpath: u64,
    step: u64,
    bristle: u64,
    pressure: f64,
    speed: f64,
    tilt: f64,
    azimuth: f64,
    twist: f64,
    distance: f64,
    progress: f64,
}

impl Reading {
    fn draw(&self, purpose: u64, step: u64) -> f64 {
        draw(self.seed, [purpose, step, self.bristle << 32 | self.subpath])
    }

    /// What each drive of a setting answers here. `alone` says whether they
    /// are asked for one dab, with chances of its own, or for the brush as a
    /// whole, which stands in the middle of every chance.
    fn answers<'a>(&'a self, driven: Driven, drives: &'a [Drive], alone: bool) -> impl Iterator<Item = f64> + 'a {
        drives.iter().enumerate().map(move |(index, drive)| {
            drive.answer(match drive.input {
                Input::Pressure => self.pressure,
                Input::Speed => self.speed,
                Input::Tilt => self.tilt,
                Input::Azimuth => self.azimuth,
                Input::Twist => self.twist,
                Input::Distance => self.distance,
                Input::Progress => self.progress,
                Input::Bristle | Input::Random if !alone => {
                    let (from, to) = drive.over;
                    (from + to) / 2.0
                }
                Input::Bristle => self.draw(Draw::Bristle as u64, 0),
                Input::Random => self.draw(Draw::Drives as u64 + driven as u64 + 8 * index as u64, self.step),
            })
        })
    }

    fn factor(&self, driven: Driven, drives: &[Drive], alone: bool) -> f64 {
        self.answers(driven, drives, alone).product::<f64>().max(0.0)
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
                pressure: 0.0,
                speed: stroke.reading(&stroke.speed, 0.0, distance, length),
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

            tried += brush.bristles;
            if tried > MOST {
                return Err(Error::new(format!(
                    "a stroke is at most {MOST} dabs, and this one has more: widen the 'spacing', 'dab' or 'size' of its \
                     brush, or give it fewer 'bristles'"
                )));
            }
            if distance >= from && width > 0.0 {
                let (point, heading) = rail.at(distance);
                for bristle in 0..brush.bristles {
                    reading.bristle = bristle as u64;
                    if !lands(brush, &reading) {
                        continue;
                    }
                    let across = brush.dab * brush.size * reading.factor(Driven::Size, &brush.size_by, true);
                    let opacity = (brush.flow * reading.factor(Driven::Flow, &brush.flow_by, true)).min(1.0);
                    if across <= 0.0 || opacity <= 0.0 {
                        continue;
                    }
                    let lane = match brush.bristles {
                        1 => 0.0,
                        many => (bristle as f64 / (many - 1) as f64 - 0.5) * (width * (1.0 - brush.dab)).max(0.0),
                    };
                    // Even over the reach, not over the area, so the dabs
                    // thin out towards the edge as a spray does.
                    let bearing = reading.draw(Draw::Bearing as u64, step) * std::f64::consts::TAU;
                    let reach = brush.scatter
                        * reading.factor(Driven::Scatter, &brush.scatter_by, true)
                        * width
                        * reading.draw(Draw::Reach as u64, step);
                    let place = point
                        + Vec2::from_angle(heading + std::f64::consts::FRAC_PI_2) * lane
                        + Vec2::from_angle(bearing) * reach;
                    let turned: f64 = reading.answers(Driven::Rotate, &brush.rotate_by, true).sum();
                    let down = across * brush.roundness * reading.factor(Driven::Roundness, &brush.roundness_by, true);
                    dabs.positions.push([place.x, place.y]);
                    dabs.rotations.push(brush.rotate + turned + if brush.follow { heading } else { 0.0 });
                    dabs.scales.push([across, down]);
                    dabs.opacities.push(opacity as f32);
                }
            }
            if length == 0.0 {
                break;
            }
            distance += brush.spacing * brush.dab * brush.size * pressed.max(CLOSEST);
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
    let place = if streak > 0.0 {
        (reading.distance / streak + reading.draw(Draw::Phase as u64, 0)) as u64
    } else {
        reading.step
    };
    reading.draw(Draw::Landing as u64, place) < density
}
