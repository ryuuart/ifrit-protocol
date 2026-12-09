//! Lines that are the contours of a path.

use std::sync::Arc;

use sigil_picture::kurbo::BezPath;

use crate::flow::{Band, Contour, Flow, Interval};

/// Band *i* is contour *i*: every sub-path of the paths given becomes one
/// line, its glyphs following the curve from the contour's start. The flow
/// ends after the last contour.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Outline {
    contours: Vec<Arc<Contour>>,
}

impl Outline {
    /// A line for every sub-path of `path` with some length.
    pub fn new(path: &BezPath) -> Self {
        Self::default().with(path)
    }

    /// The outline with every sub-path of `path` added as further lines.
    pub fn with(mut self, path: &BezPath) -> Self {
        self.contours.extend(Contour::of(path).into_iter().map(Arc::new));
        self
    }

    pub fn contours(&self) -> &[Arc<Contour>] {
        &self.contours
    }
}

impl Flow for Outline {
    fn band(&self, band: &Band) -> Option<Vec<Interval>> {
        let contour = self.contours.get(band.index)?;
        Some(vec![Interval::along(contour.clone())])
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Line, Shape};

    use super::*;

    #[test]
    fn each_contour_is_one_band_the_whole_contour_long() {
        let mut path = Line::new((0.0, 0.0), (100.0, 0.0)).to_path(0.1);
        path.extend(Circle::new((0.0, 0.0), 50.0).to_path(1e-3));
        let flow = Outline::new(&path);
        let first = flow.band(&Band::uniform(0, 20.0, 15.0)).unwrap();
        assert_eq!(first.len(), 1);
        assert_eq!(first[0].length(), 100.0);
        let second = flow.band(&Band::uniform(1, 20.0, 15.0)).unwrap();
        let second = second[0].length();
        // Chords measure a curve a little short.
        assert!((second - 100.0 * std::f32::consts::PI).abs() < 1.0, "{second}");
        assert_eq!(flow.band(&Band::uniform(2, 20.0, 15.0)), None);
    }
}
