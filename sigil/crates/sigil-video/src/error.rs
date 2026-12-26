use std::fmt;
use std::path::PathBuf;

use crate::coding::Container;

/// Why a video could not be opened, a frame of it not be given, or one not
/// be written.
#[derive(Clone, Debug, PartialEq)]
#[non_exhaustive]
pub enum Error {
    /// There is no file at the path, or it cannot be read at all.
    NotFound { path: PathBuf, reason: String },
    /// The file is in a format, or holds pictures in a coding, that no
    /// reader here decodes.
    UnknownFormat { path: PathBuf, reason: String },
    /// The file is one for the programs of FFmpeg to read or write, and
    /// `program`, which is one of them, could not be started.
    MissingProgram {
        path: PathBuf,
        program: &'static str,
        reason: String,
    },
    /// The file is in a format the reader knows and is not whole, or is
    /// not what its name says.
    Damaged { path: PathBuf, reason: String },
    /// The file at the path is no longer the one that was opened, or was
    /// written over since.
    Replaced { path: PathBuf },
    /// The file is media with no moving picture in it, such as a song.
    NoPicture { path: PathBuf },
    /// The file was opened, and the pictures for this time, in seconds on
    /// the file's timeline, could not be decoded.
    Decode { path: PathBuf, time: f64, reason: String },
    /// The graphics device cannot take the decoded frames, or not hand over
    /// those to be written.
    Device { reason: String },
    /// A time or a rate that is no finite number.
    NotFinite { what: &'static str, value: f64 },
    /// A video is to be written to a file whose name says none of the kinds
    /// that are written.
    UnknownExtension { path: PathBuf },
    /// What is asked for cannot be written in a file of this kind: its
    /// coding, its size or its frame rate.
    Unfit { path: PathBuf, reason: String },
    /// A clip was to take no more than `most` bytes, and the `smallest` that
    /// was made of it takes more. There is no file of it.
    TooLarge {
        path: PathBuf,
        most: u64,
        smallest: u64,
        reason: String,
    },
    /// No file can be written at the path.
    NotWritable { path: PathBuf, reason: String },
    /// A frame that was given is not one of the video being written, whose
    /// frames are `width` by `height` pixels.
    WrongFrame {
        path: PathBuf,
        width: u32,
        height: u32,
        reason: String,
    },
    /// The video could not be coded or its file not be closed. There is no
    /// file of it.
    Encode { path: PathBuf, reason: String },
}

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotFound { path, reason } => {
                write!(formatter, "the video '{}' cannot be read: {reason}", path.display())
            }
            Self::UnknownFormat { path, reason } => write!(
                formatter,
                "the video '{}' is in a format, or its pictures are in a coding, that is not decoded here: {reason}",
                path.display()
            ),
            Self::MissingProgram { path, program, reason } => write!(
                formatter,
                "the video '{}' is in a format that the program {program} is used for, as WebM, Matroska \
                 and GIF files are, and {program} could not be started: {reason}. It is one of FFmpeg's programs, looked for on PATH: \
                 install them with 'brew install ffmpeg' on a Mac, or with the package 'ffmpeg' of a Linux system",
                path.display()
            ),
            Self::Damaged { path, reason } => write!(
                formatter,
                "'{}' cannot be read as a video: it is damaged, cut short or no video at all: {reason}",
                path.display()
            ),
            Self::Replaced { path } => write!(
                formatter,
                "the video '{}' was replaced or written over since it was opened, and has to be opened afresh",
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
                write!(formatter, "the graphics device cannot be used for a video's frames: {reason}")
            }
            Self::NotFinite { what, value } => write!(formatter, "{what} is a finite number, not {value}"),
            Self::UnknownExtension { path } => {
                let known: Vec<_> = Container::KNOWN.iter().map(|(extension, _)| format!(".{extension}")).collect();
                write!(
                    formatter,
                    "the name '{}' does not say what kind of video to write: it ends in one of {}",
                    path.display(),
                    known.join(", ")
                )
            }
            Self::Unfit { path, reason } => {
                write!(formatter, "the video '{}' cannot be written as asked: {reason}", path.display())
            }
            Self::TooLarge { path, most, smallest, reason } => write!(
                formatter,
                "the video '{}' cannot be made as small as {most} bytes: the smallest it came to is {smallest} bytes, \
                 {reason}. Allow it more, or make it shorter or narrower",
                path.display()
            ),
            Self::NotWritable { path, reason } => {
                write!(formatter, "no video can be written at '{}': {reason}", path.display())
            }
            Self::WrongFrame { path, width, height, reason } => write!(
                formatter,
                "a frame given to the video '{}', whose frames are {width} by {height} pixels, was refused: {reason}",
                path.display()
            ),
            Self::Encode { path, reason } => {
                write!(formatter, "the video '{}' could not be written: {reason}", path.display())
            }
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
