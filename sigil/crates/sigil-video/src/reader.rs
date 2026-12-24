use std::sync::Arc;

use crate::closing::Closing;
use crate::source::Source;
use crate::{Error, Frame, Info};

/// The least rounding any time is allowed, in seconds, for one worked out
/// in floating point.
const ROUNDING: f64 = 1e-6;

/// What a reader says of the file it opened.
#[derive(Debug)]
pub(crate) struct Opened {
    pub(crate) info: Info,
    /// How far from its true time, in seconds, the file's own rounding may
    /// have put a frame.
    pub(crate) rounding: f64,
}

impl Opened {
    /// What is said of a file whose pictures have a clock of `ticks` to a
    /// second, its length freed of the rounding it was written with.
    pub(crate) fn new(mut info: Info, ticks: f64) -> Self {
        info.duration = whole_frames(info.duration, info.frame_rate, ticks);
        Self {
            rounding: rounding(ticks, info.frame_rate),
            info,
        }
    }
}

/// An open file, read frame after frame in the order they are shown. It
/// stays on the thread that opened it.
///
/// One case for each way of reading a file, the file deciding which: one
/// that answers [`Error::UnknownFormat`] leaves the file to the next.
#[derive(Debug)]
#[allow(clippy::large_enum_variant, reason = "a video has one, on its thread's stack, and it is never moved about")]
pub(crate) enum Reader {
    #[cfg(target_os = "macos")]
    Apple(crate::apple::Reader, Source),
    Ffmpeg(crate::ffmpeg::Reader),
}

impl Reader {
    /// Opens the file and stands before its first frame. Reading gives up
    /// early once `closing` says so.
    pub(crate) fn open(
        source: Source,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        closing: &Arc<Closing>,
    ) -> Result<(Self, Opened), Error> {
        #[cfg(target_os = "macos")]
        match crate::apple::Reader::open(source.path(), device, queue, closing) {
            Err(Error::UnknownFormat { .. }) => {}
            opened => {
                let (reader, opened) = opened?;
                // The system takes a file by its path alone, and holds it
                // open from then on.
                source.still_there()?;
                return Ok((Self::Apple(reader, source), opened));
            }
        }
        let (reader, opened) = crate::ffmpeg::Reader::open(source, device, queue, closing)?;
        Ok((Self::Ffmpeg(reader), opened))
    }

    /// Begins again so that the next frame read is one at or before
    /// `time`, with none missing from there on, or the file's first when
    /// there is none before.
    pub(crate) fn seek(&mut self, time: f64) -> Result<(), Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(reader, source) => {
                source.unchanged()?;
                reader.seek(time)
            }
            Self::Ffmpeg(reader) => reader.seek(time),
        }
    }

    /// The next frame, or none at the end of the file.
    pub(crate) fn next(&mut self) -> Result<Option<Frame>, Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(reader, _) => reader.next(),
            Self::Ffmpeg(reader) => reader.next(),
        }
    }
}

/// How far a frame's time in a file may be from its true one: half a tick
/// of the file's clock, of `ticks` to a second, where the frames' times had
/// to be rounded to it. They had to where the clock is finer than the
/// frames, or is not and yet does not tick a whole number of times for
/// each. One that ticks once or twice a frame was made for them, and
/// rounded nothing. The least rounding comes on top, for a time that falls
/// on half a tick.
fn rounding(ticks: f64, frame_rate: f64) -> f64 {
    let each = ticks / frame_rate;
    let rounded = each > 4.0 || each > 1.5 && (each - each.round()).abs() > 1e-3;
    if rounded { 0.5 / ticks + ROUNDING } else { ROUNDING }
}

/// A file's length as the whole number of frames it is of, where it says so
/// but for its rounding, so that a file that loops comes round when its last
/// frame is over and not a hair later, round after round.
///
/// A length is told by a clock that has a tick of a thousandth of a second
/// in many formats, however fine the pictures' own is, and in others by
/// theirs. The last frame's start and its length may each be off by half a
/// tick. Where that could be half a frame nothing can be told from it, and
/// nor can it where the clock is as coarse as a GIF's, which leaves the
/// frame rate itself a guess.
fn whole_frames(length: f64, frame_rate: f64, ticks: f64) -> f64 {
    let rounded = rounding(ticks, frame_rate) > ROUNDING;
    let off = if rounded { (1.0 / ticks).max(1e-3) } else { 1e-3 } + ROUNDING;
    let whole = (length * frame_rate).round() / frame_rate;
    let told = off < 2e-3 && off * frame_rate < 0.5;
    if told && whole > 0.0 && (whole - length).abs() <= off { whole } else { length }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A length is a whole number of frames where it was only rounded, and
    /// stays what it is where it was not or that cannot be told.
    #[test]
    fn a_length_is_freed_of_its_rounding_alone() {
        let film = 24000.0 / 1001.0;
        for (length, frame_rate, ticks, whole) in [
            (1.667, 60.0, 1000.0, 100.0 / 60.0),
            (2.085, film, 1000.0, 50.0 / film),
            (1.667, 60.0, 15360.0, 100.0 / 60.0),
            // The pictures' clock rounds nothing, and the file's does.
            (1.034, 30.0, 30.0, 31.0 / 30.0),
            // A GIF is as long as it says.
            (1.03, 29.97, 100.0, 1.03),
            // Its sound goes on past its last frame.
            (1.68, 60.0, 1000.0, 1.68),
            // A tick is half a frame.
            (0.9995, 1000.0, 1000.0, 0.9995),
            (1.0, 0.0, 1000.0, 1.0),
            (1.25, 30.0, 0.0, 1.25),
        ] {
            assert_eq!(whole_frames(length, frame_rate, ticks), whole, "{length} at {frame_rate}");
        }
    }

    /// Half a tick is allowed for only where times had to be rounded.
    #[test]
    fn a_time_may_be_off_where_the_clock_does_not_fit_the_frames() {
        for (ticks, frame_rate, rounded) in [
            (30.0, 30.0, false),
            (24000.0, 24000.0 / 1001.0, true),
            (600.0, 24000.0 / 1001.0, true),
            (100.0, 30.0, true),
            (100.0, 25.0, false),
            (100.0, 50.0, false),
            (60.0, 30.0, false),
        ] {
            assert_eq!(rounding(ticks, frame_rate) > ROUNDING, rounded, "{ticks} ticks at {frame_rate}");
        }
    }
}
