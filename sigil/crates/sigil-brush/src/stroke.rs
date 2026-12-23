use sigil_core::{Error, Result};

use crate::between::{along, among};

/// How the hand moved along a path: what it did there, the chance the
/// stroke is drawn by, and the part of the path it has covered.
///
/// Each of `pressure`, `speed`, `tilt`, `azimuth` and `twist` is one number
/// for the whole path or a run of them standing evenly along it, or, where
/// `at` says a distance for each, standing there; a smooth curve through
/// them says what is between. One left empty was not observed: the pressure is then the brush's own and the rest are 0.
#[derive(Clone, Debug, PartialEq)]
pub struct Stroke {
    pub pressure: Vec<f64>,
    pub speed: Vec<f64>,
    pub tilt: Vec<f64>,
    pub azimuth: Vec<f64>,
    pub twist: Vec<f64>,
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
        ] {
            if !values.iter().all(|value| value.is_finite()) {
                return Err(Error::new(format!("'{name}' of a stroke holds a number that is not finite")));
            }
            if !self.at.is_empty() && values.len() > 1 && values.len() != self.at.len() {
                return Err(Error::new(format!(
                    "'{name}' of a stroke holds {} numbers where 'at' holds {} distances",
                    values.len(),
                    self.at.len()
                )));
            }
        }
        if !self.at.iter().all(|distance| distance.is_finite()) || !self.at.is_sorted() {
            return Err(Error::new("'at' of a stroke is finite distances along the path, none before the last"));
        }
        if !(self.part.0.is_finite() && self.part.1.is_finite()) {
            return Err(Error::new("the part of a path a stroke paints runs between two finite shares of it"));
        }
        Ok(())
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
