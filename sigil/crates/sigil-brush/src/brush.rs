use sigil_core::{Error, Result};

use crate::drive::Drive;

/// How far one place a brush puts dabs at is from the next.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Spacing {
    /// A share of the dab, closing up as the brush narrows.
    Share(f64),
    /// A distance in the path's units, which the size does not move.
    Units(f64),
}

/// What scattered dabs are spread evenly over.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum ScatterOver {
    /// The distance from their place, so they are thickest there and thin out towards the edge.
    #[default]
    Radius,
    /// The round they land in, as thick at its edge as in its middle.
    Area,
}

impl ScatterOver {
    /// The spread of a name.
    pub fn parse(name: &str) -> Result<Self> {
        match name {
            "radius" => Ok(Self::Radius),
            "area" => Ok(Self::Area),
            _ => Err(Error::new(format!("'scatter_over' of a brush is radius or area, not '{name}'"))),
        }
    }
}

/// How a tip is put down along a path. Lengths are shares of `size` unless
/// they say otherwise, so a brush is made larger by its size alone.
#[derive(Clone, Debug, PartialEq)]
pub struct Brush {
    /// How wide the brush is, in the path's units.
    pub size: f64,
    /// How large one dab is, as a share of the size.
    pub dab: f64,
    /// How far one place along the path is from the next.
    pub spacing: Spacing,
    /// How far a dab may stand along the path from its place, to either side, as a share of the spacing there.
    pub jitter: f64,
    /// How many dabs each bristle lays at one place, each with chances of its own.
    pub count: usize,
    /// How many dabs stand side by side across the brush, each in its place for the whole stroke.
    pub bristles: usize,
    /// How far a dab may land from its place, as a share of the size.
    pub scatter: f64,
    /// What scattered dabs are spread evenly over.
    pub scatter_over: ScatterOver,
    /// How far a dab stands from its place the way the pen leans, as a share of the size.
    pub offset: f64,
    /// How likely a dab is to land, from 0 to 1.
    pub density: f64,
    /// How long a bristle goes on landing or missing, as a share of the size. At 0 every dab is on its own.
    pub streak: f64,
    /// How much of what is beneath one dab covers, from 0 to 1.
    pub flow: f64,
    /// How tall a dab is as a share of how wide it is.
    pub roundness: f64,
    /// How a dab is turned, in radians.
    pub rotate: f64,
    /// Whether a dab turns with the path besides.
    pub follow: bool,
    /// How hard the hand presses where a stroke does not say, evenly along the path.
    pub pressure: Vec<f64>,
    pub size_by: Vec<Drive>,
    /// Drives of the dab alone: the lanes, the scatter and the spacing stand as they are.
    pub dab_by: Vec<Drive>,
    pub spacing_by: Vec<Drive>,
    pub offset_by: Vec<Drive>,
    pub scatter_by: Vec<Drive>,
    pub density_by: Vec<Drive>,
    pub flow_by: Vec<Drive>,
    pub roundness_by: Vec<Drive>,
    pub rotate_by: Vec<Drive>,
}

impl Default for Brush {
    /// A plain line of dabs so close together that they read as one mark.
    fn default() -> Self {
        Self {
            size: 10.0,
            dab: 1.0,
            spacing: Spacing::Share(0.1),
            jitter: 0.0,
            count: 1,
            bristles: 1,
            scatter: 0.0,
            scatter_over: ScatterOver::Radius,
            offset: 0.0,
            density: 1.0,
            streak: 0.0,
            flow: 1.0,
            roundness: 1.0,
            rotate: 0.0,
            follow: true,
            pressure: vec![1.0],
            size_by: Vec::new(),
            dab_by: Vec::new(),
            spacing_by: Vec::new(),
            offset_by: Vec::new(),
            scatter_by: Vec::new(),
            density_by: Vec::new(),
            flow_by: Vec::new(),
            roundness_by: Vec::new(),
            rotate_by: Vec::new(),
        }
    }
}

impl Brush {
    /// Refuses a setting no dab can be laid by, naming it.
    pub fn check(&self) -> Result<()> {
        let (Spacing::Share(spacing) | Spacing::Units(spacing)) = self.spacing;
        for (name, value) in
            [("size", self.size), ("dab", self.dab), ("spacing", spacing), ("roundness", self.roundness)]
        {
            if !(value.is_finite() && value > 0.0) {
                return Err(Error::new(format!("'{name}' of a brush is more than 0, not {value}")));
            }
        }
        for (name, value) in [("jitter", self.jitter), ("scatter", self.scatter), ("streak", self.streak)] {
            if !(value.is_finite() && value >= 0.0) {
                return Err(Error::new(format!("'{name}' of a brush is at least 0, not {value}")));
            }
        }
        for (name, value) in [("density", self.density), ("flow", self.flow)] {
            if !(0.0..=1.0).contains(&value) {
                return Err(Error::new(format!("'{name}' of a brush is from 0 to 1, not {value}")));
            }
        }
        for (name, value) in [("bristles", self.bristles), ("count", self.count)] {
            if value == 0 {
                return Err(Error::new(format!("'{name}' of a brush is at least 1, not 0")));
            }
        }
        if !self.offset.is_finite() {
            return Err(Error::new(format!("'offset' of a brush is a finite number, not {}", self.offset)));
        }
        if !self.rotate.is_finite() {
            return Err(Error::new(format!("'rotate' of a brush is a finite angle, not {}", self.rotate)));
        }
        if self.pressure.is_empty() || !self.pressure.iter().all(|value| value.is_finite()) {
            return Err(Error::new("'pressure' of a brush is one finite number or more"));
        }
        for (name, drives) in [
            ("size_by", &self.size_by),
            ("dab_by", &self.dab_by),
            ("spacing_by", &self.spacing_by),
            ("offset_by", &self.offset_by),
            ("scatter_by", &self.scatter_by),
            ("density_by", &self.density_by),
            ("flow_by", &self.flow_by),
            ("roundness_by", &self.roundness_by),
            ("rotate_by", &self.rotate_by),
        ] {
            drives.iter().try_for_each(|drive| drive.check(name))?;
        }
        Ok(())
    }
}
