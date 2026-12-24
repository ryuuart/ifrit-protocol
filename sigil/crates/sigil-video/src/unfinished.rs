use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::process;
use std::sync::atomic::{AtomicU64, Ordering};

use crate::Error;

/// The file a video is written to until it is whole: one of a hidden name
/// in the folder the video belongs in, so that taking its place there is
/// one step. It is removed when it is let go without that.
#[derive(Debug)]
pub(crate) struct Unfinished {
    path: PathBuf,
    /// Where it belongs once it is whole.
    place: PathBuf,
}

impl Unfinished {
    /// Finds out whether a file can be written at `path`, by making the
    /// one that stands in for it.
    pub(crate) fn beside(path: &Path, extension: &str) -> Result<Self, Error> {
        static COUNT: AtomicU64 = AtomicU64::new(0);
        let refused = |reason: String| Error::NotWritable {
            path: path.to_owned(),
            reason,
        };
        match fs::metadata(path) {
            Ok(there) if there.is_dir() => return Err(refused("it is a folder".to_owned())),
            Ok(there) if there.permissions().readonly() => {
                return Err(refused("there is a file that may not be written to".to_owned()));
            }
            Ok(_) => {}
            Err(problem) if problem.kind() == io::ErrorKind::NotFound => {}
            Err(problem) => return Err(refused(problem.to_string())),
        }
        let folder = path.parent().filter(|folder| !folder.as_os_str().is_empty()).unwrap_or(Path::new("."));
        // Followed from the root on, because the process may be in another
        // folder by the time the file is whole.
        let folder = fs::canonicalize(folder)
            .map_err(|problem| refused(format!("its folder '{}' cannot be used: {problem}", folder.display())))?;
        let place = folder.join(path.file_name().unwrap_or_default());
        let number = COUNT.fetch_add(1, Ordering::Relaxed);
        let unfinished = folder.join(format!(".sigil-video-{}-{number}.{extension}", process::id()));
        // One of this name was left by a process that is no more.
        fs::File::create(&unfinished).map_err(|problem| refused(problem.to_string()))?;
        Ok(Self { path: unfinished, place })
    }

    pub(crate) fn path(&self) -> &Path {
        &self.path
    }

    /// Puts the file where the video belongs, in place of what is there,
    /// and answers how many bytes it has.
    pub(crate) fn keep(self) -> io::Result<u64> {
        let bytes = fs::metadata(&self.path)?.len();
        fs::rename(&self.path, &self.place)?;
        Ok(bytes)
    }
}

impl Drop for Unfinished {
    fn drop(&mut self) {
        // Once it has been put in its place there is none.
        let _ = fs::remove_file(&self.path);
    }
}
