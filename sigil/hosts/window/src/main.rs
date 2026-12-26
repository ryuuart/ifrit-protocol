//! A window that shows a running Sigil sketch.
//!
//! The sketch runs in Python and serves its frames on this machine; this
//! program is one of the places they can be shown, beside a browser tab
//! and a file. It starts the sketch itself, or attaches to one already
//! running under `python -m sigil watch` or `repl`:
//!
//! ```text
//! sigil-window SKETCH [--python PROGRAM] [-- WATCH OPTIONS]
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
mod input;
mod link;
mod python;
mod shared;

use std::process::ExitCode;
use std::sync::Mutex;

use bevy::app::OnAppExitSystems;
use bevy::asset::RenderAssetUsages;
use bevy::ecs::system::NonSendMarker;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::window::PrimaryWindow;

use backend::Backend;
use input::input;
use link::{Frame, Link, Lost, Status};
use shared::{Shared, SharedPlugin};

const USAGE: &str = "\
usage: sigil-window SKETCH [--python PROGRAM] [-- WATCH OPTIONS]
       sigil-window --connect URL

SKETCH is a sketch file, a folder holding a file of its own name, or the
name of a sketch the sketchbook keeps. It is run with a Python that has
the sigil package, the first of these that there is:
  PROGRAM
  the program SIGIL_PYTHON names
  the Python of the virtual environment VIRTUAL_ENV names
  the Python of a .venv in this folder, or in the nearest above it
  python3
What follows -- is given to `python -m sigil watch`, such as
--pixel-ratio 2. --port, --no-preview and --window are not taken there:
the window is itself where the sketch is shown, at a port it picks.
--connect shows a sketch already running, at the address
`python -m sigil watch --no-window` printed.";

/// What the command line asked for.
#[derive(Debug, PartialEq)]
enum Asked {
    Run {
        sketch: String,
        python: Option<String>,
        options: Vec<String>,
    },
    Connect { url: String },
}

fn asked(arguments: impl IntoIterator<Item = String>) -> Result<Asked, String> {
    let mut sketch = None;
    let mut python = None;
    let mut url = None;
    let mut options = Vec::new();
    let mut arguments = arguments.into_iter();
    while let Some(argument) = arguments.next() {
        let mut value = |name: &str| arguments.next().ok_or_else(|| format!("{name} needs a value"));
        match argument.as_str() {
            "--python" => python = Some(value("--python")?),
            "--connect" => url = Some(value("--connect")?),
            "--" => {
                options.extend(arguments.by_ref());
                if let Some(taken) = options.iter().find(|option| is_the_windows_own(option)) {
                    return Err(format!("{taken} is not for the sketch to be told: this window shows it, at a port it picks"));
                }
            }
            "-h" | "--help" => return Err(String::new()),
            other if other.starts_with('-') => return Err(format!("{other} is not an option")),
            _ if sketch.is_some() => return Err("one sketch at a time".into()),
            _ => sketch = Some(argument),
        }
    }
    match (sketch, url) {
        (Some(sketch), None) => Ok(Asked::Run {
            sketch,
            python,
            options,
        }),
        (None, Some(url)) if python.is_none() && options.is_empty() => Ok(Asked::Connect { url }),
        (None, None) => Err("name a sketch, or --connect to one that is running".into()),
        _ => Err("a sketch is run or connected to, not both".into()),
    }
}

/// Whether an option of `watch` says where the sketch is shown, which this
/// program has said already. `watch` takes the first letters of an option
/// for the whole of it.
fn is_the_windows_own(option: &str) -> bool {
    let flag = option.split('=').next().unwrap_or_default();
    flag.len() > 2 && ["--port", "--no-preview", "--window"].iter().any(|own| own.starts_with(flag))
}

/// The sketch being shown: the line to it, and its process when this
/// program started it.
#[derive(Resource, Debug)]
struct Sketch {
    /// What the sketch was asked for by: its name, or its address.
    name: String,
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
}

/// The sprite the frame is shown on.
#[derive(Component, Debug)]
struct Picture;

/// The text that says what is wrong, or what is waited for.
#[derive(Component, Debug)]
struct Notice;

fn main() -> ExitCode {
    let asked = match asked(std::env::args().skip(1)) {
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
    let (name, url, backend) = match asked {
        Asked::Connect { url } => (url.clone(), url, None),
        Asked::Run {
            sketch,
            python,
            options,
        } => {
            let folder = std::env::current_dir().unwrap_or_default();
            let python = python::find(python, |name| std::env::var(name).ok(), &folder);
            match Backend::start(&python, &sketch, &options, Shared::available()) {
                Ok(backend) => (sketch, backend.url.clone(), Some(Mutex::new(backend))),
                Err(problem) => {
                    eprintln!("sigil-window: {problem}; {}", python::ADVICE);
                    return ExitCode::FAILURE;
                }
            }
        }
    };
    let sketch = Sketch {
        name,
        link: Mutex::new(Link::open(&url)),
        backend,
    };

    let mut app = App::new();
    app.add_plugins(DefaultPlugins.set(WindowPlugin {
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
        .insert_resource(input::line())
        .init_resource::<Shown>()
        .add_systems(Startup, setup)
        .add_systems(Update, (receive, (fit, notice, input)).chain())
        .add_systems(Update, ended)
        .add_systems(Last, leave.in_set(OnAppExitSystems));
    match app.run() {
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
        Text::default(),
        TextFont {
            font_size: FontSize::Px(13.0),
            ..default()
        },
        TextColor(WAITING),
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

/// The colour of what is wrong.
const WRONG: Color = Color::srgb(1.0, 0.61, 0.56);
/// The colour of what is only waited for.
const WAITING: Color = Color::srgb(0.58, 0.62, 0.67);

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
    let mut link = sketch.link.lock().expect("the link's lock holds");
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
    if let Some(Frame {
        width,
        height,
        pixels,
        status,
        ..
    }) = link.take()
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

/// What is written over the bottom of the frame.
#[derive(Debug, PartialEq)]
enum Says {
    Nothing,
    /// Nothing is wrong, and there is no frame to show yet.
    Waiting(String),
    Wrong(String),
}

/// What there is to say of the sketch asked for as `name`. Of one whose
/// process this program started and which still runs, silence is only
/// waited out: it is being read, or is busy, and its end is said as such.
fn says(name: &str, started: bool, status: Option<&Status>, lost: Option<&Lost>) -> Says {
    match (lost, status) {
        (Some(Lost::Garbled(reason)), _) => Says::Wrong(format!("what answers for {name} is no sketch: {reason}")),
        (Some(Lost::Silent(reason)), _) if !started => {
            Says::Wrong(format!("nothing answers at {name}, which is asked again until something does: {reason}"))
        }
        (Some(Lost::Silent(_)), Some(_)) => Says::Waiting(format!("waiting for {name}")),
        (_, None) => Says::Waiting(format!("loading {name}")),
        (None, Some(status)) => status.error.clone().map_or(Says::Nothing, Says::Wrong),
    }
}

fn notice(
    sketch: Res<Sketch>,
    shown: Res<Shown>,
    mut text: Single<(&mut Text, &mut TextColor, &mut Node), With<Notice>>,
    mut told: Local<Option<String>>,
) {
    let link = sketch.link.lock().expect("the link's lock holds");
    let says = says(&sketch.name, sketch.backend.is_some(), shown.status.as_ref(), link.lost());
    // The terminal is told too, when it comes to be so. What went wrong in
    // the sketch its own process has said there.
    let lost = match &says {
        Says::Wrong(reason) if link.lost().is_some() => Some(reason.clone()),
        _ => None,
    };
    if *told != lost {
        if let Some(reason) = &lost {
            error!("{reason}");
        }
        *told = lost;
    }
    let (display, says, colour) = match says {
        Says::Nothing => (Display::None, String::new(), WAITING),
        Says::Waiting(says) => (Display::Flex, says, WAITING),
        Says::Wrong(says) => (Display::Flex, says, WRONG),
    };
    let (text, shade, node) = &mut *text;
    if text.0 != says {
        text.0 = says;
    }
    if shade.0 != colour {
        shade.0 = colour;
    }
    if node.display != display {
        node.display = display;
    }
}

/// Closes the window when the sketch's process, started here, has ended:
/// there is nothing left to show.
fn ended(sketch: Res<Sketch>, shown: Res<Shown>, mut exit: MessageWriter<AppExit>) {
    let Some(backend) = &sketch.backend else { return };
    let mut backend = backend.lock().expect("the backend's lock holds");
    let Some(status) = backend.ended() else { return };
    if status.success() {
        info!("the sketch's process ended");
        exit.write(AppExit::Success);
        return;
    }
    if shown.status.is_none() && python::lacks_sigil(&backend.python) {
        error!("{} has no sigil package: {}", backend.python.display(), python::ADVICE);
    } else {
        error!("the sketch's process ended ({status})");
    }
    exit.write(AppExit::error());
}

/// Ends the sketch's process and this one once the app is to exit, for
/// whatever reason it is.
///
/// workaround: the app's own shutdown may never return. It waits on the main
/// thread for the renderer's last frame, and where the renderer lets go of the
/// window in that frame, winit waits there for the main thread to close it. So
/// the process is left from here, on the main thread, and its world is not taken
/// down.
fn leave(_main_thread: NonSendMarker, mut exits: MessageReader<AppExit>, sketch: Option<ResMut<Sketch>>) {
    let exits: Vec<AppExit> = exits.read().cloned().collect();
    if exits.is_empty() {
        return;
    }
    if let Some(mut sketch) = sketch {
        drop(sketch.backend.take());
    }
    let failure = exits.iter().find_map(|exit| match exit {
        AppExit::Success => None,
        AppExit::Error(code) => Some(code.get()),
    });
    std::process::exit(failure.unwrap_or(0).into());
}

#[cfg(test)]
mod tests {
    use std::process::{Command, Stdio};
    use std::time::{Duration, Instant};

    use super::*;

    fn words(line: &str) -> Vec<String> {
        line.split_whitespace().map(str::to_owned).collect()
    }

    #[test]
    fn the_command_line_runs_a_sketch_or_connects_to_one() {
        let run = |sketch: &str, python: Option<&str>, options: &str| {
            Ok(Asked::Run {
                sketch: sketch.into(),
                python: python.map(str::to_owned),
                options: words(options),
            })
        };
        assert_eq!(asked(words("orbit")), run("orbit", None, ""));
        assert_eq!(
            asked(words("orbit --python .venv/bin/python")),
            run("orbit", Some(".venv/bin/python"), "")
        );
        assert_eq!(
            asked(words("--python other orbit -- --target cpu --connect")),
            run("orbit", Some("other"), "--target cpu --connect")
        );
        assert_eq!(
            asked(words("--connect http://127.0.0.1:8765/")),
            Ok(Asked::Connect {
                url: "http://127.0.0.1:8765/".into()
            })
        );
        assert_eq!(asked(words("a -- --pixel-ratio 2 --out port")), run("a", None, "--pixel-ratio 2 --out port"));
        for own in ["--port 80", "--port=80", "--po 80", "--no-preview", "--no-p", "--window", "--out a --port 80"] {
            let refused = asked(words(&format!("a -- {own}"))).unwrap_err();
            assert!(refused.contains("is not for the sketch to be told"), "{own}: {refused}");
        }
        for refused in ["", "a b", "a --connect url", "--connect", "--window a", "--connect url -- --out a"] {
            assert!(asked(words(refused)).is_err(), "{refused}");
        }
    }

    #[test]
    fn silence_is_waited_out_of_a_sketch_that_runs_here_and_wrong_of_one_at_an_address() {
        let status = |error: Option<&str>| Status {
            name: "orbit".into(),
            width: 2.0,
            height: 1.0,
            time: 0.0,
            playing: true,
            error: error.map(str::to_owned),
            syphon: None,
        };
        let silent = Lost::Silent("connection refused".into());
        let garbled = Lost::Garbled("the reply has no X-Frame".into());
        let loading = Says::Waiting("loading orbit".into());
        assert_eq!(says("orbit", true, None, None), loading);
        assert_eq!(says("orbit", true, None, Some(&silent)), loading);
        assert_eq!(says("orbit", true, Some(&status(None)), Some(&silent)), Says::Waiting("waiting for orbit".into()));
        for known in [None, Some(&status(None))] {
            assert!(matches!(says("url", false, known, Some(&silent)), Says::Wrong(reason) if reason.contains("refused")));
            for started in [true, false] {
                assert!(matches!(says("url", started, known, Some(&garbled)), Says::Wrong(reason) if reason.contains("X-Frame")));
            }
        }
        assert_eq!(says("url", false, None, None), Says::Waiting("loading url".into()));
        assert_eq!(says("orbit", true, Some(&status(None)), None), Says::Nothing);
        assert_eq!(says("orbit", true, Some(&status(Some("drawing failed"))), None), Says::Wrong("drawing failed".into()));
    }

    /// What names the copy of the test below that is an app and exits.
    const LEAVES: &str = "SIGIL_WINDOW_TEST_LEAVES";

    /// What an app whose shutdown never returns holds.
    #[derive(Resource)]
    struct Unending;

    impl Drop for Unending {
        fn drop(&mut self) {
            std::thread::sleep(Duration::from_secs(600));
        }
    }

    #[test]
    fn the_process_ends_when_the_app_exits_though_the_apps_shutdown_does_not_return() {
        if std::env::var_os(LEAVES).is_some() {
            App::new()
                .add_plugins(MinimalPlugins)
                .insert_resource(Unending)
                .add_systems(Update, |mut exit: MessageWriter<AppExit>| {
                    exit.write(AppExit::Success);
                    exit.write(AppExit::from_code(7));
                })
                .add_systems(Last, leave.in_set(OnAppExitSystems))
                .run();
            return;
        }
        let name = "tests::the_process_ends_when_the_app_exits_though_the_apps_shutdown_does_not_return";
        let mut app = Command::new(std::env::current_exe().unwrap())
            .args(["--exact", name])
            .env(LEAVES, "")
            .stdout(Stdio::null())
            .spawn()
            .unwrap();
        let started = Instant::now();
        let ended = loop {
            match app.try_wait().unwrap() {
                None if started.elapsed() < Duration::from_secs(10) => std::thread::sleep(Duration::from_millis(20)),
                ended => break ended,
            }
        };
        let _ = app.kill();
        let _ = app.wait();
        assert_eq!(ended.and_then(|status| status.code()), Some(7));
    }

    #[test]
    fn a_frame_is_fitted_inside_the_window_and_centred() {
        // A window twice as wide as the sketch needs: the height decides.
        let (scale, corner) = placement(Vec2::new(800.0, 200.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (2.0, Vec2::new(200.0, 0.0)));
        let (scale, corner) = placement(Vec2::new(100.0, 300.0), Vec2::new(200.0, 100.0));
        assert_eq!((scale, corner), (0.5, Vec2::new(0.0, 125.0)));
    }
}
