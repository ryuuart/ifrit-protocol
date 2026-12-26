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
    /// It has every pixel that the region covers any of, as the whole has
    /// it. So where an edge falls inside a pixel, the row or the column along
    /// that edge shows a little of what is beside the region too. A region
    /// that covers nothing, or that is not all within the whole, is refused.
    pub fn of(region: [f64; 4], (width, height): (f64, f64), scale: f64) -> Result<Self> {
        let [left, top, across, down] = region;
        let along = |from: f64, length: f64, whole: f64| {
            // What rounding adds to a sum is no part outside.
            let within = from >= 0.0 && length > 0.0 && from + length <= whole * (1.0 + 1e-9);
            let most = (whole * scale).ceil();
            (within && length * scale > 0.0 && (1.0..=f64::from(u32::MAX)).contains(&most)).then(|| {
                let first = first_covered(from * scale).min(most - 1.0);
                let end = end_covered((from + length) * scale).clamp(first + 1.0, most);
                (first as u32, (end - first) as u32, most as u32)
            })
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

    /// The largest scale, in pixels a unit, at which the part that a region
    /// from `left` on and `across` units wide is has `pixels` pixels across.
    pub fn scale_for_width(left: f64, across: f64, pixels: u32) -> f64 {
        let (right, pixels) = (left + across, f64::from(pixels));
        let most = pixels / across;
        let mut end = end_covered(right * most);
        loop {
            // The scale at which the region ends on the edge of a pixel. As
            // that is an earlier one, the part has one pixel less, or as many
            // where it begins one earlier too.
            let mut scale = most.min(end / right);
            // Of all there is, the whole has as many pixels too.
            while (right * scale).ceil() > end {
                scale = scale.next_down();
            }
            if end_covered(right * scale) - first_covered(left * scale) <= pixels {
                return scale;
            }
            end -= 1.0;
        }
    }
}

/// How little of a pixel may be covered with none of its colour changed by it.
/// The numbers that places are kept in are off by less.
const UNSEEN: f64 = 1e-3;

/// The first pixel covered by what begins at `from`, in pixels.
fn first_covered(from: f64) -> f64 {
    (from + UNSEEN).floor()
}

/// The pixel after the last one covered by what ends at `end`, in pixels.
fn end_covered(end: f64) -> f64 {
    (end - UNSEEN).ceil()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn part(region: [f64; 4], scale: f64) -> Part {
        Part::of(region, (90.0, 40.0), scale).unwrap()
    }

    #[test]
    fn a_part_has_every_pixel_its_region_covers_any_of() {
        assert_eq!(part([10.0, 5.0, 30.0, 20.0], 2.0), Part { left: 20, top: 10, width: 60, height: 40, whole: (180, 80) });
        assert_eq!(part([10.5, 5.9, 30.0, 20.2], 1.0), Part { left: 10, top: 5, width: 31, height: 22, whole: (90, 40) });
        // Edges that rounding put a little before a pixel's own, and a little after it.
        assert_eq!(part([0.3, 0.0, 9.0, 9.0], 1.0 / 0.3).left, 1);
        let hair = part([9.99999, 5.00001, 30.00002, 20.0], 1.0);
        assert_eq!((hair.left, hair.top, hair.width, hair.height), (10, 5, 30, 20));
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
    fn a_part_is_as_many_pixels_across_as_it_is_asked_to_be() {
        for (left, across) in [(0.0, 90.0), (40.0, 47.3), (0.3, 1.1), (88.9, 1.1), (12.5, 60.0)] {
            for pixels in [1, 2, 45, 640, 1361] {
                let scale = Part::scale_for_width(left, across, pixels);
                let part = part([left, 0.0, across, 40.0], scale);
                assert_eq!(part.width, pixels, "{across} from {left}: {part:?}");
                let most = f64::from(pixels) / across;
                assert!(scale <= most && scale * across > f64::from(pixels) - 2.0, "{scale} of {most}");
            }
        }
        assert_eq!(Part::scale_for_width(0.0, 1440.0, 480), 480.0 / 1440.0);
        for side in (100..1500).map(f64::from) {
            assert_eq!((side * Part::scale_for_width(0.0, side, 48)).ceil(), 48.0, "the whole of {side}");
        }
        assert_eq!(Part::scale_for_width(40.0, 1360.0, 1360), 1.0);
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
