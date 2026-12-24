use std::path::Path;

use crate::timeline::FAR;
use crate::{Error, Frame, Info, Video};

/// The most times of one file read side by side. A system has a limited
/// number of decoders for all its programs.
const MOST: usize = 8;

/// How many turns a reader is kept for after a turn last asked it for a
/// frame.
const RETENTION: u64 = 120;

/// One file shown at several times at once.
///
/// A [`Video`] is asked for one time at a time, and two that are far apart
/// would seek against each other. This holds a video for each time shown
/// together and gives each time to the one that reads toward it, so that
/// every one goes forward undisturbed.
///
/// What is shown together is said by a number, the *turn*: times asked for
/// under one number are of one picture, and another number begins the next.
/// A time goes to the video already asked for it this turn; else, of those
/// not asked this turn, to the one that stood the least before it, or
/// where none stood shortly before it to the one asked the longest ago.
/// The file is opened once more only when every video was asked this turn,
/// no more than eight times in all, and not where another file has taken its
/// place or it was removed. Past that a caller that waits has
/// its frame by a seek, and one that does not is given what the video that
/// stands nearest shows.
///
/// A video is kept while turns ask for it, and for 120 turns after; one is
/// kept however long nothing is asked. All are let go with this.
#[derive(Debug)]
pub struct Moments {
    readings: Vec<Reading>,
    looping: bool,
    /// Whether what was given last stood in for a frame still to come.
    behind: bool,
    /// The number the caller gave the present turn, and how many turns
    /// there have been.
    turn: Option<u64>,
    turns: u64,
}

/// A video and what it was asked last.
#[derive(Debug)]
struct Reading {
    video: Video,
    time: f64,
    turn: u64,
}

impl Moments {
    /// Opens the file at `path` as [`Video::open`] does.
    pub fn open(path: impl AsRef<Path>, device: &wgpu::Device, queue: &wgpu::Queue) -> Result<Self, Error> {
        Ok(Self {
            readings: vec![Reading {
                video: Video::open(path, device, queue)?,
                time: 0.0,
                turn: 0,
            }],
            looping: false,
            behind: false,
            turn: None,
            turns: 0,
        })
    }

    /// What the file is.
    pub fn info(&self) -> &Info {
        self.readings[0].video.info()
    }

    /// Whether the start of the file is read ahead when its end is near, as
    /// [`Video::set_looping`] says.
    pub fn set_looping(&mut self, looping: bool) {
        self.looping = looping;
        for reading in &mut self.readings {
            reading.video.set_looping(looping);
        }
    }

    /// The frame at `time` exactly, waiting until it has been decoded.
    pub fn frame(&mut self, turn: u64, time: f64) -> Result<Frame, Error> {
        let at = self.reading(turn, time)?.unwrap_or_else(|nearest| nearest);
        self.behind = false;
        self.asked(at, time).frame(time)
    }

    /// The newest frame at or before `time` of those already decoded, as
    /// [`Video::try_frame`] answers it. Where the video that is to read
    /// toward it has none yet, it is what the one that stands nearest
    /// shows, and there is none before any has been decoded.
    pub fn try_frame(&mut self, turn: u64, time: f64) -> Result<Option<Frame>, Error> {
        let given = match self.reading(turn, time)? {
            Ok(at) => {
                let video = self.asked(at, time);
                let given = video.try_frame(time)?;
                self.behind = video.is_behind();
                given
            }
            Err(_) => {
                self.behind = false;
                None
            }
        };
        if given.is_some() {
            return Ok(given);
        }
        self.readings.sort_by(|one, other| (one.time - time).abs().total_cmp(&(other.time - time).abs()));
        for reading in &mut self.readings {
            if let Some(frame) = reading.video.try_frame(reading.time)? {
                return Ok(Some(frame));
            }
        }
        Ok(None)
    }

    /// Whether what was given last stood in for a frame that is on its way,
    /// as [`Video::is_behind`] says. What is given for a time past the most
    /// there are videos for does not: nothing reads toward that time.
    pub fn is_behind(&self) -> bool {
        self.behind
    }

    fn asked(&mut self, at: usize, time: f64) -> &mut Video {
        let reading = &mut self.readings[at];
        (reading.time, reading.turn) = (time, self.turns);
        &mut reading.video
    }

    /// Which video is to be asked for `time`, or the nearest of them where
    /// as many as there may be show other times of this turn.
    fn reading(&mut self, turn: u64, time: f64) -> Result<Result<usize, usize>, Error> {
        if self.turn != Some(turn) {
            self.turn = Some(turn);
            self.turns += 1;
            // One is kept however long ago it was asked.
            let (turns, newest) = (self.turns, self.readings.iter().map(|reading| reading.turn).max());
            self.readings.retain(|reading| Some(reading.turn) == newest || turns - reading.turn <= RETENTION);
        }
        let stands: Vec<_> = self.readings.iter().map(|reading| (reading.time, reading.turn == self.turns)).collect();
        if let Some(at) = stands.iter().position(|&(stood, shown)| shown && stood == time) {
            return Ok(Ok(at));
        }
        let duration = self.looping.then(|| self.info().duration);
        if let Some(at) = nearest_before(&stands, time, duration) {
            return Ok(Ok(at));
        }
        let free = (0..self.readings.len()).filter(|&at| !stands[at].1);
        if let Some(at) = free.min_by_key(|&at| self.readings[at].turn) {
            return Ok(Ok(at));
        }
        if self.readings.len() < MOST {
            match self.readings[0].video.another() {
                Ok(video) => {
                    self.readings.push(Reading { video, time, turn: 0 });
                    return Ok(Ok(self.readings.len() - 1));
                }
                // The file is no longer at its path, and what holds it goes
                // on with it.
                Err(Error::Replaced { .. } | Error::NotFound { .. }) => {}
                Err(problem) => return Err(problem),
            }
        }
        let apart = |at: &usize| (stands[*at].0 - time).abs();
        let nearest = (0..stands.len()).min_by(|one, other| apart(one).total_cmp(&apart(other)));
        Ok(Err(nearest.unwrap_or(0)))
    }
}

/// Of the videos not shown yet this turn, each with the time it stands at,
/// the one that stands the least before `time` and near enough to read on
/// to it, by way of the end of a file so long that loops.
fn nearest_before(stands: &[(f64, bool)], time: f64, looping: Option<f64>) -> Option<usize> {
    let ahead = |stood: f64| match looping {
        Some(duration) if duration > 0.0 => (time - stood).rem_euclid(duration),
        _ => time - stood,
    };
    (0..stands.len())
        .filter(|&at| !stands[at].1 && (0.0..=FAR).contains(&ahead(stands[at].0)))
        .min_by(|&one, &other| ahead(stands[one].0).total_cmp(&ahead(stands[other].0)))
}

#[cfg(all(test, target_os = "macos"))]
mod tests {
    use super::*;
    use crate::common::{Clip, Pixels, device};

    /// Times shown together each have a video of their own that goes
    /// forward, whatever order they are asked in, and a time shown alone
    /// that jumps back has the one there is.
    #[test]
    fn each_time_shown_together_has_a_video_of_its_own() {
        let Some(gpu) = device("each_time_shown_together_has_a_video_of_its_own") else { return };
        let clip = Clip::new(90, 1, 30);
        let file = clip.write("moments");
        let mut moments = Moments::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        for (turn, start) in [(1, 0), (2, 1), (3, 80), (4, 5)] {
            assert_eq!(Pixels::read(&gpu, &moments.frame(turn, clip.time(start)).unwrap().texture).number(), start);
        }
        assert_eq!(moments.readings.len(), 1);

        let mut follows: Option<Vec<usize>> = None;
        for step in 0..12 {
            let mut offsets = [0, 20, 40, 60];
            offsets.rotate_left(step % 4);
            let mut stands = vec![0; 4];
            for offset in offsets {
                let frame = moments.frame(10 + step as u64, clip.time(offset + step)).unwrap();
                assert_eq!(Pixels::read(&gpu, &frame.texture).number(), offset + step);
                stands[offset / 20] = moments.readings.iter().position(|reading| {
                    reading.turn == moments.turns && reading.time == clip.time(offset + step)
                }).unwrap();
            }
            assert_eq!(moments.readings.len(), 4);
            if step > 0 {
                assert_eq!(*follows.get_or_insert(stands.clone()), stands, "a time changed its video");
            }
        }
        // One frame of the file asked for twice in a turn is asked of one video.
        let twice = [0, 1].map(|_| moments.frame(99, clip.time(3)).unwrap());
        assert_eq!(twice[0], twice[1]);
    }

    /// More times than there are videos for are each exact for who waits,
    /// and never none for who does not; those not shown any more are let
    /// go.
    #[test]
    fn times_past_the_most_are_exact_and_what_is_not_shown_is_let_go() {
        let Some(gpu) = device("times_past_the_most_are_exact") else { return };
        let clip = Clip::new(60, 1, 30);
        let file = clip.write("most");
        let mut moments = Moments::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        for number in (0..60).step_by(5) {
            let frame = moments.frame(1, clip.time(number)).unwrap();
            assert_eq!(Pixels::read(&gpu, &frame.texture).number(), number);
        }
        assert_eq!(moments.readings.len(), MOST);
        // Of these those that are read toward come, and then nothing more is
        // said to be on its way, though some show another's frame.
        let began = std::time::Instant::now();
        for turn in 2.. {
            let mut behind = false;
            for number in (0..60).step_by(5) {
                assert!(moments.try_frame(turn, clip.time(number)).unwrap().is_some());
                behind |= moments.is_behind();
            }
            if !behind {
                break;
            }
            assert!(began.elapsed().as_secs() < 20, "the times never came");
            std::thread::sleep(std::time::Duration::from_millis(1));
        }
        for turn in 0..=RETENTION {
            moments.frame(1_000_000 + turn, 1.0).unwrap();
        }
        assert_eq!(moments.readings.len(), 1);
    }

    /// A file opened again is not waited for, comes round where it loops,
    /// and is refused where the file is no longer there.
    #[test]
    fn another_video_of_a_file_is_not_waited_for() {
        let Some(gpu) = device("another_video_of_a_file_is_not_waited_for") else { return };
        let clip = Clip::new(30, 1, 30);
        let file = clip.write("another");
        let video = Video::open(file.path(), &gpu.device, &gpu.queue).unwrap();
        let mut another = video.another().unwrap();
        assert_eq!(another.info(), video.info());
        assert_eq!(Pixels::read(&gpu, &another.frame(clip.time(7)).unwrap().texture).number(), 7);
        let other = clip.write("other");
        std::fs::rename(other.path(), file.path()).unwrap();
        let replaced = video.another().unwrap_err();
        assert!(matches!(replaced, Error::Replaced { .. }), "{replaced}");
        std::fs::remove_file(file.path()).unwrap();
        let gone = video.another().unwrap_err();
        assert!(matches!(gone, Error::NotFound { .. }), "{gone}");
    }

    /// Coming round is going forward.
    #[test]
    fn a_time_follows_the_video_that_stands_before_it() {
        let stands = [(2.9, false), (1.0, false), (0.2, true)];
        assert_eq!(nearest_before(&stands, 0.1, Some(3.0)), Some(0));
        assert_eq!(nearest_before(&stands, 0.1, None), None);
        assert_eq!(nearest_before(&stands, 1.4, None), Some(1));
        assert_eq!(nearest_before(&stands, 2.5, None), None);
    }
}
