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
//! The frame is fitted to the window with its proportions kept, until it is
//! zoomed. The pointer and the keys go to the sketch, the pointer in the
//! sketch's own units. What is the window's own is not passed on: Ctrl+R
//! starts the sketch again from its setup and Ctrl+Space pauses or plays its
//! clock; with Ctrl held, or Cmd on a Mac, the wheel zooms, a drag pans, 0
//! fits the frame again and 1 shows it pixel for pixel. What goes wrong in the sketch is written over the
//! bottom of the frame, and the last frame that drew stays up behind it.

mod backend;
mod input;
mod link;
mod python;
mod ratio;
mod shared;
mod view;

use std::process::ExitCode;
use std::sync::Mutex;

use bevy::app::OnAppExitSystems;
use bevy::asset::RenderAssetUsages;
use bevy::ecs::system::NonSendMarker;
use bevy::math::DVec2;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::window::PrimaryWindow;

use backend::Backend;
use input::input;
use link::{Frame, Link, Lost, Status};
use shared::{Shared, SharedPlugin};
use view::{Sizes, View};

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
    /// How many pixels the picture on show was made with, once there is one.
    pixels: Option<UVec2>,
    status: Option<Status>,
}

impl Shown {
    /// What a view is reckoned from in `window`, once the sketch has said how
    /// large it is. Of one that does not say how fine its picture can be, that is
    /// what the one on show is, and until there is one a pixel for each unit.
    fn sizes(&self, window: &Window) -> Option<Sizes> {
        let status = self.status.as_ref()?;
        let sketch = Vec2::new(status.width, status.height);
        let shown = || self.pixels.map_or(sketch, |pixels| pixels.as_vec2());
        Some(Sizes {
            window: window.size(),
            scale_factor: window.scale_factor(),
            sketch,
            picture: status.finest_pixel_ratio.map_or_else(shown, |ratio| sketch * ratio),
        })
    }

    /// The part of the picture on show that the sketch covers, in its pixels.
    ///
    /// A picture has whole pixels, so the last of them along a side may lie partly
    /// beyond the sketch. `None` is all of it, for a picture whose ratio is not
    /// known: the word of a frame and its texture come apart from one another, so
    /// for a moment they may be of two frames.
    fn covered(&self) -> Option<Rect> {
        let (status, pixels) = (self.status.as_ref()?, self.pixels?);
        let covered = DVec2::new(status.width.into(), status.height.into()) * status.pixel_ratio?;
        (covered.ceil() == pixels.as_dvec2()).then(|| Rect::from_corners(Vec2::ZERO, covered.as_vec2()))
    }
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
        .add_systems(Update, ended)
        .add_systems(Last, leave.in_set(OnAppExitSystems));
    show(&mut app, sketch);
    match app.run() {
        AppExit::Success => ExitCode::SUCCESS,
        AppExit::Error(code) => ExitCode::from(code.get()),
    }
}

/// Has the app show `sketch` in its window and tell it of the input there. The
/// picture is laid after the input is read, so a view is seen in the frame it
/// was changed in. How large that is the sketch is told then too.
fn show(app: &mut App, sketch: Sketch) {
    app.insert_resource(sketch)
        .insert_resource(input::line())
        .init_resource::<Shown>()
        .init_resource::<View>()
        .add_systems(Startup, setup)
        .add_systems(Update, (receive, input, (lay, notice, ratio::tell)).chain());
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
///
/// The view is kept from frame to frame, and so while the sketch is edited; a
/// sketch that comes to be another size is fitted again.
fn receive(
    sketch: Res<Sketch>,
    shared: Res<Shared>,
    mut shown: ResMut<Shown>,
    mut view: ResMut<View>,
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
    if sharing {
        shown.pixels = shared.size().map(UVec2::from);
    }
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
            shown.pixels = Some(UVec2::new(width, height));
            if picture.image != shown.image {
                picture.image = shown.image.clone();
            }
        }
        match &shown.status {
            None => window.resolution.set(status.width, status.height),
            Some(before) if (before.width, before.height) != (status.width, status.height) => *view = View::Fitted,
            Some(_) => {}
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

/// Lays the picture where the view has it. It is laid by the sketch's units, so one
/// made with more pixels or fewer lies in the same place, as large.
fn lay(
    shown: Res<Shown>,
    view: Res<View>,
    window: Single<&Window, With<PrimaryWindow>>,
    picture: Single<(&mut Sprite, &mut Transform), With<Picture>>,
) {
    let Some(sizes) = shown.sizes(&window) else { return };
    let placement = view.placement(&sizes);
    let size = sizes.sketch * placement.scale;
    // A sprite is placed by its middle, from the window's, with up more than 0.
    let middle = placement.corner + size / 2.0 - sizes.window / 2.0;
    let middle = Vec3::new(middle.x, -middle.y, 0.0);
    let (mut sprite, mut transform) = picture.into_inner();
    if sprite.custom_size != Some(size) {
        sprite.custom_size = Some(size);
    }
    let covered = shown.covered();
    if sprite.rect != covered {
        sprite.rect = covered;
    }
    if transform.translation != middle {
        transform.translation = middle;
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

    use bevy::input::gestures::PinchGesture;
    use bevy::input::ButtonState;
    use bevy::input::mouse::{MouseButtonInput, MouseScrollUnit, MouseWheel};
    use bevy::input::touch::TouchPhase;
    use bevy::time::TimeUpdateStrategy;
    use bevy::window::{CursorMoved, WindowEvent};
    use bevy::winit::RawWinitWindowEvent;
    use link::Input;
    use link::tests::Sketched;
    use winit::event::{DeviceId, WindowEvent as Said};
    use winit::keyboard::ModifiersState;
    use winit::window::WindowId;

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
            pixel_ratio: None,
            finest_pixel_ratio: None,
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

    /// The picture as it is on show: where its top left corner is in the window,
    /// how large it is there, and how large the window is.
    fn laid(app: &mut App) -> (Vec2, Vec2, Vec2) {
        let world = app.world_mut();
        let window = world.query::<&Window>().single(world).unwrap().size();
        let (sprite, transform) = world.query_filtered::<(&Sprite, &Transform), With<Picture>>().single(world).unwrap();
        let size = sprite.custom_size.unwrap();
        let middle = transform.translation.truncate() * Vec2::new(1.0, -1.0);
        (window / 2.0 + middle - size / 2.0, size, window)
    }

    /// An app that shows a sketch and is told of input, with no renderer and a
    /// window that is only its numbers. It takes each of its turns to last a
    /// millisecond.
    fn shows() -> (App, Sketched) {
        let (link, sketched) = Sketched::line();
        let mut app = App::new();
        app.add_plugins(MinimalPlugins)
            .insert_resource(Assets::<Image>::default())
            .init_resource::<Shared>()
            .insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_millis(1)))
            .add_message::<RawWinitWindowEvent>()
            .add_message::<WindowEvent>();
        app.world_mut().spawn((Window::default(), PrimaryWindow));
        show(&mut app, Sketch { name: "sketch".into(), link: Mutex::new(link), backend: None });
        (app, sketched)
    }

    #[test]
    fn the_picture_lies_where_the_pointer_finds_it_from_frame_to_frame_until_the_sketch_is_another_size() {
        let (mut app, sketched) = shows();

        // The window opens at the sketch's size, with all of it on show.
        sketched.draws(300, 200);
        app.update();
        let whole = (Vec2::ZERO, Vec2::new(300.0, 200.0), Vec2::new(300.0, 200.0));
        assert_eq!(laid(&mut app), whole);

        // The picture is zoomed in the frame the pinch is read in.
        let at = Vec2::new(75.0, 150.0);
        app.world_mut().write_message(WindowEvent::from(CursorMoved { window: Entity::PLACEHOLDER, position: at, delta: None }));
        app.world_mut().write_message(WindowEvent::from(PinchGesture(1.0)));
        app.update();
        let zoomed = laid(&mut app);
        let (corner, size, _) = zoomed;
        assert!(size.abs_diff_eq(whole.1 * 1.0_f32.exp(), 1e-2), "{size}");
        assert!(((at - corner) / size * whole.1).abs_diff_eq(at, 0.5), "{corner}");
        assert_eq!(sketched.told().len(), 1);

        // The next frame, as of a sketch that was edited and saved, leaves it there.
        sketched.draws(300, 200);
        app.update();
        assert_eq!(laid(&mut app), zoomed);

        // A press is told where the picture has it.
        let at = Vec2::new(20.0, 30.0);
        app.world_mut().write_message(WindowEvent::from(CursorMoved { window: Entity::PLACEHOLDER, position: at, delta: None }));
        app.update();
        let place = (at - corner) / size * whole.1;
        let told = sketched.told();
        assert!(
            matches!(told[..], [Input::Pointer { x, y, inside: true, .. }] if Vec2::new(x, y).abs_diff_eq(place, 1e-2)),
            "{told:?} at {place}"
        );

        // A sketch of another size is all on show again, in the window as it is.
        sketched.draws(300, 100);
        app.update();
        assert_eq!(laid(&mut app), (Vec2::new(0.0, 50.0), Vec2::new(300.0, 100.0), whole.2));
    }

    #[test]
    fn a_picture_made_with_other_pixels_lies_in_the_same_place_as_large() {
        let (mut app, sketched) = shows();
        sketched.draws(300, 200);
        app.update();
        let at = Vec2::new(75.0, 150.0);
        app.world_mut().write_message(WindowEvent::from(CursorMoved { window: Entity::PLACEHOLDER, position: at, delta: None }));
        app.world_mut().write_message(WindowEvent::from(PinchGesture(0.7)));
        app.update();
        let laid_first = laid(&mut app);
        let covered = |app: &mut App| {
            let world = app.world_mut();
            world.query_filtered::<&Sprite, With<Picture>>().single(world).unwrap().rect.unwrap().max
        };
        assert_eq!(covered(&mut app), Vec2::new(600.0, 400.0));
        for (ratio, pixels) in [(1.0, Vec2::new(300.0, 200.0)), (0.123, Vec2::new(36.9, 24.6)), (2.0, Vec2::new(600.0, 400.0))] {
            sketched.draws_with(ratio, 300, 200);
            app.update();
            assert_eq!(laid(&mut app), laid_first, "{ratio}");
            // Of the 37 by 25 pixels of the small one, the sketch covers a little less.
            assert!(covered(&mut app).abs_diff_eq(pixels, 1e-3), "{ratio}");
        }
        // One pixel of the screen for each is what the finest picture would have, whatever is on show.
        sketched.draws_with(0.5, 300, 200);
        app.update();
        let world = app.world_mut();
        let window = world.query::<&Window>().single(world).unwrap().clone();
        assert_eq!(world.resource::<Shown>().sizes(&window).unwrap().picture, Vec2::new(600.0, 400.0));
        // The word of another frame than the one on show says nothing of its pixels.
        world.resource_mut::<Shown>().pixels = Some(UVec2::new(600, 400));
        app.update();
        assert_eq!(app.world().resource::<Shown>().covered(), None);
        assert_eq!(laid(&mut app), laid_first);
    }

    #[test]
    fn the_sketch_is_told_how_large_it_is_shown_by_the_screens_pixels_and_no_larger_than_it_can_be() {
        const NOTHING: [f32; 0] = [];
        let (mut app, sketched) = shows();
        let views = |app: &mut App, turns: usize| {
            for _ in 0..turns {
                app.update();
            }
            let told: Vec<f32> = sketched
                .told()
                .into_iter()
                .map(|input| match input {
                    Input::View { pixel_ratio } => pixel_ratio,
                    other => panic!("{other:?} was told"),
                })
                .collect();
            told
        };
        let resized = |app: &mut App, width: f32, height: f32, scale_factor: f32| {
            let world = app.world_mut();
            let mut window = world.query::<&mut Window>().single_mut(world).unwrap();
            window.resolution.set_scale_factor(scale_factor);
            window.resolution.set(width, height);
        };
        assert_eq!(views(&mut app, 300), NOTHING);
        sketched.draws(300, 200);
        assert_eq!(views(&mut app, 150), NOTHING);
        assert_eq!(views(&mut app, 150), [1.0]);
        // On a screen with two pixels to one of the window's it is as fine as it gets, and stays so in a larger one.
        resized(&mut app, 300.0, 200.0, 2.0);
        assert_eq!(views(&mut app, 300), [2.0]);
        resized(&mut app, 900.0, 600.0, 2.0);
        assert_eq!(views(&mut app, 300), NOTHING);
        // A window drawn together comes past half of that at once, and is told of where it stops.
        for step in 0..50 {
            resized(&mut app, 150.0 - step as f32, 600.0, 2.0);
            assert_eq!(views(&mut app, 1), if step == 1 { vec![298.0 / 300.0] } else { NOTHING.to_vec() }, "{step}");
        }
        let rest = 2.0 * 101.0 / 300.0;
        assert!(matches!(views(&mut app, 300)[..], [told] if (told - rest).abs() < 1e-5));
        // What comes made for it asks for nothing more.
        sketched.draws_with(f64::from(rest), 300, 200);
        assert_eq!(views(&mut app, 300), NOTHING);
        // A sketch that was started again knows nothing of it.
        sketched.is_away();
        assert_eq!(views(&mut app, 300), NOTHING);
        sketched.draws(300, 200);
        assert!(matches!(views(&mut app, 2)[..], [told] if (told - rest).abs() < 1e-5));
        // Nor does one that was ended and started again between two turns of the window.
        sketched.draws_with(f64::from(rest), 300, 200);
        assert_eq!(views(&mut app, 300), NOTHING);
        sketched.is_away();
        sketched.draws(300, 200);
        assert!(matches!(views(&mut app, 300)[..], [told] if (told - rest).abs() < 1e-5));
        assert_eq!(views(&mut app, 300), NOTHING);
    }

    #[test]
    fn a_key_that_was_never_seen_to_go_down_in_the_window_is_held_as_the_system_says_it_is() {
        let (mut app, sketched) = shows();
        let device_id = DeviceId::dummy();
        let held = if cfg!(target_os = "macos") { ModifiersState::SUPER } else { ModifiersState::CONTROL };
        let holds = |held: ModifiersState| Said::ModifiersChanged(held.into());
        let turned = || Said::MouseWheel {
            device_id,
            delta: winit::event::MouseScrollDelta::LineDelta(0.0, 1.0),
            phase: winit::event::TouchPhase::Moved,
        };
        let clicked = |state| Said::MouseInput { device_id, state, button: winit::event::MouseButton::Left };
        let window = Entity::PLACEHOLDER;
        let wheel = || WindowEvent::from(MouseWheel { unit: MouseScrollUnit::Line, x: 0.0, y: 1.0, window, phase: TouchPhase::Moved });
        let button = |state| WindowEvent::from(MouseButtonInput { button: MouseButton::Left, state, window });
        let moved = |x: f32| WindowEvent::from(CursorMoved { window, position: Vec2::new(x, 50.0), delta: None });
        let mut happens = |said: Vec<Said>, events: Vec<WindowEvent>| {
            for event in said {
                app.world_mut().write_message(RawWinitWindowEvent { window_id: WindowId::dummy(), event });
            }
            for event in events {
                app.world_mut().write_message(event);
            }
            app.update();
            (sketched.told(), laid(&mut app))
        };
        sketched.draws(300, 200);
        happens(vec![], vec![moved(60.0)]);

        // Of three turns read in one frame the key is held in the second alone.
        let said = vec![turned(), holds(held), turned(), holds(ModifiersState::empty()), turned()];
        let (told, (corner, size, window)) = happens(said, vec![wheel(), wheel(), wheel()]);
        assert!(matches!(told[..], [Input::Wheel { .. }, Input::Wheel { .. }]), "{told:?}");
        assert!((size.x / window.x).ln() > 0.05 && (size.x / window.x).ln() < 0.25, "{size}");

        // Held since a frame in which nothing else was said, it makes the next press the view's.
        happens(vec![holds(held)], vec![]);
        let said = vec![
            clicked(winit::event::ElementState::Pressed),
            holds(ModifiersState::empty()),
            clicked(winit::event::ElementState::Released),
            clicked(winit::event::ElementState::Pressed),
        ];
        let events = vec![button(ButtonState::Pressed), moved(100.0), button(ButtonState::Released), button(ButtonState::Pressed)];
        let (told, (dragged, ..)) = happens(said, events);
        assert_eq!(dragged, corner + Vec2::new(40.0, 0.0));
        assert!(
            matches!(told[..], [Input::Pointer { pressed: None, .. }, Input::Pointer { pressed: Some(true), .. }]),
            "{told:?}"
        );
    }
}
