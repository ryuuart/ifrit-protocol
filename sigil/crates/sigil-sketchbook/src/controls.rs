//! The controls beside the frame, in Bevy's own UI.
//!
//! Under the frame a bar names the sketch, its clock and the frames shown
//! a second, with a button for each request; over the bar a report shows
//! what keeps the sketch from running; at the left is the list of the
//! folder's sketches. None of it is part of a sketch's picture: the frame
//! is fitted into the room these leave.

use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui::Pressed;
use bevy::ui_widgets::{Activate, Button};

use crate::book::Status;
use crate::list;
use crate::stage::{self, Notice, Request, Room, Shown, Stage};

/// The bar's height in logical pixels.
const BAR_HEIGHT: f32 = 30.0;
/// The narrowest the window is made, in logical pixels: the width at which
/// the bar still shows every button.
const NARROWEST: f32 = 360.0;
const GROUND: Color = Color::srgb(0.043, 0.051, 0.063);
pub const PANEL: Color = Color::srgb(0.075, 0.086, 0.106);
const BUTTON: Color = Color::srgb(0.106, 0.122, 0.141);
const HOVERED: Color = Color::srgb(0.165, 0.184, 0.212);
const PRESSED: Color = Color::srgb(0.235, 0.263, 0.302);
pub const CURRENT: Color = Color::srgb(0.137, 0.176, 0.235);
pub const INK: Color = Color::srgb(0.788, 0.820, 0.851);
pub const DIM: Color = Color::srgb(0.490, 0.529, 0.573);
const FAILURE_GROUND: Color = Color::srgb(0.118, 0.063, 0.063);
const FAILURE_INK: Color = Color::srgb(1.0, 0.608, 0.557);

const SMALL: FontSize = FontSize::Px(12.0);

/// What the room says while no sketch is open.
const HINT: &str = "Choose a sketch from the list, drop a Python file here,\nor press Ctrl+N to start a new one.";

/// What the command line settled before the window opened.
#[derive(Resource, Debug)]
pub struct Launch {
    /// The pixels a unit it fixed, if it did.
    pub scale: Option<f64>,
    /// Whether the list of sketches starts shown.
    pub listing: bool,
}

/// What a button asks for when it is activated.
#[derive(Component, Debug)]
pub struct Asks(pub Request);

/// The colour a button has while the pointer is elsewhere.
#[derive(Component, Debug)]
pub struct Resting(pub Color);

/// A text this program writes each frame, by what it says.
#[derive(Component, Debug, Clone, Copy, PartialEq, Eq)]
pub enum Says {
    /// The bar's text: the sketch, its clock, the pace.
    Sketch,
    /// The button that pauses and plays: what pressing it would do.
    Play,
    /// What to do, in the room while no sketch is open.
    Hint,
    /// What keeps the sketch from running.
    Failure,
    /// What was just done.
    Done,
}

/// The panel that reports a failure.
#[derive(Component, Debug)]
pub struct Report;

/// The slip over a corner of the room that says what was just done.
#[derive(Component, Debug)]
pub struct Slip;

/// One line of small text, cut off where its room ends.
pub fn words(text: impl Into<String>, color: Color) -> impl Bundle {
    (
        Text::new(text),
        TextFont::from_font_size(SMALL),
        TextColor(color),
        TextLayout::default().with_no_wrap(),
    )
}

fn button(label: &str, request: Request) -> impl Bundle {
    (
        Button,
        Hovered::default(),
        Asks(request),
        Resting(BUTTON),
        Node {
            padding: UiRect::axes(px(9), px(3)),
            border_radius: BorderRadius::all(px(5)),
            ..default()
        },
        BackgroundColor(BUTTON),
        children![words(label, INK)],
    )
}

/// Builds the window's tree: the list, then the room over the report over
/// the bar.
pub fn setup(mut commands: Commands, mut images: ResMut<Assets<Image>>, launch: Res<Launch>) {
    commands.spawn(Camera2d);
    let image = images.add(stage::blank());

    let room = (
        Room,
        Node {
            width: percent(100),
            flex_grow: 1.0,
            min_height: px(0),
            overflow: Overflow::clip(),
            justify_content: JustifyContent::Center,
            align_items: AlignItems::Center,
            ..default()
        },
        children![
            (
                Shown,
                ImageNode::new(image.clone()),
                Node {
                    position_type: PositionType::Absolute,
                    ..default()
                },
            ),
            (
                Says::Hint,
                Text::new(""),
                TextFont::from_font_size(SMALL),
                TextColor(DIM),
                TextLayout::justify(Justify::Center),
            ),
            (
                Slip,
                Node {
                    display: Display::None,
                    position_type: PositionType::Absolute,
                    left: px(8),
                    bottom: px(8),
                    padding: UiRect::axes(px(9), px(4)),
                    border_radius: BorderRadius::all(px(5)),
                    ..default()
                },
                BackgroundColor(PANEL),
                children![(Says::Done, words("", INK))],
            ),
        ],
    );
    let report = (
        Report,
        Node {
            display: Display::None,
            width: percent(100),
            max_height: percent(45),
            flex_shrink: 0.0,
            padding: UiRect::all(px(10)),
            overflow: Overflow::clip(),
            ..default()
        },
        BackgroundColor(FAILURE_GROUND),
        children![(
            Says::Failure,
            Text::new(""),
            TextFont::from(FontSource::monospace()).with_font_size(SMALL),
            TextColor(FAILURE_INK),
        )],
    );
    let bar = (
        Node {
            width: percent(100),
            height: px(BAR_HEIGHT),
            flex_shrink: 0.0,
            padding: UiRect::horizontal(px(10)),
            column_gap: px(12),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::SpaceBetween,
            overflow: Overflow::clip(),
            ..default()
        },
        BackgroundColor(PANEL),
        children![
            // The text is cut off by the node around it, which gives way
            // to the buttons; a text clips nothing of its own.
            (
                Node {
                    flex_grow: 1.0,
                    flex_shrink: 1.0,
                    flex_basis: px(0),
                    min_width: px(0),
                    overflow: Overflow::clip(),
                    ..default()
                },
                children![(Says::Sketch, words("", INK))],
            ),
            (
                Node {
                    column_gap: px(6),
                    flex_shrink: 0.0,
                    ..default()
                },
                children![
                    button("sketches", Request::List),
                    button("new", Request::New),
                    button("save", Request::Save),
                    button("restart", Request::Restart),
                    (
                        Button,
                        Hovered::default(),
                        Asks(Request::Toggle),
                        Resting(BUTTON),
                        Node {
                            padding: UiRect::axes(px(9), px(3)),
                            border_radius: BorderRadius::all(px(5)),
                            ..default()
                        },
                        BackgroundColor(BUTTON),
                        children![(Says::Play, words("pause", INK))],
                    ),
                ],
            ),
        ],
    );
    commands.spawn((
        Node {
            width: percent(100),
            height: percent(100),
            // The tree is as large as the window, never as large as its
            // longest line of text would make it.
            min_width: px(0),
            min_height: px(0),
            overflow: Overflow::clip(),
            ..default()
        },
        BackgroundColor(GROUND),
        children![
            list::panel(),
            (
                Node {
                    flex_grow: 1.0,
                    min_width: px(0),
                    height: percent(100),
                    flex_direction: FlexDirection::Column,
                    ..default()
                },
                children![room, report, bar],
            ),
        ],
    ));
    commands.insert_resource(Stage::new(image, launch.scale, launch.listing));
}

/// Passes on what an activated button asks for.
pub fn asked(activate: On<Activate>, asks: Query<&Asks>, mut requests: MessageWriter<Request>) {
    if let Ok(asks) = asks.get(activate.entity) {
        requests.write(asks.0.clone());
    }
}

/// Shows which button the pointer is over and which is held down.
pub fn tint(mut buttons: Query<(&Hovered, Has<Pressed>, &Resting, &mut BackgroundColor), With<Button>>) {
    for (hovered, pressed, resting, mut color) in &mut buttons {
        let wanted = match (pressed, hovered.get()) {
            (true, _) => PRESSED,
            (false, true) => HOVERED,
            (false, false) => resting.0,
        };
        if color.0 != wanted {
            color.0 = wanted;
        }
    }
}

/// Writes the bar, the report, the hint and the window's title from what
/// the sketchbook last said.
#[allow(clippy::too_many_arguments)]
pub fn describe(
    status: Res<Status>,
    notice: Res<Notice>,
    time: Res<Time<Real>>,
    mut window: Single<&mut Window>,
    mut texts: Query<(&mut Text, &Says)>,
    mut report: Single<&mut Node, (With<Report>, Without<Slip>)>,
    mut slip: Single<&mut Node, (With<Slip>, Without<Report>)>,
    mut pace: Local<f32>,
) {
    // The pace is evened out over about half a second of frames.
    let seconds = time.delta_secs();
    if seconds > 0.0 {
        let weight = (seconds / 0.5).min(1.0);
        *pace += (1.0 / seconds - *pace) * weight;
    }

    let said = if status.name.is_empty() {
        String::new()
    } else {
        format!("{}    {:.1}s    {:.0} fps", status.name, status.time, *pace)
    };
    // A failure of this program's own comes before the sketch's.
    let failure = match (&status.error, notice.failure) {
        (_, true) => notice.text.as_str(),
        (Some(error), false) => error.as_str(),
        (None, false) => "",
    };
    let done = if notice.failure { "" } else { notice.text.as_str() };
    for (mut text, says) in &mut texts {
        let wanted = match says {
            Says::Sketch => said.as_str(),
            Says::Play if status.playing => "pause",
            Says::Play => "play",
            Says::Hint if status.path.is_none() => HINT,
            Says::Hint => "",
            Says::Failure => failure,
            Says::Done => done,
        };
        // A text is changed only where it differs, so that nothing is
        // laid out again for words that stand.
        if text.0 != wanted {
            text.0 = wanted.to_owned();
        }
    }
    show(&mut report, !failure.is_empty());
    show(&mut slip, !done.is_empty());

    let title = if status.name.is_empty() {
        "sketchbook".to_owned()
    } else {
        format!("{} · sketchbook", status.name)
    };
    if window.title != title {
        window.title = title;
    }
}

/// Lays a node out or leaves it out.
fn show(node: &mut Node, shown: bool) {
    let display = if shown { Display::Flex } else { Display::None };
    if node.display != display {
        node.display = display;
    }
}

/// The window's size in logical pixels for a sketch of this size: the
/// sketch with the bar under it and, while it is shown, the list beside
/// it, and never narrower than the bar's buttons.
pub fn window_size(width: f32, height: f32, listing: bool) -> (f32, f32) {
    let list = if listing { list::WIDTH } else { 0.0 };
    (width.max(NARROWEST) + list, height + BAR_HEIGHT)
}

/// Gives the window the size of the sketch that was opened, or of the
/// size the running sketch now declares, with the bar under it and the
/// list beside it; showing or hiding the list widens or narrows the
/// window by the list, so the frame keeps the room it had.
pub fn resize(
    status: Res<Status>,
    stage: Res<Stage>,
    mut window: Single<&mut Window>,
    mut sized_for: Local<(u64, f32, f32)>,
    mut listing: Local<bool>,
) {
    let wanted = (status.opened, status.width, status.height);
    if *sized_for != wanted {
        *sized_for = wanted;
        *listing = stage.listing;
        let (width, height) = window_size(status.width, status.height, stage.listing);
        window.resolution.set(width, height);
    } else if *listing != stage.listing {
        *listing = stage.listing;
        let change = if stage.listing { list::WIDTH } else { -list::WIDTH };
        let width = (window.resolution.width() + change).max(NARROWEST);
        let height = window.resolution.height();
        window.resolution.set(width, height);
    }
}
