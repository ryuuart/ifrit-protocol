//! A window that shows a running Sigil sketch.
//!
//! The sketch runs in Python and serves its frames on this machine; this
//! program is one of the places they can be shown, beside a browser tab
//! and a file. It starts the sketch itself, or attaches to one already
//! running under `python -m sigil watch` or `repl`:
//!
//! ```text
//! sigil-window SKETCH [--python PROGRAM]
//! sigil-window --connect URL
//! ```
//!
//! The frame is fitted to the window with its proportions kept. The
//! pointer and the keys go to the sketch, the pointer in the sketch's own
//! units. Two chords are the window's own and are not passed on:
//! Ctrl+R starts the sketch again from its setup and Ctrl+Space pauses or
//! plays its clock. What goes wrong in the sketch is written over the
//! bottom of the frame, and the last frame that drew stays up behind it.

mod backend;
mod link;
mod shared;

use std::process::ExitCode;
use std::sync::Mutex;

use bevy::asset::RenderAssetUsages;
use bevy::input::ButtonState;
use bevy::input::keyboard::{Key, KeyboardInput};
use bevy::input::mouse::{MouseButtonInput, MouseScrollUnit, MouseWheel};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::window::{CursorLeft, CursorMoved, PrimaryWindow};

use backend::Backend;
use link::{Frame, Input, Link, Status};
use shared::{Shared, SharedPlugin};

const USAGE: &str = "\
usage: sigil-window SKETCH [--python PROGRAM]
       sigil-window --connect URL

SKETCH is a sketch file, a folder holding a file of its own name, or the
name of a sketch the sketchbook keeps. It is run with PROGRAM, or the
program SIGIL_PYTHON names, or python3: a Python that has the sigil
package. --connect shows a sketch already running, at the address
`python -m sigil watch` printed.";

/// What the command line asked for.
#[derive(Debug, PartialEq)]
enum Asked {
    Run { sketch: String, python: String },
    Connect { url: String },
}

fn asked(arguments: impl IntoIterator<Item = String>, named_python: Option<String>) -> Result<Asked, String> {
    let mut sketch = None;
    let mut python = None;
    let mut url = None;
    let mut arguments = arguments.into_iter();
    while let Some(argument) = arguments.next() {
        let mut value = |name: &str| arguments.next().ok_or_else(|| format!("{name} needs a value"));
        match argument.as_str() {
            "--python" => python = Some(value("--python")?),
            "--connect" => url = Some(value("--connect")?),
            "-h" | "--help" => return Err(String::new()),
            other if other.starts_with('-') => return Err(format!("{other} is not an option")),
            _ if sketch.is_some() => return Err("one sketch at a time".into()),
            _ => sketch = Some(argument),
        }
    }
    match (sketch, url) {
        (Some(sketch), None) => Ok(Asked::Run {
            sketch,
            python: python.or(named_python).unwrap_or_else(|| "python3".into()),
        }),
        (None, Some(url)) if python.is_none() => Ok(Asked::Connect { url }),
        (None, None) => Err("name a sketch, or --connect to one that is running".into()),
        _ => Err("a sketch is run or connected to, not both".into()),
    }
}

/// The sketch being shown: the line to it, and its process when this
/// program started it.
#[derive(Resource, Debug)]
struct Sketch {
    link: Mutex<Link>,
    backend: Option<Mutex<Backend>>,
}

/// What the window knows of the sketch from the frames so far.
#[derive(Resource, Debug, Default)]
struct Shown {
    /// The image the pixels the sketch sends are shown as.
    image: Handle<Image>,
    /// The image a frame the sketch shares as a texture is drawn into.
    texture: Handle<Image>,
    /// Whether the picture shows the shared texture and not sent pixels.
    sharing: bool,
    status: Option<Status>,
    /// Why no frames are coming, when none are.
    lost: Option<String>,
    /// Where the pointer was last known to be, in the sketch's units.
    pointer: Option<Vec2>,
}

/// The sprite the frame is shown on.
#[derive(Component, Debug)]
struct Picture;

/// The text a failure is written in.
#[derive(Component, Debug)]
struct Notice;

fn main() -> ExitCode {
    let asked = match asked(std::env::args().skip(1), std::env::var("SIGIL_PYTHON").ok()) {
        Ok(asked) => asked,
        Err(problem) => {
            if problem.is_empty() {
                println!("{USAGE}");
                return ExitCode::SUCCESS;
            }
            eprintln!("sigil-window: {problem}\n{USAGE}");
            return ExitCode::from(2);
        }
    };
    let (url, backend) = match asked {
        Asked::Connect { url } => (url, None),
        Asked::Run { sketch, python } => match Backend::start(&python, &sketch, Shared::available()) {
            Ok(backend) => (backend.url.clone(), Some(Mutex::new(backend))),
            Err(problem) => {
                eprintln!("sigil-window: {problem}");
                return ExitCode::FAILURE;
            }
        },
    };
    let sketch = Sketch {
        link: Mutex::new(Link::open(&url)),
        backend,
    };

    let exit = App::new()
        .add_plugins(DefaultPlugins.set(WindowPlugin {
            primary_window: Some(Window {
                title: "sigil".into(),
                name: Some("sigil.window".into()),
                resolution: (640, 360).into(),
                ..default()
            }),
            ..default()
        }))
        .add_plugins(SharedPlugin)
        .insert_resource(ClearColor(Color::srgb_u8(0x0b, 0x0d, 0x10)))
        .insert_resource(sketch)
        .init_resource::<Shown>()
        .add_systems(Startup, setup)
        .add_systems(Update, (receive, (fit, notice, pointer, keys)).chain())
        .add_systems(Update, ended)
        .run();
    // The sketch's process ends with the app's world, which holds it.
    match exit {
        AppExit::Success => ExitCode::SUCCESS,
        AppExit::Error(code) => ExitCode::from(code.get()),
    }
}

fn setup(mut commands: Commands, mut images: ResMut<Assets<Image>>, mut shown: ResMut<Shown>) {
    commands.spawn(Camera2d);
    shown.image = images.add(image(1, 1, vec![0; 4]));
    shown.texture = images.add(shared::image(1, 1));
    commands.spawn((Picture, Sprite::from_image(shown.image.clone())));
    commands.spawn((
        Notice,
        Text::new("waiting for the sketch"),
        TextFont {
            font_size: FontSize::Px(13.0),
            ..default()
        },
        TextColor(Color::srgb_u8(0xff, 0x9b, 0x8e)),
        BackgroundColor(Color::srgba_u8(0x0b, 0x0d, 0x10, 0xe6)),
        Node {
            position_type: PositionType::Absolute,
            left: Val::Px(0.0),
            right: Val::Px(0.0),
            bottom: Val::Px(0.0),
            padding: UiRect::all(Val::Px(10.0)),
            ..default()
        },
    ));
}

/// Straight RGBA8 pixels as a texture a sprite shows.
fn image(width: u32, height: u32, pixels: Vec<u8>) -> Image {
    Image::new(
        Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    )
}

/// Takes the newest frame, if one came, and makes the window the sketch's
/// size the first time the sketch says what that is. A frame the sketch
/// shares as a texture is shown in place of the pixels it sends, and
/// while one is, no pixels are asked for. When there is no longer a
/// texture to read, its last frame stays on show until pixels arrive.
fn receive(
    sketch: Res<Sketch>,
    shared: Res<Shared>,
    mut shown: ResMut<Shown>,
    mut images: ResMut<Assets<Image>>,
    mut window: Single<&mut Window, With<PrimaryWindow>>,
    mut picture: Single<&mut Sprite, With<Picture>>,
) {
    let link = sketch.link.lock().expect("the link's lock holds");
    let published = shown.status.as_ref().and_then(|status| status.syphon.as_deref());
    shared.seek(published, shown.texture.id());
    if let Some((width, height)) = shared.size() {
        // The renderer draws into an image the size of the frame it reads.
        let fits = images
            .get(&shown.texture)
            .is_some_and(|image| (image.width(), image.height()) == (width, height));
        if !fits {
            let _ = images.insert(&shown.texture, shared::image(width, height));
        }
    }
    let sharing = shared.shown();
    if sharing != shown.sharing {
        shown.sharing = sharing;
        link.pixels(!sharing);
        if sharing {
            picture.image = shown.texture.clone();
            info!("showing the sketch's frames as the texture it shares");
        } else {
            info!("showing the sketch's frames as the pixels it sends");
        }
    }
    let (frame, lost) = link.take();
    if let Some(Frame {
        width,
        height,
        pixels,
        status,
        ..
    }) = frame
    {
        if !pixels.is_empty() && !shown.sharing {
            // A sprite follows the asset under its handle, so the handle stays.
            let _ = images.insert(&shown.image, image(width, height, pixels));
            if picture.image != shown.image {
                picture.image = shown.image.clone();
            }
        }
        if shown.status.is_none() {
            window.resolution.set(status.width, status.height);
        }
        let title = format!(
            "{} · {:.2}s{} · sigil",
            status.name,
            status.time,
            if status.playing { "" } else { " · paused" }
        );
        if window.title != title {
            window.title = title;
        }
        shown.status = Some(status);
        shown.lost = None;
    }
    if lost.is_some() {
        shown.lost = lost;
    }
}

/// How many window pixels a unit of the sketch takes, and where the
/// sketch's top left corner is in the window, for a frame fitted inside
/// the window and centred.
fn placement(window: Vec2, sketch: Vec2) -> (f32, Vec2) {
    let scale = (window.x / sketch.x).min(window.y / sketch.y);
    (scale, (window - sketch * scale) / 2.0)
}

fn fit(
    shown: Res<Shown>,
    window: Single<&Window, With<PrimaryWindow>>,
    mut picture: Single<&mut Sprite, With<Picture>>,
) {
    let Some(status) = &shown.status else { return };
    let (scale, _) = placement(window.size(), Vec2::new(status.width, status.height));
    let size = Some(Vec2::new(status.width, status.height) * scale);
    if picture.custom_size != size {
        picture.custom_size = size;
    }
}

fn notice(shown: Res<Shown>, mut text: Single<(&mut Text, &mut Node), With<Notice>>) {
    let says = match (&shown.lost, &shown.status) {
        (Some(reason), _) => format!("the sketch is not answering: {reason}"),
        (None, Some(status)) => status.error.clone().unwrap_or_default(),
        (None, None) => "waiting for the sketch".into(),
    };
    let display = if says.is_empty() { Display::None } else { Display::Flex };
    let (text, node) = &mut *text;
    if text.0 != says {
        text.0 = says;
    }
    if node.display != display {
        node.display = display;
    }
}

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

fn pointer(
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

fn keys(sketch: Res<Sketch>, held: Res<ButtonInput<KeyCode>>, mut pressed: MessageReader<KeyboardInput>) {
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

/// Closes the window when the sketch's process, started here, has ended:
/// there is nothing left to show.
fn ended(sketch: Res<Sketch>, mut exit: MessageWriter<AppExit>) {
    let Some(backend) = &sketch.backend else { return };
    if let Some(status) = backend.lock().expect("the backend's lock holds").ended() {
        error!("the sketch's process ended ({status})");
        exit.write(if status.success() { AppExit::Success } else { AppExit::error() });
    }
}

#[cfg(test)]
mod tests {
    use bevy::input::touch::TouchPhase;

    use super::*;

    fn words(line: &str) -> Vec<String> {
        line.split_whitespace().map(str::to_owned).collect()
    }

    #[test]
    fn the_command_line_runs_a_sketch_or_connects_to_one() {
        assert_eq!(
            asked(words("orbit"), None),
            Ok(Asked::Run {
                sketch: "orbit".into(),
                python: "python3".into()
            })
        );
        assert_eq!(
            asked(words("orbit --python .venv/bin/python"), Some("other".into())),
            Ok(Asked::Run {
                sketch: "orbit".into(),
                python: ".venv/bin/python".into()
            })
        );
        assert_eq!(
            asked(words("orbit"), Some("named".into())),
            Ok(Asked::Run {
                sketch: "orbit".into(),
                python: "named".into()
            })
        );
        assert_eq!(
            asked(words("--connect http://127.0.0.1:8765/"), None),
            Ok(Asked::Connect {
                url: "http://127.0.0.1:8765/".into()
            })
        );
        for refused in ["", "a b", "a --connect url", "--connect", "--window a"] {
            assert!(asked(words(refused), None).is_err(), "{refused}");
        }
    }

    #[test]
    fn a_frame_is_fitted_inside_the_window_and_centred() {
        // A window twice as wide as the sketch needs: the height decides.
        let (scale, corner) = placement(Vec2::new(800.0, 200.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (2.0, Vec2::new(200.0, 0.0)));
        let (scale, corner) = placement(Vec2::new(100.0, 300.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (0.5, Vec2::new(0.0, 125.0)));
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
