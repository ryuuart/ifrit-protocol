use std::fmt;
use std::path::PathBuf;

/// Why a video could not be opened or a frame of it not be given.
#[derive(Clone, Debug, PartialEq)]
#[non_exhaustive]
pub enum Error {
    /// There is no file at the path, or it cannot be read at all.
    NotFound { path: PathBuf, reason: String },
    /// The file is in a format, or holds pictures in a coding, that the
    /// system's reader does not decode. Another reader might.
    UnknownFormat { path: PathBuf, reason: String },
    /// The file is in a format the reader knows and is not whole, or is
    /// not what its name says.
    Damaged { path: PathBuf, reason: String },
    /// The file is media with no moving picture in it, such as a song.
    NoPicture { path: PathBuf },
    /// The file was opened, and the pictures for this time, in seconds on
    /// the file's timeline, could not be decoded.
    Decode { path: PathBuf, time: f64, reason: String },
    /// The graphics device cannot take the decoded frames.
    Device { reason: String },
    /// A time or a rate that is no finite number.
    NotFinite { what: &'static str, value: f64 },
}

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotFound { path, reason } => {
                write!(formatter, "the video '{}' cannot be read: {reason}", path.display())
            }
            Self::UnknownFormat { path, reason } => write!(
                formatter,
                "the video '{}' is in a format the system's own reader does not decode, as WebM and Matroska \
                 files are: {reason}. The ffmpeg program reads such files; converted by it to an mp4 or mov \
                 file, the video opens here",
                path.display()
            ),
            Self::Damaged { path, reason } => write!(
                formatter,
                "'{}' cannot be read as a video: it is damaged, cut short or no video at all: {reason}",
                path.display()
            ),
            Self::NoPicture { path } => {
                write!(formatter, "'{}' holds no moving picture", path.display())
            }
            Self::Decode { path, time, reason } => write!(
                formatter,
                "the video '{}' could not be decoded at {time:.3} seconds: {reason}",
                path.display()
            ),
            Self::Device { reason } => {
                write!(formatter, "the graphics device cannot show a video's frames: {reason}")
            }
            Self::NotFinite { what, value } => write!(formatter, "{what} is a finite number, not {value}"),
        }
    }
}

impl std::error::Error for Error {}

/// `value`, or the refusal of a number that is none.
pub(crate) fn finite(what: &'static str, value: f64) -> Result<f64, Error> {
    if value.is_finite() {
        Ok(value)
    } else {
        Err(Error::NotFinite { what, value })
    }
}
