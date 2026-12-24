use std::path::PathBuf;

use pyo3::create_exception;
use pyo3::exceptions::{PyFileNotFoundError, PyOSError, PyRuntimeError, PyValueError};
use pyo3::prelude::*;
use sigil_compositor::Gpu;
use sigil_video::{Error, Moments, Settings};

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
        | Error::Unfit { .. }
        | Error::WrongFrame { .. } => PyValueError::new_err(message),
        Error::MissingProgram { .. } => MissingProgramError::new_err(message),
        _ => PyRuntimeError::new_err(message),
    }
}

/// An open video file, whose frames are textures on the graphics device.
#[pyclass(module = "sigil._native")]
pub(crate) struct Video {
    moments: Moments,
    gpu: Gpu,
    /// The frames given this turn and the one before, so that the same
    /// frame asked for again is the same `Texture`, which tells whatever
    /// shows it that nothing changed.
    given: Vec<(u64, Py<Texture>)>,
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
            moments,
            gpu,
            given: Vec::new(),
        })
    }

    /// How many pixels across it is shown at.
    #[getter]
    fn width(&self) -> u32 {
        self.moments.info().width
    }

    /// How many pixels down it is shown at.
    #[getter]
    fn height(&self) -> u32 {
        self.moments.info().height
    }

    /// How long it is, in seconds.
    #[getter]
    fn duration(&self) -> f64 {
        self.moments.info().duration
    }

    /// How many frames it has a second, and the mean of that where they
    /// are not evenly spaced.
    #[getter]
    fn frame_rate(&self) -> f64 {
        self.moments.info().frame_rate
    }

    /// Whether the start of the file is read ahead when its end is near.
    fn set_looping(&mut self, looping: bool) {
        self.moments.set_looping(looping);
    }

    /// The frame at `time`, in seconds on the file's timeline. Told to
    /// `wait` it is that frame exactly. Otherwise nothing is waited for:
    /// it is the newest decoded toward that time, or `None` before any has
    /// been, and beside it whether it stands in so for one still on its
    /// way. Times asked for under one `turn` are shown together, and each
    /// goes forward undisturbed by the others.
    fn frame(&mut self, py: Python<'_>, turn: u64, time: f64, wait: bool) -> PyResult<(Option<Py<Texture>>, bool)> {
        let moments = &mut self.moments;
        let found = if wait {
            py.detach(|| moments.frame(turn, time)).map(Some)
        } else {
            moments.try_frame(turn, time)
        };
        let found = found.map_err(raised)?;
        let behind = moments.is_behind();
        let Some(frame) = found else {
            return Ok((None, behind));
        };
        self.given.retain(|(given, _)| given.abs_diff(turn) <= 1);
        for (given, texture) in &mut self.given {
            if *texture.borrow(py).on_device().1 == frame.texture {
                *given = turn;
                return Ok((Some(texture.clone_ref(py)), behind));
            }
        }
        let texture = Py::new(py, Texture::holding(&self.gpu, frame.texture))?;
        self.given.push((turn, texture.clone_ref(py)));
        Ok((Some(texture), behind))
    }

    fn __repr__(&self) -> String {
        let info = self.moments.info();
        format!("Video({}x{}, {} s)", info.width, info.height, info.duration)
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

/// A video file being written, frame after frame. Let go before it is
/// finished it leaves no file.
#[pyclass(module = "sigil._native")]
pub(crate) struct VideoWriter {
    /// The writer, until it has been finished.
    writer: Option<sigil_video::Writer>,
}

impl VideoWriter {
    fn writing(&mut self) -> PyResult<&mut sigil_video::Writer> {
        self.writer.as_mut().ok_or_else(|| PyValueError::new_err("the video is finished, and takes no more frames"))
    }
}

#[pymethods]
impl VideoWriter {
    /// Begins a video at `path`, whose name says what kind of file it is,
    /// of frames `width` by `height` pixels, `frames` of them to every
    /// `seconds` seconds.
    #[new]
    fn new(py: Python<'_>, path: PathBuf, width: u32, height: u32, frames: u32, seconds: u32) -> PyResult<Self> {
        let settings = Settings::new(width, height, (frames, seconds));
        let writer = py.detach(|| sigil_video::Writer::create(&path, &settings)).map_err(raised)?;
        Ok(Self { writer: Some(writer) })
    }

    /// Whether the name of `path` says a kind of video that is written.
    #[staticmethod]
    fn knows(path: PathBuf) -> bool {
        sigil_video::Writer::knows(path)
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

    /// Closes the file, which is then at its path.
    fn finish(&mut self, py: Python<'_>) -> PyResult<()> {
        self.writing()?;
        let writer = self.writer.take();
        py.detach(|| writer.map(sigil_video::Writer::finish).transpose()).map_err(raised)?;
        Ok(())
    }
}
