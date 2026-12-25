//! The pointer, its buttons, the wheel and the keys, told the sketch as a
//! browser would tell them.

use bevy::input::ButtonState;
use bevy::input::keyboard::{Key, KeyboardInput};
use bevy::input::mouse::{MouseButtonInput, MouseScrollUnit, MouseWheel};
use bevy::prelude::*;
use bevy::window::{CursorLeft, CursorMoved, PrimaryWindow};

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

/// A turn of the wheel as a browser's `WheelEvent` states it, in pixels of
/// a window `scale_factor` of the screen's to one of its own. The system
/// counts the other way: more than 0 is up there, and to the left.
fn wheel_input(turn: &MouseWheel, scale_factor: f32) -> Input {
    // What browsers take one line for: a notch of a wheel on a Mac, and one elsewhere.
    let line = if cfg!(target_os = "macos") { 40.0 } else { 100.0 };
    let pixels = match turn.unit {
        MouseScrollUnit::Line => line,
        MouseScrollUnit::Pixel => 1.0 / scale_factor,
    };
    Input::Wheel {
        delta_x: 0.0 - turn.x * pixels,
        delta_y: 0.0 - turn.y * pixels,
    }
}

/// A button that went down or came up, as the sketch is told it. `at` is
/// where the pointer is, and whether that is over the sketch.
///
/// The system gives no place for a pointer that is beyond the window, as
/// one that lets go of a drag may be. Such a button is told where the
/// pointer was `last` known to be, and as beside the sketch, so that no
/// release is ever missing; and not at all where that was never known,
/// since the sketch then knows of no press either.
fn button_input(button: &MouseButtonInput, at: Option<(Vec2, bool)>, last: Option<Vec2>) -> Option<Input> {
    let (at, inside) = at.or_else(|| last.map(|last| (last, false)))?;
    Some(Input::Pointer {
        x: at.x,
        y: at.y,
        pressed: Some(button.state == ButtonState::Pressed),
        inside,
        button: button_number(button.button),
    })
}

pub(crate) fn pointer(
    sketch: Res<Sketch>,
    mut shown: ResMut<Shown>,
    window: Single<&Window, With<PrimaryWindow>>,
    mut moved: MessageReader<CursorMoved>,
    mut left: MessageReader<CursorLeft>,
    mut buttons: MessageReader<MouseButtonInput>,
    mut wheel: MessageReader<MouseWheel>,
) {
    let Some(size) = shown.status.as_ref().map(|status| Vec2::new(status.width, status.height)) else {
        return;
    };
    let (scale, corner) = placement(window.size(), size);
    let place = |position: Vec2| (position - corner) / scale;
    let inside = |at: Vec2| at.x >= 0.0 && at.y >= 0.0 && at.x <= size.x && at.y <= size.y;
    let link = sketch.link.lock().expect("the link's lock holds");
    let mut last = window.cursor_position().map(place);
    for motion in moved.read() {
        let at = place(motion.position);
        last = Some(at);
        link.send(Input::Pointer {
            x: at.x,
            y: at.y,
            pressed: None,
            inside: inside(at),
            button: 0,
        });
    }
    for button in buttons.read() {
        if let Some(told) = button_input(button, last.map(|at| (at, inside(at))), shown.pointer) {
            link.send(told);
        }
    }
    for turn in wheel.read() {
        link.send(wheel_input(turn, window.scale_factor()));
    }
    if left.read().last().is_some() {
        let at = last.or(shown.pointer).unwrap_or(Vec2::NEG_ONE);
        link.send(Input::Pointer {
            x: at.x,
            y: at.y,
            pressed: None,
            inside: false,
            button: 0,
        });
    }
    if last.is_some() {
        shown.pointer = last;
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

pub(crate) fn keys(sketch: Res<Sketch>, held: Res<ButtonInput<KeyCode>>, mut pressed: MessageReader<KeyboardInput>) {
    let link = sketch.link.lock().expect("the link's lock holds");
    let control = held.any_pressed([KeyCode::ControlLeft, KeyCode::ControlRight]);
    for input in pressed.read() {
        if input.repeat {
            continue;
        }
        let down = input.state == ButtonState::Pressed;
        if control && matches!(input.key_code, KeyCode::KeyR | KeyCode::Space) {
            if down {
                let name = if input.key_code == KeyCode::KeyR { "restart" } else { "toggle" };
                link.send(Input::Command { name });
            }
            continue;
        }
        if let Some(key) = key_name(&input.logical_key) {
            link.send(Input::Key { key, pressed: down });
        }
    }
}

#[cfg(test)]
mod tests {
    use bevy::input::touch::TouchPhase;

    use super::*;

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
    fn a_release_beyond_the_window_is_told_where_the_pointer_was_last_known_to_be() {
        let release = MouseButtonInput {
            button: MouseButton::Left,
            state: ButtonState::Released,
            window: Entity::PLACEHOLDER,
        };
        let told = |x, y, inside| {
            Some(Input::Pointer {
                x,
                y,
                pressed: Some(false),
                inside,
                button: 0,
            })
        };
        let last = Some(Vec2::new(420.0, 70.0));
        assert_eq!(button_input(&release, None, last), told(420.0, 70.0, false));
        assert_eq!(button_input(&release, Some((Vec2::new(3.0, 4.0), true)), last), told(3.0, 4.0, true));
        assert_eq!(button_input(&release, None, None), None);
    }

    #[test]
    fn buttons_and_the_wheel_are_told_as_a_browser_tells_them() {
        assert_eq!(button_number(MouseButton::Left), 0);
        assert_eq!(button_number(MouseButton::Right), 2);
        let turn = |unit, x, y| MouseWheel {
            unit,
            x,
            y,
            window: Entity::PLACEHOLDER,
            phase: TouchPhase::Moved,
        };
        let down = wheel_input(&turn(MouseScrollUnit::Pixel, 0.0, -30.0), 2.0);
        assert_eq!(
            down,
            Input::Wheel {
                delta_x: 0.0,
                delta_y: 15.0
            }
        );
        let Input::Wheel { delta_x, delta_y } = wheel_input(&turn(MouseScrollUnit::Line, 1.0, -1.0), 2.0) else {
            panic!("a turn of the wheel is told as one");
        };
        assert!(delta_x < 0.0 && delta_y == -delta_x);
    }
}
