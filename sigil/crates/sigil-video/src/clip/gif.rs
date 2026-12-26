use std::path::Path;

use super::held::{Anew, Held};
use super::kept::Kept;
use super::{Job, Take, begins};
use crate::Error;
use crate::coding::Plan;
use crate::ffmpeg::Encoder;
use crate::ffmpeg::gif::{coding, finding_colors};
use crate::unfinished::Unfinished;

/// How a quality is met: with how many colours, and by how much a pixel has
/// to change to be drawn anew.
///
/// A GIF keeps its pixels as they are, so nothing makes it small but fewer
/// colours to tell apart and fewer pixels that differ from the frame
/// before.
struct Means {
    colors: u32,
    still: u8,
}

impl Means {
    fn of(quality: f64) -> Self {
        Self {
            // From 32 to all there may be, which three quarters has.
            colors: (5.0 + 3.0 * (quality / 0.75).min(1.0)).exp2().round() as u32,
            still: ((1.0 - quality) * 12.0).round() as u8,
        }
    }
}

/// Writes the frames as a GIF. One pass over them finds the colours of the
/// whole clip and another writes it in those, so that what stands still has
/// one colour throughout and is written once.
pub(super) fn write(job: &Job<'_>, kept: &mut Kept, take: &Take, plan: &Plan, to: &Path) -> Result<(), Error> {
    let means = Means::of(take.quality);
    let colors = Unfinished::beside(job.path, "colors")?;
    let finding = finding_colors(job.path, plan, means.colors, colors.path(), job.closing)?;
    hand_over(job, kept, take, plan, means.still, finding)?;
    // The last frame ends where the clip does, which is sooner than the ones
    // before it do where fewer were left for it to stand for.
    let last = (kept.frames() - 1) / u64::from(take.every);
    let lasts = begins(kept.frames(), job.plan.frame_rate, 100) - begins(last, plan.frame_rate, 100);
    let writing = coding(job.path, plan, colors.path(), lasts, to, job.closing)?;
    hand_over(job, kept, take, plan, means.still, writing)
}

fn hand_over(job: &Job<'_>, kept: &mut Kept, take: &Take, plan: &Plan, still: u8, mut to: Encoder) -> Result<(), Error> {
    let mut held = Held::new(plan.width, take.quality, still, Anew::Pixels);
    job.each(kept, take, |frame| to.write_bytes(held.after(frame)))?;
    to.finish()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_quality_is_a_number_of_colours_and_a_change_that_is_passed_over() {
        let means = [0.0, 0.25, 0.5, 0.75, 1.0].map(|quality| (Means::of(quality).colors, Means::of(quality).still));
        assert_eq!(means, [(32, 12), (64, 9), (128, 6), (256, 3), (256, 0)]);
    }
}
