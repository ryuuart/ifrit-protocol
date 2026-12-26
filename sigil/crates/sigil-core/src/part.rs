use crate::{Error, Result};

/// Part of something that is drawn, in whole pixels of the whole of it.
///
/// Whoever draws a frame may be asked for a part of it alone. What it draws
/// then has the very pixels the whole would have there, so a part is told in
/// those and not in units.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Part {
    /// How many pixels of the whole lie to its left.
    pub left: u32,
    /// How many pixels of the whole lie above it.
    pub top: u32,
    pub width: u32,
    pub height: u32,
    /// How many pixels the whole has, across and down.
    pub whole: (u32, u32),
}

impl Part {
    /// All of something `width` by `height` pixels.
    pub fn all(width: u32, height: u32) -> Self {
        Self { left: 0, top: 0, width, height, whole: (width, height) }
    }

    /// The part of something `width` by `height` units, drawn at `scale`
    /// pixels a unit, that `region` is: its left, its top, its width and its
    /// height in units.
    ///
    /// It begins at the pixel its corner falls in, and has as many pixels as
    /// hold its size, as the whole has. So where an edge falls inside a pixel
    /// that pixel is whole, and the last row and column may show a little of
    /// what is beside the region. A region that covers nothing, or that is not
    /// all within the whole, is refused.
    pub fn of(region: [f64; 4], (width, height): (f64, f64), scale: f64) -> Result<Self> {
        let [left, top, across, down] = region;
        let along = |from: f64, length: f64, whole: f64| {
            // What rounding took from an edge that lies on a pixel's is given back.
            let within = from >= 0.0 && length > 0.0 && from + length <= whole * (1.0 + 1e-9);
            let pixels = |units: f64| (units * scale).ceil();
            let (count, most) = (pixels(length), pixels(whole));
            (within && count >= 1.0 && most <= f64::from(u32::MAX))
                .then(|| ((from * scale + 1e-6).floor().min(most - count).max(0.0) as u32, count as u32, most as u32))
        };
        match (along(left, across, width), along(top, down, height)) {
            (Some((left, width, most_across)), Some((top, height, most_down))) => {
                Ok(Self { left, top, width, height, whole: (most_across, most_down) })
            }
            _ => Err(Error::new(format!(
                "a region {across} by {down} at ({left}, {top}) is no part of what is {width} by {height}"
            ))),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn part(region: [f64; 4], scale: f64) -> Part {
        Part::of(region, (90.0, 40.0), scale).unwrap()
    }

    #[test]
    fn a_part_begins_at_the_pixel_its_corner_is_in_and_holds_its_size() {
        assert_eq!(part([10.0, 5.0, 30.0, 20.0], 2.0), Part { left: 20, top: 10, width: 60, height: 40, whole: (180, 80) });
        assert_eq!(part([10.5, 5.9, 30.0, 20.2], 1.0), Part { left: 10, top: 5, width: 30, height: 21, whole: (90, 40) });
        // An edge that rounding put a little before the pixel's own.
        assert_eq!(part([0.3, 0.0, 9.0, 9.0], 1.0 / 0.3).left, 1);
        let small = part([1.0, 1.0, 0.1, 0.1], 0.5);
        assert_eq!((small.width, small.height), (1, 1), "a part smaller than a pixel is one");
    }

    #[test]
    fn a_part_never_runs_past_the_whole() {
        for scale in [0.1, 0.47, 1.0, 1.5, 4.0 / 3.0] {
            let most = |units: f64| (units * scale).ceil() as u32;
            assert_eq!(part([0.0, 0.0, 90.0, 40.0], scale), Part::all(most(90.0), most(40.0)));
            for step in 1..=80 {
                let from = f64::from(step) * 1.1;
                let part = part([from, 0.0, 90.0 - from, 40.0], scale);
                assert!(part.left + part.width <= most(90.0), "from {from} at {scale}: {part:?}");
            }
        }
    }

    #[test]
    fn what_is_no_part_of_the_whole_is_refused() {
        for region in [
            [0.0, 0.0, 0.0, 10.0],
            [0.0, 0.0, 10.0, -1.0],
            [-1.0, 0.0, 10.0, 10.0],
            [80.0, 0.0, 11.0, 10.0],
            [f64::NAN, 0.0, 10.0, 10.0],
            [0.0, 0.0, f64::INFINITY, 10.0],
        ] {
            assert!(Part::of(region, (90.0, 40.0), 1.0).is_err(), "{region:?}");
        }
    }
}
