//! Where the frame is in the window.

use bevy::prelude::*;

/// How many window pixels a unit of the sketch takes, and where the
/// sketch's top left corner is in the window, for a frame fitted inside
/// the window and centred.
pub(crate) fn placement(window: Vec2, sketch: Vec2) -> (f32, Vec2) {
    let scale = (window.x / sketch.x).min(window.y / sketch.y);
    (scale, (window - sketch * scale) / 2.0)
}

/// Where the frame is in the window, and how large in the sketch's units.
pub(crate) struct Fitted {
    pub(crate) scale: f32,
    pub(crate) corner: Vec2,
    pub(crate) size: Vec2,
}

impl Fitted {
    /// A place in the window in the sketch's units, and whether it is over
    /// the sketch.
    pub(crate) fn place(&self, at: Vec2) -> (Vec2, bool) {
        let at = (at - self.corner) / self.scale;
        (at, at.x >= 0.0 && at.y >= 0.0 && at.x <= self.size.x && at.y <= self.size.y)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_frame_is_fitted_inside_the_window_and_centred() {
        // A window twice as wide as the sketch needs: the height decides.
        let (scale, corner) = placement(Vec2::new(800.0, 200.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (2.0, Vec2::new(200.0, 0.0)));
        let (scale, corner) = placement(Vec2::new(100.0, 300.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (0.5, Vec2::new(0.0, 125.0)));
    }
}
