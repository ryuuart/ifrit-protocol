/// The value a share of the way along numbers that stand evenly, held at the ends.
pub(crate) fn along(values: &[f64], share: f64) -> f64 {
    let last = values.len() - 1;
    let place = share.clamp(0.0, 1.0) * last as f64;
    let before = (place as usize).min(last.saturating_sub(1));
    curve(values, |index| index as f64, before, place)
}

/// The value at a place among numbers that stand at places of their own, held at the ends.
pub(crate) fn among(values: &[f64], places: &[f64], place: f64) -> f64 {
    let after = places.partition_point(|at| *at <= place);
    if after == 0 {
        return values[0];
    }
    if after == places.len() {
        return values[after - 1];
    }
    curve(values, |index| places[index], after - 1, place)
}

/// Steffen's curve between a number and the one after it: it passes through
/// every number, turns smoothly at each, and rises or falls only where they
/// do, so it never goes past two neighbours. Numbers on a line stay on it.
fn curve(values: &[f64], at: impl Fn(usize) -> f64, before: usize, place: f64) -> f64 {
    if values.len() == 1 {
        return values[0];
    }
    let gap = |index: usize| at(index + 1) - at(index);
    let slope = |index: usize| if gap(index) > 0.0 { (values[index + 1] - values[index]) / gap(index) } else { 0.0 };
    let tangent = |index: usize| {
        if index == 0 {
            return slope(0);
        }
        if index == values.len() - 1 {
            return slope(index - 1);
        }
        let (left, right) = (slope(index - 1), slope(index));
        let (short, long) = (gap(index - 1), gap(index));
        if left * right <= 0.0 {
            return 0.0;
        }
        let mean = (left * long + right * short) / (short + long);
        left.signum() * (2.0 * left.abs()).min(2.0 * right.abs()).min(mean.abs())
    };
    let width = gap(before);
    let share = (place - at(before)) / width;
    let (start, end) = (tangent(before) * width, tangent(before + 1) * width);
    let rise = values[before + 1] - values[before];
    values[before] + share * (start + share * (3.0 * rise - 2.0 * start - end + share * (start + end - 2.0 * rise)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_curve_passes_through_every_number_and_past_none() {
        let values = [0.0, 1.0, 0.2, 0.2, 0.9];
        let places = [0.0, 1.0, 1.5, 4.0, 5.0];
        for (value, place) in values.iter().zip(places) {
            assert!((among(&values, &places, place) - value).abs() < 1e-12);
        }
        for step in 0..=500 {
            let share = step as f64 / 500.0;
            assert!((0.0..=1.0).contains(&along(&values, share)));
            assert!((0.0..=1.0).contains(&among(&values, &places, share * 5.0)));
        }
        assert!((among(&values, &places, 2.7) - 0.2).abs() < 1e-12);
        assert!((along(&[1.0, 2.0, 3.0, 4.0], 0.43) - 2.29).abs() < 1e-12);
    }

    #[test]
    fn two_numbers_at_one_place_are_a_step() {
        let (values, places) = ([0.0, 0.0, 1.0, 1.0], [0.0, 2.0, 2.0, 4.0]);
        assert_eq!([1.9, 2.1].map(|place| among(&values, &places, place)), [0.0, 1.0]);
    }
}
