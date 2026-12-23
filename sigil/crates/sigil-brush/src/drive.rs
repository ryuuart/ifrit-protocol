use sigil_core::{Error, Result};

use crate::between::along;

/// What a [`Drive`] reads at each dab.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Input {
    /// How hard the hand presses, from 0 to 1.
    Pressure,
    /// How fast the hand moves, in whatever units the stroke says it.
    Speed,
    /// How far the pen leans, from 0 upright to 1 flat.
    Tilt,
    /// Which way the pen leans, in radians.
    Azimuth,
    /// How far the pen is turned about its own length, in radians.
    Twist,
    /// How far along the path the dab is, in the path's units.
    Distance,
    /// How far along the path the dab is, from 0 at its start to 1 at its end.
    Progress,
    /// A number from 0 to 1 that each bristle keeps for the whole stroke.
    Bristle,
    /// A number from 0 to 1 drawn for each dab.
    Random,
}

impl Input {
    /// Every input by its name.
    pub const NAMES: [(&'static str, Self); 9] = [
        ("pressure", Self::Pressure),
        ("speed", Self::Speed),
        ("tilt", Self::Tilt),
        ("azimuth", Self::Azimuth),
        ("twist", Self::Twist),
        ("distance", Self::Distance),
        ("progress", Self::Progress),
        ("bristle", Self::Bristle),
        ("random", Self::Random),
    ];

    /// The input of a name.
    pub fn parse(name: &str) -> Result<Self> {
        Self::NAMES.iter().find(|(known, _)| *known == name).map(|(_, input)| *input).ok_or_else(|| {
            let names: Vec<_> = Self::NAMES.iter().map(|(known, _)| *known).collect();
            Error::new(format!("'{name}' is not an input of a brush: use one of {}", names.join(", ")))
        })
    }
}

/// How one setting of a brush answers one input.
///
/// `factors` stand evenly along `over`, the stretch of the input they are
/// for, with a smooth curve through them that never passes beyond two
/// neighbours, and an input outside it answers as its nearer end. A setting is multiplied by the answer, except a turn,
/// which has the answer added to it in radians.
#[derive(Clone, Debug, PartialEq)]
pub struct Drive {
    pub input: Input,
    pub factors: Vec<f64>,
    pub over: (f64, f64),
}

impl Drive {
    /// A drive over an input that runs from 0 to 1.
    pub fn new(input: Input, factors: impl Into<Vec<f64>>) -> Self {
        Self { input, factors: factors.into(), over: (0.0, 1.0) }
    }

    /// The answer for a value of the input.
    pub fn answer(&self, value: f64) -> f64 {
        let (from, to) = self.over;
        along(&self.factors, (value - from) / (to - from))
    }

    pub(crate) fn check(&self, setting: &str) -> Result<()> {
        if self.factors.is_empty() || !self.factors.iter().all(|factor| factor.is_finite()) {
            return Err(Error::new(format!("a drive of '{setting}' has one finite factor or more, not {:?}", self.factors)));
        }
        let (from, to) = self.over;
        if !(from.is_finite() && to.is_finite() && from != to) {
            return Err(Error::new(format!("a drive of '{setting}' is over two finite numbers that differ, not {from} and {to}")));
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn factors_stand_evenly_over_the_stretch_and_hold_past_its_ends() {
        let drive = Drive { input: Input::Speed, factors: vec![0.0, 1.0, 0.5], over: (100.0, 300.0) };
        let answers: Vec<f64> = [0.0, 100.0, 150.0, 200.0, 250.0, 300.0, 900.0].map(|speed| drive.answer(speed)).to_vec();
        assert_eq!((answers[0], answers[1], answers[3], answers[5], answers[6]), (0.0, 0.0, 1.0, 0.5, 0.5));
        assert!((0.5..1.0).contains(&answers[2]) && (0.5..1.0).contains(&answers[4]));
        assert_eq!(Drive::new(Input::Pressure, [0.4]).answer(0.9), 0.4);
    }

    #[test]
    fn every_input_is_found_by_its_name_and_another_is_refused_with_the_names() {
        for (name, input) in Input::NAMES {
            assert_eq!(Input::parse(name).unwrap(), input);
        }
        assert!(Input::parse("force").unwrap_err().message().contains("pressure, speed"));
    }
}
