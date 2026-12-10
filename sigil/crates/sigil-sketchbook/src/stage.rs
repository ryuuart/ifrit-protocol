//! The frame on screen.
//!
//! Once for every frame the window shows, the sketchbook is turned: it is
//! given the input that arrived and the wall time that passed, and gives
//! back the pixels of a new frame when there is one. The pixels go into
//! one texture, shown whole and as large as the room beside the controls
//! allows.

use std::path::PathBuf;

use bevy::asset::RenderAssetUsages;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::ui::UiGlobalTransform;

use crate::book::{Book, Event, Pixels, Status};
use crate::fit::{Area, Fit};

/// The fewest and the most pixels a unit a frame is asked for at, however
/// small or large the window shows it.
const SCALES: (f64, f64) = (0.25, 8.0);

/// The room the frame is fitted into: the node beside the controls.
#[derive(Component, Debug)]
pub struct Room;

/// The node that shows the frame.
#[derive(Component, Debug)]
pub struct Shown;

/// What the window asks of the sketchbook, from a control, a key or a
/// file dropped on it.
#[derive(Message, Clone, Debug, PartialEq)]
pub enum Request {
    Restart,
    Toggle,
    /// Write the frame on screen as a PNG beside the sketch.
    Save,
    /// Start a sketch from the starter and open it.
    New,
    Open(PathBuf),
    /// Show the folder's sketches, or put the list away.
    List,
}

/// The frame as the window shows it.
#[derive(Resource, Debug)]
pub struct Stage {
    /// The texture the latest frame is in.
    pub image: Handle<Image>,
    /// Where the frame sits in the window, in logical pixels.
    pub fit: Fit,
    /// The pixels a unit the command line fixed, if it did.
    pub fixed_scale: Option<f64>,
    /// The pixels a unit the sketchbook was last asked to draw at.
    asked_scale: Option<f64>,
    /// Input and commands waiting for the next turn.
    pub pending: Vec<Event>,
    /// Whether the list of sketches is shown.
    pub listing: bool,
}

impl Stage {
    pub fn new(image: Handle<Image>, fixed_scale: Option<f64>, listing: bool) -> Self {
        Self {
            image,
            fit: Fit::default(),
            fixed_scale,
            asked_scale: None,
            pending: Vec::new(),
            listing,
        }
    }
}

/// What this program itself has to say under the frame: a request the
/// sketchbook refused, or a file it wrote. A sketch's own errors are in
/// the [`Status`].
#[derive(Resource, Debug, Default)]
pub struct Notice {
    pub text: String,
    /// Whether the text is a failure, which stays until the next request.
    pub failure: bool,
    /// Seconds the text has left on screen, for one that is no failure.
    pub remaining: f32,
}

impl Notice {
    fn say(&mut self, text: String) {
        (self.text, self.failure, self.remaining) = (text, false, 4.0);
    }

    fn fail(&mut self, text: String) {
        (self.text, self.failure, self.remaining) = (text, true, 0.0);
    }
}

/// A texture of one transparent pixel, shown until the first frame comes.
pub fn blank() -> Image {
    picture(Pixels {
        width: 1,
        height: 1,
        rgba: vec![0; 4],
    })
}

fn picture(pixels: Pixels) -> Image {
    Image::new(
        Extent3d {
            width: pixels.width,
            height: pixels.height,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        pixels.rgba,
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    )
}

/// Fits the frame into its room and places the node that shows it.
pub fn place(
    status: Res<Status>,
    mut stage: ResMut<Stage>,
    room: Single<(&ComputedNode, &UiGlobalTransform), With<Room>>,
    mut shown: Single<&mut Node, With<Shown>>,
) {
    let (computed, transform) = *room;
    // A node's size and centre are in physical pixels.
    let logical = computed.inverse_scale_factor();
    let size = computed.size() * logical;
    let centre = transform.translation * logical;
    let area = Area {
        left: centre.x - size.x / 2.0,
        top: centre.y - size.y / 2.0,
        width: size.x,
        height: size.y,
    };
    let fit = Fit::new(status.width, status.height, area);
    if fit == stage.fit {
        return;
    }
    stage.fit = fit;
    shown.left = px(fit.shown.left - area.left);
    shown.top = px(fit.shown.top - area.top);
    shown.width = px(fit.shown.width);
    shown.height = px(fit.shown.height);
}

/// Carries out what the controls, the keys and dropped files asked for.
pub fn serve(
    book: NonSend<Book>,
    mut requests: MessageReader<Request>,
    mut stage: ResMut<Stage>,
    mut notice: ResMut<Notice>,
) {
    for request in requests.read() {
        let outcome = match request {
            Request::Restart => {
                stage.pending.push(Event::Restart);
                Ok(None)
            }
            Request::Toggle => {
                stage.pending.push(Event::Toggle);
                Ok(None)
            }
            Request::List => {
                stage.listing = !stage.listing;
                Ok(None)
            }
            Request::Save => book.save().map(|file| Some(format!("saved {}", name_of(&file)))),
            Request::New => book.new_sketch().map(|file| Some(format!("started {}", name_of(&file)))),
            Request::Open(path) => book.open(path).map(|()| None),
        };
        match outcome {
            Ok(Some(said)) => notice.say(said),
            Ok(None) if notice.failure => notice.say(String::new()),
            Ok(None) => {}
            Err(problem) => notice.fail(last_line(&problem)),
        }
    }
}

/// A file's name without the folders it is in.
fn name_of(file: &std::path::Path) -> String {
    file.file_name().unwrap_or(file.as_os_str()).to_string_lossy().into_owned()
}

/// The last line of what Python raised: its kind and its message.
fn last_line(problem: &str) -> String {
    problem.lines().last().unwrap_or(problem).to_owned()
}

/// Turns the sketchbook once and shows what it drew.
pub fn turn(
    book: NonSend<Book>,
    time: Res<Time<Real>>,
    window: Single<&Window>,
    mut stage: ResMut<Stage>,
    mut status: ResMut<Status>,
    mut notice: ResMut<Notice>,
    mut images: ResMut<Assets<Image>>,
) {
    // The frame is drawn with as many pixels as the window shows it with,
    // unless the command line fixed how many.
    if stage.fixed_scale.is_none() && stage.fit.zoom > 0.0 {
        let scale = (f64::from(stage.fit.zoom) * f64::from(window.scale_factor())).clamp(SCALES.0, SCALES.1);
        // A window dragged to a new size passes through sizes a hair apart.
        let scale = (scale * 1000.0).round() / 1000.0;
        if stage.asked_scale != Some(scale) {
            stage.asked_scale = Some(scale);
            if let Err(problem) = book.show_at(scale) {
                notice.fail(last_line(&problem));
            }
        }
    }

    let events = std::mem::take(&mut stage.pending);
    match book.turn(time.delta_secs_f64(), &events) {
        Ok(Some(pixels)) => {
            let _ = images.insert(stage.image.id(), picture(pixels));
        }
        Ok(None) => {}
        Err(problem) => notice.fail(last_line(&problem)),
    }
    match book.status() {
        Ok(read) => {
            if *status != read {
                *status = read;
            }
        }
        Err(problem) => notice.fail(last_line(&problem)),
    }

    if !notice.failure && notice.remaining > 0.0 {
        notice.remaining -= time.delta_secs();
        if notice.remaining <= 0.0 {
            notice.text.clear();
        }
    }
}

/// Finishes the running sketch when the window closes.
pub fn close(book: NonSend<Book>, mut exits: MessageReader<AppExit>) {
    if exits.read().next().is_some()
        && let Err(problem) = book.close()
    {
        eprintln!("{problem}");
    }
}
