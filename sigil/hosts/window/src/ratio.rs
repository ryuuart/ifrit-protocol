//! How large the sketch is shown, told to it so that it makes its frames with
//! the pixels they are shown with and no more.
//!
//! What is told is how many of the screen's pixels a unit of the sketch takes.
//! A turn of the wheel and a drag of the window's edge pass through many such
//! sizes, and each would have a frame made for it alone, so a size is told once
//! it has stood a moment; and at once where the picture on show is so far from
//! it that it is seen to be blurred, or costs many times what is seen of it.
//!
//! Bevy's run conditions for a delay, such as `once_after_delay`, count from
//! when the app started and cannot be begun again as the view changes, so its
//! [`Timer`] is wound here.

use std::time::Duration;

use bevy::prelude::*;
use bevy::time::Real;
use bevy::window::PrimaryWindow;

use crate::link::Input;
use crate::view::View;
use crate::{Shown, Sketch};

/// How long the sketch is shown at one size before it is told of it.
const STANDS: Duration = Duration::from_millis(200);

/// How many times finer or coarser than it is shown the picture may be before
/// the sketch is told at once.
const FAR: f32 = 2.0;

/// What the sketch was told of the size it is shown at, and what it may be told
/// next. Each size is in the screen's pixels to a unit.
#[derive(Debug)]
pub(crate) struct Told {
    last: Option<f32>,
    /// The size it is shown at now, and how long it has been.
    seen: f32,
    stood: Timer,
}

impl Default for Told {
    fn default() -> Self {
        Self {
            last: None,
            seen: 0.0,
            stood: Timer::new(STANDS, TimerMode::Once),
        }
    }
}

impl Told {
    /// What to tell a sketch that is `shown` so large after another turn of
    /// `passed`, where there is anything to. `made` is what the picture on show
    /// was made for.
    fn next(&mut self, shown: f32, made: Option<f32>, passed: Duration) -> Option<f32> {
        // A window that is put away has no size.
        if !(shown.is_finite() && shown > 0.0) {
            return None;
        }
        if shown == self.seen {
            self.stood.tick(passed);
        } else {
            self.seen = shown;
            self.stood.reset();
        }
        let far = |from: f32| shown > from * FAR || shown * FAR < from;
        // What was told last is on its way, so nothing is told at once that is near to that.
        let at_once = made.is_some_and(far) && self.last.is_none_or(far);
        if self.last == Some(shown) || !(at_once || self.stood.is_finished()) {
            return None;
        }
        self.last = Some(shown);
        self.last
    }
}

/// Tells the sketch how large the view shows it, when there is something to
/// tell. One that does not answer is told again once it does, since it may have
/// been started anew.
pub(crate) fn tell(
    sketch: Res<Sketch>,
    shown: Res<Shown>,
    view: Res<View>,
    time: Res<Time<Real>>,
    window: Single<&Window, With<PrimaryWindow>>,
    mut told: Local<Told>,
) {
    let link = sketch.link.lock().expect("the link's lock holds");
    if link.broke_off() {
        *told = Told::default();
    }
    if link.lost().is_some() {
        return;
    }
    let Some(sizes) = shown.sizes(&window) else { return };
    // Past its finest the picture is enlarged, whatever the sketch is told.
    let ratio = (view.placement(&sizes).scale * sizes.scale_factor).min(sizes.picture.x / sizes.sketch.x);
    let made = shown.pixels.map(|pixels| pixels.x as f32 / sizes.sketch.x);
    if let Some(pixel_ratio) = told.next(ratio, made, time.delta()) {
        link.send(Input::View { pixel_ratio });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TURN: Duration = Duration::from_millis(16);

    #[test]
    fn a_size_is_told_once_it_has_stood_a_moment_and_once() {
        let mut told = Told::default();
        let mut heard: Vec<f32> = Vec::new();
        // A run of turns of the wheel, each before the last has stood, and then rest.
        for turn in 0..40 {
            heard.extend(told.next(1.0 + 0.02 * turn as f32, Some(1.0), TURN));
        }
        assert!(heard.is_empty(), "{heard:?}");
        for _ in 0..11 {
            assert_eq!(told.next(1.8, Some(1.0), TURN), None);
        }
        for _ in 0..40 {
            heard.extend(told.next(1.8, Some(1.0), TURN));
        }
        assert_eq!(heard, [1.8]);
    }

    #[test]
    fn a_size_far_from_that_of_the_picture_is_told_at_once_and_again_only_as_far_from_what_was_told() {
        let mut told = Told::default();
        assert_eq!(told.next(1.0, Some(2.0), TURN), None);
        assert_eq!(told.next(0.99, Some(2.0), TURN), Some(0.99));
        // The picture is still the one before, and the wheel goes on.
        for shown in [0.9, 0.8, 0.7, 0.6, 0.5] {
            assert_eq!(told.next(shown, Some(2.0), TURN), None, "{shown}");
        }
        assert_eq!(told.next(0.49, Some(2.0), TURN), Some(0.49));
        // Up again, with a picture that came for the first of the two.
        assert_eq!(told.next(1.5, Some(0.99), TURN), None);
        assert_eq!(told.next(2.1, Some(0.99), TURN), Some(2.1));
    }

    #[test]
    fn a_window_of_no_size_tells_nothing_and_keeps_what_was_told() {
        let mut told = Told::default();
        assert_eq!(told.next(0.5, Some(2.0), TURN), Some(0.5));
        for shown in [0.0, f32::NAN, f32::INFINITY] {
            assert_eq!(told.next(shown, Some(0.5), STANDS), None);
        }
        assert_eq!(told.next(0.5, Some(0.5), STANDS), None);
    }
}
