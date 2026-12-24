use std::collections::HashMap;

use super::program::{command, hand, output, unreadable};
use crate::source::Source;
use crate::{Error, Info};

/// What `ffprobe` says of a file, with the pictures described as `ffmpeg`
/// hands them over: turned and cropped as the file says, their pixels not
/// yet square.
#[derive(Debug)]
pub(super) struct File {
    pub(super) info: Info,
    /// The number of the stream that holds the pictures.
    pub(super) stream: usize,
    /// The decoder to ask for by name, where the one that would be taken
    /// does not give all that is there.
    pub(super) decoder: Option<&'static str>,
    /// What FFmpeg calls the format of the file.
    pub(super) demuxer: String,
    pub(super) width: u32,
    pub(super) height: u32,
    /// How many ticks the pictures' clock has to a second.
    pub(super) ticks: f64,
    /// The time in the file at which its timeline is at nought.
    pub(super) origin: f64,
    /// What FFmpeg calls the order its pixels are decoded to, and its words
    /// for their colour, `unknown` or `unspecified` where the file does not
    /// say.
    pub(super) pixels: String,
    pub(super) range: String,
    pub(super) matrix: String,
    pub(super) primaries: String,
    pub(super) transfer: String,
    pub(super) siting: String,
}

/// What is asked about: the streams, and the file as a whole.
const ASKED: &str = "stream=index,codec_type,codec_name,width,height,sample_aspect_ratio,pix_fmt,color_range,\
    color_space,color_transfer,color_primaries,chroma_location,r_frame_rate,avg_frame_rate,time_base\
    :stream_disposition=attached_pic:stream_tags=alpha_mode\
    :stream_side_data=rotation,crop_top,crop_bottom,crop_left,crop_right:format=format_name,start_time,duration";

/// Asks `ffprobe` what the file is.
pub(super) fn file(source: &Source) -> Result<File, Error> {
    let path = source.path();
    let told = probed(source, &["-show_entries", ASKED, "-of", "flat"])?;
    let damaged = |reason: String| Error::Damaged {
        path: path.to_owned(),
        reason,
    };
    if !told.status.success() {
        return Err(damaged(last_words(&told.stderr)));
    }
    let answers = Answers::of(&String::from_utf8_lossy(&told.stdout));
    let kind = |at: usize| answers.stream(at, "codec_type");
    let streams = 0..answers.streams();
    // A picture attached to a song is no moving one.
    let at = streams
        .clone()
        .find(|at| kind(*at) == "video" && answers.stream(*at, "disposition.attached_pic") != "1")
        .ok_or_else(|| Error::NoPicture { path: path.to_owned() })?;
    let said = |name: &str| answers.stream(at, name);
    let number = |name: &str| said(name).parse::<f64>().ok();

    let codec = said("codec_name");
    if matches!(codec, "" | "none" | "unknown") {
        return Err(Error::UnknownFormat {
            path: path.to_owned(),
            reason: "ffmpeg has no decoder for its pictures".to_owned(),
        });
    }
    let (wide, high) = (number("width").unwrap_or(0.0), number("height").unwrap_or(0.0));
    if wide < 1.0 || high < 1.0 || matches!(said("pix_fmt"), "" | "unknown") {
        return Err(damaged(last_words(&told.stderr)));
    }

    let cropped = |name: &str| answers.beside(at, name).unwrap_or(0.0);
    let seen = |all: f64, before: &str, after: &str| (all - cropped(before) - cropped(after)).max(1.0);
    let (wide, high) = (seen(wide, "crop_left", "crop_right"), seen(high, "crop_top", "crop_bottom"));
    // What a pixel is across for what it is down.
    let shape = said("sample_aspect_ratio")
        .split_once(':')
        .and_then(|(across, down)| Some(across.parse::<f64>().ok()? / down.parse::<f64>().ok()?))
        .filter(|shape| shape.is_finite() && *shape > 0.0)
        .unwrap_or(1.0);
    let shown = ((wide * shape).round().max(1.0), high);
    let on_its_side = (answers.beside(at, "rotation").unwrap_or(0.0).rem_euclid(180.0) - 90.0).abs() <= 1.0;
    let turned = |(width, height): (f64, f64)| {
        if on_its_side { (height as u32, width as u32) } else { (width as u32, height as u32) }
    };
    let (width, height) = turned((wide, high));
    let (shown_width, shown_height) = turned(shown);

    // The decoders of FFmpeg's own for these two do not look at the alpha,
    // which lies beside the pictures as pictures of its own; those of the
    // library that made the codings do.
    let beside = said("tags.alpha_mode") == "1" || said("tags.ALPHA_MODE") == "1";
    let decoder = match codec {
        "vp8" if beside => Some("libvpx"),
        "vp9" if beside => Some("libvpx-vp9"),
        _ => None,
    };
    let pixels = if decoder.is_some() { "yuva420p".to_owned() } else { said("pix_fmt").to_owned() };

    // The shortest rate that all the frames keep to says it exactly where
    // they are evenly spaced, and the mean where they are not. Evenly
    // spaced frames whose times are rounded to a coarse clock have a mean
    // that is off by a part of its tick.
    let (even, mean) = (fraction(said("r_frame_rate")), fraction(said("avg_frame_rate")));
    let tick = fraction(said("time_base")).unwrap_or(0.0);
    let frame_rate = match (even, mean) {
        (Some(even), Some(mean)) if (1.0 / even - 1.0 / mean).abs() < (0.5 * tick).max(1e-4 / mean) => even,
        (even, mean) => mean.or(even).unwrap_or(0.0),
    };
    // Some formats begin their clock at any number. One that begins before
    // nought does so for its sound alone.
    let start = answers.whole("start_time").unwrap_or(0.0);
    let origin = start.max(0.0);
    let end = match answers.whole("duration") {
        Some(duration) => start + duration,
        None => last_picture(source, at)?,
    };
    Ok(File {
        info: Info {
            width: shown_width,
            height: shown_height,
            duration: (end - origin).max(0.0),
            frame_rate,
            has_alpha: has_alpha(&pixels),
            has_sound: streams.clone().any(|at| kind(at) == "audio"),
        },
        stream: at,
        decoder,
        demuxer: answers.said("format.format_name").to_owned(),
        width,
        height,
        ticks: if tick > 0.0 { 1.0 / tick } else { 0.0 },
        origin,
        pixels,
        range: said("color_range").to_owned(),
        matrix: said("color_space").to_owned(),
        primaries: said("color_primaries").to_owned(),
        transfer: said("color_transfer").to_owned(),
        siting: said("chroma_location").to_owned(),
    })
}

/// When the last picture is over, for a file that does not say how long it
/// is, as one written while it was sent does not: found by reading it to
/// its end, without decoding it.
fn last_picture(source: &Source, stream: usize) -> Result<f64, Error> {
    let asked = ["-select_streams", &stream.to_string(), "-show_entries", "packet=pts_time,duration_time", "-of", "csv=p=0"];
    let told = probed(source, &asked)?;
    let ends = String::from_utf8_lossy(&told.stdout);
    let ends = ends.lines().filter_map(|line| {
        let mut words = line.split(',');
        let start = words.next()?.parse::<f64>().ok()?;
        Some(start + words.next().and_then(|length| length.parse::<f64>().ok()).unwrap_or(0.0))
    });
    Ok(ends.fold(0.0, f64::max))
}

/// What `ffprobe` says of the file, asked in these words.
fn probed(source: &Source, asked: &[&str]) -> Result<std::process::Output, Error> {
    let mut command = command("ffprobe");
    let name = hand(&mut command, source).map_err(|problem| unreadable(source.path(), &problem))?;
    output(source.path(), "ffprobe", command.args(["-v", "error"]).args(asked).arg(name))
}

/// Whether FFmpeg's order of pixels of this name has alpha in it. One that
/// looks colours up in a list may have it in the list.
fn has_alpha(pixels: &str) -> bool {
    ["yuva", "ya8", "ya16", "yaf", "gbrap", "rgba", "bgra", "argb", "abgr", "ayuv", "vuya", "uyva", "pal8"]
        .iter()
        .any(|order| pixels.starts_with(order))
}

/// A number FFmpeg writes as a fraction, unless it is none.
pub(super) fn fraction(written: &str) -> Option<f64> {
    let (over, under) = written.split_once('/')?;
    let number = over.parse::<f64>().ok()? / under.parse::<f64>().ok()?;
    (number.is_finite() && number > 0.0).then_some(number)
}

/// The last line a program said, without who in the program said it.
fn last_words(said: &[u8]) -> String {
    let said = String::from_utf8_lossy(said);
    let line = said.lines().rfind(|line| !line.trim().is_empty()).unwrap_or("ffprobe does not say why");
    line.rsplit(": ").next().unwrap_or(line).trim().to_owned()
}

/// What `ffprobe` answered, by the path of each entry.
struct Answers(HashMap<String, String>);

impl Answers {
    /// Reads lines of `streams.stream.0.codec_name="vp9"`.
    fn of(told: &str) -> Self {
        let entries = told.lines().filter_map(|line| line.split_once('='));
        Self(entries.map(|(name, value)| (name.to_owned(), value.trim_matches('"').to_owned())).collect())
    }

    /// The answer at this path, and nothing where there is none.
    fn said(&self, name: &str) -> &str {
        self.0.get(name).map_or("", String::as_str)
    }

    fn stream(&self, at: usize, name: &str) -> &str {
        self.said(&format!("streams.stream.{at}.{name}"))
    }

    fn streams(&self) -> usize {
        (0..).take_while(|at| !self.stream(*at, "index").is_empty()).count()
    }

    /// A number of the file as a whole.
    fn whole(&self, name: &str) -> Option<f64> {
        self.said(&format!("format.{name}")).parse().ok()
    }

    /// A number from what lies beside a stream's pictures, of which there
    /// may be several lots.
    fn beside(&self, at: usize, name: &str) -> Option<f64> {
        (0..8).find_map(|lot| self.stream(at, &format!("side_data_list.side_data.{lot}.{name}")).parse().ok())
    }
}
