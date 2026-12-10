//! The pointer and the keys, as the running sketch is told of them.
//!
//! The pointer is given in the frame's units. A press belongs to the
//! sketch only when it began over the frame, so a click on a control is
//! not also a click in the sketch. Keys are named as a web page names
//! them, and a key pressed with Control held is this program's own.

use std::collections::HashMap;

use bevy::input::ButtonState;
use bevy::input::keyboard::{Key, KeyboardFocusLost, KeyboardInput};
use bevy::input::mouse::MouseButtonInput;
use bevy::prelude::*;

use crate::book::Event;
use crate::stage::{Request, Stage};

/// The name the package's `Keys` knows a key by: the character it types,
/// or its name as a web page spells it (`Enter`, `ArrowLeft`), with the
/// space bar as the space it types. A key with no such name has none.
pub fn name_of(key: &Key) -> Option<String> {
    match key {
        Key::Character(typed) => Some(typed.to_string()),
        Key::Space => Some(" ".to_owned()),
        Key::Unidentified(_) | Key::Dead(_) => None,
        // Every other key is a variant with no data, named as the web
        // names that key, which is what printing it gives.
        named => Some(format!("{named:?}")),
    }
}

/// What a key pressed with Control held asks for.
fn shortcut(key: &Key) -> Option<Request> {
    let Key::Character(typed) = key else {
        return None;
    };
    match typed.to_lowercase().as_str() {
        "r" => Some(Request::Restart),
        "p" => Some(Request::Toggle),
        "s" => Some(Request::Save),
        "n" => Some(Request::New),
        "o" => Some(Request::List),
        _ => None,
    }
}

/// What the sketch was last told of the pointer.
#[derive(Debug, Default)]
pub struct Told {
    x: f32,
    y: f32,
    pressed: bool,
    inside: bool,
}

/// Tells the sketch where the pointer is whenever that changes, and of
/// every press and release in the order they came, so that a click
/// shorter than a frame is still a press and then a release.
pub fn pointer(
    window: Single<&Window>,
    mut buttons: MessageReader<MouseButtonInput>,
    mut stage: ResMut<Stage>,
    mut told: Local<Told>,
) {
    let (x, y, inside) = match window.cursor_position() {
        Some(cursor) => stage.fit.units(cursor.x, cursor.y),
        // A pointer that left the window stays where it was last seen.
        None => (told.x, told.y, false),
    };
    if (x, y, inside) != (told.x, told.y, told.inside) {
        (told.x, told.y, told.inside) = (x, y, inside);
        let pressed = told.pressed;
        stage.pending.push(Event::Pointer { x, y, pressed, inside });
    }
    for button in buttons.read() {
        if button.button != MouseButton::Left {
            continue;
        }
        // A press that begins beside the frame, on a control, is not the
        // sketch's; the release of one that began over it always is.
        let pressed = button.state == ButtonState::Pressed;
        if pressed == told.pressed || (pressed && !inside) {
            continue;
        }
        told.pressed = pressed;
        stage.pending.push(Event::Pointer { x, y, pressed, inside });
    }
}

/// Tells the sketch which keys go down and come up, and takes the keys
/// pressed with Control held as requests.
pub fn keys(
    mut inputs: MessageReader<KeyboardInput>,
    mut focus_lost: MessageReader<KeyboardFocusLost>,
    mut stage: ResMut<Stage>,
    mut requests: MessageWriter<Request>,
    // The name each key went down under, by the key's place on the
    // keyboard: a key let go with Shift held comes up under another name
    // than it went down under.
    mut down: Local<HashMap<KeyCode, String>>,
) {
    for input in inputs.read() {
        // Whether Control is held is read from the keys that came before
        // this one, so a shortcut typed faster than a frame is still one.
        let control = down.contains_key(&KeyCode::ControlLeft) || down.contains_key(&KeyCode::ControlRight);
        match input.state {
            ButtonState::Pressed if control => {
                if !input.repeat
                    && let Some(request) = shortcut(&input.logical_key)
                {
                    requests.write(request);
                }
            }
            ButtonState::Pressed => {
                if let Some(name) = name_of(&input.logical_key)
                    && !down.contains_key(&input.key_code)
                {
                    stage.pending.push(Event::Key {
                        name: name.clone(),
                        pressed: true,
                    });
                    down.insert(input.key_code, name);
                }
            }
            ButtonState::Released => {
                if let Some(name) = down.remove(&input.key_code) {
                    stage.pending.push(Event::Key { name, pressed: false });
                }
            }
        }
    }
    // A window that loses the keyboard never hears its keys come up.
    if focus_lost.read().next().is_some() {
        for (_, name) in down.drain() {
            stage.pending.push(Event::Key { name, pressed: false });
        }
    }
}

/// Opens a Python file dropped on the window.
pub fn dropped(mut drops: MessageReader<FileDragAndDrop>, mut requests: MessageWriter<Request>) {
    for drop in drops.read() {
        if let FileDragAndDrop::DroppedFile { path_buf, .. } = drop
            && path_buf.extension().is_some_and(|extension| extension == "py")
        {
            requests.write(Request::Open(path_buf.clone()));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn keys_are_named_as_a_web_page_names_them() {
        for (key, name) in [
            (Key::Character("a".into()), Some("a")),
            (Key::Character("É".into()), Some("É")),
            (Key::Space, Some(" ")),
            (Key::Enter, Some("Enter")),
            (Key::ArrowLeft, Some("ArrowLeft")),
            (Key::Escape, Some("Escape")),
            (Key::Shift, Some("Shift")),
            (Key::Backspace, Some("Backspace")),
            (Key::F5, Some("F5")),
            (Key::Dead(Some('´')), None),
        ] {
            assert_eq!(name_of(&key).as_deref(), name, "{key:?}");
        }
    }

    #[test]
    fn control_with_a_letter_is_a_request_whatever_its_case() {
        assert_eq!(shortcut(&Key::Character("r".into())), Some(Request::Restart));
        assert_eq!(shortcut(&Key::Character("S".into())), Some(Request::Save));
        assert_eq!(shortcut(&Key::Character("x".into())), None);
        assert_eq!(shortcut(&Key::Enter), None);
    }
}
