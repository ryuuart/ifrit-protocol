use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;

use crate::device::{Device, Texture};
#[cfg(target_os = "macos")]
use crate::own_thread::OwnThread;

/// A publication through Syphon: frames offered, as textures, to every
/// program on this Mac that reads Syphon.
#[pyclass(module = "sigil._native")]
pub(crate) struct Syphon {
    #[cfg(target_os = "macos")]
    server: OwnThread<sigil_syphon::Server>,
    name: String,
}

#[pymethods]
impl Syphon {
    /// Starts publishing under `name` from the graphics device. Raises
    /// where there is no Syphon: on a system that is not macOS, or a Mac
    /// without the framework.
    #[new]
    #[cfg_attr(not(target_os = "macos"), allow(unused_variables))]
    fn new(device: &Device, name: &str) -> PyResult<Self> {
        #[cfg(target_os = "macos")]
        {
            let server = sigil_syphon::Server::new(&device.gpu().device, name)
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))?;
            Ok(Self {
                server: OwnThread::new("a Syphon publication", server),
                name: name.to_owned(),
            })
        }
        #[cfg(not(target_os = "macos"))]
        Err(PyRuntimeError::new_err("Syphon shares textures between programs on a Mac, and this is not one"))
    }

    /// The name the publication is offered under.
    #[getter]
    fn name(&self) -> &str {
        &self.name
    }

    /// What tells this publication from every other, for a reader in
    /// another program to find it by.
    #[getter]
    fn identity(&self) -> PyResult<String> {
        #[cfg(target_os = "macos")]
        {
            self.server
                .get()?
                .identity()
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))
        }
        #[cfg(not(target_os = "macos"))]
        Ok(String::new())
    }

    /// Whether any program is reading the publication now.
    #[getter]
    fn has_clients(&self) -> PyResult<bool> {
        #[cfg(target_os = "macos")]
        {
            Ok(self.server.get()?.has_clients())
        }
        #[cfg(not(target_os = "macos"))]
        Ok(false)
    }

    /// Publishes a finished frame as it stands on the device.
    #[cfg_attr(not(target_os = "macos"), allow(unused_variables))]
    fn publish(&self, frame: &Texture) -> PyResult<()> {
        #[cfg(target_os = "macos")]
        {
            let (gpu, texture) = frame.on_device();
            self.server
                .get()?
                .publish(&gpu.queue, texture)
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))
        }
        #[cfg(not(target_os = "macos"))]
        Ok(())
    }

    /// Whether Syphon is on this machine: whether frames can be shared
    /// with other programs as textures at all.
    #[staticmethod]
    fn available() -> bool {
        #[cfg(target_os = "macos")]
        {
            sigil_syphon::available()
        }
        #[cfg(not(target_os = "macos"))]
        false
    }

    /// Lets what other programs have said reach this one. A program
    /// started after a publication finds it only if the publisher's main
    /// thread calls this from time to time, and a program hears of
    /// another's publication the same way.
    #[staticmethod]
    fn turn() {
        #[cfg(target_os = "macos")]
        sigil_syphon::turn();
    }

    fn __repr__(&self) -> String {
        format!("Syphon({:?})", self.name)
    }
}

/// A reader of a publication through Syphon: another program's newest
/// frame, kept as a texture on the graphics device.
#[pyclass(module = "sigil._native")]
pub(crate) struct SyphonReader {
    #[cfg(target_os = "macos")]
    reader: OwnThread<sigil_syphon::Reader>,
    #[cfg(target_os = "macos")]
    gpu: sigil_compositor::Gpu,
    /// The frame last read as the texture a frame takes, with the count
    /// of the reader's changes it was wrapped at.
    #[cfg(target_os = "macos")]
    read: Option<(u64, Py<Texture>)>,
}

#[pymethods]
impl SyphonReader {
    /// A reader of a publication offered under `name` by the program
    /// called `application`, either left empty being any, and of several
    /// the first that has a frame. The publication need not be there
    /// yet. Raises where there is no
    /// Syphon: on a system that is not macOS, or a Mac without the
    /// framework.
    #[new]
    #[cfg_attr(not(target_os = "macos"), allow(unused_variables))]
    fn new(device: &Device, name: &str, application: &str) -> PyResult<Self> {
        #[cfg(target_os = "macos")]
        {
            let client = sigil_syphon::Client::named(name, application)
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))?;
            Ok(Self {
                reader: OwnThread::new("a reader of Syphon", sigil_syphon::Reader::new(client, sigil_compositor::FORMAT)),
                gpu: device.gpu().clone(),
                read: None,
            })
        }
        #[cfg(not(target_os = "macos"))]
        Err(PyRuntimeError::new_err("Syphon shares textures between programs on a Mac, and this is not one"))
    }

    /// Brings the reader up to the publication's newest frame and gives
    /// it: a texture whose top row is the picture's top, the same one for
    /// as long as no newer frame has come, or `None` while the
    /// publication is not there or has published nothing.
    ///
    /// Called on the main thread, which is also how a program with no
    /// window hears of a publication that started after it.
    fn read(&mut self, py: Python<'_>) -> PyResult<Option<Py<Texture>>> {
        #[cfg(target_os = "macos")]
        {
            let reader = self.reader.get_mut()?;
            reader
                .read(&self.gpu.device, &self.gpu.queue)
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))?;
            let Some(kept) = reader.texture() else {
                self.read = None;
                return Ok(None);
            };
            let changes = reader.changes();
            if !self.read.as_ref().is_some_and(|(wrapped, _)| *wrapped == changes) {
                let texture = Py::new(py, Texture::holding(&self.gpu, kept.clone()))?;
                self.read = Some((changes, texture));
            }
            Ok(self.read.as_ref().map(|(_, texture)| texture.clone_ref(py)))
        }
        #[cfg(not(target_os = "macos"))]
        {
            let _ = py;
            Ok(None)
        }
    }

    /// The publication frames arrive from, as its name and the name of
    /// the program that offers it, or `None` while none stands.
    #[getter]
    fn publication(&self) -> PyResult<Option<(String, String)>> {
        #[cfg(target_os = "macos")]
        {
            let publication = self.reader.get()?.client().publication();
            Ok(publication.map(|publication| (publication.name, publication.application)))
        }
        #[cfg(not(target_os = "macos"))]
        Ok(None)
    }

    /// Every publication this program has heard of, each as its name and
    /// the name of the program that offers it. A program hears of them on
    /// its main thread's run loop, which `Syphon.turn()` turns; where
    /// there is no Syphon there are none.
    #[staticmethod]
    fn publications() -> Vec<(String, String)> {
        #[cfg(target_os = "macos")]
        {
            sigil_syphon::publications()
                .unwrap_or_default()
                .into_iter()
                .map(|publication| (publication.name, publication.application))
                .collect()
        }
        #[cfg(not(target_os = "macos"))]
        Vec::new()
    }

    fn __repr__(&self) -> PyResult<String> {
        Ok(match self.publication()? {
            Some((name, application)) => format!("SyphonReader({name:?} from {application:?})"),
            None => "SyphonReader(waiting)".to_owned(),
        })
    }
}
