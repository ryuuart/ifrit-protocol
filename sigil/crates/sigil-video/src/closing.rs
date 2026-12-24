use std::io;
use std::process::{Child, ExitStatus};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, MutexGuard, PoisonError};

/// Tells the thread that reads a video that the video is being dropped,
/// and ends the program that thread may be waiting on.
///
/// The program is held here and not by the reader because the thread that
/// drops the video is the one that ends it, while the reader waits for its
/// next word. The reader alone waits for it to be gone.
#[derive(Debug, Default)]
pub(crate) struct Closing {
    closed: AtomicBool,
    program: Mutex<Option<Child>>,
}

impl Closing {
    /// Says that nothing more is wanted, and ends the program that is
    /// running, if one is.
    pub(crate) fn close(&self) {
        let mut program = self.program();
        self.closed.store(true, Ordering::Relaxed);
        if let Some(program) = &mut *program {
            // One that has ended by itself is no failure.
            let _ = program.kill();
        }
    }

    pub(crate) fn is_closed(&self) -> bool {
        self.closed.load(Ordering::Relaxed)
    }

    /// Runs the program `started` starts, one at a time, and answers
    /// whether it did: none is started once the video is being dropped.
    pub(crate) fn run(&self, started: impl FnOnce() -> io::Result<Child>) -> io::Result<bool> {
        let mut program = self.program();
        if self.is_closed() {
            return Ok(false);
        }
        *program = Some(started()?);
        Ok(true)
    }

    /// Waits for the program to be gone, ending it first unless it is
    /// `over` by itself, and answers how it ended. No trace of it is left
    /// in the system's list.
    pub(crate) fn reap(&self, over: bool) -> Option<ExitStatus> {
        let mut program = self.program().take()?;
        if !over {
            let _ = program.kill();
        }
        program.wait().ok()
    }

    fn program(&self) -> MutexGuard<'_, Option<Child>> {
        self.program.lock().unwrap_or_else(PoisonError::into_inner)
    }
}
