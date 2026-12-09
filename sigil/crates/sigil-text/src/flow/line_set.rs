//! Line slots given outright, band by band.
//!
//! For text that lands where no block can put it: scattered labels,
//! hand-placed captions, one slot for each animated position.

use crate::flow::{Band, Flow, Interval};

/// Band *i* is the intervals at index *i*, whatever they are: any origin,
/// any direction, any number. The flow ends after the last.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct LineSet(pub Vec<Vec<Interval>>);

impl Flow for LineSet {
    fn band(&self, band: &Band) -> Option<Vec<Interval>> {
        self.0.get(band.index).cloned()
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Point;

    use super::*;

    #[test]
    fn each_band_is_the_slots_given_for_it_and_the_set_ends_after_the_last() {
        let set = LineSet(vec![
            vec![Interval::line(Point::new(50.0, 40.0), 100.0)],
            vec![],
            vec![
                Interval::line(Point::new(200.0, 90.0), 80.0),
                Interval::column(Point::new(0.0, 0.0), 30.0),
            ],
        ]);
        assert_eq!(set.band(&Band::uniform(0, 20.0, 15.0)).unwrap(), set.0[0]);
        assert_eq!(set.band(&Band::uniform(1, 20.0, 15.0)).unwrap(), []);
        assert_eq!(set.band(&Band::uniform(2, 20.0, 15.0)).unwrap().len(), 2);
        assert_eq!(set.band(&Band::uniform(3, 20.0, 15.0)), None);
    }
}
