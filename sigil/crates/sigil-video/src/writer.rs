use std::path::{Path, PathBuf};
use std::ops::ControlFlow;
use std::sync::{Arc, Mutex, PoisonError};
use std::sync::mpsc::{Receiver, Sender, SyncSender, channel, sync_channel};
use std::thread::{self, JoinHandle};

use crate::clip::Take;
use crate::closing::Closing;
use crate::coding::{Container, Plan};
use crate::deliver::Deliver;
use crate::encoder::{Encoder, Intake, Picture};
use crate::shrink::shrink;
use crate::unfinished::Unfinished;
use crate::{Coding, Error, Usual};

/// How many frames may wait to be coded before one more waits for its turn.
const WAITING: usize = 2;

/// What video to write.
#[derive(Clone, Debug, PartialEq)]
pub struct Settings {
    /// How many pixels across the picture in every frame is. It need not be
    /// a whole number, as of something drawn at a scale it often is not: a
    /// frame then has as many as hold all of it, and the file only those that
    /// it fills.
    pub width: f64,
    /// How many pixels down the picture in every frame is, in the same way.
    pub height: f64,
    /// How many pixels across the frames are in the file, which are then
    /// made smaller and keep their shape, or none for as many as they have.
    /// The file has as many rows as they then fill, and of H.264 and HEVC,
    /// which take an even height, the even number below.
    pub written_width: Option<u32>,
    /// How many frames there are and how many seconds they fill, a
    /// fraction, so that a rate such as 30000 frames in 1001 seconds is
    /// exact.
    pub frame_rate: (u32, u32),
    /// How the pictures are coded, or none for what files of the name's
    /// kind usually hold: H.264 in an mp4, VP9 in a webm, a GIF in a gif,
    /// a WebP in a webp, and in a mov ProRes 4444 where alpha is kept and HEVC where it is
    /// not.
    pub coding: Option<Coding>,
    /// Whether alpha is kept where the coding can keep it. Where it is not
    /// kept, frames are seen over black.
    pub keep_alpha: bool,
    /// How many bits a second of the video may take, about, or none for
    /// what its size and frame rate need. ProRes 4444, GIF and WebP take
    /// none.
    pub bit_rate: Option<u32>,
    /// How good a clip is, a GIF or a WebP, from 0, the smallest file, to 1,
    /// at which a WebP loses nothing and a GIF only colours; or none for
    /// one in which what is lost is hardly seen.
    pub quality: Option<f64>,
    /// How many bytes a clip may have at most, or none for as many as it
    /// takes. One that has more is made less good, then of fewer frames a
    /// second, then of fewer pixels, each only as far as that has to go, and
    /// what became of it is in [`Written`].
    pub most_bytes: Option<u64>,
    /// How many frames are to come, or none where that is not known. The
    /// frames of a GIF, and of a clip that has a number of bytes to keep to,
    /// are kept on the disk until it is made, and where they would find no
    /// room there it is refused before the first.
    pub expected_frames: Option<u64>,
}

impl Settings {
    /// Frames of this size at this rate, coded as files of the name's kind
    /// usually are, with alpha where that can keep it.
    pub fn new(width: impl Into<f64>, height: impl Into<f64>, frame_rate: (u32, u32)) -> Self {
        Self {
            width: width.into(),
            height: height.into(),
            written_width: None,
            frame_rate,
            coding: None,
            keep_alpha: true,
            bit_rate: None,
            quality: None,
            most_bytes: None,
            expected_frames: None,
        }
    }
}

/// What a [`Writer`] wrote.
#[derive(Clone, Debug, PartialEq)]
pub struct Written {
    /// How many pixels across its frames are.
    pub width: u32,
    /// How many pixels down its frames are.
    pub height: u32,
    /// How many frames there are and how many seconds they fill, a
    /// fraction.
    pub frame_rate: (u32, u32),
    /// How many frames the file holds: each that was given, once, or of a
    /// clip that was to be small one of every few.
    pub frames: u64,
    /// How long it is, in seconds.
    pub duration: f64,
    /// How many bytes the file has.
    pub bytes: u64,
    /// How its pictures are coded.
    pub coding: Coding,
    /// How good a clip is, from 0 to 1, and none for a video.
    pub quality: Option<f64>,
    /// Whether its frames may be seen through.
    pub has_alpha: bool,
}

/// A video file being written, frame after frame.
///
/// The k-th frame given stands at k over the frame rate, whenever it was
/// given. A frame is taken as it is at the call, so the texture or the
/// bytes it was given as may be drawn over at once; coding it is the work
/// of a thread of the writer's own. Where that falls a few frames behind,
/// giving another waits for it.
///
/// The file is at its path only once [`finish`](Self::finish) has answered,
/// in place of any that was there. Until then it is written under a hidden
/// name beside it, and a writer dropped without being finished removes
/// that, ends any program it ran, and waits until both are done.
#[derive(Debug)]
pub struct Writer {
    path: PathBuf,
    plan: Plan,
    intake: Intake,
    /// The pass that draws a texture for the encoder, made for the device
    /// of the first one.
    deliver: Option<Deliver>,
    frames: u64,
    /// Where pictures go to be coded, until no more are to come.
    pictures: Option<SyncSender<Picture>>,
    coding: Option<JoinHandle<Result<Option<Take>, Error>>>,
    /// Which attempt the thread begins to make a clip as small as it is to
    /// be. It is guarded only so that a writer may be shared.
    attempts: Mutex<Receiver<u32>>,
    closing: Arc<Closing>,
    /// Why no more frames are taken.
    failed: Option<Error>,
    unfinished: Option<Unfinished>,
}

impl Writer {
    /// Whether the name of `path` says a kind of file that is written, for
    /// a caller that writes other files too.
    pub fn knows(path: impl AsRef<Path>) -> bool {
        Container::of(path.as_ref()).is_ok()
    }

    /// What is to be given of a run at `frame_rate` for a file at `path`,
    /// where nobody has said: all of it for a video, and for a clip, a GIF or
    /// a WebP, as much as makes one that is small. The writer itself leaves
    /// out nothing unasked.
    pub fn usual(path: impl AsRef<Path>, frame_rate: (u32, u32)) -> Result<Usual, Error> {
        Container::of(path.as_ref()).map(|container| container.usual_of(frame_rate))
    }

    /// Begins a video at `path`, whose name says what kind of file it is:
    /// it ends in `.mp4`, `.mov`, `.webm`, `.gif` or `.webp`. What cannot be written
    /// there, or not as `settings` ask, is refused here.
    pub fn create(path: impl AsRef<Path>, settings: &Settings) -> Result<Self, Error> {
        let path = path.as_ref().to_owned();
        let plan = Plan::of(&path, settings)?;
        Self::begin(path, plan)
    }

    /// Begins what has been planned.
    pub(crate) fn begin(path: PathBuf, plan: Plan) -> Result<Self, Error> {
        let unfinished = Unfinished::beside(&path, plan.container.extension())?;
        let intake = Intake::new(&path, &plan)?;
        let closing = Arc::new(Closing::default());
        let (pictures, given) = sync_channel(WAITING);
        let (answer, started) = sync_channel(1);
        let (told, attempts) = channel();
        let coding = {
            let (path, file, closing) = (path.clone(), unfinished.path().to_owned(), Arc::clone(&closing));
            thread::Builder::new().name("sigil video writer".to_owned()).spawn(move || {
                // The encoder is started here because it stays on the
                // thread it was started on.
                let encoder = match Encoder::start(&path, &file, &plan, &closing) {
                    Ok(encoder) => encoder,
                    Err(problem) => {
                        let _ = answer.send(Err(problem));
                        return Ok(None);
                    }
                };
                let _ = answer.send(Ok(()));
                write(encoder, &given, &closing, &told)
            })
        }
        .map_err(|problem| Error::Encode {
            path: path.clone(),
            reason: format!("no thread could be started to write it: {problem}"),
        })?;
        let started = started.recv().unwrap_or_else(|_| Err(stopped(&path)));
        let writer = Self {
            path,
            plan,
            intake,
            deliver: None,
            frames: 0,
            pictures: Some(pictures),
            coding: Some(coding),
            attempts: Mutex::new(attempts),
            closing,
            failed: None,
            unfinished: Some(unfinished),
        };
        // Let go where it did not start, so that nothing is left behind.
        started.map(|()| writer)
    }

    /// Gives the next frame as a texture: sRGB-encoded colour multiplied by
    /// its alpha, top row first, in `Rgba8Unorm` or `Bgra8Unorm`, that may
    /// be bound as one a shader reads.
    ///
    /// It is a texture of `device`, and what draws it has been submitted to
    /// `queue` before. A frame refused
    /// with [`Error::WrongFrame`] is not in the file, and the next takes
    /// its place; after any other refusal no more are taken.
    pub fn write_frame(
        &mut self,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        frame: &wgpu::Texture,
    ) -> Result<(), Error> {
        self.still_writing()?;
        let size = (frame.width(), frame.height());
        if size != self.plan.given || frame.depth_or_array_layers() != 1 {
            return Err(self.wrong(format!("it is {} by {} pixels", size.0, size.1)));
        }
        let read = frame.usage().contains(wgpu::TextureUsages::TEXTURE_BINDING);
        let taken = matches!(frame.format(), wgpu::TextureFormat::Rgba8Unorm | wgpu::TextureFormat::Bgra8Unorm);
        if !(read && taken && frame.sample_count() == 1) {
            return Err(self.wrong(format!(
                "a frame is a texture in Rgba8Unorm or Bgra8Unorm, of one sample a pixel, that a shader may read, and \
                 this one is in {:?}, of {}, for {:?}",
                frame.format(),
                frame.sample_count(),
                frame.usage()
            )));
        }
        let deliver = match self.deliver.take() {
            Some(deliver) if deliver.device == *device => deliver,
            _ => Deliver::new(device, self.plan.alpha, self.plan.scale),
        };
        let picture = self.intake.texture(self.deliver.insert(deliver), queue, frame);
        self.give(picture)
    }

    /// Gives the next frame as bytes, for which no device is needed: red,
    /// green, blue and alpha of each pixel, the colour sRGB-encoded and not
    /// multiplied by its alpha, row after row from the top with nothing
    /// between them, as an image is kept.
    pub fn write_pixels(&mut self, rgba: &[u8]) -> Result<(), Error> {
        self.still_writing()?;
        let given = self.plan.given;
        let expected = given.0 as usize * given.1 as usize * 4;
        if rgba.len() != expected {
            return Err(self.wrong(format!("it is {} bytes and not {expected}", rgba.len())));
        }
        let written = (self.plan.width, self.plan.height);
        let picture = if given == written {
            self.intake.pixels(rgba)
        } else {
            self.intake.pixels(&shrink(rgba, given, written, self.plan.scale))
        };
        self.give(picture)
    }

    /// Waits until every frame given has been coded, puts the file at its
    /// path and says what it is. A video of no frames is refused, and
    /// nothing is written then.
    pub fn finish(self) -> Result<Written, Error> {
        self.finish_with(|_| ControlFlow::Continue(()))
    }

    /// As [`finish`](Self::finish), for a caller that waits with somebody. A
    /// clip that has a number of bytes to keep to is coded over and over until
    /// it does, and `attempt` is called on this thread as each time begins,
    /// with which it is, the first being 1. Where it breaks off no file is
    /// written, which is an [`Error::Encode`].
    pub fn finish_with(mut self, mut attempt: impl FnMut(u32) -> ControlFlow<()>) -> Result<Written, Error> {
        self.still_writing()?;
        if self.frames == 0 {
            return Err(self.not_written("no frame was given".to_owned()));
        }
        self.pictures = None;
        // There are no more once the thread is done.
        let attempts = self.attempts.get_mut().unwrap_or_else(PoisonError::into_inner);
        if attempts.iter().any(|number| attempt(number).is_break()) {
            return Err(self.not_written("it was given up".to_owned()));
        }
        let take = self.coded()?;
        let kept = self.unfinished.take().map_or(Ok(0), Unfinished::keep);
        let every = take.map_or(1, |take| take.every);
        let plan = take.map_or(self.plan, |take| self.plan.taken(&take));
        let (frames, seconds) = self.plan.frame_rate;
        Ok(Written {
            width: plan.width,
            height: plan.height,
            frame_rate: plan.frame_rate,
            frames: self.frames.div_ceil(u64::from(every)),
            duration: self.frames as f64 * f64::from(seconds) / f64::from(frames),
            bytes: kept.map_err(|problem| self.not_written(problem.to_string()))?,
            coding: plan.coding,
            quality: take.map(|take| take.quality),
            has_alpha: plan.has_alpha(),
        })
    }

    fn still_writing(&self) -> Result<(), Error> {
        self.failed.clone().map_or(Ok(()), Err)
    }

    /// Sends the next picture to be coded.
    fn give(&mut self, picture: Result<Picture, Error>) -> Result<(), Error> {
        let given = picture.and_then(|picture| {
            let taken = self.pictures.as_ref().is_some_and(|pictures| pictures.send(picture).is_ok());
            // The thread takes none only once it has failed.
            if taken { Ok(()) } else { Err(self.coded().err().unwrap_or_else(|| stopped(&self.path))) }
        });
        match &given {
            Ok(()) => self.frames += 1,
            Err(problem) => self.failed = Some(problem.clone()),
        }
        given
    }

    /// Waits for the thread to be done, and answers what became of it.
    fn coded(&mut self) -> Result<Option<Take>, Error> {
        self.coding.take().map_or(Ok(None), |coding| coding.join().unwrap_or_else(|_| Err(stopped(&self.path))))
    }

    fn wrong(&self, reason: String) -> Error {
        Error::WrongFrame {
            path: self.path.clone(),
            width: self.plan.given.0,
            height: self.plan.given.1,
            reason,
        }
    }

    fn not_written(&self, reason: String) -> Error {
        Error::Encode {
            path: self.path.clone(),
            reason,
        }
    }
}

impl Drop for Writer {
    fn drop(&mut self) {
        // Said before the thread is told that no more pictures come, which
        // would otherwise mean that the file is whole.
        self.closing.close();
        self.pictures = None;
        let _ = self.coded();
    }
}

fn stopped(path: &Path) -> Error {
    Error::Encode {
        path: path.to_owned(),
        reason: "the thread that wrote it stopped".to_owned(),
    }
}

/// Codes what is given until no more comes, and then closes the file, or
/// leaves it where the writer was dropped.
fn write(
    mut encoder: Encoder,
    given: &Receiver<Picture>,
    closing: &Closing,
    attempts: &Sender<u32>,
) -> Result<Option<Take>, Error> {
    for picture in given {
        if closing.is_closed() {
            break;
        }
        encoder.write(picture)?;
    }
    if closing.is_closed() {
        return Ok(None);
    }
    // Nobody listens where the writer is being dropped.
    encoder.finish(&|attempt| {
        let _ = attempts.send(attempt);
    })
}
