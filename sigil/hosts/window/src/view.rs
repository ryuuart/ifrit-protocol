//! What of the sketch the window shows: all of it, or a part of it larger.
//!
//! A [`View`] and the [`Sizes`] of the moment say where the frame stands in
//! the window, its [`Placement`]. The picture is laid by it and the pointer
//! is mapped by it, so what is pointed at is what is seen there.
//!
//! Bevy has a camera that pans and zooms, `PanCamera`, which this does not
//! use. It reads the wheel and a drag whether or not a key is held, so that
//! the sketch would be told of the same input. It reads the wheel as it summed
//! up over a frame, so that a press after a turn in the same frame would be
//! mapped by the view from before it.
//! It moves and scales a camera in the renderer's own world, where nothing
//! says which part of the sketch that comes to, and it has no way back to the
//! whole of it.

use bevy::prelude::*;

/// How many pixels of the screen the most enlarged picture has for each of its
/// own, along each side.
const MOST_PIXELS: f32 = 32.0;

/// What a view is reckoned from.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) struct Sizes {
    /// The window, in its own pixels, which the pointer is told in too.
    pub(crate) window: Vec2,
    /// How many of the screen's pixels one of the window's is, along each side.
    pub(crate) scale_factor: f32,
    /// The sketch, in its units.
    pub(crate) sketch: Vec2,
    /// The picture with the most pixels the sketch draws it with, which the one
    /// on show may have fewer than.
    pub(crate) picture: Vec2,
}

impl Sizes {
    /// The scale at which the whole sketch is as large as the window has room for.
    fn fitted(&self) -> f32 {
        (self.window.x / self.sketch.x).min(self.window.y / self.sketch.y)
    }

    /// The scale at which each pixel of the picture is one of the screen's.
    fn pixel_for_pixel(&self) -> f32 {
        self.picture.x / self.sketch.x / self.scale_factor
    }
}

/// Which part of the sketch is shown, and how large.
#[derive(Resource, Debug, Clone, Copy, PartialEq, Default)]
pub(crate) enum View {
    /// The whole sketch, as large as the window has room for and centred in it.
    #[default]
    Fitted,
    Zoomed {
        /// How many of the window's pixels a unit of the sketch takes.
        scale: f32,
        /// The point of the sketch at the middle of the window.
        middle: Vec2,
    },
}

impl View {
    /// The scale, and the point of the sketch at the middle of the window.
    fn scale_and_middle(&self, sizes: &Sizes) -> (f32, Vec2) {
        match *self {
            Self::Fitted => (sizes.fitted(), sizes.sketch / 2.0),
            Self::Zoomed { scale, middle } => (scale, middle),
        }
    }

    /// Where the frame stands in the window. It begins on a whole pixel of the
    /// screen, so that a picture made with the pixels it is shown with is not
    /// blurred by lying between them.
    pub(crate) fn placement(&self, sizes: &Sizes) -> Placement {
        let (scale, middle) = self.scale_and_middle(sizes);
        let corner = sizes.window / 2.0 - middle * scale;
        Placement {
            scale,
            corner: (corner * sizes.scale_factor).round() / sizes.scale_factor,
            size: sizes.sketch,
            window: sizes.window,
        }
    }

    /// Makes the sketch `by` times as large as it is, or as near to that as the
    /// ends allow, with the point of it that is at `about` in the window kept
    /// there.
    ///
    /// The ends are the whole sketch or its picture at its finest pixel for
    /// pixel, whichever is smaller, and [`MOST_PIXELS`]. A view that a resized window left beyond
    /// one of them is not brought back by a turn, only kept from going further.
    ///
    /// On the way down the fitted size is come to as [`View::Fitted`], and gone
    /// beyond by the next turn only: the place kept under the pointer would else
    /// leave a sketch that the window has room for partly outside it.
    pub(crate) fn zoom(&mut self, by: f32, about: Vec2, sizes: &Sizes) {
        let (scale, middle) = self.scale_and_middle(sizes);
        let least = sizes.fitted().min(sizes.pixel_for_pixel()).min(scale);
        let most = sizes.fitted().max(sizes.pixel_for_pixel() * MOST_PIXELS).max(scale);
        let zoomed = (scale * by).max(least).min(most);
        // A pinch may come as no number at all.
        if !by.is_finite() || !zoomed.is_finite() || zoomed <= 0.0 {
            return;
        }
        let fitted = sizes.fitted();
        if *self != Self::Fitted && by < 1.0 && scale >= fitted && zoomed <= fitted {
            *self = Self::Fitted;
        } else if zoomed != scale {
            let from_middle = about - sizes.window / 2.0;
            *self = Self::Zoomed {
                scale: zoomed,
                middle: middle + from_middle / scale - from_middle / zoomed,
            };
        }
    }

    /// Moves the sketch in the window `by` so many of the window's pixels. In a
    /// window of no size, as one put away is, a fitted sketch has none either and
    /// stays as it is.
    pub(crate) fn pan(&mut self, by: Vec2, sizes: &Sizes) {
        let (scale, middle) = self.scale_and_middle(sizes);
        if scale > 0.0 {
            *self = Self::Zoomed {
                scale,
                middle: middle - by / scale,
            };
        }
    }

    /// Shows each pixel of the picture at its finest as one of the screen's, with what is at
    /// the middle of the window kept there.
    pub(crate) fn show_pixel_for_pixel(&mut self, sizes: &Sizes) {
        let (_, middle) = self.scale_and_middle(sizes);
        *self = Self::Zoomed {
            scale: sizes.pixel_for_pixel(),
            middle,
        };
    }
}

/// Where the frame stands in the window.
#[derive(Debug, Clone, Copy, PartialEq)]
pub(crate) struct Placement {
    /// How many of the window's pixels a unit of the sketch takes.
    pub(crate) scale: f32,
    /// Where the sketch's top left corner is in the window.
    pub(crate) corner: Vec2,
    /// The sketch, in its units.
    size: Vec2,
    window: Vec2,
}

impl Placement {
    /// A place in the window in the sketch's units, and whether the sketch is
    /// seen there.
    pub(crate) fn place(&self, at: Vec2) -> (Vec2, bool) {
        let place = (at - self.corner) / self.scale;
        let within = |at: Vec2, size: Vec2| at.cmpge(Vec2::ZERO).all() && at.cmple(size).all();
        (place, within(place, self.size) && within(at, self.window))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A sketch of 200 by 100 units drawn with two pixels to a unit, in a window
    /// of 400 by 300 with two of the screen's pixels to one of its own.
    const SIZES: Sizes = Sizes {
        window: Vec2::new(400.0, 300.0),
        scale_factor: 2.0,
        sketch: Vec2::new(200.0, 100.0),
        picture: Vec2::new(400.0, 200.0),
    };

    fn in_a_window(width: f32, height: f32) -> Sizes {
        Sizes {
            window: Vec2::new(width, height),
            ..SIZES
        }
    }

    /// The most a place moves for the frame beginning on a whole pixel of the
    /// screen, and a little for the arithmetic.
    fn a_pixel(sizes: &Sizes) -> f32 {
        0.5 / sizes.scale_factor + 1e-2
    }

    /// Where in the window a place of the sketch is.
    fn seen(placement: &Placement, place: Vec2) -> Vec2 {
        placement.corner + place * placement.scale
    }

    #[test]
    fn a_fitted_frame_is_as_large_as_the_window_has_room_for_and_centred() {
        for (window, sketch, scale, corner) in [
            // A window wider than the sketch needs: the height decides.
            ((800.0, 200.0), (200.0, 100.0), 2.0, (200.0, 0.0)),
            ((100.0, 300.0), (200.0, 100.0), 0.5, (0.0, 125.0)),
            ((200.0, 100.0), (200.0, 100.0), 1.0, (0.0, 0.0)),
            ((1280.0, 721.0), (1920.0, 1080.0), 1280.0 / 1920.0, (0.0, 0.5)),
            ((333.0, 777.0), (1000.0, 4000.0), 777.0 / 4000.0, (69.5, 0.0)),
        ] {
            let sizes = Sizes {
                window: window.into(),
                sketch: sketch.into(),
                ..SIZES
            };
            let placement = View::Fitted.placement(&sizes);
            assert_eq!(placement.scale, scale, "{sizes:?}");
            assert!(placement.corner.abs_diff_eq(corner.into(), 1e-4), "{sizes:?}: {placement:?}");
        }
    }

    #[test]
    fn a_zoom_about_a_pointer_keeps_the_place_under_it() {
        for about in [Vec2::new(200.0, 150.0), Vec2::new(13.0, 61.5), Vec2::new(399.0, 299.0), Vec2::ZERO] {
            let mut view = View::Fitted;
            let (place, _) = view.placement(&SIZES).place(about);
            // In and out again, over many turns: what each is off by does not add up.
            for by in std::iter::repeat_n(1.07, 40).chain(std::iter::repeat_n(0.95, 40)) {
                let before = view.placement(&SIZES).scale;
                view.zoom(by, about, &SIZES);
                let placement = view.placement(&SIZES);
                assert!((placement.scale / before - by).abs() < 1e-4, "{view:?}");
                assert!(seen(&placement, place).abs_diff_eq(about, a_pixel(&SIZES)), "{about}: {view:?}");
            }
        }
    }

    #[test]
    fn a_place_in_the_window_and_the_sketchs_there_say_the_same_under_any_view() {
        let mut zoomed = View::Fitted;
        zoomed.zoom(3.3, Vec2::new(90.0, 210.0), &SIZES);
        let mut panned = zoomed;
        panned.pan(Vec2::new(-1234.5, 77.0), &SIZES);
        let mut pixels = View::Fitted;
        pixels.show_pixel_for_pixel(&SIZES);
        for view in [View::Fitted, zoomed, panned, pixels] {
            for sizes in [SIZES, in_a_window(1023.0, 401.0)] {
                let placement = view.placement(&sizes);
                for at in [Vec2::ZERO, Vec2::new(17.5, 250.0), sizes.window, Vec2::new(-40.0, 900.0)] {
                    let (place, _) = placement.place(at);
                    assert!(seen(&placement, place).abs_diff_eq(at, 1e-2), "{view:?} at {at}");
                }
            }
        }
    }

    #[test]
    fn a_pan_takes_the_place_under_the_pointer_with_it() {
        let mut view = View::Fitted;
        for from in [Vec2::new(200.0, 150.0), Vec2::new(30.0, 40.0)] {
            let (place, _) = view.placement(&SIZES).place(from);
            let by = Vec2::new(-60.5, 25.0);
            view.pan(by, &SIZES);
            let placement = view.placement(&SIZES);
            assert!(seen(&placement, place).abs_diff_eq(from + by, 2.0 * a_pixel(&SIZES)), "{view:?}");
            view.zoom(1.7, from, &SIZES);
        }
    }

    #[test]
    fn a_zoom_holds_at_its_ends() {
        let about = Vec2::new(50.0, 60.0);
        let far = |mut view: View, by: f32, sizes: &Sizes| {
            for _ in 0..200 {
                view.zoom(by, about, sizes);
            }
            (view, view.placement(sizes).scale)
        };
        // The picture pixel for pixel is half as large as the fitted one here, in
        // a window with room for twice the units.
        assert_eq!(far(View::Fitted, 1.1, &SIZES).1, 32.0);
        assert_eq!(far(View::Fitted, 0.9, &SIZES).1, 1.0);
        // It is larger than the window here, so the whole sketch is the least, and
        // what is fitted stays so.
        let small = in_a_window(100.0, 300.0);
        assert_eq!(far(View::Fitted, 0.9, &small), (View::Fitted, 0.5));
        let (near, most) = far(View::Fitted, 1.1, &small);
        assert_eq!(most, 32.0);
        assert_eq!(far(near, 0.9, &small).1, 0.5);
        // One turn beyond an end goes to it.
        assert_eq!(far(View::Fitted, 1e9, &SIZES).1, 32.0);
        assert_eq!(far(View::Fitted, 0.0, &SIZES).1, 1.0);
    }

    #[test]
    fn zooming_out_comes_to_the_whole_sketch_fitted_from_wherever_it_was() {
        // A window of the sketch's own size, zoomed at one corner and back at the other.
        let sizes = Sizes { picture: SIZES.sketch * 2.0, ..in_a_window(200.0, 100.0) };
        let mut view = View::Fitted;
        view.zoom(6.0, Vec2::splat(5.0), &sizes);
        for _ in 0..40 {
            view.zoom(0.9, Vec2::new(195.0, 95.0), &sizes);
        }
        assert_eq!(view, View::Fitted);
        // One that was only dragged away comes back too.
        view.pan(Vec2::new(150.0, 0.0), &sizes);
        view.zoom(0.9, Vec2::ZERO, &sizes);
        assert_eq!(view, View::Fitted);

        // Where the picture pixel for pixel is smaller, a turn stops at the fitted
        // size on its way there, and what is on show then stays in the window whole.
        view.zoom(6.0, Vec2::splat(5.0), &SIZES);
        view.zoom(0.1, Vec2::new(395.0, 295.0), &SIZES);
        assert_eq!(view, View::Fitted);
        view.zoom(0.1, Vec2::new(395.0, 295.0), &SIZES);
        let placement = view.placement(&SIZES);
        assert_eq!(placement.scale, 1.0);
        let end = seen(&placement, SIZES.sketch);
        assert!(placement.corner.cmpge(Vec2::ZERO).all() && end.cmple(SIZES.window).all(), "{placement:?}");
        // Zooming in from there does not stop at it.
        view.zoom(3.0, Vec2::ZERO, &SIZES);
        assert_eq!(view.placement(&SIZES).scale, 3.0);
    }

    #[test]
    fn a_view_that_a_resized_window_left_beyond_an_end_does_not_jump_to_it() {
        let least = View::Zoomed {
            scale: 0.5,
            middle: Vec2::new(100.0, 50.0),
        };
        for (by, scale) in [(0.9, 0.5), (1.5, 0.75)] {
            let mut view = least;
            view.zoom(by, Vec2::ZERO, &SIZES);
            assert_eq!(view.placement(&SIZES).scale, scale);
        }
    }

    #[test]
    fn a_turn_that_is_no_number_and_a_window_with_no_room_leave_the_view() {
        let nowhere = in_a_window(0.0, 0.0);
        for (by, sizes) in [(f32::NAN, SIZES), (f32::INFINITY, SIZES), (1.1, nowhere)] {
            let mut view = View::Fitted;
            view.zoom(by, Vec2::ZERO, &sizes);
            assert_eq!(view, View::Fitted, "{by}");
        }
        let mut view = View::Fitted;
        view.pan(Vec2::new(10.0, 0.0), &nowhere);
        assert_eq!(view, View::Fitted);
    }

    #[test]
    fn a_picture_shown_pixel_for_pixel_lies_on_the_screens_pixels() {
        for window in [(400.0, 300.0), (400.5, 299.5), (101.0, 1000.5)] {
            let fitted = View::Fitted.placement(&in_a_window(window.0, window.1));
            assert_eq!((fitted.corner * SIZES.scale_factor).fract(), Vec2::ZERO);
            for picture in [SIZES.picture, SIZES.sketch * 3.0] {
                let sizes = Sizes {
                    picture,
                    ..in_a_window(window.0, window.1)
                };
                let mut view = View::Fitted;
                view.zoom(1.3, Vec2::new(77.0, 12.0), &sizes);
                let (_, middle) = view.scale_and_middle(&sizes);
                view.show_pixel_for_pixel(&sizes);
                let placement = view.placement(&sizes);
                let on_screen = sizes.sketch * placement.scale * sizes.scale_factor;
                assert!(on_screen.abs_diff_eq(picture, 1e-3), "{on_screen}");
                assert_eq!((placement.corner * sizes.scale_factor).fract(), Vec2::ZERO);
                assert!(seen(&placement, middle).abs_diff_eq(sizes.window / 2.0, a_pixel(&sizes)));
            }
        }
    }

    #[test]
    fn a_resized_window_keeps_a_fitted_view_fitted_and_a_zoomed_one_on_its_middle() {
        let mut zoomed = View::Fitted;
        zoomed.zoom(4.0, Vec2::new(300.0, 100.0), &SIZES);
        let (scale, middle) = zoomed.scale_and_middle(&SIZES);
        for sizes in [in_a_window(1000.0, 200.0), in_a_window(151.0, 80.0)] {
            let placement = zoomed.placement(&sizes);
            assert_eq!(placement.scale, scale);
            assert!(seen(&placement, middle).abs_diff_eq(sizes.window / 2.0, a_pixel(&sizes)));
            let fitted = View::Fitted.placement(&sizes);
            assert!(seen(&fitted, sizes.sketch / 2.0).abs_diff_eq(sizes.window / 2.0, a_pixel(&sizes)));
        }
    }

    #[test]
    fn a_place_beyond_the_window_shows_nothing_of_a_sketch_that_goes_on_there() {
        let mut view = View::Fitted;
        view.zoom(4.0, SIZES.window / 2.0, &SIZES);
        let placement = view.placement(&SIZES);
        assert!(placement.place(Vec2::new(1.0, 1.0)).1);
        assert_eq!(placement.place(Vec2::new(-1.0, 150.0)), (Vec2::new(74.875, 50.0), false));
        assert!(!View::Fitted.placement(&SIZES).place(Vec2::new(200.0, 40.0)).1);
    }
}
