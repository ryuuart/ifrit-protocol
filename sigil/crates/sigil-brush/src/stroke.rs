use std::borrow::Cow;

use sigil_core::{Error, Result};

use crate::between::{along, among};

/// How long a hand's speed is felt for, in seconds. What was read longer
/// ago than this counts for little, so the unevenness of a stylus that is
/// read hundreds of times a second does not show.
const SETTLING: f64 = 0.04;

/// How the hand moved along a path: what it did there, the chance the
/// stroke is drawn by, and the part of the path it has covered.
///
/// Each of `pressure`, `speed`, `tilt`, `azimuth` and `twist` is one number
/// for the whole path or a run of them standing evenly along it, or, where
/// `at` says a distance for each, standing there; a smooth curve through
/// them says what is between. One left empty was not observed: the pressure is then the brush's own and the rest are 0.
/// `seconds` says when the hand was at each place, in the same way, and the speed is worked out from them.
#[derive(Clone, Debug, PartialEq)]
pub struct Stroke {
    pub pressure: Vec<f64>,
    pub speed: Vec<f64>,
    pub tilt: Vec<f64>,
    pub azimuth: Vec<f64>,
    pub twist: Vec<f64>,
    /// When the hand was at each place, none before the last. Given in the
    /// place of `speed`, which is then in the path's units a second,
    /// starting from rest and smoothed.
    pub seconds: Vec<f64>,
    pub at: Vec<f64>,
    pub seed: u64,
    /// The part of the path that is painted, as shares of it. What is
    /// painted is what the whole stroke has there.
    pub part: (f64, f64),
}

impl Default for Stroke {
    fn default() -> Self {
        Self {
            pressure: Vec::new(),
            speed: Vec::new(),
            tilt: Vec::new(),
            azimuth: Vec::new(),
            twist: Vec::new(),
            seconds: Vec::new(),
            at: Vec::new(),
            seed: 0,
            part: (0.0, 1.0),
        }
    }
}

impl Stroke {
    pub(crate) fn check(&self) -> Result<()> {
        for (name, values) in [
            ("pressure", &self.pressure),
            ("speed", &self.speed),
            ("tilt", &self.tilt),
            ("azimuth", &self.azimuth),
            ("twist", &self.twist),
            ("seconds", &self.seconds),
        ] {
            if !values.iter().all(|value| value.is_finite()) {
                return Err(Error::new(format!("'{name}' of a stroke holds a number that is not finite")));
            }
            self.fits(name, values)?;
        }
        if !self.at.iter().all(|distance| distance.is_finite()) || !self.at.is_sorted() {
            return Err(Error::new("'at' of a stroke is finite distances along the path, none before the last"));
        }
        if !self.seconds.is_empty() {
            if !self.speed.is_empty() {
                return Err(Error::new("a stroke is told its 'speed' or the 'seconds' it is worked out from, not both"));
            }
            if self.seconds.len() < 2 || !self.seconds.is_sorted() {
                return Err(Error::new("'seconds' of a stroke is two times or more, none before the last"));
            }
        }
        if !(self.part.0.is_finite() && self.part.1.is_finite()) {
            return Err(Error::new("the part of a path a stroke paints runs between two finite shares of it"));
        }
        Ok(())
    }

    /// Refuses a run that has not a number for each distance it is told to stand at.
    pub(crate) fn fits(&self, name: &str, values: &[f64]) -> Result<()> {
        if !self.at.is_empty() && values.len() > 1 && values.len() != self.at.len() {
            return Err(Error::new(format!(
                "'{name}' of a stroke holds {} numbers where 'at' holds {} distances",
                values.len(),
                self.at.len()
            )));
        }
        Ok(())
    }

    /// How fast the hand was at each of its places along a path of a length.
    pub(crate) fn speeds(&self, length: f64) -> Cow<'_, [f64]> {
        if self.seconds.is_empty() {
            return Cow::Borrowed(&self.speed);
        }
        let even = length / (self.seconds.len() - 1) as f64;
        let (mut felt, mut moved) = (0.0, 0.0);
        let mut speeds = vec![felt];
        for (index, times) in self.seconds.windows(2).enumerate() {
            moved += if self.at.is_empty() { even } else { self.at[index + 1] - self.at[index] };
            let taken = times[1] - times[0];
            // Two places read at one time have no speed between them, and the way goes to the next reading.
            if taken > 0.0 {
                let kept = (-taken / SETTLING).exp();
                felt = kept * felt + (1.0 - kept) * moved / taken;
                moved = 0.0;
            }
            speeds.push(felt);
        }
        Cow::Owned(speeds)
    }

    /// What `values` hold a distance along a path of a length, or `unsaid` where there are none.
    pub(crate) fn reading(&self, values: &[f64], unsaid: f64, distance: f64, length: f64) -> f64 {
        match values {
            [] => unsaid,
            [value] => *value,
            _ if self.at.is_empty() => along(values, if length > 0.0 { distance / length } else { 0.0 }),
            _ => among(values, &self.at, distance),
        }
    }
}
