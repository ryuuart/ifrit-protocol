use std::fs::{File, Metadata};
use std::io::{self, Seek};
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::time::SystemTime;

use crate::Error;

/// A file to be read, held open: what takes its place at its path, or that
/// it is removed from there, changes nothing for whoever reads from this.
#[derive(Debug)]
pub(crate) struct Source {
    path: PathBuf,
    file: File,
    mark: Mark,
}

/// What tells a file from every other and from itself written over: where
/// it lies, how long it is and when it was last written to.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Mark {
    place: (u64, u64),
    length: u64,
    written: Option<SystemTime>,
}

impl Mark {
    fn of(file: &Metadata) -> Self {
        Self {
            place: place(file),
            length: file.len(),
            written: file.modified().ok(),
        }
    }
}

/// The volume and the number a file has there, which no other file has while
/// this one is open.
#[cfg(unix)]
fn place(file: &Metadata) -> (u64, u64) {
    use std::os::unix::fs::MetadataExt;
    (file.dev(), file.ino())
}

/// Where a file's number is not to be had, its length and its time tell it.
#[cfg(not(unix))]
fn place(_: &Metadata) -> (u64, u64) {
    (0, 0)
}

impl Source {
    /// Opens the file at `path`.
    pub(crate) fn open(path: &Path) -> Result<Self, Error> {
        let missing = |reason: String| Error::NotFound {
            path: path.to_owned(),
            reason,
        };
        // Looked at first, for opening a pipe waits for what writes to it.
        if !std::fs::metadata(path).map_err(|problem| missing(problem.to_string()))?.is_file() {
            return Err(missing("it is not a file".to_owned()));
        }
        let file = File::open(path).map_err(|problem| missing(problem.to_string()))?;
        let mark = Mark::of(&file.metadata().map_err(|problem| missing(problem.to_string()))?);
        Ok(Self {
            path: path.to_owned(),
            file,
            mark,
        })
    }

    /// Opens the file at `path`, which has to be the one of this mark still.
    pub(crate) fn again(path: &Path, mark: Mark) -> Result<Self, Error> {
        let source = Self::open(path)?;
        if source.mark == mark { Ok(source) } else { Err(source.replaced()) }
    }

    pub(crate) fn path(&self) -> &Path {
        &self.path
    }

    pub(crate) fn mark(&self) -> Mark {
        self.mark
    }

    /// Refuses a file that was written over where it lies since it was
    /// opened, of which nothing is left to read on from.
    pub(crate) fn unchanged(&self) -> Result<(), Error> {
        let stands = self.file.metadata().is_ok_and(|file| Mark::of(&file) == self.mark);
        if stands { Ok(()) } else { Err(self.replaced()) }
    }

    /// Refuses what was opened by the file's path, after this was, where
    /// another file had come there by then.
    #[cfg(target_os = "macos")]
    pub(crate) fn still_there(&self) -> Result<(), Error> {
        Self::again(&self.path, self.mark).map(drop)
    }

    /// The file from its start, for a program to be given as its input. No
    /// two programs may read from it at once: on some systems they share
    /// the place they read at.
    pub(crate) fn input(&self) -> io::Result<Stdio> {
        let mut file = self.file.try_clone()?;
        file.rewind()?;
        Ok(file.into())
    }

    fn replaced(&self) -> Error {
        Error::Replaced { path: self.path.clone() }
    }
}
