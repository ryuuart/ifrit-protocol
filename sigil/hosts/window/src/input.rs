//! The pointer, its buttons, the wheel and the keys, told the sketch as a
//! browser would tell them, one thing after another in the order it happened.

use bevy::input::ButtonState;
use bevy::input::keyboard::{Key, KeyboardInput};
use bevy::input::mouse::{MouseButtonInput, MouseScrollPixelsPerLine, MouseScrollUnit, MouseWheel};
use bevy::prelude::*;
use bevy::window::{PrimaryWindow, WindowEvent};

use crate::link::Input;
use crate::{Shown, Sketch, placement};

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
fn wheel_input(turn: &MouseWheel, line: MouseScrollPixelsPerLine, scale_factor: f32) -> Input {
    let turned = Vec2::new(turn.x, turn.y);
    let pixels = match turn.unit {
        MouseScrollUnit::Line => turned * line,
        MouseScrollUnit::Pixel => turned / scale_factor,
    };
    Input::Wheel {
        delta_x: 0.0 - pixels.x,
        delta_y: 0.0 - pixels.y,
    }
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

/// Where the frame is in the window, and how large in the sketch's units.
struct Fitted {
    scale: f32,
    corner: Vec2,
    size: Vec2,
}

impl Fitted {
    /// A place in the window in the sketch's units, and whether it is over
    /// the sketch.
    fn place(&self, at: Vec2) -> (Vec2, bool) {
        let at = (at - self.corner) / self.scale;
        (at, at.x >= 0.0 && at.y >= 0.0 && at.x <= self.size.x && at.y <= self.size.y)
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
    /// The keys that are down, each by what it was named as it went down.
    keys: Vec<(KeyCode, String)>,
}

impl Told {
    fn pointer(&self, frame: &Fitted, pressed: Option<bool>, button: u16) -> Option<Input> {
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
    fn button(&self, frame: &Fitted, button: &MouseButtonInput) -> Option<Input> {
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
    window: Single<&Window, With<PrimaryWindow>>,
    line: Res<MouseScrollPixelsPerLine>,
    mut told: Local<Told>,
    mut events: MessageReader<WindowEvent>,
) {
    let link = sketch.link.lock().expect("the link's lock holds");
    let frame = shown.status.as_ref().map(|status| {
        let size = Vec2::new(status.width, status.height);
        let (scale, corner) = placement(window.size(), size);
        Fitted { scale, corner, size }
    });
    for event in events.read() {
        tell(&mut told, event, frame.as_ref(), *line, window.scale_factor(), &mut |input| link.send(input));
    }
}

fn tell(
    told: &mut Told,
    event: &WindowEvent,
    frame: Option<&Fitted>,
    line: MouseScrollPixelsPerLine,
    scale_factor: f32,
    send: &mut dyn FnMut(Input),
) {
    let input = match event {
        WindowEvent::CursorMoved(moved) => {
            told.pointer = Some(moved.position);
            told.left = false;
            frame.and_then(|frame| told.pointer(frame, None, 0))
        }
        WindowEvent::CursorLeft(_) => {
            told.left = true;
            frame.and_then(|frame| told.pointer(frame, None, 0))
        }
        WindowEvent::MouseButtonInput(button) => frame.and_then(|frame| told.button(frame, button)),
        WindowEvent::MouseWheel(turn) => frame.map(|_| wheel_input(turn, line, scale_factor)),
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

    /// What a sketch of 200 by 100 units, shown twice as large with 50 pixels
    /// above it, is told of events.
    fn told(events: impl IntoIterator<Item = WindowEvent>) -> Vec<Input> {
        let frame = Fitted { scale: 2.0, corner: Vec2::new(0.0, 50.0), size: Vec2::new(200.0, 100.0) };
        let (mut told, mut inputs) = (Told::default(), Vec::new());
        for event in events {
            tell(&mut told, &event, Some(&frame), line(), 2.0, &mut |input| inputs.push(input));
        }
        inputs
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
        let (mut known, mut inputs) = (Told::default(), Vec::new());
        let frame = Fitted { scale: 1.0, corner: Vec2::ZERO, size: Vec2::splat(100.0) };
        let press = button(MouseButton::Left, ButtonState::Pressed);
        for (event, frame) in [(moved(7.0, 8.0), None), (press.clone(), None), (press, Some(&frame))] {
            tell(&mut known, &event, frame, line(), 1.0, &mut |input| inputs.push(input));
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
        let Input::Wheel { delta_x, delta_y } = wheel_input(&turn(MouseScrollUnit::Line, 1.0, -1.0), line(), 2.0) else {
            panic!("a turn of the wheel is told as one");
        };
        assert!(delta_x < 0.0 && delta_y == -delta_x);
    }
}
