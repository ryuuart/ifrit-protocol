use crate::error::{Error, finite};

/// How near its end, in seconds, a time that loops counts as the start of
/// the next round, so that a clock added up from fractions of a second
/// does not show the last frame twice.
const ROUNDING: f64 = 1e-6;

/// Where on a file's timeline a moment of the caller's clock falls.
///
/// The words are those of an HTML video element. A playback nothing was
/// said to runs from its start at the clock's zero, once, at the file's
/// own rate. Its position is a function of the clock alone, so a moment
/// can be asked for without the moments before it; what is said to it
/// (`play`, `pause`, a new position or rate) takes hold at the clock it is
/// said at.
///
/// A rate of 2 covers two seconds of the file in one of the clock, and one
/// below 0 runs backward. Looping, a position past either end comes round
/// at the other; not looping, it is held there.
#[derive(Clone, Debug, PartialEq)]
pub struct Playback {
    duration: f64,
    /// The clock at which something was last said, and where on the file
    /// it stood then.
    clock: f64,
    position: f64,
    rate: f64,
    looping: bool,
    paused: bool,
}

impl Playback {
    /// The playback of a file `duration` seconds long, running from its
    /// start at the clock's zero.
    pub fn new(duration: f64) -> Result<Self, Error> {
        Ok(Self {
            duration: finite("a video's duration", duration)?.max(0.0),
            clock: 0.0,
            position: 0.0,
            rate: 1.0,
            looping: false,
            paused: false,
        })
    }

    /// The time on the file's timeline at `clock`, from 0 to the duration.
    pub fn current_time(&self, clock: f64) -> f64 {
        self.within(self.position(clock))
    }

    /// A position that may lie past either end of the file, as the time on
    /// its timeline that shows there: held at the end or, looping, come
    /// round at the other.
    pub fn within(&self, position: f64) -> f64 {
        if !self.looping {
            return position.clamp(0.0, self.duration);
        }
        if self.duration <= 0.0 {
            return 0.0;
        }
        let round = position.rem_euclid(self.duration);
        if self.duration - round < ROUNDING { 0.0 } else { round }
    }

    /// Whether it has run to the end it runs toward and stands there,
    /// which a playback that loops never does.
    pub fn ended(&self, clock: f64) -> bool {
        let position = self.position(clock);
        !self.looping && if self.rate < 0.0 { position <= 0.0 } else { position >= self.duration }
    }

    /// Whether it stands still because it was told to.
    pub fn paused(&self) -> bool {
        self.paused
    }

    /// How many seconds of the file it covers in one of the clock.
    pub fn playback_rate(&self) -> f64 {
        self.rate
    }

    /// Whether it comes round at its ends.
    pub fn looping(&self) -> bool {
        self.looping
    }

    /// Runs on from where it stands, or over again when it has ended.
    pub fn play(&mut self, clock: f64) -> Result<(), Error> {
        let ended = self.ended(clock);
        self.stand(clock)?;
        if ended {
            self.position = if self.rate < 0.0 { self.duration } else { 0.0 };
        }
        self.paused = false;
        Ok(())
    }

    /// Stands where it is.
    pub fn pause(&mut self, clock: f64) -> Result<(), Error> {
        self.stand(clock)?;
        self.paused = true;
        Ok(())
    }

    /// Goes to `time` on the file's timeline, held between its ends.
    pub fn set_current_time(&mut self, clock: f64, time: f64) -> Result<(), Error> {
        let time = finite("a time", time)?;
        self.stand(clock)?;
        self.position = time.clamp(0.0, self.duration);
        Ok(())
    }

    /// Runs on from where it stands at another rate.
    pub fn set_playback_rate(&mut self, clock: f64, rate: f64) -> Result<(), Error> {
        let rate = finite("a playback rate", rate)?;
        self.stand(clock)?;
        self.rate = rate;
        Ok(())
    }

    /// Whether it comes round at its ends from `clock` on.
    pub fn set_looping(&mut self, clock: f64, looping: bool) -> Result<(), Error> {
        self.stand(clock)?;
        self.looping = looping;
        Ok(())
    }

    /// The position at `clock`, neither held at the ends nor brought
    /// round.
    fn position(&self, clock: f64) -> f64 {
        if self.paused { self.position } else { self.position + (clock - self.clock) * self.rate }
    }

    /// Counts from where it stands at `clock`.
    fn stand(&mut self, clock: f64) -> Result<(), Error> {
        let clock = finite("a clock", clock)?;
        self.position = self.current_time(clock);
        self.clock = clock;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_playback_nothing_was_said_to_is_the_clock_held_at_the_end() {
        let playback = Playback::new(3.0).unwrap();
        assert_eq!(playback.current_time(-1.0), 0.0);
        assert_eq!(playback.current_time(1.25), 1.25);
        assert_eq!(playback.current_time(8.0), 3.0);
        assert!(!playback.ended(2.9) && playback.ended(3.0));
    }

    #[test]
    fn a_looping_playback_comes_round_and_never_ends() {
        let mut playback = Playback::new(3.0).unwrap();
        playback.set_looping(0.0, true).unwrap();
        assert_eq!(playback.current_time(3.0), 0.0);
        assert_eq!(playback.current_time(7.5), 1.5);
        assert!(!playback.ended(7.5));
        // A clock added up frame by frame reaches the end a hair early.
        let clock = (0..90).fold(0.0, |clock, _| clock + 1.0 / 30.0);
        assert!(clock != 3.0);
        assert!(playback.current_time(clock) < 1e-6);
        // So does a position asked for by itself, before the start too.
        assert_eq!((playback.within(7.5), playback.within(-0.5)), (1.5, 2.5));
        playback.set_looping(0.0, false).unwrap();
        assert_eq!((playback.within(7.5), playback.within(-0.5)), (3.0, 0.0));
    }

    #[test]
    fn a_rate_takes_hold_where_the_playback_stands() {
        let mut playback = Playback::new(10.0).unwrap();
        playback.set_playback_rate(2.0, 0.5).unwrap();
        assert_eq!(playback.current_time(4.0), 3.0);
        playback.set_playback_rate(4.0, 2.0).unwrap();
        assert_eq!(playback.current_time(5.0), 5.0);
        // Backward, it runs to the beginning and has ended there.
        playback.set_playback_rate(5.0, -1.0).unwrap();
        assert_eq!(playback.current_time(7.0), 3.0);
        assert!(!playback.ended(9.0) && playback.ended(10.0));
        assert_eq!(playback.current_time(12.0), 0.0);
    }

    #[test]
    fn a_paused_playback_stands_and_plays_on_from_there() {
        let mut playback = Playback::new(10.0).unwrap();
        playback.pause(2.0).unwrap();
        assert_eq!(playback.current_time(6.0), 2.0);
        playback.set_current_time(6.0, 7.0).unwrap();
        assert!(playback.paused());
        assert_eq!(playback.current_time(8.0), 7.0);
        playback.play(8.0).unwrap();
        assert_eq!(playback.current_time(9.5), 8.5);
    }

    #[test]
    fn playing_one_that_has_ended_begins_it_again() {
        let mut playback = Playback::new(2.0).unwrap();
        playback.play(5.0).unwrap();
        assert_eq!(playback.current_time(5.5), 0.5);
    }

    #[test]
    fn a_number_that_is_none_is_refused_and_changes_nothing() {
        let mut playback = Playback::new(2.0).unwrap();
        let before = playback.clone();
        assert!(playback.set_playback_rate(0.0, f64::NAN).is_err());
        assert!(playback.set_current_time(0.0, f64::INFINITY).is_err());
        assert!(playback.pause(f64::NAN).is_err());
        assert_eq!(playback, before);
        assert!(Playback::new(f64::NAN).is_err());
    }
}
