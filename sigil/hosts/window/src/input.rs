//! The pointer, its buttons, the wheel and the keys, told the sketch as a
//! browser would tell them, one thing after another in the order it happened.
//!
//! What is done to the view, with a key held for it, is the window's own and
//! is not told. It changes the view there and then, so that what comes after
//! it is told by the view it was made in.

use bevy::input::ButtonState;
use bevy::input::gestures::PinchGesture;
use bevy::input::keyboard::{Key, KeyboardInput};
use bevy::input::mouse::{MouseButtonInput, MouseScrollPixelsPerLine, MouseScrollUnit, MouseWheel};
use bevy::prelude::*;
use bevy::window::{PrimaryWindow, WindowEvent};

use crate::link::Input;
use crate::view::{Placement, Sizes, View};
use crate::{Shown, Sketch};

/// The key that is held for the wheel, a drag and the numbers to be the view's,
/// under the name the sketch knows it by: the one a browser zooms by.
const VIEW_KEY: &str = if cfg!(target_os = "macos") { "Meta" } else { "Control" };

/// How much larger one pixel of the wheel makes the sketch, as a power of e. A
/// notch of a hundred makes it a fifth larger.
const ZOOM_OF_A_PIXEL: f32 = 0.002;

/// The number a browser's `MouseEvent.button` gives a button, which is the
/// one a sketch reads it by.
fn button_number(button: MouseButton) -> u16 {
    match button {
        MouseButton::Left => 0,
        MouseButton::Middle => 1,
        MouseButton::Right => 2,
        MouseButton::Back => 3,
        MouseButton::Forward => 4,
        MouseButton::Other(number) => number,
    }
}

/// How far a line of the wheel goes, in pixels: what browsers take a notch of
/// one for on a Mac, and what they and the renderer do elsewhere.
pub(crate) fn line() -> MouseScrollPixelsPerLine {
    let mut line = MouseScrollPixelsPerLine::default();
    if cfg!(target_os = "macos") {
        *line = 40.0;
    }
    line
}

/// A turn of the wheel as a browser's `WheelEvent` states it, in pixels of
/// a window `scale_factor` of the screen's to one of its own. The system
/// counts the other way: more than 0 is up there, and to the left.
fn turned(turn: &MouseWheel, line: MouseScrollPixelsPerLine, scale_factor: f32) -> Vec2 {
    let turned = Vec2::new(turn.x, turn.y);
    let pixels = match turn.unit {
        MouseScrollUnit::Line => turned * line,
        MouseScrollUnit::Pixel => turned / scale_factor,
    };
    Vec2::ZERO - pixels
}

/// The name a browser's `KeyboardEvent.key` gives a key, which is the
/// name a sketch reads keys by; `None` for a key with no such name.
fn key_name(key: &Key) -> Option<String> {
    match key {
        Key::Character(text) => Some(text.to_string()),
        Key::Space => Some(" ".into()),
        Key::Unidentified(_) | Key::Dead(_) => None,
        // The command key, and the one with a window on it.
        Key::Super => Some("Meta".into()),
        // Every other key is named here as the browser names it.
        named => Some(format!("{named:?}")),
    }
}

/// What the sketch was told of the pointer and the keys so far, by which the
/// next of either is told.
#[derive(Debug, Default)]
pub(crate) struct Told {
    /// Where in the window the pointer was last known to be.
    pointer: Option<Vec2>,
    /// Whether it went out of the window since.
    left: bool,
    /// Whether the main button is down to drag the view, until it comes up.
    panning: bool,
    /// The keys that are down, each by what it was named as it went down.
    keys: Vec<(KeyCode, String)>,
}

impl Told {
    /// Whether the key is held that makes input the view's.
    fn holds_the_view(&self) -> bool {
        self.keys.iter().any(|(_, key)| key == VIEW_KEY)
    }

    /// Whether a button is the view's: the main one, that goes down while the
    /// key is held, and then comes up whatever is held.
    fn drags(&mut self, button: &MouseButtonInput) -> bool {
        if button.button != MouseButton::Left {
            return false;
        }
        match button.state {
            ButtonState::Pressed => {
                self.panning = self.holds_the_view();
                self.panning
            }
            ButtonState::Released => std::mem::take(&mut self.panning),
        }
    }

    fn pointer(&self, frame: &Placement, pressed: Option<bool>, button: u16) -> Option<Input> {
        let (at, inside) = frame.place(self.pointer?);
        Some(Input::Pointer {
            x: at.x,
            y: at.y,
            pressed,
            inside: inside && !self.left,
            button,
        })
    }

    /// A button that went down or came up.
    ///
    /// The system gives no place for a pointer that is beyond the window, as
    /// one that lets go of a drag may be. Such a button is told where the
    /// pointer was last known to be, and as beside the sketch, so that no
    /// release is ever missing; and not at all where that was never known,
    /// since the sketch then knows of no press either.
    fn button(&self, frame: &Placement, button: &MouseButtonInput) -> Option<Input> {
        self.pointer(frame, Some(button.state == ButtonState::Pressed), button_number(button.button))
    }

    /// A key that went down or came up, or one of the window's own chords.
    ///
    /// A key comes up by the name it went down by, which another key may have
    /// changed since, and whatever is held by then: only what goes down
    /// while Ctrl is held can be a chord.
    fn key(&mut self, input: &KeyboardInput) -> Option<Input> {
        if input.repeat {
            return None;
        }
        if input.state == ButtonState::Released {
            let place = self.keys.iter().position(|(code, _)| *code == input.key_code)?;
            let (_, key) = self.keys.remove(place);
            return Some(Input::Key { key, pressed: false });
        }
        if self.keys.iter().any(|(_, key)| key == "Control") {
            match input.key_code {
                KeyCode::KeyR => return Some(Input::Command { name: "restart" }),
                KeyCode::Space => return Some(Input::Command { name: "toggle" }),
                _ => {}
            }
        }
        let key = key_name(&input.logical_key)?;
        self.keys.push((input.key_code, key.clone()));
        Some(Input::Key { key, pressed: true })
    }

    /// Every key that is down, let go: the window has no more say of them
    /// once another program has the keyboard.
    fn let_go(&mut self) -> impl Iterator<Item = Input> {
        self.keys.drain(..).map(|(_, key)| Input::Key { key, pressed: false })
    }
}

/// Tells the sketch what happened since the last frame, from the one stream
/// the window's events are all in. Until the sketch has said how large it is
/// the pointer is followed and nothing told of it.
pub(crate) fn input(
    sketch: Res<Sketch>,
    shown: Res<Shown>,
    mut view: ResMut<View>,
    window: Single<&Window, With<PrimaryWindow>>,
    line: Res<MouseScrollPixelsPerLine>,
    mut told: Local<Told>,
    mut events: MessageReader<WindowEvent>,
) {
    let link = sketch.link.lock().expect("the link's lock holds");
    let sizes = shown.sizes(&window);
    for event in events.read() {
        tell(&mut told, &mut view, event, sizes.as_ref(), *line, &mut |input| link.send(input));
    }
}

fn tell(
    told: &mut Told,
    view: &mut View,
    event: &WindowEvent,
    sizes: Option<&Sizes>,
    line: MouseScrollPixelsPerLine,
    send: &mut dyn FnMut(Input),
) {
    // Where the view is changed about: the pointer, or the window's middle for one never seen.
    let about = |told: &Told, sizes: &Sizes| told.pointer.unwrap_or(sizes.window / 2.0);
    let input = match event {
        WindowEvent::CursorMoved(moved) => {
            let from = told.pointer.replace(moved.position);
            told.left = false;
            if told.panning {
                if let (Some(from), Some(sizes)) = (from, sizes)
                    && from != moved.position
                {
                    view.pan(moved.position - from, sizes);
                }
                return;
            }
            sizes.and_then(|sizes| told.pointer(&view.placement(sizes), None, 0))
        }
        WindowEvent::CursorLeft(_) => {
            told.left = true;
            sizes.and_then(|sizes| told.pointer(&view.placement(sizes), None, 0))
        }
        WindowEvent::MouseButtonInput(button) => {
            if told.drags(button) {
                return;
            }
            sizes.and_then(|sizes| told.button(&view.placement(sizes), button))
        }
        WindowEvent::MouseWheel(turn) => sizes.and_then(|sizes| {
            let turned = turned(turn, line, sizes.scale_factor);
            if told.holds_the_view() {
                view.zoom((-turned.y * ZOOM_OF_A_PIXEL).exp(), about(told, sizes), sizes);
                return None;
            }
            Some(Input::Wheel {
                delta_x: turned.x,
                delta_y: turned.y,
            })
        }),
        WindowEvent::PinchGesture(PinchGesture(by)) => {
            // `by` is what part of its size the sketch grows by. As a power of e it is
            // the same for so small a part, and never turns the sketch over.
            if let Some(sizes) = sizes {
                view.zoom(by.exp(), about(told, sizes), sizes);
            }
            return;
        }
        WindowEvent::KeyboardInput(KeyboardInput {
            key_code: key_code @ (KeyCode::Digit0 | KeyCode::Numpad0 | KeyCode::Digit1 | KeyCode::Numpad1),
            state: ButtonState::Pressed,
            repeat: false,
            ..
        }) if told.holds_the_view() => sizes.and_then(|sizes| {
            let before = *view;
            match key_code {
                KeyCode::Digit0 | KeyCode::Numpad0 => *view = View::Fitted,
                _ => view.show_pixel_for_pixel(sizes),
            }
            // The key is not told, but a pointer that stood still is over another
            // place of the sketch now, which is.
            if *view == before || told.panning {
                return None;
            }
            told.pointer(&view.placement(sizes), None, 0)
        }),
        WindowEvent::KeyboardInput(input) => told.key(input),
        WindowEvent::KeyboardFocusLost(_) => return told.let_go().for_each(send),
        _ => None,
    };
    if let Some(input) = input {
        send(input);
    }
}

#[cfg(test)]
mod tests {
    use bevy::input::keyboard::KeyboardFocusLost;
    use bevy::input::touch::TouchPhase;
    use bevy::window::{CursorLeft, CursorMoved};

    use super::*;

    /// A sketch of 200 by 100 units in a window that shows it twice as large, with
    /// 50 pixels above it.
    const SIZES: Sizes = Sizes {
        window: Vec2::new(400.0, 300.0),
        scale_factor: 2.0,
        sketch: Vec2::new(200.0, 100.0),
        picture: Vec2::new(400.0, 200.0),
    };

    /// What that sketch is told of events, and the view they leave.
    fn told_and_seen(events: impl IntoIterator<Item = WindowEvent>) -> (Vec<Input>, View) {
        let (mut told, mut view, mut inputs) = (Told::default(), View::Fitted, Vec::new());
        for event in events {
            tell(&mut told, &mut view, &event, Some(&SIZES), line(), &mut |input| inputs.push(input));
        }
        (inputs, view)
    }

    fn told(events: impl IntoIterator<Item = WindowEvent>) -> Vec<Input> {
        told_and_seen(events).0
    }

    /// The key that is held for the view, going down or coming up.
    fn view_key(state: ButtonState) -> WindowEvent {
        match VIEW_KEY {
            "Meta" => key(KeyCode::SuperLeft, Key::Super, state),
            _ => key(KeyCode::ControlLeft, Key::Control, state),
        }
    }

    fn digit(key_code: KeyCode, name: &str, state: ButtonState) -> WindowEvent {
        key(key_code, Key::Character(name.into()), state)
    }

    fn moved(x: f32, y: f32) -> WindowEvent {
        CursorMoved { window: Entity::PLACEHOLDER, position: Vec2::new(x, y), delta: None }.into()
    }

    fn button(button: MouseButton, state: ButtonState) -> WindowEvent {
        MouseButtonInput { button, state, window: Entity::PLACEHOLDER }.into()
    }

    fn turn(unit: MouseScrollUnit, x: f32, y: f32) -> MouseWheel {
        MouseWheel { unit, x, y, window: Entity::PLACEHOLDER, phase: TouchPhase::Moved }
    }

    fn key(key_code: KeyCode, logical_key: Key, state: ButtonState) -> WindowEvent {
        KeyboardInput { key_code, logical_key, state, text: None, repeat: false, window: Entity::PLACEHOLDER }.into()
    }

    fn at(x: f32, y: f32, pressed: Option<bool>, inside: bool, button: u16) -> Input {
        Input::Pointer { x, y, pressed, inside, button }
    }

    fn said(key: &str, pressed: bool) -> Input {
        Input::Key { key: key.into(), pressed }
    }

    #[test]
    fn keys_are_named_as_a_browser_names_them() {
        assert_eq!(key_name(&Key::Character("a".into())).as_deref(), Some("a"));
        assert_eq!(key_name(&Key::Space).as_deref(), Some(" "));
        assert_eq!(key_name(&Key::ArrowLeft).as_deref(), Some("ArrowLeft"));
        assert_eq!(key_name(&Key::Enter).as_deref(), Some("Enter"));
        assert_eq!(key_name(&Key::Dead(None)), None);
        assert_eq!(key_name(&Key::Super).as_deref(), Some("Meta"));
        assert_eq!(key_name(&Key::Shift).as_deref(), Some("Shift"));
    }

    #[test]
    fn a_move_a_press_and_a_move_are_told_in_the_order_they_came_each_where_it_was() {
        use ButtonState::{Pressed, Released};
        let events = [
            moved(20.0, 70.0),
            button(MouseButton::Left, Pressed),
            moved(40.0, 90.0),
            turn(MouseScrollUnit::Pixel, 0.0, -30.0).into(),
            button(MouseButton::Right, Pressed),
            button(MouseButton::Left, Released),
            moved(60.0, 20.0),
        ];
        assert_eq!(
            told(events),
            [
                at(10.0, 10.0, None, true, 0),
                at(10.0, 10.0, Some(true), true, 0),
                at(20.0, 20.0, None, true, 0),
                Input::Wheel { delta_x: 0.0, delta_y: 15.0 },
                at(20.0, 20.0, Some(true), true, 2),
                at(20.0, 20.0, Some(false), true, 0),
                at(30.0, -15.0, None, false, 0),
            ]
        );
    }

    #[test]
    fn a_release_beyond_the_window_is_told_where_the_pointer_was_last_known_to_be() {
        let release = || button(MouseButton::Left, ButtonState::Released);
        let left = || CursorLeft { window: Entity::PLACEHOLDER }.into();
        assert_eq!(told([moved(20.0, 70.0), release()])[1], at(10.0, 10.0, Some(false), true, 0));
        let beyond = told([moved(20.0, 70.0), left(), release()]);
        assert_eq!(beyond[1..], [at(10.0, 10.0, None, false, 0), at(10.0, 10.0, Some(false), false, 0)]);
        assert_eq!(told([left(), release()]), []);
    }

    #[test]
    fn a_sketch_that_has_not_said_how_large_it_is_is_told_where_the_pointer_is_once_it_has() {
        let (mut known, mut view, mut inputs) = (Told::default(), View::Fitted, Vec::new());
        let press = button(MouseButton::Left, ButtonState::Pressed);
        for (event, sizes) in [(moved(14.0, 66.0), None), (press.clone(), None), (press, Some(&SIZES))] {
            tell(&mut known, &mut view, &event, sizes, line(), &mut |input| inputs.push(input));
        }
        assert_eq!(inputs, [at(7.0, 8.0, Some(true), true, 0)]);
    }

    #[test]
    fn every_key_that_is_down_is_let_go_when_the_window_loses_the_keyboard_and_once() {
        use ButtonState::{Pressed, Released};
        let events = [
            key(KeyCode::ShiftLeft, Key::Shift, Pressed),
            key(KeyCode::KeyA, Key::Character("A".into()), Pressed),
            KeyboardFocusLost.into(),
            // The renderer tells of each by itself besides.
            key(KeyCode::ShiftLeft, Key::Shift, Released),
            key(KeyCode::KeyA, Key::Character("a".into()), Released),
        ];
        assert_eq!(told(events), [said("Shift", true), said("A", true), said("Shift", false), said("A", false)]);
    }

    #[test]
    fn a_key_comes_up_by_the_name_it_went_down_by_and_whatever_is_held_by_then() {
        use ButtonState::{Pressed, Released};
        let events = [
            key(KeyCode::KeyR, Key::Character("r".into()), Pressed),
            key(KeyCode::ControlLeft, Key::Control, Pressed),
            key(KeyCode::KeyR, Key::Character("R".into()), Released),
            key(KeyCode::KeyR, Key::Character("r".into()), Pressed),
            key(KeyCode::KeyR, Key::Character("r".into()), Released),
            key(KeyCode::ControlLeft, Key::Control, Released),
        ];
        assert_eq!(
            told(events),
            [
                said("r", true),
                said("Control", true),
                said("r", false),
                Input::Command { name: "restart" },
                said("Control", false),
            ]
        );
    }

    #[test]
    fn buttons_and_the_wheel_are_told_as_a_browser_tells_them() {
        assert_eq!(button_number(MouseButton::Left), 0);
        assert_eq!(button_number(MouseButton::Right), 2);
        let turned = turned(&turn(MouseScrollUnit::Line, 1.0, -1.0), line(), 2.0);
        assert!(turned.x < 0.0 && turned.y == -turned.x);
    }

    #[test]
    fn the_wheel_is_the_sketchs_and_with_the_key_held_the_views() {
        use ButtonState::{Pressed, Released};
        let wheel = || turn(MouseScrollUnit::Pixel, 0.0, 200.0).into();
        let told_of = Input::Wheel { delta_x: 0.0, delta_y: -100.0 };
        let (inputs, view) = told_and_seen([moved(100.0, 90.0), wheel()]);
        assert_eq!((&inputs[1..], view), (&[told_of.clone()][..], View::Fitted));

        let (inputs, view) = told_and_seen([moved(100.0, 90.0), view_key(Pressed), wheel(), view_key(Released), wheel()]);
        // The key itself is told as ever, since the sketch may hold it for something too.
        assert_eq!(inputs[1..], [said(VIEW_KEY, true), said(VIEW_KEY, false), told_of]);
        let placement = view.placement(&SIZES);
        assert!((placement.scale - 2.0 * 0.2_f32.exp()).abs() < 1e-5, "{placement:?}");
        assert!(placement.place(Vec2::new(100.0, 90.0)).0.abs_diff_eq(Vec2::new(50.0, 20.0), 0.2));
        // Down is smaller.
        let (_, view) = told_and_seen([view_key(Pressed), turn(MouseScrollUnit::Line, 0.0, -1.0).into()]);
        assert!(view.placement(&SIZES).scale < 2.0);
    }

    #[test]
    fn a_pinch_is_the_views_with_the_key_or_without_it() {
        let place = |view: View| view.placement(&SIZES).place(Vec2::new(300.0, 200.0)).0;
        let (inputs, view) = told_and_seen([moved(300.0, 200.0), PinchGesture(0.1).into()]);
        assert_eq!(inputs.len(), 1);
        assert!(view.placement(&SIZES).scale > 2.0);
        assert!(place(view).abs_diff_eq(place(View::Fitted), 0.2));
        let (inputs, view) = told_and_seen([view_key(ButtonState::Pressed), PinchGesture(-0.1).into()]);
        assert_eq!(inputs, [said(VIEW_KEY, true)]);
        assert!(view.placement(&SIZES).scale < 2.0);
    }

    #[test]
    fn a_drag_with_the_key_held_moves_the_view_until_the_button_comes_up() {
        use ButtonState::{Pressed, Released};
        let events = [
            moved(100.0, 90.0),
            view_key(Pressed),
            button(MouseButton::Left, Pressed),
            moved(130.0, 100.0),
            // The key may come up first: the drag goes on, and its end is not told.
            view_key(Released),
            moved(160.0, 140.0),
            button(MouseButton::Left, Released),
            moved(162.0, 140.0),
            button(MouseButton::Left, Pressed),
        ];
        let (inputs, view) = told_and_seen(events);
        assert_eq!(
            inputs,
            [
                at(50.0, 20.0, None, true, 0),
                said(VIEW_KEY, true),
                said(VIEW_KEY, false),
                // What was under the pointer has come with it.
                at(51.0, 20.0, None, true, 0),
                at(51.0, 20.0, Some(true), true, 0),
            ]
        );
        assert_eq!(view.placement(&SIZES).corner, Vec2::new(60.0, 100.0));
    }

    #[test]
    fn a_drag_of_the_sketchs_own_stays_the_sketchs_when_the_key_goes_down_in_it() {
        use ButtonState::{Pressed, Released};
        let events = [
            moved(100.0, 90.0),
            button(MouseButton::Left, Pressed),
            view_key(Pressed),
            moved(120.0, 90.0),
            button(MouseButton::Left, Released),
            // No other button is the view's.
            button(MouseButton::Right, Pressed),
        ];
        let (inputs, view) = told_and_seen(events);
        assert_eq!(view, View::Fitted);
        assert_eq!(
            inputs[3..],
            [
                at(60.0, 20.0, None, true, 0),
                at(60.0, 20.0, Some(false), true, 0),
                at(60.0, 20.0, Some(true), true, 2),
            ]
        );
    }

    #[test]
    fn nought_fits_and_one_shows_the_picture_pixel_for_pixel_with_the_key_held() {
        use ButtonState::{Pressed, Released};
        let zoomed = || [moved(100.0, 90.0), view_key(Pressed), turn(MouseScrollUnit::Pixel, 0.0, 200.0).into()];
        for nought in [KeyCode::Digit0, KeyCode::Numpad0] {
            let press = [digit(nought, "0", Pressed), digit(nought, "0", Released)];
            let (inputs, view) = told_and_seen(zoomed().into_iter().chain(press));
            assert_eq!(view, View::Fitted);
            // The zoom was about the pointer, so the same place is under it again.
            assert_eq!(inputs[2..], [at(50.0, 20.0, None, true, 0)]);
        }
        for one in [KeyCode::Digit1, KeyCode::Numpad1] {
            let press = [digit(one, "1", Pressed), digit(one, "1", Released)];
            let (inputs, view) = told_and_seen([moved(100.0, 90.0), view_key(Pressed)].into_iter().chain(press));
            assert_eq!(view.placement(&SIZES).scale, 1.0);
            // The middle of the sketch stays at the window's.
            assert_eq!(inputs[2..], [at(0.0, -10.0, None, false, 0)]);
        }
        // Without the key they are the sketch's, and the view stands.
        let (inputs, view) = told_and_seen([digit(KeyCode::Digit1, "1", Pressed), digit(KeyCode::Digit0, "0", Pressed)]);
        assert_eq!((inputs, view), (vec![said("1", true), said("0", true)], View::Fitted));
    }
}
