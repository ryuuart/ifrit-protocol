use std::ops::ControlFlow;
use std::path::PathBuf;
use std::sync::{Mutex, MutexGuard, PoisonError};

use pyo3::create_exception;
use pyo3::exceptions::{PyFileNotFoundError, PyOSError, PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use sigil_compositor::Gpu;
use sigil_video::{Error, Info, Moments, Settings};

use crate::device::{Device, Texture};
use crate::picture::Image;

create_exception!(
    sigil._native,
    MissingProgramError,
    PyRuntimeError,
    "A video is of a kind that one of FFmpeg's programs reads or writes, and it could not be started."
);

/// A failure of the video crate as the exception a caller of Python's own
/// would expect: a file that is not there, one that cannot be written, a
/// file or a value that cannot serve, or a failure of the machine.
fn raised(problem: Error) -> PyErr {
    let message = problem.to_string();
    match problem {
        Error::NotFound { .. } => PyFileNotFoundError::new_err(message),
        Error::NotWritable { .. } => PyOSError::new_err(message),
        Error::UnknownFormat { .. }
        | Error::Damaged { .. }
        | Error::NoPicture { .. }
        | Error::NotFinite { .. }
        | Error::UnknownExtension { .. }
        | Error::TooLarge { .. }
        | Error::Unfit { .. }
        | Error::WrongFrame { .. } => PyValueError::new_err(message),
        Error::MissingProgram { .. } => MissingProgramError::new_err(message),
        _ => PyRuntimeError::new_err(message),
    }
}

/// An open video file, whose frames are textures on the graphics device.
///
/// Any thread may ask it anything: what the file is stands from the start,
/// and one that asks for a frame while another waits for one comes after it.
#[pyclass(module = "sigil._native", frozen)]
pub(crate) struct Video {
    info: Info,
    /// Locked only while the interpreter is let go of, for whoever holds
    /// this may be waiting for a frame.
    moments: Mutex<Moments>,
    gpu: Gpu,
    given: Mutex<Vec<Given>>,
}

/// A frame given this turn or the one before, kept so that the same frame
/// asked for again is the same `Texture`, which tells whatever shows it that
/// nothing changed.
struct Given {
    turn: u64,
    frame: sigil_video::wgpu::Texture,
    texture: Py<Texture>,
}

fn locked<T>(held: &Mutex<T>) -> MutexGuard<'_, T> {
    held.lock().unwrap_or_else(PoisonError::into_inner)
}

#[pymethods]
impl Video {
    /// Opens the file at `path` for frames on `device`, and waits until
    /// what it is has been read.
    #[new]
    fn new(py: Python<'_>, device: &Device, path: PathBuf) -> PyResult<Self> {
        let gpu = device.gpu().clone();
        let moments = py.detach(|| Moments::open(&path, &gpu.device, &gpu.queue)).map_err(raised)?;
        Ok(Self {
            info: moments.info().clone(),
            moments: Mutex::new(moments),
            gpu,
            given: Mutex::default(),
        })
    }

    /// How many pixels across it is shown at.
    #[getter]
    fn width(&self) -> u32 {
        self.info.width
    }

    /// How many pixels down it is shown at.
    #[getter]
    fn height(&self) -> u32 {
        self.info.height
    }

    /// How long it is, in seconds.
    #[getter]
    fn duration(&self) -> f64 {
        self.info.duration
    }

    /// How many frames it has a second, and the mean of that where they
    /// are not evenly spaced.
    #[getter]
    fn frame_rate(&self) -> f64 {
        self.info.frame_rate
    }

    /// Whether the start of the file is read ahead when its end is near.
    fn set_looping(&self, py: Python<'_>, looping: bool) {
        py.detach(|| locked(&self.moments).set_looping(looping));
    }

    /// The frame at `time`, in seconds on the file's timeline. Told to
    /// `wait` it is that frame exactly. Otherwise nothing is waited for:
    /// it is the newest decoded toward that time, or `None` before any has
    /// been, and beside it whether it stands in so for one still on its
    /// way. Times asked for under one `turn` are shown together, and each
    /// goes forward undisturbed by the others.
    fn frame(&self, py: Python<'_>, turn: u64, time: f64, wait: bool) -> PyResult<(Option<Py<Texture>>, bool)> {
        let found = py.detach(|| {
            let mut moments = locked(&self.moments);
            let found = if wait { moments.frame(turn, time).map(Some) } else { moments.try_frame(turn, time) };
            found.map(|found| (found, moments.is_behind()))
        });
        let (found, behind) = found.map_err(raised)?;
        let Some(frame) = found else {
            return Ok((None, behind));
        };
        // What is past is let go once the lock is, which is never held over
        // anything that could run Python.
        let (_past, known) = {
            let mut given = locked(&self.given);
            let past: Vec<_> = given.extract_if(.., |one| one.turn.abs_diff(turn) > 1).collect();
            let known = given.iter_mut().find(|one| one.frame == frame.texture).map(|one| {
                one.turn = turn;
                one.texture.clone_ref(py)
            });
            (past, known)
        };
        if known.is_some() {
            return Ok((known, behind));
        }
        let texture = Py::new(py, Texture::holding(&self.gpu, frame.texture.clone()))?;
        let given = Given { turn, frame: frame.texture, texture: texture.clone_ref(py) };
        locked(&self.given).push(given);
        Ok((Some(texture), behind))
    }

    fn __repr__(&self) -> String {
        format!("Video({}x{}, {} s)", self.info.width, self.info.height, self.info.duration)
    }
}

/// Where on a video's timeline a moment of a clock falls, in the words of
/// an HTML video element. What is said to it takes hold at the clock it is
/// said at.
#[pyclass(module = "sigil._native")]
pub(crate) struct Playback {
    inner: sigil_video::Playback,
}

#[pymethods]
impl Playback {
    /// The playback of a video `duration` seconds long, running from its
    /// start at the clock's zero.
    #[new]
    fn new(duration: f64) -> PyResult<Self> {
        let inner = sigil_video::Playback::new(duration).map_err(raised)?;
        Ok(Self { inner })
    }

    /// The time on the video's timeline at `clock`.
    fn current_time(&self, clock: f64) -> f64 {
        self.inner.current_time(clock)
    }

    /// A time that may lie past either end of the video, held there or,
    /// where it loops, come round.
    fn within(&self, time: f64) -> f64 {
        self.inner.within(time)
    }

    /// Whether it has run to its end and stands there.
    fn ended(&self, clock: f64) -> bool {
        self.inner.ended(clock)
    }

    /// Runs on from where it stands, or over again when it has ended.
    fn play(&mut self, clock: f64) -> PyResult<()> {
        self.inner.play(clock).map_err(raised)
    }

    /// Stands where it is.
    fn pause(&mut self, clock: f64) -> PyResult<()> {
        self.inner.pause(clock).map_err(raised)
    }

    /// Goes to `time` on the video's timeline, held between its ends.
    fn set_current_time(&mut self, clock: f64, time: f64) -> PyResult<()> {
        self.inner.set_current_time(clock, time).map_err(raised)
    }

    /// Runs on from where it stands at another rate.
    fn set_playback_rate(&mut self, clock: f64, rate: f64) -> PyResult<()> {
        self.inner.set_playback_rate(clock, rate).map_err(raised)
    }

    /// Whether it comes round at its ends from `clock` on.
    fn set_looping(&mut self, clock: f64, looping: bool) -> PyResult<()> {
        self.inner.set_looping(clock, looping).map_err(raised)
    }
}

/// What a video file that was written is.
#[pyclass(module = "sigil._native", frozen, get_all)]
pub(crate) struct Written {
    /// How many pixels across its frames are.
    width: u32,
    /// How many pixels down its frames are.
    height: u32,
    /// How many frames it has a second.
    fps: f64,
    /// How many frames it was written with.
    frames: u64,
    /// How long it is, in seconds.
    duration: f64,
    /// How many bytes it has.
    bytes: u64,
    /// How good a clip is, from 0 to 1, and `None` for a video.
    quality: Option<f64>,
}

#[pymethods]
impl Written {
    fn __repr__(&self) -> String {
        let quality = self.quality.map_or(String::new(), |quality| format!(", quality={quality:.2}"));
        format!(
            "Written({}x{}, {} frames at {:.4} fps, {} bytes{quality})",
            self.width, self.height, self.frames, self.fps, self.bytes
        )
    }
}

/// A video file being written, frame after frame. Let go before it is
/// finished it leaves no file.
#[pyclass(module = "sigil._native")]
pub(crate) struct VideoWriter {
    /// The writer, until it has been finished.
    writer: Option<sigil_video::Writer>,
}

impl VideoWriter {
    fn writing(&mut self) -> PyResult<&mut sigil_video::Writer> {
        self.writer.as_mut().ok_or_else(finished)
    }
}

fn finished() -> PyErr {
    PyValueError::new_err("the video is finished, and takes no more frames")
}

#[pymethods]
impl VideoWriter {
    /// Begins a video at `path`, whose name says what kind of file it is,
    /// of pictures `width` by `height` pixels, `frames` of them to every
    /// `seconds` seconds. Where a side is no whole number each is given in as
    /// many pixels as hold it, and the file has those that it fills. In the file they are `written_width` pixels wide
    /// where that is said. Of a clip, a WebP or a GIF, `quality` says how
    /// good it is, from 0 to 1, and `most_bytes` how many it may have.
    /// `expected_frames` is how many are to come, where that is known.
    #[new]
    #[pyo3(signature = (path, width, height, frames, seconds, *, written_width=None, quality=None, most_bytes=None,
                        expected_frames=None))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        py: Python<'_>,
        path: PathBuf,
        width: f64,
        height: f64,
        frames: u32,
        seconds: u32,
        written_width: Option<u32>,
        quality: Option<f64>,
        most_bytes: Option<u64>,
        expected_frames: Option<u64>,
    ) -> PyResult<Self> {
        let settings = Settings {
            written_width,
            quality,
            most_bytes,
            expected_frames,
            ..Settings::new(width, height, (frames, seconds))
        };
        let writer = py.detach(|| sigil_video::Writer::create(&path, &settings)).map_err(raised)?;
        Ok(Self { writer: Some(writer) })
    }

    /// Whether the name of `path` says a kind of video that is written.
    #[staticmethod]
    fn knows(path: PathBuf) -> bool {
        sigil_video::Writer::knows(path)
    }

    /// What is to be given of a run of `frames` every `seconds` seconds for a
    /// file at `path` where nobody has said: one of how many frames, how many
    /// pixels wide it is at most, how many seconds it has of a run that does
    /// not say how long it is, and whether it takes an even number of pixels
    /// each way and no other. The second and the third are `None` for a video.
    #[staticmethod]
    fn usual(path: PathBuf, frames: u32, seconds: u32) -> PyResult<(u32, Option<u32>, Option<f64>, bool)> {
        let usual = sigil_video::Writer::usual(path, (frames, seconds)).map_err(raised)?;
        Ok((usual.step, usual.most_width, usual.duration, usual.even))
    }

    /// Writes an image as the next frame.
    fn write_image(&mut self, py: Python<'_>, image: &Image) -> PyResult<()> {
        let writer = self.writing()?;
        let rgba = image.inner.rgba8();
        py.detach(|| writer.write_pixels(rgba)).map_err(raised)
    }

    /// Writes a texture as the next frame, without its pixels leaving the
    /// device where the coding takes them there.
    fn write_texture(&mut self, py: Python<'_>, texture: &Texture) -> PyResult<()> {
        let writer = self.writing()?;
        let (gpu, texture) = texture.on_device();
        py.detach(|| writer.write_frame(&gpu.device, &gpu.queue, texture)).map_err(raised)
    }

    /// Closes the file, which is then at its path, and says what it is. A
    /// clip that is to be small may take several attempts, and each is told
    /// to `attempt_callback` as it begins, the first as 1. What that raises
    /// gives the clip up.
    #[pyo3(signature = (attempt_callback=None))]
    fn finish(&mut self, py: Python<'_>, attempt_callback: Option<Py<PyAny>>) -> PyResult<Written> {
        let writer = self.writer.take().ok_or_else(finished)?;
        let mut problem = None;
        let written = py.detach(|| {
            writer.finish_with(|attempt| {
                let told = Python::attach(|py| {
                    py.check_signals()?;
                    attempt_callback.as_ref().map_or(Ok(()), |callback| callback.call1(py, (attempt,)).map(drop))
                });
                told.map_or_else(
                    |raised| {
                        problem = Some(raised);
                        ControlFlow::Break(())
                    },
                    ControlFlow::Continue,
                )
            })
        });
        if let Some(problem) = problem {
            return Err(problem);
        }
        let written = written.map_err(raised)?;
        let (frames, seconds) = written.frame_rate;
        Ok(Written {
            width: written.width,
            height: written.height,
            fps: f64::from(frames) / f64::from(seconds),
            frames: written.frames,
            duration: written.duration,
            bytes: written.bytes,
            quality: written.quality,
        })
    }
}
