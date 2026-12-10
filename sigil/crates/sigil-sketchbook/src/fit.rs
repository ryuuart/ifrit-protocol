//! Where a frame sits in the room a window has for it.

/// A rectangle in a window's logical pixels: its top left corner and its
/// size.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Area {
    pub left: f32,
    pub top: f32,
    pub width: f32,
    pub height: f32,
}

/// A frame of some size in units, shown whole and as large as an area
/// allows, in the middle of it.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Fit {
    /// The rectangle the frame covers.
    pub shown: Area,
    /// Logical pixels one unit of the frame is shown at; zero when the
    /// area or the frame has no room.
    pub zoom: f32,
}

impl Fit {
    /// Fits a frame of `width` by `height` units into `area`.
    pub fn new(width: f32, height: f32, area: Area) -> Self {
        if !(width > 0.0 && height > 0.0 && area.width > 0.0 && area.height > 0.0) {
            return Self {
                shown: Area {
                    left: area.left,
                    top: area.top,
                    width: 0.0,
                    height: 0.0,
                },
                zoom: 0.0,
            };
        }
        let zoom = (area.width / width).min(area.height / height);
        let (shown_width, shown_height) = (width * zoom, height * zoom);
        Self {
            shown: Area {
                left: area.left + (area.width - shown_width) / 2.0,
                top: area.top + (area.height - shown_height) / 2.0,
                width: shown_width,
                height: shown_height,
            },
            zoom,
        }
    }

    /// A point of the window in the frame's units, and whether it is over
    /// the frame.
    pub fn units(&self, x: f32, y: f32) -> (f32, f32, bool) {
        if self.zoom <= 0.0 {
            return (0.0, 0.0, false);
        }
        let (x, y) = ((x - self.shown.left) / self.zoom, (y - self.shown.top) / self.zoom);
        let inside = x >= 0.0 && y >= 0.0 && x < self.shown.width / self.zoom && y < self.shown.height / self.zoom;
        (x, y, inside)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_frame_is_shown_whole_in_the_middle_of_its_area() {
        // A wide frame in a tall area is as wide as the area, with room above and below.
        let area = Area {
            left: 100.0,
            top: 0.0,
            width: 400.0,
            height: 600.0,
        };
        let fit = Fit::new(200.0, 100.0, area);
        assert_eq!(fit.zoom, 2.0);
        assert_eq!(
            fit.shown,
            Area {
                left: 100.0,
                top: 200.0,
                width: 400.0,
                height: 200.0
            }
        );

        // A tall frame in the same area is as tall as the area allows.
        let fit = Fit::new(100.0, 300.0, area);
        assert_eq!(fit.zoom, 2.0);
        assert_eq!((fit.shown.left, fit.shown.top), (200.0, 0.0));

        // A frame larger than its area is shown smaller.
        let fit = Fit::new(1600.0, 2400.0, area);
        assert_eq!(fit.zoom, 0.25);
    }

    #[test]
    fn a_point_of_the_window_is_read_in_the_frame_s_units() {
        let fit = Fit::new(
            200.0,
            100.0,
            Area {
                left: 100.0,
                top: 0.0,
                width: 400.0,
                height: 600.0,
            },
        );
        assert_eq!(fit.units(100.0, 200.0), (0.0, 0.0, true));
        assert_eq!(fit.units(300.0, 300.0), (100.0, 50.0, true));
        // The far edges belong to what lies beyond the frame.
        assert_eq!(fit.units(500.0, 400.0), (200.0, 100.0, false));
        // A point beside the frame still has a place in its units.
        assert_eq!(fit.units(90.0, 100.0), (-5.0, -50.0, false));
    }

    #[test]
    fn an_area_or_a_frame_with_no_room_shows_nothing() {
        let nothing = Fit::new(200.0, 100.0, Area::default());
        assert_eq!(nothing.zoom, 0.0);
        assert_eq!(nothing.units(10.0, 10.0), (0.0, 0.0, false));
        let area = Area {
            left: 0.0,
            top: 0.0,
            width: 10.0,
            height: 10.0,
        };
        assert_eq!(Fit::new(0.0, 100.0, area).zoom, 0.0);
    }
}
