use std::fs::File;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

use crate::Error;
use crate::coding::Plan;
use crate::rows::Drawn;
use crate::unfinished::Unfinished;

/// Frames kept as they were given, in a hidden file beside the video, which
/// is removed when this is let go. They may be more than memory holds, and
/// take at most half of what is free on the disk, which others need too.
#[derive(Debug)]
pub(super) struct Kept {
    path: PathBuf,
    file: File,
    /// How many bytes one frame has.
    size: usize,
    frames: u64,
    /// How many bytes were free when it began, where the system says.
    free: Option<u64>,
    _unfinished: Unfinished,
}

impl Kept {
    pub(super) fn beside(path: &Path, plan: &Plan) -> Result<Self, Error> {
        let unfinished = Unfinished::beside(path, "frames")?;
        let file = File::options().read(true).write(true).open(unfinished.path());
        let free = free(unfinished.path());
        let size = plan.width as usize * plan.height as usize * 4;
        if let Some(frames) = plan.expected_frames {
            finds_room(path, frames, size, free)?;
        }
        Ok(Self {
            path: path.to_owned(),
            file: file.map_err(|problem| failed(path, &problem))?,
            size,
            frames: 0,
            free,
            _unfinished: unfinished,
        })
    }

    pub(super) fn frames(&self) -> u64 {
        self.frames
    }

    pub(super) fn add(&mut self, frame: &Drawn) -> Result<(), Error> {
        finds_room(&self.path, self.frames + 1, self.size, self.free)?;
        frame.rows(|rows| self.file.write_all(rows))?.map_err(|problem| failed(&self.path, &problem))?;
        self.frames += 1;
        Ok(())
    }

    /// Reads a frame into `frame`, in place of what is there.
    pub(super) fn read(&mut self, number: u64, frame: &mut Vec<u8>) -> Result<(), Error> {
        frame.resize(self.size, 0);
        let found = self.file.seek(SeekFrom::Start(number * self.size as u64));
        found.and_then(|_| self.file.read_exact(frame)).map_err(|problem| failed(&self.path, &problem))
    }
}

/// How many bytes are free on the disk that `path` is on.
#[cfg(unix)]
fn free(path: &Path) -> Option<u64> {
    let disk = rustix::fs::statvfs(path).ok()?;
    Some(disk.f_bavail.saturating_mul(disk.f_frsize))
}

#[cfg(not(unix))]
fn free(_: &Path) -> Option<u64> {
    None
}

/// Refuses `frames` of `size` bytes each where they would take more than half
/// of what is `free`.
fn finds_room(path: &Path, frames: u64, size: usize, free: Option<u64>) -> Result<(), Error> {
    let takes = frames.saturating_mul(size as u64);
    let Some(free) = free.filter(|free| takes > free / 2) else { return Ok(()) };
    let gigabytes = |bytes: u64| bytes as f64 / 1e9;
    Err(Error::Unfit {
        path: path.to_owned(),
        reason: format!(
            "its frames are kept on the disk until it is made, and {frames} of them take {:.1} GB, more than half of the \
             {:.1} GB that are free there. Make it narrower or shorter, or a .webp with no limit to its bytes, of which \
             none are kept",
            gigabytes(takes),
            gigabytes(free)
        ),
    })
}

fn failed(path: &Path, problem: &io::Error) -> Error {
    Error::Encode {
        path: path.to_owned(),
        reason: format!("its frames could not be kept beside it until the last had come: {problem}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn frames_take_no_more_than_half_of_what_is_free() {
        let asked = |frames, free| finds_room(Path::new("a.gif"), frames, 2400 * 1680 * 4, free);
        assert_eq!((asked(720, None), asked(720, Some(30_000_000_000))), (Ok(()), Ok(())));
        let said = asked(720, Some(14_000_000_000)).unwrap_err().to_string();
        for words in ["a.gif", "720 of them take 11.6 GB", "14.0 GB that are free", "narrower or shorter"] {
            assert!(said.contains(words), "{said}");
        }
    }

    #[cfg(unix)]
    #[test]
    fn a_disk_says_how_much_is_free() {
        assert!(free(Path::new(".")).is_some_and(|bytes| bytes > 0));
        assert_eq!(free(Path::new("no such folder")), None);
    }
}
