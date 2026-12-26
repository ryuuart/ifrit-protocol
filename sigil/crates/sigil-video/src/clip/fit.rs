use std::path::Path;

use super::Take;
use crate::Error;

/// Below this quality what a clip shows is hurt more than by fewer frames.
const LEAST_QUALITY: f64 = 0.3;
/// Fewer frames a second than this are no longer seen as a movement, so
/// pixels are given up before them.
const LEAST_RATE: f64 = 10.0;
/// A clip is made at most so many times narrower.
const NARROWEST: u32 = 4;
/// How many times what lies between a quality that fits and one that does
/// not is halved.
const HALVINGS: u32 = 4;

/// The best way to code a clip that is asked for as `asked` in no more than
/// `most` bytes: `code` codes it in one way and says how many it took.
///
/// Quality is given up first, then frames, then pixels, each only as far as
/// it goes without spoiling the clip, and once the clip is small enough as
/// much quality as fits is given back. What was coded last of all that fits
/// is what is answered.
pub(super) fn within(
    path: &Path,
    most: u64,
    asked: Take,
    (frames, seconds): (u32, u32),
    mut code: impl FnMut(&Take) -> Result<u64, Error>,
) -> Result<Take, Error> {
    let whole = code(&asked)?;
    if whole <= most {
        return Ok(asked);
    }
    let least = asked.quality.min(LEAST_QUALITY);
    let mut take = Take { quality: least, ..asked };
    let mut bytes = if least < asked.quality { code(&take)? } else { whole };
    let rate = f64::from(frames) / f64::from(seconds);
    while bytes > most && rate / f64::from(take.every + 1) >= LEAST_RATE {
        take.every += 1;
        bytes = code(&take)?;
    }
    let narrowest = asked.width.div_ceil(NARROWEST);
    while bytes > most {
        if take.width == narrowest {
            return Err(Error::TooLarge {
                path: path.to_owned(),
                most,
                smallest: bytes,
                reason: format!(
                    "{} pixels wide, {} frames a second, a quality of {:.2}",
                    take.width,
                    (rate / f64::from(take.every) * 100.0).round() / 100.0,
                    take.quality
                ),
            });
        }
        // The bytes go with the pixels, about; a little less is aimed at,
        // since they do not go down quite as fast.
        let narrower = f64::from(take.width) * (most as f64 / bytes as f64).sqrt() * 0.97;
        take.width = (narrower as u32).clamp(narrowest, take.width - 1);
        bytes = code(&take)?;
    }
    let mut over = asked.quality;
    for _ in 0..HALVINGS {
        let quality = (take.quality + over) / 2.0;
        if code(&Take { quality, ..take })? <= most {
            take.quality = quality;
        } else {
            over = quality;
        }
    }
    Ok(take)
}

#[cfg(test)]
mod tests {
    use super::*;

    const ASKED: Take = Take { quality: 0.75, every: 1, width: 400 };

    /// Fits a clip at `rate` frames a second whose bytes go with its quality,
    /// its frames and its pixels, a million as [`ASKED`] says.
    fn fitted(most: u64, asked: Take, rate: u32) -> (Result<Take, Error>, Vec<(Take, u64)>) {
        let mut coded = Vec::new();
        let found = within(Path::new("a.gif"), most, asked, (rate, 1), |take| {
            let part = take.quality / 0.75 / f64::from(take.every) * (f64::from(take.width) / 400.0).powi(2);
            let bytes = (part * 1e6) as u64;
            coded.push((*take, bytes));
            Ok(bytes)
        });
        (found, coded)
    }

    /// What is answered is the last that was coded of all that fit, for that
    /// is the one the file holds.
    fn found(most: u64) -> (Take, u64) {
        let (found, coded) = fitted(most, ASKED, 30);
        let last = *coded.iter().rfind(|(_, bytes)| *bytes <= most).unwrap();
        assert_eq!(found.unwrap(), last.0);
        last
    }

    #[test]
    fn a_clip_gives_up_quality_then_frames_then_pixels() {
        assert_eq!(found(1_000_000).0, ASKED);
        let (take, bytes) = found(600_000);
        assert!((take.every, take.width) == (1, 400) && take.quality > 0.4, "{take:?}");
        assert!(bytes > 550_000, "{bytes} of 600000 bytes are used");
        let (take, _) = found(300_000);
        assert!((take.every, take.width) == (2, 400) && take.quality >= 0.3, "{take:?}");
        let (take, bytes) = found(60_000);
        assert!(take.every == 3 && take.width < 400 && take.quality >= 0.3, "{take:?}");
        assert!(bytes > 50_000, "{bytes} of 60000 bytes are used");
    }

    #[test]
    fn a_quality_asked_for_that_is_lower_is_the_lowest() {
        let (found, _) = fitted(100_000, Take { quality: 0.1, ..ASKED }, 30);
        assert_eq!(found.unwrap(), Take { quality: 0.1, every: 2, width: 400 });
    }

    /// Where neither quality nor frames are there to give up, it is as many
    /// pixels as the bytes ask for.
    #[test]
    fn a_clip_with_only_pixels_to_give_up_keeps_most_of_them() {
        let asked = Take { quality: 0.3, ..ASKED };
        let (found, _) = fitted(360_000, asked, 15);
        let take = found.unwrap();
        assert!((take.quality, take.every) == (0.3, 1) && (360..400).contains(&take.width), "{take:?}");
    }

    #[test]
    fn a_size_that_nothing_reaches_is_refused_with_the_smallest_there_was() {
        let (found, coded) = fitted(5_000, ASKED, 30);
        let smallest = coded.iter().map(|(_, bytes)| *bytes).min().unwrap();
        let said = found.unwrap_err().to_string();
        for words in ["5000 bytes", &format!("{smallest} bytes"), "100 pixels wide", "10 frames a second", "0.30"] {
            assert!(said.contains(words), "{said}");
        }
    }
}
