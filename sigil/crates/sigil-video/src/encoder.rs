use std::path::Path;
use std::sync::Arc;

use crate::Error;
use crate::clip::Take;
use crate::closing::Closing;
use crate::coding::Plan;
use crate::deliver::Deliver;

/// Takes frames on the caller's thread as they are when they are given, and
/// makes pictures of them for an [`Encoder`] on another.
///
/// This and the two below have one case for each way of writing a file.
#[derive(Debug)]
pub(crate) enum Intake {
    #[cfg(target_os = "macos")]
    Apple(crate::apple::Intake),
    Rows(crate::rows::Intake),
}

/// A frame on its way to being coded, which the device may still be
/// drawing.
#[derive(Debug)]
pub(crate) enum Picture {
    #[cfg(target_os = "macos")]
    Apple(crate::apple::Drawn),
    Rows(crate::rows::Drawn),
}

/// Codes pictures into a file. It stays on the thread it was started on,
/// and one let go before it is finished stops writing.
#[derive(Debug)]
pub(crate) enum Encoder {
    #[cfg(target_os = "macos")]
    Apple(crate::apple::Encoder),
    Ffmpeg(crate::ffmpeg::Encoder),
    Clip(Box<crate::clip::Encoder>),
}

impl Intake {
    pub(crate) fn new(path: &Path, plan: &Plan) -> Result<Self, Error> {
        #[cfg(target_os = "macos")]
        if plan.by_the_system {
            return crate::apple::Intake::new(path, plan).map(Self::Apple);
        }
        let _ = path;
        Ok(Self::Rows(crate::rows::Intake::new(plan)))
    }

    /// Hands the device the work that makes a picture of `frame`.
    pub(crate) fn texture(
        &mut self,
        deliver: &Deliver,
        queue: &wgpu::Queue,
        frame: &wgpu::Texture,
    ) -> Result<Picture, Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(intake) => intake.texture(deliver, queue, frame).map(Picture::Apple),
            Self::Rows(intake) => Ok(Picture::Rows(intake.texture(deliver, queue, frame))),
        }
    }

    /// Makes a picture of rows of red, green, blue and alpha, the colour
    /// not multiplied by it.
    pub(crate) fn pixels(&mut self, rgba: &[u8]) -> Result<Picture, Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(intake) => intake.pixels(rgba).map(Picture::Apple),
            Self::Rows(intake) => Ok(Picture::Rows(intake.pixels(rgba))),
        }
    }
}

impl Encoder {
    /// Begins the file at `unfinished`, of the video that is to be at
    /// `path`. Writing gives up early once `closing` says so.
    pub(crate) fn start(path: &Path, unfinished: &Path, plan: &Plan, closing: &Arc<Closing>) -> Result<Self, Error> {
        #[cfg(target_os = "macos")]
        if plan.by_the_system {
            return crate::apple::Encoder::start(path, unfinished, plan, closing).map(Self::Apple);
        }
        if plan.container.is_clip() {
            return crate::clip::Encoder::start(path, unfinished, plan, closing).map(|encoder| Self::Clip(Box::new(encoder)));
        }
        crate::ffmpeg::Encoder::start(path, unfinished, plan, closing).map(Self::Ffmpeg)
    }

    /// Codes the next frame, once the device has drawn it.
    pub(crate) fn write(&mut self, picture: Picture) -> Result<(), Error> {
        match (self, picture) {
            #[cfg(target_os = "macos")]
            (Self::Apple(encoder), Picture::Apple(drawn)) => encoder.write(&drawn),
            (Self::Ffmpeg(encoder), Picture::Rows(drawn)) => encoder.write(&drawn),
            (Self::Clip(encoder), Picture::Rows(drawn)) => encoder.write(&drawn),
            #[cfg(target_os = "macos")]
            _ => unreachable!("one plan chose both the intake and the encoder"),
        }
    }

    /// Codes what is still held back and closes the file, and answers how a
    /// clip was coded. The attempts that takes are `told` as they begin.
    pub(crate) fn finish(self, told: &dyn Fn(u32)) -> Result<Option<Take>, Error> {
        match self {
            #[cfg(target_os = "macos")]
            Self::Apple(encoder) => encoder.finish().map(|()| None),
            Self::Ffmpeg(encoder) => encoder.finish().map(|()| None),
            Self::Clip(encoder) => encoder.finish(told).map(Some),
        }
    }
}

/// Waits until the device has done the work `submitted` stands for, which
/// lies before all that is submitted after it.
pub(crate) fn wait(device: &wgpu::Device, submitted: &wgpu::SubmissionIndex) -> Result<(), Error> {
    let until = wgpu::PollType::Wait {
        submission_index: Some(submitted.clone()),
        timeout: None,
    };
    device.poll(until).map(drop).map_err(|problem| Error::Device {
        reason: format!("it stopped answering: {problem}"),
    })
}
