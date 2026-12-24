use std::path::Path;
use std::sync::atomic::AtomicBool;

use crate::{Error, Frame, Info};

/// What a reader says of the file it opened.
#[derive(Debug)]
pub(crate) struct Opened {
    pub(crate) info: Info,
    /// How far from its true time, in seconds, the file's own rounding may
    /// have put a frame.
    pub(crate) rounding: f64,
}

/// An open file, read frame after frame in the order they are shown. It
/// stays on the thread that opened it.
///
/// One case for each way of reading a file, the file deciding which: one
/// that answers [`Error::UnknownFormat`] leaves the file to the next.
#[derive(Debug)]
pub(crate) enum Reader {
    #[cfg(target_os = "macos")]
    Apple(crate::apple::Reader),
}

impl Reader {
    /// Opens the file and stands before its first frame.
    #[cfg(target_os = "macos")]
    pub(crate) fn open(path: &Path, device: &wgpu::Device, queue: &wgpu::Queue) -> Result<(Self, Opened), Error> {
        let (reader, opened) = crate::apple::Reader::open(path, device, queue)?;
        Ok((Self::Apple(reader), opened))
    }

    /// Refuses the file: this system has no reader of its own.
    #[cfg(not(target_os = "macos"))]
    pub(crate) fn open(path: &Path, _device: &wgpu::Device, _queue: &wgpu::Queue) -> Result<(Self, Opened), Error> {
        Err(Error::UnknownFormat {
            path: path.to_owned(),
            reason: "this system has no reader of its own".to_owned(),
        })
    }

    /// Begins again so that the next frame read is one at or before
    /// `time`, with none missing from there on, or the file's first when
    /// there is none before. Gives up early once `closed` is set.
    pub(crate) fn seek(&mut self, time: f64, closed: &AtomicBool) -> Result<(), Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(reader) => reader.seek(time, closed),
            #[cfg(not(target_os = "macos"))]
            _ => unreachable!("no reader of this system has opened a file"),
        }
    }

    /// The next frame, or none at the end of the file.
    pub(crate) fn next(&mut self) -> Result<Option<Frame>, Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(reader) => reader.next(),
            #[cfg(not(target_os = "macos"))]
            _ => unreachable!("no reader of this system has opened a file"),
        }
    }
}
