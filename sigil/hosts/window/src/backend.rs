//! The sketch's own process, when the window starts it.
//!
//! A sketch runs in Python: `python -m sigil watch SKETCH` reads the file,
//! runs it, reads it again when it is saved, and serves its frames on a
//! port of this machine. The window starts that command, shows what it
//! serves, and stops it when the window closes.

use std::io;
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, ExitStatus, Stdio};

/// A sketch run by this program.
#[derive(Debug)]
pub struct Backend {
    child: Child,
    /// The Python that runs it.
    pub python: PathBuf,
    /// Where the sketch serves its frames.
    pub url: String,
}

impl Backend {
    /// Runs `sketch` (a file, a folder holding a file of its own name, or
    /// a name the sketchbook keeps) with `python`, serving on a port that
    /// was free when asked for. What the sketch prints, and what goes
    /// wrong in it, goes to this program's own terminal. `options` are what
    /// else `watch` is told. With `share` the sketch also publishes each
    /// frame as a texture, for a window that can read one, unless it is told
    /// to draw where there is none. That is said by a `--syphon` of the
    /// window's own, without a name; one among `options` is said beside it, by
    /// which the sketch knows that other programs are to have the picture too.
    pub fn start(python: &Path, sketch: &str, options: &[String], share: bool) -> io::Result<Self> {
        let port = TcpListener::bind("127.0.0.1:0")?.local_addr()?.port();
        let child = Command::new(python)
            .args(["-m", "sigil", "watch", sketch, "--port", &port.to_string(), "--until-eof"])
            .args((share && draws_on_the_device(options)).then_some("--syphon"))
            .args(options)
            // The sketch stops when its input ends, and this process holds
            // the other end: however this process goes, the sketch follows.
            .stdin(Stdio::piped())
            .spawn()
            .map_err(|problem| io::Error::new(problem.kind(), format!("{} could not be run: {problem}", python.display())))?;
        Ok(Self {
            child,
            python: python.to_owned(),
            url: format!("http://127.0.0.1:{port}/"),
        })
    }

    /// How the sketch's process ended, or `None` while it runs.
    pub fn ended(&mut self) -> Option<ExitStatus> {
        self.child.try_wait().ok().flatten()
    }
}

impl Drop for Backend {
    /// Ends the sketch's process. It is not waited for, since one that holds
    /// much on the graphics device takes long to be gone, and the window
    /// would stand there until it was.
    fn drop(&mut self) {
        let _ = self.child.kill();
    }
}

/// Whether a sketch told `options` draws every frame on the graphics
/// device, the only place a texture can be shared from.
fn draws_on_the_device(options: &[String]) -> bool {
    let words: Vec<&str> = options.iter().flat_map(|option| option.splitn(2, '=')).collect();
    !words.windows(2).any(|pair| pair[0] == "--target" && matches!(pair[1], "cpu" | "auto"))
}

#[cfg(all(test, unix))]
mod tests {
    use std::fs;
    use std::io::{BufRead, BufReader, Read};
    use std::os::unix::fs::PermissionsExt;
    use std::sync::mpsc::channel;
    use std::thread;
    use std::time::{Duration, Instant};

    use super::*;

    /// A program that stands in for a Python running a sketch.
    fn stand_in(name: &str, script: &str) -> PathBuf {
        let program = std::env::temp_dir().join(format!("sigil-window-{}-{name}", std::process::id()));
        fs::write(&program, format!("#!/bin/sh\n{script}\n")).unwrap();
        fs::set_permissions(&program, fs::Permissions::from_mode(0o755)).unwrap();
        program
    }

    /// What names the stand-in to the copy of this test that holds a sketch
    /// and is killed.
    const HELD: &str = "SIGIL_WINDOW_TEST_HOLDS";

    #[test]
    fn a_sketch_is_told_of_its_window_being_killed() {
        if let Some(program) = std::env::var_os(HELD) {
            let _backend = Backend::start(Path::new(&program), "sketch", &[], false).unwrap();
            println!("holding");
            thread::sleep(Duration::from_secs(60));
            return;
        }
        // It ends when it was asked to by its options, and its input ends.
        let program = stand_in("held", r#"case "$*" in *--until-eof*) cat >/dev/null;; *) exec sleep 60;; esac"#);
        let mut window = Command::new(std::env::current_exe().unwrap())
            .args(["--exact", "backend::tests::a_sketch_is_told_of_its_window_being_killed", "--nocapture"])
            .env(HELD, &program)
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut said = BufReader::new(window.stdout.take().unwrap());
        let mut line = String::new();
        while !line.contains("holding") {
            line.clear();
            assert_ne!(said.read_line(&mut line).unwrap(), 0, "the copy of this test started no sketch");
        }
        window.kill().unwrap();
        window.wait().unwrap();
        // The sketch has the same output, which ends once nobody is left to write to it.
        let (ended, end) = channel();
        thread::spawn(move || {
            let _ = ended.send(said.read_to_string(&mut String::new()));
        });
        end.recv_timeout(Duration::from_secs(10)).expect("the sketch ends with its window").unwrap();
        fs::remove_file(program).unwrap();
    }

    #[test]
    fn a_sketch_that_does_not_heed_its_input_ends_when_the_window_is_closed() {
        let program = stand_in("heedless", "exec sleep 60");
        let mut backend = Backend::start(&program, "sketch", &[], false).unwrap();
        assert_eq!(backend.ended(), None);
        let process = backend.child.id().to_string();
        drop(backend);
        // This process never waited for it, so what is left of it is its number.
        let runs = || {
            let told = Command::new("ps").args(["-o", "stat=", "-p", &process]).output().unwrap();
            let state = String::from_utf8(told.stdout).unwrap();
            !state.trim().is_empty() && !state.trim().starts_with('Z')
        };
        let closed = Instant::now();
        while runs() {
            assert!(closed.elapsed() < Duration::from_secs(10), "its process is ended");
            thread::sleep(Duration::from_millis(20));
        }
        fs::remove_file(program).unwrap();
    }

    #[test]
    fn a_texture_is_asked_for_only_of_a_sketch_that_draws_on_the_device() {
        let told = |line: &str| draws_on_the_device(&line.split_whitespace().map(str::to_owned).collect::<Vec<_>>());
        assert!(told("") && told("--out cpu") && told("--target device --pixel-ratio 2"));
        assert!(!told("--target cpu") && !told("--pixel-ratio 2 --target=auto"));
    }
}
