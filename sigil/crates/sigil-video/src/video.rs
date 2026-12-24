use std::path::{Path, PathBuf};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError, mpsc};
use std::thread;

use crate::closing::Closing;
use crate::error::finite;
use crate::reader::{Opened, Reader};
use crate::source::{Mark, Source};
use crate::timeline::{Step, Timeline};
use crate::Error;

/// What a video file is.
#[derive(Clone, Debug, PartialEq)]
pub struct Info {
    /// How many pixels across it is shown at: turned as the file says and
    /// of square pixels. Every frame's texture is this wide.
    pub width: u32,
    /// How many pixels down it is shown at.
    pub height: u32,
    /// How long it is, in seconds. Where its sound goes on after its
    /// picture, the last frame stands until then.
    pub duration: f64,
    /// How many frames it has a second, and the mean of that where its
    /// frames are not evenly spaced.
    pub frame_rate: f64,
    /// Whether its frames may be seen through.
    pub has_alpha: bool,
    /// Whether it has a sound track, which this crate does not read.
    pub has_sound: bool,
}

/// One frame of a video, on the graphics device.
#[derive(Clone, Debug, PartialEq)]
pub struct Frame {
    /// The picture, its first row at the top: sRGB-encoded colour,
    /// multiplied by its alpha, in `Bgra8Unorm`. It can also be viewed as
    /// `Bgra8UnormSrgb`, through which the device decodes the colour to
    /// light.
    ///
    /// Its pixels never change: another frame is another texture, and one
    /// that is held keeps its pixels for as long as it is. Two frames are
    /// one when their textures are equal.
    pub texture: wgpu::Texture,
    /// When it is first shown, in seconds on the file's timeline.
    pub time: f64,
}

/// An open video file and the thread that reads it ahead.
///
/// It is asked for the frame at a time on the file's own timeline, in any
/// order. The frame at a time is the last that begins at or before it:
/// before the first it is the first, and after the last the last. A file
/// whose clock is finer than its frames has rounded each frame's time to a
/// tick of it, and a frame counts as begun half a tick early, so that the
/// k-th frame is the one at k over the frame rate.
///
/// It goes on as it was where the file is replaced or removed. One that is
/// written over where it lies cannot be read on from, and is refused with
/// [`Error::Replaced`] at the next seek.
///
/// Going forward, frames are read before they are asked for. A time before
/// the frame last asked for, or far after it, is sought: the file is
/// decoded again from the last place before it that it can be decoded
/// from.
///
/// The frame last asked for and a few after it are held, on the device,
/// and let go as later ones are asked for. Dropping the video lets go of
/// them all and stops the thread, which is not waited for: it ends when
/// the frame it is decoding is done. A [`Frame`] a caller holds stands on
/// its own.
#[derive(Debug)]
pub struct Video {
    info: Info,
    shared: Arc<Shared>,
    opening: Opening,
}

/// What a reader of the file is opened with, but for the file itself, which
/// each holds for itself.
#[derive(Clone, Debug)]
struct Opening {
    path: PathBuf,
    /// Tells the file from another at its path.
    mark: Mark,
    device: wgpu::Device,
    queue: wgpu::Queue,
}

impl Opening {
    fn open(&self, source: Source, closing: &Arc<Closing>) -> Result<(Reader, Opened), Error> {
        Reader::open(source, &self.device, &self.queue, closing)
    }

    /// Starts the thread that reads, which runs `body`.
    fn spawn(&self, body: impl FnOnce() + Send + 'static) -> Result<(), Error> {
        thread::Builder::new()
            .name("sigil video".to_owned())
            .spawn(body)
            .map(drop)
            .map_err(|problem| Error::NotFound {
                path: self.path.clone(),
                reason: format!("no thread could be started to read it: {problem}"),
            })
    }
}

/// What the video and its thread both hold.
#[derive(Debug)]
struct Shared {
    timeline: Mutex<Timeline>,
    /// Told when a frame has been read and when another is asked for.
    changed: Condvar,
    closing: Arc<Closing>,
}

impl Shared {
    /// The timeline, which nothing holds while it decodes or waits.
    fn timeline(&self) -> MutexGuard<'_, Timeline> {
        self.timeline.lock().unwrap_or_else(PoisonError::into_inner)
    }

    fn wait<'a>(&self, timeline: MutexGuard<'a, Timeline>) -> MutexGuard<'a, Timeline> {
        self.changed.wait(timeline).unwrap_or_else(PoisonError::into_inner)
    }
}

impl Video {
    /// Opens the file at `path`, for frames on `device`, and waits until
    /// what it is has been read. Its first frames are then read without
    /// being waited for.
    ///
    /// The thread that reads makes its textures on `device` and may submit
    /// work of its own to `queue`, always before a frame that needs it is
    /// given.
    pub fn open(path: impl AsRef<Path>, device: &wgpu::Device, queue: &wgpu::Queue) -> Result<Self, Error> {
        let source = Source::open(path.as_ref())?;
        let opening = Opening {
            path: path.as_ref().to_owned(),
            mark: source.mark(),
            device: device.clone(),
            queue: queue.clone(),
        };
        let (answer, opened) = mpsc::sync_channel(1);
        let begun = opening.clone();
        opening.spawn(move || {
            // The reader is opened here because it stays on the thread
            // it was opened on.
            let closing = Arc::new(Closing::default());
            let (mut reader, Opened { info, rounding }) = match begun.open(source, &closing) {
                Ok(opened) => opened,
                Err(problem) => {
                    let _ = answer.send(Err(problem));
                    return;
                }
            };
            let shared = Arc::new(Shared {
                timeline: Mutex::new(Timeline::new(rounding)),
                changed: Condvar::new(),
                closing,
            });
            let path = begun.path.clone();
            let video = Self {
                info,
                shared: Arc::clone(&shared),
                opening: begun,
            };
            if answer.send(Ok(video)).is_ok() {
                let _leaving = Leaving {
                    shared: &shared,
                    path,
                    problem: None,
                };
                read(&mut reader, &shared);
            }
        })?;
        opened.recv().unwrap_or_else(|_| {
            Err(Error::Damaged {
                path: opening.path,
                reason: "the thread that opened it stopped".to_owned(),
            })
        })
    }

    /// The same file opened once more, for a time shown beside this one's,
    /// without waiting for it: what the file is is known. Refused where the
    /// file at the path is no longer this one ([`Error::Replaced`],
    /// [`Error::NotFound`]). Why it could not be read again, should it not
    /// be, is answered to whoever asks it for a frame.
    pub fn another(&self) -> Result<Self, Error> {
        let source = Source::again(&self.opening.path, self.opening.mark)?;
        let (rounding, looping) = {
            let timeline = self.shared.timeline();
            (timeline.rounding(), timeline.looping)
        };
        let mut timeline = Timeline::new(rounding);
        timeline.looping = looping;
        let shared = Arc::new(Shared {
            timeline: Mutex::new(timeline),
            changed: Condvar::new(),
            closing: Arc::default(),
        });
        let (begun, theirs) = (self.opening.clone(), Arc::clone(&shared));
        self.opening.spawn(move || {
            let mut leaving = Leaving {
                shared: &theirs,
                path: begun.path.clone(),
                problem: None,
            };
            match begun.open(source, &theirs.closing) {
                Ok((mut reader, _)) => read(&mut reader, &theirs),
                Err(problem) => leaving.problem = Some(problem),
            }
        })?;
        Ok(Self {
            info: self.info.clone(),
            shared,
            opening: self.opening.clone(),
        })
    }

    /// What the file is.
    pub fn info(&self) -> &Info {
        &self.info
    }

    /// Whether the start of the file is read ahead when its end is near,
    /// for a caller that will ask for it next. It changes no answer:
    /// where a looping video stands is the caller's to say, as a
    /// [`Playback`](crate::Playback) does.
    pub fn set_looping(&mut self, looping: bool) {
        self.shared.timeline().looping = looping;
        self.shared.changed.notify_all();
    }

    /// The frame at `time` exactly, waiting until it has been decoded.
    pub fn frame(&mut self, time: f64) -> Result<Frame, Error> {
        let mut timeline = self.want(time)?;
        loop {
            if timeline.exact().is_some() {
                // Certain, so this is the exact one, and it is noted as
                // given for a caller that does not wait after this.
                if let Some(found) = timeline.latest()? {
                    return Ok(found);
                }
            }
            timeline = self.shared.wait(timeline);
        }
    }

    /// The newest frame at or before `time` of those already decoded, and
    /// sets the thread reading toward it. It never waits for a frame to be
    /// decoded: while none has been that leads to `time`, as just after a
    /// seek, it is the frame this last gave, and before the first there is
    /// none.
    pub fn try_frame(&mut self, time: f64) -> Result<Option<Frame>, Error> {
        self.want(time)?.latest()
    }

    /// Whether what [`Video::try_frame`] last gave stood in for the frame
    /// at its time, which is still being decoded, so that a caller whose
    /// clock stands still has to ask once more. The frames
    /// [`Video::frame`] gives never do.
    pub fn is_behind(&self) -> bool {
        self.shared.timeline().behind
    }

    fn want(&self, time: f64) -> Result<MutexGuard<'_, Timeline>, Error> {
        let time = finite("a time in a video", time)?;
        let mut timeline = self.shared.timeline();
        timeline.want(time);
        self.shared.changed.notify_all();
        Ok(timeline)
    }
}

impl Drop for Video {
    fn drop(&mut self) {
        // Set while the timeline is held, so that the thread either sees
        // it before it waits or is waiting when it is told.
        let timeline = self.shared.timeline();
        self.shared.closing.close();
        drop(timeline);
        self.shared.changed.notify_all();
    }
}

/// Tells whoever waits for a frame when the thread that reads is gone, as
/// it is when the graphics device refuses what it was asked, so that no
/// caller waits on a thread that is not there.
struct Leaving<'a> {
    shared: &'a Shared,
    path: PathBuf,
    /// Why it leaves, where that is known.
    problem: Option<Error>,
}

impl Drop for Leaving<'_> {
    fn drop(&mut self) {
        let problem = self.problem.take().unwrap_or_else(|| Error::Damaged {
            path: std::mem::take(&mut self.path),
            reason: "the thread that read it stopped".to_owned(),
        });
        self.shared.timeline().stop(problem);
        self.shared.changed.notify_all();
    }
}

/// Reads what the timeline asks for until the video is dropped.
fn read(reader: &mut Reader, shared: &Shared) {
    let mut timeline = shared.timeline();
    while !shared.closing.is_closed() {
        let run = match timeline.next() {
            Step::Wait => {
                timeline = shared.wait(timeline);
                continue;
            }
            Step::Seek { run, time } => {
                drop(timeline);
                let sought = reader.seek(time);
                timeline = shared.timeline();
                if let Err(problem) = sought {
                    timeline.take(run, Err(problem));
                    shared.changed.notify_all();
                }
                continue;
            }
            Step::Read { run } => run,
        };
        drop(timeline);
        let read = reader.next();
        timeline = shared.timeline();
        timeline.take(run, read);
        shared.changed.notify_all();
    }
}

#[cfg(all(test, target_os = "macos"))]
mod tests;
