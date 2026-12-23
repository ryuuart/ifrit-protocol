use crate::chance::draw;
use crate::drive::{Drive, Input};

/// What the draws of a dab are for. A drive's own draws come after these.
#[derive(Clone, Copy)]
pub(crate) enum Draw {
    Landing,
    Phase,
    Bearing,
    Reach,
    Bristle,
    Drives,
}

/// The settings that have drives, as the draws of their drives are numbered.
#[derive(Clone, Copy)]
pub(crate) enum Driven {
    Size,
    Scatter,
    Density,
    Flow,
    Roundness,
    Rotate,
}

/// What the drives of a dab read.
pub(crate) struct Reading {
    pub(crate) seed: u64,
    pub(crate) subpath: u64,
    pub(crate) step: u64,
    pub(crate) bristle: u64,
    pub(crate) pressure: f64,
    pub(crate) speed: f64,
    pub(crate) tilt: f64,
    pub(crate) azimuth: f64,
    pub(crate) twist: f64,
    pub(crate) distance: f64,
    pub(crate) progress: f64,
}

impl Reading {
    pub(crate) fn draw(&self, purpose: u64, step: u64) -> f64 {
        draw(self.seed, [purpose, step, self.bristle << 32 | self.subpath])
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
                Input::Bristle => self.draw(Draw::Bristle as u64, 0),
                Input::Random => self.draw(Draw::Drives as u64 + driven as u64 + 8 * index as u64, self.step),
            })
        })
    }

    pub(crate) fn factor(&self, driven: Driven, drives: &[Drive], alone: bool) -> f64 {
        self.answers(driven, drives, alone).product::<f64>().max(0.0)
    }
}
