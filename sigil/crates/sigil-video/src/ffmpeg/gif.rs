//! What `ffmpeg` is told to write a GIF, which takes it two passes over the
//! frames.

use std::path::Path;
use std::sync::Arc;

use super::encoder::{Encoder, given};
use super::program::file_name;
use crate::Error;
use crate::closing::Closing;
use crate::coding::{Coding, Plan};

/// Finds out whether the `ffmpeg` that is installed writes GIFs.
pub(crate) fn ready(path: &Path) -> Result<(), Error> {
    super::encoder::ready(path, Coding::Gif)
}

/// Starts the pass that finds the colours of a clip, at most `colors` of
/// them, and writes them to the file `to`. One is kept for what is clear
/// where the clip has alpha.
pub(crate) fn finding_colors(
    path: &Path,
    plan: &Plan,
    colors: u32,
    to: &Path,
    closing: &Arc<Closing>,
) -> Result<Encoder, Error> {
    let mut command = given(plan);
    let clear = u8::from(plan.has_alpha());
    command.args(["-vf", &format!("palettegen=max_colors={colors}:reserve_transparent={clear}")]);
    command.args(["-f", "rawvideo", "-pixel_format", "bgra"]).arg(file_name(to));
    Encoder::run(path, command, closing)
}

/// Starts the pass that writes a clip in the colours of the file `colors`,
/// whose last frame lasts for `last` hundredths of a second.
pub(crate) fn coding(
    path: &Path,
    plan: &Plan,
    colors: &Path,
    last: i32,
    to: &Path,
    closing: &Arc<Closing>,
) -> Result<Encoder, Error> {
    let mut command = given(plan);
    // They come as a picture of 16 by 16 pixels, however many they are.
    command.args(["-f", "rawvideo", "-pixel_format", "bgra", "-video_size", "16x16", "-i"]).arg(file_name(colors));
    // The pattern that stands for the colours between those there are keeps
    // its place from frame to frame, so what stands still does and is
    // written once, and it repeats, which the file's coding makes small. A
    // spread of the error to the pixels around does neither.
    command.args(["-lavfi", "paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle:alpha_threshold=128"]);
    // Each picture is written once, at the time its place in line says.
    command.args(["-fps_mode", "passthrough", "-f", "gif", "-final_delay", &last.to_string()]).arg(file_name(to));
    Encoder::run(path, command, closing)
}
