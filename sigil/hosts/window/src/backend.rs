//! The sketch's own process, when the window starts it.
//!
//! A sketch runs in Python: `python -m sigil watch SKETCH` reads the file,
//! runs it, reads it again when it is saved, and serves its frames on a
//! port of this machine. The window starts that command, shows what it
//! serves, and stops it when the window closes.

use std::io;
use std::net::TcpListener;
use std::process::{Child, Command, ExitStatus, Stdio};

/// A sketch run by this program.
#[derive(Debug)]
pub struct Backend {
    child: Child,
    /// Where the sketch serves its frames.
    pub url: String,
}

impl Backend {
    /// Runs `sketch` (a file, a folder holding a file of its own name, or
    /// a name the sketchbook keeps) with `python`, serving on a port that
    /// was free when asked for. What the sketch prints, and what goes
    /// wrong in it, goes to this program's own terminal. With `share` the
    /// sketch also publishes each frame as a texture, for a window that
    /// can read one.
    pub fn start(python: &str, sketch: &str, share: bool) -> io::Result<Self> {
        let port = TcpListener::bind("127.0.0.1:0")?.local_addr()?.port();
        let child = Command::new(python)
            .args(["-m", "sigil", "watch", sketch, "--port", &port.to_string(), "--until-eof"])
            .args(share.then_some("--syphon"))
            // The sketch stops when its input ends, and this process holds
            // the other end: however this process goes, the sketch follows.
            .stdin(Stdio::piped())
            .spawn()
            .map_err(|problem| io::Error::new(problem.kind(), format!("{python} could not be run: {problem}")))?;
        Ok(Self {
            child,
            url: format!("http://127.0.0.1:{port}/"),
        })
    }

    /// How the sketch's process ended, or `None` while it runs.
    pub fn ended(&mut self) -> Option<ExitStatus> {
        self.child.try_wait().ok().flatten()
    }
}

impl Drop for Backend {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
