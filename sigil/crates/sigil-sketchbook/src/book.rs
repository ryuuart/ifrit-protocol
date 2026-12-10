//! The Python package's sketchbook, as this program drives it.
//!
//! Everything a sketch is lives in Python: `sigil.sketchbook.Sketchbook`
//! reads the file, runs it, reads it again when it is saved and draws its
//! frames. A [`Book`] starts the interpreter, makes that object and calls
//! its methods, turning what comes back into plain values.
//!
//! Every call is made from the thread the book was started on. The
//! package's graphics device belongs to the thread that opened it, so a
//! book is kept where only that thread reaches it.

use std::path::{Path, PathBuf};

use bevy::prelude::Resource;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

use crate::arguments::Arguments;
use crate::environment;

/// What the window tells the running sketch, in the order it happened.
#[derive(Clone, Debug, PartialEq)]
pub enum Event {
    /// The pointer at a place in the frame's units, held down or not, over
    /// the frame or not.
    Pointer { x: f32, y: f32, pressed: bool, inside: bool },
    /// A key went down or came up, named as the package names keys.
    Key { name: String, pressed: bool },
    /// Finish the sketch and start it again from its `setup`.
    Restart,
    /// Pause the sketch's clock, or let it run again.
    Toggle,
}

impl Event {
    /// The event as the dictionary `sigil.live` reads.
    fn describe<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let described = PyDict::new(py);
        match self {
            Self::Pointer { x, y, pressed, inside } => {
                described.set_item("type", "pointer")?;
                described.set_item("x", x)?;
                described.set_item("y", y)?;
                described.set_item("pressed", pressed)?;
                described.set_item("inside", inside)?;
            }
            Self::Key { name, pressed } => {
                described.set_item("type", "key")?;
                described.set_item("key", name)?;
                described.set_item("pressed", pressed)?;
            }
            Self::Restart | Self::Toggle => {
                described.set_item("type", "command")?;
                described.set_item("name", if *self == Self::Restart { "restart" } else { "toggle" })?;
            }
        }
        Ok(described)
    }
}

/// What the sketchbook says of itself after a turn.
#[derive(Resource, Clone, Debug, Default, PartialEq)]
pub struct Status {
    /// The running sketch's name; the open file's stem while it cannot
    /// run; empty while nothing is open.
    pub name: String,
    /// The file that is open, running or not.
    pub path: Option<PathBuf>,
    /// The folder whose sketches the sketchbook lists.
    pub folder: PathBuf,
    /// The frame's size in units.
    pub width: f32,
    pub height: f32,
    /// Seconds on the sketch's clock.
    pub time: f64,
    pub playing: bool,
    /// How many sketches were opened so far.
    pub opened: u64,
    /// What keeps the sketch from running or drawing, in the package's words.
    pub error: Option<String>,
}

/// A frame's pixels: straight-alpha sRGB red, green, blue and alpha, a
/// byte each, top row first.
#[derive(Clone, Debug)]
pub struct Pixels {
    pub width: u32,
    pub height: u32,
    pub rgba: Vec<u8>,
}

/// The sketchbook object, in the interpreter this program started.
#[derive(Debug)]
pub struct Book {
    sketchbook: Py<PyAny>,
}

impl Book {
    /// Starts the interpreter, finds the `sigil` package and opens the
    /// path the command line named. A refusal says what was looked for.
    pub fn start(arguments: &Arguments) -> Result<Self, String> {
        Python::initialize();
        asked(|py| {
            let environment = settle(py, arguments)?;
            let module = match py.import("sigil.sketchbook") {
                Ok(module) => module,
                Err(problem) => return Ok(Err(not_found(py, &problem, &environment))),
            };
            let keywords = PyDict::new(py);
            keywords.set_item("scale", arguments.scale)?;
            let sketchbook = match &arguments.path {
                Some(path) => module.getattr("Sketchbook")?.call((path.as_path(),), Some(&keywords))?,
                None => module.getattr("Sketchbook")?.call((), Some(&keywords))?,
            };
            Ok(Ok(Self {
                sketchbook: sketchbook.unbind(),
            }))
        })?
    }

    /// One frame: the sketch reads its file again if it was saved, takes
    /// the events, moves its clock by `elapsed` seconds and draws. `None`
    /// leaves the frame on screen standing.
    pub fn turn(&self, elapsed: f64, events: &[Event]) -> Result<Option<Pixels>, String> {
        asked(|py| {
            let described = PyList::empty(py);
            for event in events {
                described.append(event.describe(py)?)?;
            }
            let image = self.sketchbook.bind(py).call_method1("turn", (elapsed, described))?;
            if image.is_none() {
                return Ok(None);
            }
            let rgba = image.call_method0("rgba8")?;
            Ok(Some(Pixels {
                width: image.getattr("width")?.extract()?,
                height: image.getattr("height")?.extract()?,
                rgba: rgba.extract::<&[u8]>()?.to_vec(),
            }))
        })
    }

    pub fn status(&self) -> Result<Status, String> {
        asked(|py| {
            let status = self.sketchbook.bind(py).call_method0("status")?;
            Ok(Status {
                name: status.get_item("name")?.extract()?,
                path: status.get_item("path")?.extract()?,
                folder: status.get_item("folder")?.extract()?,
                width: status.get_item("width")?.extract()?,
                height: status.get_item("height")?.extract()?,
                time: status.get_item("time")?.extract()?,
                playing: status.get_item("playing")?.extract()?,
                opened: status.get_item("opened")?.extract()?,
                error: status.get_item("error")?.extract()?,
            })
        })
    }

    /// The files of the folder that declare a sketch, in the order of
    /// their names.
    pub fn sketches(&self) -> Result<Vec<PathBuf>, String> {
        asked(|py| self.sketchbook.bind(py).call_method0("sketches")?.extract())
    }

    /// Runs the sketch a file declares in place of the one running.
    pub fn open(&self, path: &Path) -> Result<(), String> {
        asked(|py| self.sketchbook.bind(py).call_method1("open", (path,)).map(drop))
    }

    /// Writes the starter sketch into the folder under a free name and
    /// opens it; returns its file.
    pub fn new_sketch(&self) -> Result<PathBuf, String> {
        asked(|py| self.sketchbook.bind(py).call_method0("new")?.extract())
    }

    /// Writes the frame on screen as a PNG beside the sketch; returns the
    /// file.
    pub fn save(&self) -> Result<PathBuf, String> {
        asked(|py| self.sketchbook.bind(py).call_method0("save")?.extract())
    }

    /// Has the frames drawn at `scale` pixels a unit from now on.
    pub fn show_at(&self, scale: f64) -> Result<(), String> {
        asked(|py| self.sketchbook.bind(py).call_method1("show_at", (scale,)).map(drop))
    }

    /// Finishes the running sketch.
    pub fn close(&self) -> Result<(), String> {
        asked(|py| self.sketchbook.bind(py).call_method0("close").map(drop))
    }
}

/// Runs `ask` in the interpreter; what Python raises comes back as its
/// traceback and message.
fn asked<T>(ask: impl FnOnce(Python<'_>) -> PyResult<T>) -> Result<T, String> {
    Python::attach(|py| {
        ask(py).map_err(|problem| {
            let trace = problem
                .traceback(py)
                .and_then(|trace| trace.format().ok())
                .unwrap_or_default();
            format!("{trace}{problem}")
        })
    })
}

/// Gives the interpreter the packages of the environment the sketches run
/// in, and returns a sentence saying which that is.
fn settle(py: Python<'_>, arguments: &Arguments) -> PyResult<String> {
    let system = py.import("sys")?;
    // A program that starts the interpreter itself gives it no arguments.
    system.setattr("argv", vec!["sketchbook"])?;

    let mut starts = Vec::new();
    if let Some(path) = arguments.path.as_deref().and_then(|path| std::path::absolute(path).ok()) {
        starts.push(path);
    }
    starts.extend(std::env::current_dir().ok());
    starts.extend(std::env::current_exe().ok());
    let activated = std::env::var_os("VIRTUAL_ENV").map(PathBuf::from);
    let Some(found) = environment::find(arguments.environment.as_deref(), activated.as_deref(), &starts) else {
        return Ok(format!(
            "it found no Python environment: VIRTUAL_ENV names none, and there is no .venv at or above {}",
            starts.iter().map(|start| start.display().to_string()).collect::<Vec<_>>().join(", ")
        ));
    };

    if !found.is_dir() {
        return Ok(format!("the environment it was given, {}, is not a folder", found.display()));
    }
    let version = py.version_info();
    let packages = environment::packages(&found, version.major, version.minor);
    if !packages.is_dir() {
        let held = environment::interpreters(&found);
        return Ok(format!(
            "the environment at {} holds packages for {}, and this program runs Python {}.{}",
            found.display(),
            if held.is_empty() { "no Python".to_owned() } else { format!("Python {}", held.join(" and ")) },
            version.major,
            version.minor
        ));
    }
    // An interpreter started from inside an activated environment has
    // its packages already; adding them again would run its path files twice.
    let known: Vec<PathBuf> = system.getattr("path")?.extract()?;
    if !known.contains(&packages) {
        py.import("site")?.call_method1("addsitedir", (packages.as_path(),))?;
    }
    // What a sketch starts as another process is the environment's
    // interpreter, not this program.
    let interpreter = found.join(if cfg!(windows) { "Scripts/python.exe" } else { "bin/python" });
    if interpreter.is_file() {
        system.setattr("executable", interpreter.as_path())?;
    }
    Ok(format!("it looked in the environment at {}", found.display()))
}

/// What to say when the `sigil` package cannot be imported.
fn not_found(py: Python<'_>, problem: &PyErr, environment: &str) -> String {
    let version = py.version_info();
    let prefix = py
        .import("sys")
        .and_then(|system| system.getattr("prefix")?.extract::<String>())
        .unwrap_or_default();
    format!(
        "sketchbook could not import the sigil package: {problem}\n\
         \x20 it runs Python {}.{}.{} from {prefix}\n\
         \x20 {environment}\n\
         Install the package into an environment built for that Python (in a checkout, `maturin develop` \
         from sigil/), then start sketchbook from that environment or name it with --environment.",
        version.major, version.minor, version.patch
    )
}
