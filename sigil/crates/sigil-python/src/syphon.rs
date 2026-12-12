use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;

use crate::device::{Device, Texture};

/// A publication through Syphon: frames offered, as textures, to every
/// program on this Mac that reads Syphon.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct Syphon {
    #[cfg(target_os = "macos")]
    server: sigil_syphon::Server,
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
                server,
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
                .identity()
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))
        }
        #[cfg(not(target_os = "macos"))]
        Ok(String::new())
    }

    /// Whether any program is reading the publication now.
    #[getter]
    fn has_clients(&self) -> bool {
        #[cfg(target_os = "macos")]
        {
            self.server.has_clients()
        }
        #[cfg(not(target_os = "macos"))]
        false
    }

    /// Publishes a finished frame as it stands on the device.
    #[cfg_attr(not(target_os = "macos"), allow(unused_variables))]
    fn publish(&self, frame: &Texture) -> PyResult<()> {
        #[cfg(target_os = "macos")]
        {
            let (gpu, texture) = frame.on_device();
            self.server
                .publish(&gpu.queue, texture)
                .map_err(|problem| PyRuntimeError::new_err(problem.message().to_owned()))
        }
        #[cfg(not(target_os = "macos"))]
        Ok(())
    }

    /// Lets what other programs have asked reach this one. A program
    /// started after a publication finds it only if the publisher's main
    /// thread calls this from time to time.
    #[staticmethod]
    fn turn() {
        #[cfg(target_os = "macos")]
        sigil_syphon::turn();
    }

    fn __repr__(&self) -> String {
        format!("Syphon({:?})", self.name)
    }
}
