//! A video file's frames on the graphics device: the frame for a time, as
//! a texture, and frames written out as a video file.
//!
//! A [`Video`] is an open file. It says what the file is ([`Info`]) and
//! answers the frame for a time on the file's own timeline as a [`Frame`],
//! a wgpu texture: [`Video::frame`] exactly, waiting for it, which is what
//! a still or an export asks, and [`Video::try_frame`] without waiting,
//! which is what a live window asks. A thread of the video's own reads
//! ahead of what was asked for.
//!
//! [`Moments`] is an open file shown at several times at once, with a
//! [`Video`] for each of them.
//!
//! A [`Playback`] is the arithmetic between a clock and that timeline:
//! where a video that loops, runs at another rate, is paused or was sought
//! stands at a moment of the caller's clock. It knows no file and no
//! device.
//!
//! A [`Writer`] makes a file of frames handed to it one after another, as
//! textures or as bytes: an mp4, a mov, a WebM, or a clip small enough to
//! share, an animated WebP or a GIF, as its name says, sized, timed and
//! coded as its [`Settings`] ask.
//!
//! On a Mac the frames are decoded by AVFoundation into surfaces the
//! graphics device reads where they lie, so no pixel crosses the
//! processor. A file it does not know, such as WebM, and any file on
//! another system, is decoded by the program `ffmpeg`, whose pictures are
//! uploaded; where that is not installed the file is refused with
//! [`Error::MissingProgram`]. Writing is divided in the same way, but that an
//! animated WebP is coded in this process and needs no program.

// The tests' own helper, which the tests of the interface share, calls the
// crate by its name.
#[cfg(all(test, target_os = "macos"))]
extern crate self as sigil_video;

#[cfg(target_os = "macos")]
#[allow(unsafe_code)]
mod apple;
mod clip;
mod closing;
mod coding;
#[cfg(all(test, target_os = "macos"))]
#[path = "../tests/common/mod.rs"]
mod common;
mod conform;
mod deliver;
mod encoder;
mod error;
mod ffmpeg;
mod moments;
mod playback;
mod reader;
mod rows;
mod shrink;
mod source;
mod timeline;
mod unfinished;
mod video;
mod writer;

pub use coding::{Coding, Usual};
pub use error::Error;
pub use moments::Moments;
pub use playback::Playback;
pub use video::{Frame, Info, Video};
pub use wgpu;
pub use writer::{Settings, Writer, Written};
