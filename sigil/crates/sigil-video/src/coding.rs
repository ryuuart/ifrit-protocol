use std::fmt;
use std::path::Path;

use crate::clip::Take;
use crate::deliver::Alpha;
use crate::shrink::{height_at, whole};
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
    /// An animated GIF: 256 colours, each pixel of which is seen or is not.
    Gif,
    /// An animated WebP, which has every colour and keeps alpha. It is mostly
    /// smaller than a GIF, and larger where a fine grain moves.
    WebP,
}

impl Coding {
    /// Whether it keeps one colour for every two by two pixels, and so takes
    /// an even number of them each way.
    fn takes_even(self) -> bool {
        matches!(self, Self::H264 | Self::Hevc)
    }
}

impl fmt::Display for Coding {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::H264 => "H.264",
            Self::Hevc => "HEVC",
            Self::ProRes4444 => "ProRes 4444",
            Self::Vp9 => "VP9",
            Self::Gif => "GIF",
            Self::WebP => "WebP",
        })
    }
}

/// The most frames a second a clip has where nothing is said.
const USUAL_RATE: u32 = 30;

/// The most pixels across a clip has where nothing is said: type is still
/// read at it, and it fills what a conversation shows a picture in.
const USUAL_WIDTH: u32 = 640;

/// How many seconds a clip has of what does not say how long it is.
const USUAL_DURATION: f64 = 4.0;

/// How good a clip is where nothing is said, from 0 to 1: what is lost is
/// not seen without looking for it.
const USUAL_QUALITY: f64 = 0.75;

/// What a file is to have of a run of frames where nobody says, which
/// [`Writer::usual`](crate::Writer::usual) answers.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Usual {
    /// Of how many frames one is given to the writer.
    pub step: u32,
    /// How many pixels across it has at most, or none for as many as there
    /// are.
    pub most_width: Option<u32>,
    /// How many seconds it has of a run that does not say how long it is, or
    /// none where that has to be said.
    pub duration: Option<f64>,
    /// Whether it takes an even number of pixels each way and no other.
    pub even: bool,
}

/// The kind of file, which its name says.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Container {
    Mp4,
    Mov,
    WebM,
    Gif,
    WebP,
}

impl Container {
    /// Every kind, by how the names of its files end.
    pub(crate) const KNOWN: [(&'static str, Self); 5] = [
        ("mp4", Self::Mp4),
        ("mov", Self::Mov),
        ("webm", Self::WebM),
        ("gif", Self::Gif),
        ("webp", Self::WebP),
    ];

    pub(crate) fn of(path: &Path) -> Result<Self, Error> {
        let extension = path.extension().unwrap_or_default();
        let known = Self::KNOWN.into_iter().find(|(known, _)| extension.eq_ignore_ascii_case(known));
        known.map(|(_, container)| container).ok_or_else(|| Error::UnknownExtension { path: path.to_owned() })
    }

    pub(crate) fn extension(self) -> &'static str {
        Self::KNOWN.into_iter().find_map(|(name, known)| (known == self).then_some(name)).unwrap_or_default()
    }

    /// Whether it is a clip, which is shown where a picture is and is made
    /// to be small.
    pub(crate) fn is_clip(self) -> bool {
        matches!(self, Self::Gif | Self::WebP)
    }

    /// What is taken of a run at `frame_rate` where nobody said: a video has
    /// it all, and a clip, which takes bytes for every frame and pixel, no
    /// more than it needs to be seen and to be seen as moving.
    pub(crate) fn usual_of(self, (frames, seconds): (u32, u32)) -> Usual {
        let even = self.usual(true).takes_even();
        if !self.is_clip() {
            return Usual { step: 1, most_width: None, duration: None, even };
        }
        Usual {
            step: frames.div_ceil(seconds.saturating_mul(USUAL_RATE).max(1)).max(1),
            most_width: Some(USUAL_WIDTH),
            duration: Some(USUAL_DURATION),
            even,
        }
    }

    /// The codings a file of this kind is written in.
    fn codings(self) -> &'static [Coding] {
        match self {
            Self::Mp4 => &[Coding::H264, Coding::Hevc],
            Self::Mov => &[Coding::ProRes4444, Coding::Hevc, Coding::H264],
            Self::WebM => &[Coding::Vp9],
            Self::Gif => &[Coding::Gif],
            Self::WebP => &[Coding::WebP],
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
    /// How many pixels of a frame that is given one in the file covers, each
    /// way.
    pub(crate) scale: f64,
    /// Frames, and the seconds they fill.
    pub(crate) frame_rate: (u32, u32),
    /// What the coding is given of a frame that can be seen through.
    pub(crate) alpha: Alpha,
    /// Bits a second, where they were said.
    pub(crate) bit_rate: Option<u32>,
    /// How good a clip is, from 0 to 1.
    pub(crate) quality: f64,
    /// How many bytes a clip may have, where that was said.
    pub(crate) most_bytes: Option<u64>,
    /// How many frames are to come, where that was said.
    pub(crate) expected_frames: Option<u64>,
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
            quality,
            most_bytes,
            expected_frames,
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

        if coding == Coding::WebP && !cfg!(feature = "webp") {
            return Err(unfit("this build of sigil-video was made without its feature 'webp', which writes them".to_owned()));
        }

        if !(width > 0.0 && height > 0.0 && width.max(height) <= f64::from(u32::MAX)) {
            return Err(unfit(format!("{width} by {height} pixels is no size")));
        }
        let (picture, given) = ((width, height), (width.ceil() as u32, height.ceil() as u32));
        let even = coding.takes_even();
        let (wide, down) = (whole(width), whole(height));
        let (width, height, scale) = match written_width {
            None => (wide, down, 1.0),
            Some(0) => return Err(unfit("a video is at least 1 pixel wide".to_owned())),
            Some(across) if across > wide => {
                return Err(unfit(format!("its frames are {wide} pixels wide, and are not made larger to be {across}")));
            }
            Some(across) => {
                let scale = if across == wide { 1.0 } else { width / f64::from(across) };
                (across, height_at(across, picture, even), scale)
            }
        };
        if even && (width % 2 == 1 || height % 2 == 1) {
            return Err(unfit(format!(
                "{coding} keeps one colour for every two by two pixels, so both sides are even: {width} by {height} \
                 pixels is not, and {} by {} is, or a width of {} said of the file",
                width.next_multiple_of(2),
                height.next_multiple_of(2),
                (width / 2 * 2).max(2)
            )));
        }
        // A side is kept as a number of two bytes in every kind of file but a
        // WebP, which has fourteen bits for it, and what shows the first two
        // takes none that is longer.
        let longest = match coding {
            _ if even => 8192,
            Coding::WebP => 16383,
            _ => 65535,
        };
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
            Container::WebP => Some((90, "what shows a WebP slows down frames that stand for a hundredth of a second or less")),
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
        if container == Container::WebP && u64::from(seconds) > 16777 * u64::from(frames) {
            return Err(unfit("a frame of a WebP stands for at most 16777 seconds".to_owned()));
        }
        if bit_rate == Some(0) {
            return Err(unfit("no picture is written in 0 bits a second".to_owned()));
        }
        if bit_rate.is_some() && matches!(coding, Coding::ProRes4444 | Coding::Gif | Coding::WebP) {
            return Err(unfit(format!("{coding} takes the bits its pictures need, and no bit rate")));
        }

        if (quality.is_some() || most_bytes.is_some()) && !container.is_clip() {
            return Err(unfit(format!(
                "how good it is and how many bytes it may have are said of a clip, a .webp or a .gif, and not of a .{}",
                container.extension()
            )));
        }
        let quality = quality.unwrap_or(USUAL_QUALITY);
        if !(0.0..=1.0).contains(&quality) {
            return Err(unfit(format!("a quality is from 0, the smallest file, to 1, not {quality}")));
        }
        if most_bytes == Some(0) {
            return Err(unfit("no clip is written in 0 bytes".to_owned()));
        }

        let by_the_system = cfg!(target_os = "macos") && matches!(container, Container::Mp4 | Container::Mov);
        let alpha = match coding {
            _ if !keep_alpha => Alpha::Flattened,
            Coding::H264 => Alpha::Flattened,
            Coding::Hevc if by_the_system && container == Container::Mov => Alpha::Multiplied,
            Coding::Hevc => Alpha::Flattened,
            Coding::ProRes4444 | Coding::Vp9 | Coding::Gif | Coding::WebP => Alpha::Straight,
        };
        Ok(Self {
            container,
            coding,
            given,
            width,
            height,
            scale,
            frame_rate,
            alpha,
            bit_rate,
            quality,
            most_bytes,
            expected_frames,
            by_the_system,
        })
    }

    /// The same clip coded in one way of several.
    pub(crate) fn taken(&self, take: &Take) -> Self {
        let (frames, seconds) = self.frame_rate;
        Self {
            width: take.width,
            height: height_at(take.width, (f64::from(self.width), f64::from(self.height)), false),
            frame_rate: (frames, seconds.saturating_mul(take.every)),
            quality: take.quality,
            ..*self
        }
    }

    /// How many frames there may be from one that stands alone to the next:
    /// two seconds of them, which is how far back a seek has to begin.
    pub(crate) fn keyframes_apart(&self) -> u32 {
        let (frames, seconds) = self.frame_rate;
        (2 * u64::from(frames)).div_ceil(u64::from(seconds)).try_into().unwrap_or(u32::MAX)
    }

    pub(crate) fn has_alpha(&self) -> bool {
        self.alpha != Alpha::Flattened
    }
}
