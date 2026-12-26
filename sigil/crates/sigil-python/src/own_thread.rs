//! What may be used only on the thread that made it, held by a Python object
//! that any thread may let go of.

use std::any::Any;
use std::fmt;
use std::sync::mpsc::{Receiver, Sender, channel};

use pyo3::PyErr;
use pyo3::exceptions::PyRuntimeError;
use send_wrapper::SendWrapper;

/// Something that was let go of on another thread than its own.
type Returned = Box<dyn Any + Send>;

thread_local! {
    /// What other threads let go of and this one made. What is still in it
    /// when the thread ends is freed then, on the thread.
    static RETURNED: (Sender<Returned>, Receiver<Returned>) = channel();
}

/// A value that is used only on the thread that made it and freed there too,
/// wherever it is let go of: Python frees an object on whichever thread
/// dropped the last name for it or ran the collector. Let go of on another
/// thread it is handed back, and freed when its own next makes one of these,
/// draws a frame on a device, or ends. Where its own has ended there is nowhere to free it, and it is
/// left as it is.
///
/// On another thread it is not to be had, which is an error that says so.
pub(crate) struct OwnThread<T: 'static> {
    value: Option<SendWrapper<T>>,
    home: Sender<Returned>,
    called: &'static str,
}

/// The refusal of what is of another thread, by what an author calls it.
#[derive(Debug)]
pub(crate) struct Elsewhere(&'static str);

impl fmt::Display for Elsewhere {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{} is used on another thread than the one that made it, which is the only one it works on", self.0)
    }
}

impl From<Elsewhere> for PyErr {
    fn from(refusal: Elsewhere) -> Self {
        PyRuntimeError::new_err(refusal.to_string())
    }
}

impl From<Elsewhere> for sigil_core::Error {
    fn from(refusal: Elsewhere) -> Self {
        Self::new(refusal.to_string())
    }
}

/// Frees what this thread made and others let go of since it last did.
pub(crate) fn free_returned() {
    // One freed may hand back another, which waits for the next time.
    let returned: Vec<Returned> = RETURNED.with(|(_, returned)| returned.try_iter().collect());
    drop(returned);
}

impl<T: 'static> OwnThread<T> {
    /// Holds `value`, which a refusal names as `called`: `a World`.
    pub(crate) fn new(called: &'static str, value: T) -> Self {
        free_returned();
        Self { value: Some(SendWrapper::new(value)), home: RETURNED.with(|(home, _)| home.clone()), called }
    }

    pub(crate) fn get(&self) -> Result<&T, Elsewhere> {
        self.value.as_ref().filter(|value| value.valid()).map(|value| &**value).ok_or(Elsewhere(self.called))
    }

    pub(crate) fn get_mut(&mut self) -> Result<&mut T, Elsewhere> {
        self.value.as_mut().filter(|value| value.valid()).map(|value| &mut **value).ok_or(Elsewhere(self.called))
    }
}

impl<T: 'static> Drop for OwnThread<T> {
    fn drop(&mut self) {
        let Some(value) = self.value.take().filter(|value| !value.valid()) else { return };
        if let Err(unreturned) = self.home.send(Box::new(value)) {
            std::mem::forget(unreturned);
        }
    }
}
