use crate::chance::draw;
use crate::drive::{Drive, Input};
use crate::stroke::Stroke;

/// What the draws of a dab are for. A drive's own draws are numbered from
/// `Drives` on, without an end, so what comes after it stands far past any
/// a brush could have.
#[derive(Clone, Copy)]
pub(crate) enum Draw {
    Landing,
    Phase,
    Bearing,
    Reach,
    Bristle,
    Drives,
    Jitter = 1 << 30,
}

/// The settings that have drives, as the draws of their drives are numbered,
/// eight of them. The spacing is one for the brush as a whole and draws nothing.
#[derive(Clone, Copy)]
pub(crate) enum Driven {
    Size,
    Scatter,
    Density,
    Flow,
    Roundness,
    Rotate,
    Dab,
    Offset,
    Spacing,
}

/// What the drives of a dab read.
pub(crate) struct Reading {
    pub(crate) seed: u64,
    pub(crate) subpath: u64,
    pub(crate) step: u64,
    pub(crate) bristle: u64,
    /// Which of the dabs its bristle lays at this step.
    pub(crate) copy: u64,
    pub(crate) pressure: f64,
    pub(crate) speed: f64,
    pub(crate) tilt: f64,
    pub(crate) azimuth: f64,
    pub(crate) twist: f64,
    pub(crate) distance: f64,
    pub(crate) progress: f64,
}

/// How far along a path of a length a distance is, from 0 to 1.
pub(crate) fn share(distance: f64, length: f64) -> f64 {
    if length > 0.0 { distance / length } else { 0.0 }
}

impl Reading {
    /// What the hand did a distance along a path of a length, for its first
    /// dab. `speeds` are the stroke's own there, and `pressure` stands where
    /// it says none.
    pub(crate) fn of(stroke: &Stroke, speeds: &[f64], pressure: f64, distance: f64, length: f64) -> Self {
        Self {
            seed: stroke.seed,
            subpath: 0,
            step: 0,
            bristle: 0,
            copy: 0,
            pressure: stroke.reading(&stroke.pressure, pressure, distance, length),
            speed: stroke.reading(speeds, 0.0, distance, length),
            tilt: stroke.reading(&stroke.tilt, 0.0, distance, length),
            azimuth: stroke.reading(&stroke.azimuth, 0.0, distance, length),
            twist: stroke.reading(&stroke.twist, 0.0, distance, length),
            distance,
            progress: share(distance, length),
        }
    }

    /// A draw for one dab.
    pub(crate) fn draw(&self, purpose: u64) -> f64 {
        self.drawn(self.copy << 32 | purpose, self.step)
    }

    /// A draw every dab of a bristle shares, at one place of its choosing.
    pub(crate) fn keep(&self, purpose: Draw, place: u64) -> f64 {
        self.drawn(purpose as u64, place)
    }

    fn drawn(&self, purpose: u64, place: u64) -> f64 {
        draw(self.seed, [purpose, place, self.bristle << 32 | self.subpath])
    }

    /// What each drive of a setting answers here. `alone` says whether they
    /// are asked for one dab, with chances of its own, or for the brush as a
    /// whole, which stands in the middle of every chance.
    pub(crate) fn answers<'a>(&'a self, driven: Driven, drives: &'a [Drive], alone: bool) -> impl Iterator<Item = f64> + 'a {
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
                Input::Bristle => self.keep(Draw::Bristle, 0),
                Input::Random => self.draw(Draw::Drives as u64 + driven as u64 + 8 * index as u64),
            })
        })
    }

    pub(crate) fn factor(&self, driven: Driven, drives: &[Drive], alone: bool) -> f64 {
        self.answers(driven, drives, alone).product::<f64>().max(0.0)
    }
}
