use std::fs::File;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

use crate::Error;
use crate::coding::Plan;
use crate::rows::Drawn;
use crate::unfinished::Unfinished;

/// Frames kept as they were given, in a hidden file beside the video, which
/// is removed when this is let go. They may be more than memory holds.
#[derive(Debug)]
pub(super) struct Kept {
    path: PathBuf,
    file: File,
    /// How many bytes one frame has.
    size: usize,
    frames: u64,
    _unfinished: Unfinished,
}

impl Kept {
    pub(super) fn beside(path: &Path, plan: &Plan) -> Result<Self, Error> {
        let unfinished = Unfinished::beside(path, "frames")?;
        let file = File::options().read(true).write(true).open(unfinished.path());
        Ok(Self {
            path: path.to_owned(),
            file: file.map_err(|problem| failed(path, &problem))?,
            size: plan.width as usize * plan.height as usize * 4,
            frames: 0,
            _unfinished: unfinished,
        })
    }

    pub(super) fn frames(&self) -> u64 {
        self.frames
    }

    pub(super) fn add(&mut self, frame: &Drawn) -> Result<(), Error> {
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

fn failed(path: &Path, problem: &io::Error) -> Error {
    Error::Encode {
        path: path.to_owned(),
        reason: format!("its frames could not be kept beside it until the last had come: {problem}"),
    }
}
