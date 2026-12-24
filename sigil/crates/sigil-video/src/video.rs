use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex, MutexGuard, PoisonError, mpsc};
use std::thread;

use crate::error::finite;
use crate::reader::{Opened, Reader};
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
}

/// What the video and its thread both hold.
#[derive(Debug)]
struct Shared {
    timeline: Mutex<Timeline>,
    /// Told when a frame has been read and when another is asked for.
    changed: Condvar,
    closed: AtomicBool,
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
        let path = path.as_ref().to_owned();
        let (device, queue) = (device.clone(), queue.clone());
        let (answer, opened) = mpsc::sync_channel(1);
        let unopened = path.clone();
        thread::Builder::new()
            .name("sigil video".to_owned())
            .spawn(move || {
                // The reader is opened here because it stays on the thread
                // it was opened on.
                let (mut reader, Opened { info, rounding }) = match Reader::open(&path, &device, &queue) {
                    Ok(opened) => opened,
                    Err(problem) => {
                        let _ = answer.send(Err(problem));
                        return;
                    }
                };
                let shared = Arc::new(Shared {
                    timeline: Mutex::new(Timeline::new(rounding)),
                    changed: Condvar::new(),
                    closed: AtomicBool::new(false),
                });
                let video = Self {
                    info,
                    shared: Arc::clone(&shared),
                };
                if answer.send(Ok(video)).is_ok() {
                    let _leaving = Leaving { shared: &shared, path };
                    read(&mut reader, &shared);
                }
            })
            .map_err(|problem| Error::NotFound {
                path: unopened.clone(),
                reason: format!("no thread could be started to read it: {problem}"),
            })?;
        opened.recv().unwrap_or_else(|_| {
            Err(Error::Damaged {
                path: unopened,
                reason: "the thread that opened it stopped".to_owned(),
            })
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
            if let Some(found) = timeline.exact() {
                return found;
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
        self.shared.closed.store(true, Ordering::Relaxed);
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
}

impl Drop for Leaving<'_> {
    fn drop(&mut self) {
        self.shared.timeline().stop(Error::Damaged {
            path: std::mem::take(&mut self.path),
            reason: "the thread that read it stopped".to_owned(),
        });
        self.shared.changed.notify_all();
    }
}

/// Reads what the timeline asks for until the video is dropped.
fn read(reader: &mut Reader, shared: &Shared) {
    let mut timeline = shared.timeline();
    while !shared.closed.load(Ordering::Relaxed) {
        let run = match timeline.next() {
            Step::Wait => {
                timeline = shared.wait(timeline);
                continue;
            }
            Step::Seek { run, time } => {
                drop(timeline);
                let sought = reader.seek(time, &shared.closed);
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
