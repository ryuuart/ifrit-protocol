use std::fmt;
use std::fs;
use std::path::{Path, PathBuf};

use webp_animation::{ColorMode, Encoder, EncoderOptions, EncodingConfig, EncodingType, LossyEncodingConfig};

use super::begins;
use super::held::{Anew, Held};
use crate::Error;
use crate::coding::Plan;

/// Codes an animated WebP, a frame at a time, with Google's encoder.
///
/// That writes of each frame the part that changed, blended over the frame
/// before or not, in its lossy or its lossless coding, whichever is
/// smallest, and lets a frame that shows nothing new stand as part of the
/// one before.
pub(super) struct Coder {
    path: PathBuf,
    encoder: Encoder,
    held: Held,
    /// Frames, and the seconds they fill.
    frame_rate: (u32, u32),
    frames: u64,
}

impl Coder {
    pub(super) fn new(path: &Path, plan: &Plan, quality: f64) -> Result<Self, Error> {
        // The best there is loses nothing, and what is asked of the encoder
        // then is not how good it is but how hard to look for a smaller
        // file.
        let lossless = quality >= 1.0;
        let config = EncodingConfig {
            encoding_type: if lossless {
                EncodingType::Lossless
            } else {
                EncodingType::Lossy(LossyEncodingConfig::default())
            },
            quality: if lossless { 75.0 } else { (quality * 100.0) as f32 },
            ..EncodingConfig::default()
        };
        // It loops for ever where nothing is said, and has no frame that
        // stands alone but the first, for each of those costs as much as
        // the first and a clip is played from its start.
        let options = EncoderOptions {
            allow_mixed: !lossless,
            color_mode: ColorMode::Bgra,
            encoding_config: Some(config),
            ..EncoderOptions::default()
        };
        let encoder = Encoder::new_with_options((plan.width, plan.height), options);
        Ok(Self {
            path: path.to_owned(),
            encoder: encoder.map_err(|problem| failed(path, &problem))?,
            held: Held::new(plan.width, quality, if lossless { 0 } else { passed_over(quality) }, Anew::Blocks),
            frame_rate: plan.frame_rate,
            frames: 0,
        })
    }

    pub(super) fn add(&mut self, frame: &[u8]) -> Result<(), Error> {
        let at = self.now();
        self.encoder.add_frame(self.held.after(frame), at).map_err(|problem| failed(&self.path, &problem))?;
        self.frames += 1;
        Ok(())
    }

    /// Ends the last frame at `end`, in thousandths of a second, and writes
    /// the file.
    pub(super) fn finish(self, to: &Path, end: i32) -> Result<(), Error> {
        let file = self.encoder.finalize(end).map_err(|problem| failed(&self.path, &problem))?;
        fs::write(to, &*file).map_err(|problem| failed(&self.path, &problem))
    }

    /// When the next frame begins, in thousandths of a second.
    pub(super) fn now(&self) -> i32 {
        begins(self.frames, self.frame_rate, 1000)
    }
}

/// By how much a pixel may change from one frame to the next before the
/// encoder codes it again, at a quality from 0 to 1.
///
/// workaround: it holds each frame against the one it was given before and
/// not against what it has coded, so what changes by less than this in every
/// frame would never be seen to change, however far it went. It draws a block
/// of pixels anew where one of them changed by more, so of frames in which a
/// block either stays as it is or has a pixel that did, it codes every change.
fn passed_over(quality: f64) -> u8 {
    let part = quality.sqrt();
    (31.0 * (1.0 - part) + part).round() as u8
}

impl fmt::Debug for Coder {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.debug_struct("Coder").field("path", &self.path).field("frames", &self.frames).finish_non_exhaustive()
    }
}

fn failed(path: &Path, problem: &dyn fmt::Display) -> Error {
    Error::Encode {
        path: path.to_owned(),
        reason: problem.to_string(),
    }
}
