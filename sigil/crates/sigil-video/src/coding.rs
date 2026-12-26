use std::fmt;
use std::path::Path;

use crate::deliver::Alpha;
use crate::shrink::height_at;
use crate::{Error, Settings};

/// How the pictures of a video are coded.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
#[non_exhaustive]
pub enum Coding {
    /// What every player and browser shows. It keeps no alpha.
    H264,
    /// Smaller than H.264 at the same look, and shown by fewer. In a mov
    /// that a Mac writes it keeps alpha.
    Hevc,
    /// Nearly what was given, in large files, for editing. It keeps alpha.
    ProRes4444,
    /// What a WebM file holds. It keeps alpha.
    Vp9,
    /// An animated GIF: 256 colours a frame, each pixel of which is seen or
    /// is not.
    Gif,
}

impl fmt::Display for Coding {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::H264 => "H.264",
            Self::Hevc => "HEVC",
            Self::ProRes4444 => "ProRes 4444",
            Self::Vp9 => "VP9",
            Self::Gif => "GIF",
        })
    }
}

/// The kind of file, which its name says.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Container {
    Mp4,
    Mov,
    WebM,
    Gif,
}

impl Container {
    /// Every kind, by how the names of its files end.
    pub(crate) const KNOWN: [(&'static str, Self); 4] =
        [("mp4", Self::Mp4), ("mov", Self::Mov), ("webm", Self::WebM), ("gif", Self::Gif)];

    pub(crate) fn of(path: &Path) -> Result<Self, Error> {
        let extension = path.extension().unwrap_or_default();
        let known = Self::KNOWN.into_iter().find(|(known, _)| extension.eq_ignore_ascii_case(known));
        known.map(|(_, container)| container).ok_or_else(|| Error::UnknownExtension { path: path.to_owned() })
    }

    pub(crate) fn extension(self) -> &'static str {
        Self::KNOWN.into_iter().find_map(|(name, known)| (known == self).then_some(name)).unwrap_or_default()
    }

    /// The codings a file of this kind is written in.
    fn codings(self) -> &'static [Coding] {
        match self {
            Self::Mp4 => &[Coding::H264, Coding::Hevc],
            Self::Mov => &[Coding::ProRes4444, Coding::Hevc, Coding::H264],
            Self::WebM => &[Coding::Vp9],
            Self::Gif => &[Coding::Gif],
        }
    }

    /// The one it is written in where nothing else is said.
    fn usual(self, keep_alpha: bool) -> Coding {
        match self {
            Self::Mov if !keep_alpha => Coding::Hevc,
            _ => self.codings()[0],
        }
    }
}

/// What is to be written, worked out from what was asked for and found to
/// be possible.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Plan {
    pub(crate) container: Container,
    pub(crate) coding: Coding,
    /// How large the frames are that are given.
    pub(crate) given: (u32, u32),
    /// How large they are in the file.
    pub(crate) width: u32,
    pub(crate) height: u32,
    /// Frames, and the seconds they fill.
    pub(crate) frame_rate: (u32, u32),
    /// What the coding is given of a frame that can be seen through.
    pub(crate) alpha: Alpha,
    /// Bits a second, where they were said.
    pub(crate) bit_rate: Option<u32>,
    /// Whether the Mac's own writer writes it, and not ffmpeg.
    pub(crate) by_the_system: bool,
}

impl Plan {
    pub(crate) fn of(path: &Path, settings: &Settings) -> Result<Self, Error> {
        let Settings {
            width,
            height,
            written_width,
            frame_rate,
            coding,
            keep_alpha,
            bit_rate,
        } = *settings;
        let unfit = |reason: String| Error::Unfit {
            path: path.to_owned(),
            reason,
        };
        let container = Container::of(path)?;
        let coding = coding.unwrap_or_else(|| container.usual(keep_alpha));
        if !container.codings().contains(&coding) {
            let taken: Vec<_> = container.codings().iter().map(Coding::to_string).collect();
            return Err(unfit(format!(
                "a .{} file holds {}, not {coding}",
                container.extension(),
                taken.join(" or ")
            )));
        }

        if width == 0 || height == 0 {
            return Err(unfit(format!("{width} by {height} pixels is no size")));
        }
        let given = (width, height);
        let even = matches!(coding, Coding::H264 | Coding::Hevc);
        let (width, height) = match written_width {
            None => given,
            Some(0) => return Err(unfit("a video is at least 1 pixel wide".to_owned())),
            Some(across) if across > width => {
                return Err(unfit(format!("its frames are {width} pixels wide, and are not made larger to be {across}")));
            }
            Some(across) => (across, height_at(across, given, even)),
        };
        if even && (width % 2 == 1 || height % 2 == 1) {
            return Err(unfit(format!(
                "{coding} keeps one colour for every two by two pixels, so both sides are even: {width} by {height} \
                 pixels is not, and {} by {} is",
                width.next_multiple_of(2),
                height.next_multiple_of(2)
            )));
        }
        // A side is kept as a number of two bytes in every kind of file, and
        // what shows the first two takes none that is longer.
        let longest = if even { 8192 } else { 65535 };
        if width.max(height) > longest {
            return Err(unfit(format!("a side in {coding} is at most {longest} pixels, not {}", width.max(height))));
        }
        let (frames, seconds) = frame_rate;
        if frames == 0 || seconds == 0 || i32::try_from(frames.max(seconds)).is_err() {
            return Err(unfit(format!("{frames}/{seconds} frames a second is no frame rate")));
        }
        // The fastest at which each frame is still shown at its own time.
        let fastest = match container {
            Container::Gif => Some((50, "what shows a GIF slows down frames that stand for less than two hundredths of a second")),
            Container::WebM => Some((1000, "a WebM file tells time in thousandths of a second")),
            Container::Mp4 | Container::Mov => None,
        };
        if let Some((fastest, why)) = fastest
            && u64::from(frames) > fastest * u64::from(seconds)
        {
            return Err(unfit(format!("{frames}/{seconds} frames a second is more than {fastest}, and {why}")));
        }
        if container == Container::Gif && u64::from(seconds) > 655 * u64::from(frames) {
            return Err(unfit("a frame of a GIF stands for at most 655 seconds".to_owned()));
        }
        if bit_rate == Some(0) {
            return Err(unfit("no picture is written in 0 bits a second".to_owned()));
        }
        if bit_rate.is_some() && matches!(coding, Coding::ProRes4444 | Coding::Gif) {
            return Err(unfit(format!("{coding} takes the bits its pictures need, and no bit rate")));
        }

        let by_the_system = cfg!(target_os = "macos") && matches!(container, Container::Mp4 | Container::Mov);
        let alpha = match coding {
            _ if !keep_alpha => Alpha::Flattened,
            Coding::H264 => Alpha::Flattened,
            Coding::Hevc if by_the_system && container == Container::Mov => Alpha::Multiplied,
            Coding::Hevc => Alpha::Flattened,
            Coding::ProRes4444 | Coding::Vp9 | Coding::Gif => Alpha::Straight,
        };
        Ok(Self {
            container,
            coding,
            given,
            width,
            height,
            frame_rate,
            alpha,
            bit_rate,
            by_the_system,
        })
    }

    /// How many frames there may be from one that stands alone to the next:
    /// two seconds of them, which is how far back a seek has to begin.
    pub(crate) fn keyframes_apart(&self) -> u32 {
        let (frames, seconds) = self.frame_rate;
        (2 * u64::from(frames)).div_ceil(u64::from(seconds)).try_into().unwrap_or(u32::MAX)
    }

    /// How many pixels of a frame that is given one in the file covers, each
    /// way.
    pub(crate) fn scale(&self) -> f64 {
        f64::from(self.given.0) / f64::from(self.width)
    }

    pub(crate) fn has_alpha(&self) -> bool {
        self.alpha != Alpha::Flattened
    }
}
