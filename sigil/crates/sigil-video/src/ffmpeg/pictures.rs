use super::probe::File;
use crate::Error;
use crate::conform::Planes;

/// How the pictures of a file are asked for, and what is made of them.
///
/// They are asked for as they are coded wherever the pass on the device can
/// make a frame of that: 8 bits a value, one plane after another, colour at
/// the size it is kept in. That is the fewest bytes a picture can be handed
/// over in, and the program has then nothing to convert.
#[derive(Debug)]
pub(super) struct Pictures {
    /// What `ffmpeg` is told to do with each.
    pub(super) filter: String,
    /// The size of each plane, in the order they come.
    pub(super) sizes: Vec<(u32, u32)>,
    pub(super) planes: Planes,
}

impl Pictures {
    /// `converts` is asked only of a file whose light goes beyond what is
    /// shown here: whether the program can bring it into that.
    pub(super) fn of(file: &File, converts: impl FnOnce() -> Result<bool, Error>) -> Result<Self, Error> {
        let unsaid = |word: &str| matches!(word, "" | "unknown" | "unspecified" | "reserved");
        let bright = matches!(file.transfer.as_str(), "smpte2084" | "arib-std-b67" | "linear") && converts()?;
        // How much red and blue weigh in what is light, for the ways of
        // coding colour the pass knows.
        let weights = match file.matrix.as_str() {
            "bt709" => Some((0.2126, 0.0722)),
            "smpte170m" | "bt470bg" => Some((0.299, 0.114)),
            "bt2020nc" => Some((0.2627, 0.0593)),
            // As the web's browsers take them: pictures as high as those of
            // high definition are coded as it is, and lower ones as
            // television was.
            word if unsaid(word) && file.height >= 720 => Some((0.2126, 0.0722)),
            word if unsaid(word) => Some((0.299, 0.114)),
            _ => None,
        };
        let in_colors = ["rgb", "bgr", "gbr", "argb", "abgr", "0rgb", "0bgr", "x2", "pal8"]
            .iter()
            .any(|order| file.pixels.starts_with(order));
        let weights = weights.filter(|_| !bright && !in_colors);

        let (width, height) = (file.width, file.height);
        let mut words = format!("scale={width}:{height}");
        let alpha = file.info.has_alpha;
        let full = file.range == "pc";
        let (order, halved, mut planes) = match weights {
            None => {
                if bright {
                    words += ":out_primaries=bt709:out_transfer=bt709";
                }
                (if alpha { "gbrap" } else { "gbrp" }, (false, false), colors())
            }
            Some(weights) => {
                words += if full { ":out_range=pc" } else { ":out_range=tv" };
                let has = |orders: &[&str]| orders.iter().any(|order| file.pixels.contains(order));
                let (order, halved) = if has(&["420", "nv12", "nv21", "p010", "p012", "p016"]) {
                    (if alpha { "yuva420p" } else { "yuv420p" }, (true, true))
                } else if has(&["422", "yuyv", "uyvy", "nv16", "nv20", "p210", "y210"]) {
                    (if alpha { "yuva422p" } else { "yuv422p" }, (true, false))
                } else {
                    (if alpha { "yuva444p" } else { "yuv444p" }, (false, false))
                };
                let planes = Planes {
                    mixed: mixed(weights, full),
                    placed: placed((width, height), halved, &file.siting),
                    recolored: None,
                };
                (order, halved, planes)
            }
        };
        if !bright {
            planes.recolored = recolored(&file.primaries);
        }
        let small = (half(width, halved.0), half(height, halved.1));
        let mut sizes = vec![(width, height), small, small];
        if alpha {
            sizes.push((width, height));
        }
        Ok(Self {
            filter: format!("{words},format={order}"),
            sizes,
            planes,
        })
    }
}

fn half(side: u32, halved: bool) -> u32 {
    if halved { side.div_ceil(2) } else { side }
}

/// What sRGB's red, green and blue take of the red, green and blue FFmpeg
/// calls by this name, all of them as light. Those of television are taken
/// as sRGB's own, which the system does too, and so is any other set.
fn recolored(primaries: &str) -> Option<[[f32; 3]; 3]> {
    match primaries {
        "bt2020" => Some([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]]),
        "smpte432" => Some([[1.2249, -0.2249, 0.0], [-0.0421, 1.0421, 0.0], [-0.0196, -0.0786, 1.0983]]),
        _ => None,
    }
}

/// Planes that hold green, blue and red as they are.
fn colors() -> Planes {
    Planes {
        mixed: [[0.0, 0.0, 1.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        placed: [1.0, 1.0, 0.0, 0.0],
        recolored: None,
    }
}

/// What red, green and blue take of lightness and of the two differences
/// from it, in planes that use all of their range or leave a margin at
/// either end of it.
fn mixed((red, blue): (f32, f32), full: bool) -> [[f32; 4]; 3] {
    let green = 1.0 - red - blue;
    let (light, dark, strong, middle) =
        if full { (1.0, 0.0, 1.0, 128.0 / 255.0) } else { (255.0 / 219.0, 16.0 / 219.0, 255.0 / 224.0, 128.0 / 224.0) };
    let of = |from_blue: f32, from_red: f32| {
        [light, from_blue * strong, from_red * strong, -dark - (from_blue + from_red) * middle]
    };
    let (from_red, from_blue) = (2.0 * (1.0 - red), 2.0 * (1.0 - blue));
    [of(0.0, from_red), of(-from_blue * blue / green, -from_red * red / green), of(from_blue, 0.0)]
}

/// Where on a plane kept at half its size a place on the whole picture is.
/// Its values stand in the middle of the two pixels they are for, or on
/// the first of them, which is what a file that does not say means across.
fn placed((width, height): (u32, u32), halved: (bool, bool), siting: &str) -> [f32; 4] {
    let across = if matches!(siting, "center" | "top" | "bottom") { 0.0 } else { 0.25 };
    let down = match siting {
        "topleft" | "top" => 0.25,
        "bottomleft" | "bottom" => -0.25,
        _ => 0.0,
    };
    let along = |side: u32, halved: bool, offset: f32| {
        let kept = half(side, halved) as f32;
        if halved { (side as f32 * 0.5 / kept, offset / kept) } else { (1.0, 0.0) }
    };
    let (across, down) = (along(width, halved.0, across), along(height, halved.1, down));
    [across.0, down.0, across.1, down.1]
}
