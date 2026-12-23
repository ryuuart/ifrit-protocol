//! Gradients the rasterisers' own do not say as they are asked for.

use std::f32::consts::TAU;

use kurbo::Point;
use peniko::{Color, Extend, Gradient};

/// How much further than a whole turn an angle may run and be one, which is
/// what rounding adds to it.
const ROUNDING: f32 = 1e-5;

/// Colours round `center` from the angle `start` to `end`, in radians from
/// the x axis towards the y axis, whichever turn the two are said in. Each
/// stop is its share of the way and its colour.
///
/// workaround: the rasterisers read the angle of a pixel as one from nought
/// to a whole turn and compare it with those of the gradient as they are,
/// so a sweep that starts before nought or ends past a turn shows one
/// colour where the rest of it should be, and one that runs backwards shows
/// its first alone. One that carries its last colour on is written as a
/// whole turn that repeats, which they do carry past nought. One longer
/// than a turn is left as it is, and so is one that repeats or reflects,
/// which begins again at every whole turn.
pub fn sweep(center: Point, start: f32, end: f32, stops: &[(f32, Color)], extend: Extend) -> Gradient {
    let (low, high) = (start.min(end), start.max(end));
    let inside = start <= end && low >= 0.0 && high <= TAU + ROUNDING;
    let Some((_, last)) = stops.last().filter(|_| extend == Extend::Pad && !inside && high - low <= TAU + ROUNDING) else {
        return Gradient::new_sweep(center, start, end).with_extend(extend).with_stops(stops);
    };
    let share = ((high - low) / TAU).min(1.0);
    let mut turn: Vec<(f32, Color)> = stops.iter().map(|(place, color)| (place.clamp(0.0, 1.0) * share, *color)).collect();
    if end < start {
        turn.reverse();
        turn.iter_mut().for_each(|(place, _)| *place = share - *place);
    }
    if share < 1.0 {
        turn.extend([(share, *last), (1.0, *last)]);
    }
    Gradient::new_sweep(center, low, low + TAU).with_extend(Extend::Repeat).with_stops(turn.as_slice())
}

#[cfg(test)]
mod tests {
    use kurbo::{Affine, Rect, Vec2};
    use sigil_core::Color as Ink;

    use super::*;
    use crate::{Picture, cpu};

    /// The colour the sweep shows at each of eight angles, forty five degrees apart from a little past the x axis.
    fn shown(start: f32, end: f32, extend: Extend) -> Vec<[u8; 4]> {
        let stops = [(0.0, "#ff0000"), (0.5, "#00ff00"), (1.0, "#0000ff")];
        let stops = stops.map(|(place, color)| (place, Color::from(Ink::parse(color).unwrap())));
        let mut picture = Picture::new();
        let center = Point::new(50.0, 50.0);
        picture.fill(&Rect::new(0.0, 0.0, 100.0, 100.0), sweep(center, start, end, &stops, extend), Affine::IDENTITY);
        let image = cpu::render(&picture, 100.0, 100.0, &cpu::Options::default()).unwrap();
        (0..8)
            .map(|step| {
                let at = center + Vec2::from_angle((f64::from(step) * 45.0 + 10.0).to_radians()) * 40.0;
                image.pixel(at.x as u32, at.y as u32)
            })
            .collect()
    }

    fn assert_alike(one: &[[u8; 4]], other: &[[u8; 4]]) {
        let apart = one.iter().flatten().zip(other.iter().flatten()).map(|(one, other)| one.abs_diff(*other)).max();
        assert!(apart <= Some(8), "{one:?} {other:?}");
    }

    #[test]
    fn a_sweep_shows_the_same_colours_from_wherever_it_starts() {
        let whole = shown(0.0, TAU, Extend::Pad);
        for steps in [-9_i32, -3, 1, 5, 11] {
            let start = steps as f32 * TAU / 8.0;
            let mut turned = shown(start, start + TAU, Extend::Pad);
            turned.rotate_left(steps.rem_euclid(8) as usize);
            assert_alike(&turned, &whole);
        }
        let mut back = shown(TAU / 8.0, TAU / 8.0 - TAU, Extend::Pad);
        back.rotate_left(1);
        let mirrored = shown(TAU, 0.0, Extend::Pad);
        assert_alike(&back, &mirrored);
    }

    #[test]
    fn a_window_across_the_x_axis_carries_its_last_colour_on_to_where_it_starts() {
        let (blue, eighth) = ([0, 0, 255, 255], TAU / 8.0);
        let across = shown(-2.0 * eighth, 2.0 * eighth, Extend::Pad);
        assert_eq!(across[2..6], [blue; 4]);
        assert!(across[6][0] > 150 && across[7][1] > 100 && across[0][1] > 150 && across[1][2] > 100, "{across:?}");
        // Backwards it is the same colours the other way round, and carries on from the end it reaches last.
        let back = shown(2.0 * eighth, -2.0 * eighth, Extend::Pad);
        assert_eq!(back[2..6], [blue; 4]);
        assert!(back[1][0] > 100 && back[6][2] > 150, "{back:?}");
        // One inside the turn holds each end on its own side of the axis.
        let inside = shown(2.0 * eighth, 6.0 * eighth, Extend::Pad);
        assert_eq!((inside[0], inside[7]), ([255, 0, 0, 255], blue));
    }
}
