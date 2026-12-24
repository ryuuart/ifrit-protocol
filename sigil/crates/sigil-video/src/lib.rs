//! A video file's frames on the graphics device: the frame for a time, as
//! a texture.
//!
//! A [`Video`] is an open file. It says what the file is ([`Info`]) and
//! answers the frame for a time on the file's own timeline as a [`Frame`],
//! a wgpu texture: [`Video::frame`] exactly, waiting for it, which is what
//! a still or an export asks, and [`Video::try_frame`] without waiting,
//! which is what a live window asks. A thread of the video's own reads
//! ahead of what was asked for.
//!
//! A [`Playback`] is the arithmetic between a clock and that timeline:
//! where a video that loops, runs at another rate, is paused or was sought
//! stands at a moment of the caller's clock. It knows no file and no
//! device.
//!
//! On a Mac the frames are decoded by AVFoundation into surfaces the
//! graphics device reads where they lie, so no pixel crosses the
//! processor. On any other system every file is refused with
//! [`Error::UnknownFormat`].

#[cfg(target_os = "macos")]
#[allow(unsafe_code)]
mod apple;
#[cfg(target_os = "macos")]
mod conform;
mod error;
mod playback;
mod reader;
mod timeline;
mod video;

pub use error::Error;
pub use playback::Playback;
pub use video::{Frame, Info, Video};
pub use wgpu;
