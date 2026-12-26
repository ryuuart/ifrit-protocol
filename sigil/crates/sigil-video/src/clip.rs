//! Writing a clip: moving pictures in a file of still ones, which loops for
//! ever and is shown where a picture is, an animated WebP or a GIF.
//!
//! Such a file holds nothing of how its pictures move, so it is large unless
//! it is made with care: a picture is only what changed since the one
//! before. A WebP is coded here, by the encoder that [`webp`] carries; a GIF
//! by the program `ffmpeg`, which first looks over the whole clip for the
//! colours it is to have. Where the frames have to be gone over more than
//! once, for that or to keep to a number of bytes, they are [`Kept`] until
//! the last has come.

mod fit;
mod gif;
mod held;
mod kept;
#[cfg(feature = "webp")]
mod webp;

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use crate::Error;
use crate::closing::Closing;
use crate::coding::{Coding, Plan};
use crate::ffmpeg::gif::ready;
use crate::rows::Drawn;
use crate::shrink::shrink;
use crate::unfinished::Unfinished;
use kept::Kept;

/// One way of coding a clip.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Take {
    /// From 0, the smallest file, to 1.
    pub(crate) quality: f64,
    /// Of how many frames one is in the file.
    pub(crate) every: u32,
    /// How many pixels across it is.
    pub(crate) width: u32,
}

/// Codes frames into a clip.
#[derive(Debug)]
pub(crate) struct Encoder {
    path: PathBuf,
    /// The file the clip is written to.
    unfinished: PathBuf,
    plan: Plan,
    closing: Arc<Closing>,
    work: Work,
}

/// What is done with a frame as it comes.
#[derive(Debug)]
enum Work {
    /// It is coded.
    #[cfg(feature = "webp")]
    Coded(Box<webp::Coder>),
    /// It is kept until all have come.
    Kept(Kept),
}

impl Encoder {
    pub(crate) fn start(path: &Path, unfinished: &Path, plan: &Plan, closing: &Arc<Closing>) -> Result<Self, Error> {
        if plan.coding == Coding::Gif {
            ready(path)?;
        }
        let work = match plan.coding {
            #[cfg(feature = "webp")]
            Coding::WebP if plan.most_bytes.is_none() => {
                Work::Coded(Box::new(webp::Coder::new(path, plan, plan.quality)?))
            }
            _ => Work::Kept(Kept::beside(path, plan)?),
        };
        Ok(Self {
            path: path.to_owned(),
            unfinished: unfinished.to_owned(),
            plan: *plan,
            closing: Arc::clone(closing),
            work,
        })
    }

    pub(crate) fn write(&mut self, drawn: &Drawn) -> Result<(), Error> {
        match &mut self.work {
            #[cfg(feature = "webp")]
            Work::Coded(coder) => {
                let mut frame = Vec::with_capacity(self.plan.width as usize * self.plan.height as usize * 4);
                // Memory takes every row.
                let _ = drawn.rows(|rows| {
                    frame.extend_from_slice(rows);
                    Ok(())
                })?;
                coder.add(&frame)
            }
            Work::Kept(kept) => kept.add(drawn),
        }
    }

    /// Codes what is still to be, and closes the file. Of a clip that is to
    /// keep to a number of bytes each attempt is `told`, the first being 1,
    /// before it is made.
    pub(crate) fn finish(mut self, told: &dyn Fn(u32)) -> Result<Take, Error> {
        let asked = self.asked();
        #[cfg(feature = "webp")]
        if let Work::Coded(coder) = self.work {
            let end = coder.now();
            coder.finish(&self.unfinished, end)?;
            return Ok(asked);
        }
        #[cfg_attr(not(feature = "webp"), expect(irrefutable_let_patterns))]
        let Work::Kept(ref mut kept) = self.work else { unreachable!("what was coded has been answered") };
        let job = Job {
            path: &self.path,
            plan: &self.plan,
            closing: &self.closing,
        };
        let Some(most) = self.plan.most_bytes else {
            job.code(kept, &asked, &self.unfinished)?;
            return Ok(asked);
        };
        // One that is small enough takes the place of the one before, which
        // was smaller and less good.
        let trial = Unfinished::beside(&self.path, self.plan.container.extension())?;
        let mut attempt = 0;
        fit::within(&self.path, most, asked, self.plan.frame_rate, |take| {
            attempt += 1;
            told(attempt);
            let bytes = job.code(kept, take, trial.path())?;
            if bytes <= most {
                fs::rename(trial.path(), &self.unfinished).map_err(|problem| job.failed(problem.to_string()))?;
            }
            Ok(bytes)
        })
    }

    /// The clip as it was asked for.
    fn asked(&self) -> Take {
        Take {
            quality: self.plan.quality,
            every: 1,
            width: self.plan.width,
        }
    }
}

/// When the frame `number`, the first being 0, begins at `frame_rate`, frames
/// and the seconds they fill, in ticks of which there are `ticks` to a second.
fn begins(number: u64, (frames, seconds): (u32, u32), ticks: u32) -> i32 {
    (number as f64 * f64::from(ticks) * f64::from(seconds) / f64::from(frames)).round() as i32
}

/// What every way of coding one clip shares.
struct Job<'a> {
    path: &'a Path,
    plan: &'a Plan,
    closing: &'a Arc<Closing>,
}

impl Job<'_> {
    /// Codes the frames that were kept into the file `to` and answers how
    /// many bytes that has.
    fn code(&self, kept: &mut Kept, take: &Take, to: &Path) -> Result<u64, Error> {
        let plan = self.plan.taken(take);
        match plan.coding {
            #[cfg(feature = "webp")]
            Coding::WebP => {
                let mut coder = webp::Coder::new(self.path, &plan, take.quality)?;
                self.each(kept, take, |frame| coder.add(frame))?;
                coder.finish(to, begins(kept.frames(), self.plan.frame_rate, 1000))?;
            }
            _ => gif::write(self, kept, take, &plan, to)?,
        }
        fs::metadata(to).map(|file| file.len()).map_err(|problem| self.failed(problem.to_string()))
    }

    /// Hands over each frame that is in the file, as large as it is there.
    fn each(
        &self,
        kept: &mut Kept,
        take: &Take,
        mut hand_over: impl FnMut(&[u8]) -> Result<(), Error>,
    ) -> Result<(), Error> {
        let (whole, plan) = ((self.plan.width, self.plan.height), self.plan.taken(take));
        let size = (plan.width, plan.height);
        let mut frame = Vec::new();
        for number in (0..kept.frames()).step_by(take.every as usize) {
            // Whoever waits for the writer to be gone does not wait for a
            // clip that nobody wants.
            if self.closing.is_closed() {
                return Err(self.failed("it was given up".to_owned()));
            }
            kept.read(number, &mut frame)?;
            if size != whole {
                frame = shrink(&frame, whole, size, f64::from(whole.0) / f64::from(size.0));
            }
            hand_over(&frame)?;
        }
        Ok(())
    }

    fn failed(&self, reason: String) -> Error {
        Error::Encode {
            path: self.path.to_owned(),
            reason,
        }
    }
}
