use std::collections::VecDeque;

use crate::{Error, Frame};

/// How many frames after the one asked for are kept ready.
const AHEAD: usize = 4;

/// How far past the last frame read, in seconds, a time is still read on
/// to. A time further on is sought, which begins again near it.
pub(crate) const FAR: f64 = 1.0;

/// Frames read one after another, none missing between them.
#[derive(Debug)]
struct Run {
    /// Tells this run from every other, so that a frame still being read
    /// for one that has been given up is known and let go.
    number: u64,
    /// The earliest time these frames answer: that of the first of them,
    /// and before any time at all where that is the file's own first.
    from: f64,
    /// The time they were begun for, which reading on leads to however
    /// long before it the first of them is.
    toward: f64,
    frames: VecDeque<Frame>,
    /// How the reading ended, once it has: at the end of the file, or
    /// refused.
    end: Option<Result<(), Error>>,
}

impl Run {
    fn new(number: u64, from: f64) -> Self {
        Self {
            number,
            from,
            toward: from.max(0.0),
            frames: VecDeque::new(),
            end: None,
        }
    }

    /// Lets go of the frames `time` has passed.
    fn pass(&mut self, time: f64) {
        while self.frames.get(1).is_some_and(|next| next.time <= time) {
            self.frames.pop_front();
            self.from = self.frames[0].time;
        }
    }

    /// The last time these frames have been read to, or are being.
    fn reached(&self) -> f64 {
        self.frames.back().map_or(self.toward, |frame| frame.time.max(self.toward))
    }
}

/// What the thread that reads does next.
#[derive(Debug)]
pub(crate) enum Step {
    /// Nothing, until something else is asked for.
    Wait,
    /// Begins again so that the next frame read is at or before this time.
    Seek { run: u64, time: f64 },
    /// Reads one frame on.
    Read { run: u64 },
}

/// The frames read and not yet passed, and what is to be read next.
///
/// An entry is a decoded frame, known by its own time in the file. None
/// goes stale while the file stands. What is held is the frame that was
/// asked for last, up to [`AHEAD`] that follow it and, when the video
/// loops and its end has been read, as many from its start. A frame is let
/// go once a later time is asked for, or when a time these frames do not
/// lead to is, or with the video.
#[derive(Debug)]
pub(crate) struct Timeline {
    /// The time asked for last, in seconds on the file's timeline.
    wanted: f64,
    pub(crate) looping: bool,
    /// How long before its own time a frame counts as begun, which is as
    /// much as its time may have been rounded by.
    rounding: f64,
    run: Run,
    /// The frames from the file's start, read once its end has been.
    round: Option<Run>,
    /// The frame given last, for a caller that does not wait.
    shown: Option<Frame>,
    /// Whether what was given last stood in for a frame still to be read.
    pub(crate) behind: bool,
    runs: u64,
    /// Why nothing will be read any more, once the thread has stopped of
    /// itself.
    stopped: Option<Error>,
}

impl Timeline {
    /// The timeline of a reader that stands at the start of its file.
    pub(crate) fn new(rounding: f64) -> Self {
        Self {
            wanted: 0.0,
            looping: false,
            rounding,
            run: Run::new(0, f64::NEG_INFINITY),
            round: None,
            shown: None,
            behind: false,
            runs: 0,
            stopped: None,
        }
    }

    /// How long before its own time a frame counts as begun.
    pub(crate) fn rounding(&self) -> f64 {
        self.rounding
    }

    /// Asks for the frame at `time`.
    pub(crate) fn want(&mut self, time: f64) {
        self.wanted = time;
        let time = time + self.rounding;
        if time < self.run.from
            && let Some(round) = self.round.take()
        {
            self.run = round;
        }
        self.run.pass(time);
    }

    /// The frame that was asked for, or why there is none, once either is
    /// certain.
    pub(crate) fn exact(&self) -> Option<Result<Frame, Error>> {
        if let Some(problem) = &self.stopped {
            return Some(Err(problem.clone()));
        }
        let time = self.wanted + self.rounding;
        if time < self.run.from {
            return None;
        }
        let frames = &self.run.frames;
        // Before the first frame of the file, that frame is what shows.
        let at = frames.iter().rposition(|frame| frame.time <= time).unwrap_or(0);
        match (frames.get(at), &self.run.end) {
            // Another frame follows, or the time asked for is this one's
            // own, so none that is still to be read stands between them.
            (Some(frame), _) if at + 1 < frames.len() || self.wanted <= frame.time + self.rounding => {
                Some(Ok(frame.clone()))
            }
            (Some(frame), Some(Ok(()))) => Some(Ok(frame.clone())),
            (_, Some(Err(problem))) => Some(Err(problem.clone())),
            _ => None,
        }
    }

    /// The newest frame that has been read of those at or before the time
    /// asked for, and where none has, the one given last.
    pub(crate) fn latest(&mut self) -> Result<Option<Frame>, Error> {
        let time = self.wanted + self.rounding;
        let exact = self.exact();
        self.behind = exact.is_none();
        let found = match exact {
            Some(found) => Some(found?),
            None if time < self.run.from => None,
            None => self.run.frames.iter().rfind(|frame| frame.time <= time).cloned(),
        };
        if found.is_some() {
            self.shown = found;
        }
        Ok(self.shown.clone())
    }

    /// What to read next for the time asked for last.
    pub(crate) fn next(&mut self) -> Step {
        let time = self.wanted + self.rounding;
        let run = &self.run;
        if time < run.from || run.end.is_none() && time > run.reached() + FAR {
            self.round = None;
            self.run = self.begun(self.wanted);
            return Step::Seek {
                run: self.run.number,
                time: self.wanted,
            };
        }
        match &run.end {
            None if run.frames.len() <= AHEAD => Step::Read { run: run.number },
            Some(Ok(())) if self.looping => match &self.round {
                None => {
                    let round = self.begun(f64::NEG_INFINITY);
                    let run = round.number;
                    self.round = Some(round);
                    Step::Seek { run, time: 0.0 }
                }
                Some(round) if round.end.is_none() && round.frames.len() < AHEAD => Step::Read { run: round.number },
                Some(_) => Step::Wait,
            },
            _ => Step::Wait,
        }
    }

    /// Takes what was read for the run of this number: a frame, the end of
    /// the file or a refusal. What was read for one given up is let go.
    pub(crate) fn take(&mut self, number: u64, read: Result<Option<Frame>, Error>) {
        let run = match &mut self.round {
            Some(round) if round.number == number => round,
            _ if self.run.number == number => &mut self.run,
            _ => return,
        };
        match read {
            Ok(Some(frame)) => {
                run.from = run.from.min(frame.time);
                run.frames.push_back(frame);
            }
            Ok(None) => run.end = Some(Ok(())),
            Err(problem) => run.end = Some(Err(problem)),
        }
        self.run.pass(self.wanted + self.rounding);
    }

    /// Answers everything asked from here on with `problem`.
    pub(crate) fn stop(&mut self, problem: Error) {
        self.stopped = Some(problem);
    }

    fn begun(&mut self, from: f64) -> Run {
        self.runs += 1;
        Run::new(self.runs, from)
    }
}
