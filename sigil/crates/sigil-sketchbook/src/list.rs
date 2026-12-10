//! The list of the folder's sketches, beside the frame.
//!
//! The list holds the files the sketchbook says declare a sketch. It is
//! read again every so often while it is shown, so a file saved into the
//! folder appears in it, and choosing an entry asks for that file to be
//! opened.

use std::path::PathBuf;

use bevy::input::mouse::{MouseScrollUnit, MouseWheel};
use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::ui_widgets::Button;

use crate::book::{Book, Status};
use crate::controls::{Asks, CURRENT, DIM, INK, PANEL, Resting, words};
use crate::stage::{Request, Stage};

/// The list's width in logical pixels.
pub const WIDTH: f32 = 220.0;
/// Seconds between two readings of the folder.
const LISTING_PERIOD: f32 = 0.5;
/// Logical pixels one notch of a mouse wheel moves the list.
const WHEEL_LINE: f32 = 24.0;

/// The panel that lists the folder's sketches, and the node its entries
/// are children of.
#[derive(Component, Debug)]
pub struct Panel;
#[derive(Component, Debug)]
pub struct Entries;

/// The folder's sketches as last read, and which of them the entries show
/// as open.
#[derive(Resource, Debug, Default)]
pub struct Listed {
    files: Vec<PathBuf>,
    open: Option<PathBuf>,
    /// Seconds until the folder is read again.
    wait: f32,
    /// Whether the entries on screen are behind `files` and `open`.
    stale: bool,
}

/// The list's node, left out of the layout until the list is shown.
pub fn panel() -> impl Bundle {
    (
        Panel,
        Node {
            display: Display::None,
            width: px(WIDTH),
            height: percent(100),
            flex_shrink: 0.0,
            flex_direction: FlexDirection::Column,
            ..default()
        },
        BackgroundColor(PANEL),
        children![(
            Entries,
            Node {
                width: percent(100),
                flex_grow: 1.0,
                min_height: px(0),
                flex_direction: FlexDirection::Column,
                padding: UiRect::vertical(px(6)),
                overflow: Overflow::scroll_y(),
                ..default()
            },
        )],
    )
}

/// Reads the folder's sketches every so often while the list is shown.
pub fn read_folder(
    book: NonSend<Book>,
    status: Res<Status>,
    stage: Res<Stage>,
    time: Res<Time<Real>>,
    mut listed: ResMut<Listed>,
) {
    if !stage.listing {
        // The list is read at once the next time it is shown.
        listed.wait = 0.0;
        return;
    }
    if listed.open != status.path {
        listed.open.clone_from(&status.path);
        listed.stale = true;
        listed.wait = 0.0;
    }
    listed.wait -= time.delta_secs();
    if listed.wait > 0.0 {
        return;
    }
    listed.wait = LISTING_PERIOD;
    if let Ok(files) = book.sketches()
        && files != listed.files
    {
        listed.files = files;
        listed.stale = true;
    }
}

/// Shows or hides the list and writes its entries when they changed.
pub fn show(
    mut commands: Commands,
    stage: Res<Stage>,
    mut listed: ResMut<Listed>,
    mut panel: Single<&mut Node, With<Panel>>,
    entries: Single<Entity, With<Entries>>,
) {
    let display = if stage.listing { Display::Flex } else { Display::None };
    if panel.display != display {
        panel.display = display;
    }
    if !listed.stale {
        return;
    }
    listed.stale = false;
    commands.entity(*entries).despawn_children();
    if listed.files.is_empty() {
        commands.entity(*entries).with_child((
            Node {
                padding: UiRect::axes(px(12), px(4)),
                ..default()
            },
            words("No sketches in this folder yet.", DIM),
        ));
    }
    for file in &listed.files {
        let current = listed.open.as_ref() == Some(file);
        let resting = if current { CURRENT } else { PANEL };
        let name = file.file_stem().map(|stem| stem.to_string_lossy().into_owned()).unwrap_or_default();
        commands.entity(*entries).with_child((
            Button,
            Hovered::default(),
            Asks(Request::Open(file.clone())),
            Resting(resting),
            Node {
                width: percent(100),
                flex_shrink: 0.0,
                padding: UiRect::axes(px(12), px(4)),
                ..default()
            },
            BackgroundColor(resting),
            children![words(name, if current { INK } else { DIM })],
        ));
    }
}

/// Moves the list with the mouse wheel while the pointer is over it.
pub fn scroll(
    mut wheels: MessageReader<MouseWheel>,
    stage: Res<Stage>,
    window: Single<&Window>,
    mut entries: Single<(&mut ScrollPosition, &ComputedNode), With<Entries>>,
) {
    let over = stage.listing && window.cursor_position().is_some_and(|cursor| cursor.x < WIDTH);
    let (position, computed) = &mut *entries;
    let most = ((computed.content_size().y - computed.size().y) * computed.inverse_scale_factor()).max(0.0);
    for wheel in wheels.read() {
        if !over {
            continue;
        }
        let moved = match wheel.unit {
            MouseScrollUnit::Line => wheel.y * WHEEL_LINE,
            MouseScrollUnit::Pixel => wheel.y,
        };
        position.y = (position.y - moved).clamp(0.0, most);
    }
}
