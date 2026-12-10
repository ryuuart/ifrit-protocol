//! The window Sigil sketches run in.
//!
//! This program is a Bevy app that hosts a Python interpreter. The
//! interpreter runs the sketch, through the `sigil` package's own
//! sketchbook; Bevy opens the window, reads the pointer and the keys,
//! shows each frame the sketch draws and puts controls beside it. The two
//! meet in [`book`], and nowhere else.

use std::process::ExitCode;

use bevy::app::OnAppExitSystems;
use bevy::log::{Level, LogPlugin};
use bevy::prelude::*;
use bevy::window::WindowResolution;

mod arguments;
mod book;
mod controls;
mod environment;
mod fit;
mod input;
mod list;
mod stage;

fn main() -> ExitCode {
    let arguments = match arguments::read(std::env::args().skip(1)) {
        Ok(Some(arguments)) => arguments,
        Ok(None) => {
            print!("{}", arguments::USAGE);
            return ExitCode::SUCCESS;
        }
        Err(refusal) => {
            eprintln!("{refusal}");
            return ExitCode::from(2);
        }
    };
    // The interpreter is started on this thread, which is also the one
    // Bevy runs the systems that call it on.
    let started = book::Book::start(&arguments).and_then(|book| book.status().map(|status| (book, status)));
    let (book, status) = match started {
        Ok(started) => started,
        Err(problem) => {
            eprintln!("{problem}");
            return ExitCode::FAILURE;
        }
    };

    let listing = status.path.is_none();
    let (width, height) = controls::window_size(status.width, status.height, listing);
    let mut resolution = WindowResolution::default();
    resolution.set(width, height);
    let window = Window {
        title: "sketchbook".to_owned(),
        resolution,
        ..default()
    };
    App::new()
        .add_plugins(
            DefaultPlugins
                .set(WindowPlugin {
                    primary_window: Some(window),
                    ..default()
                })
                // The terminal is the sketch's: what it prints is not
                // mixed with this program's own progress.
                .set(LogPlugin {
                    level: Level::WARN,
                    ..default()
                }),
        )
        .insert_non_send(book)
        .insert_resource(controls::Launch {
            scale: arguments.scale,
            listing,
        })
        .insert_resource(status)
        .init_resource::<stage::Notice>()
        .init_resource::<list::Listed>()
        .add_message::<stage::Request>()
        .add_observer(controls::asked)
        .add_systems(Startup, controls::setup)
        .add_systems(
            Update,
            (
                (input::pointer, input::keys, input::dropped),
                stage::place,
                stage::serve,
                stage::turn,
                (controls::describe, controls::resize, controls::tint, list::read_folder, list::scroll),
                list::show,
            )
                .chain(),
        )
        // Bevy asks for the exit in this schedule when the window closes;
        // the sketch is finished in the set that runs after the asking.
        .add_systems(Last, stage::close.in_set(OnAppExitSystems))
        .run();
    ExitCode::SUCCESS
}
