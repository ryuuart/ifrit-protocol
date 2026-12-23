/// A number from 0 up to 1 for a place among the draws of a seed.
///
/// It is the mixing step of SplitMix64 over the words folded together, and
/// not a stream: a draw is found by where it is used, so a stroke that is
/// painted in part, or has one more bristle, keeps every other draw it had.
pub(crate) fn draw(seed: u64, place: [u64; 3]) -> f64 {
    let mixed = place.into_iter().fold(mix(seed), |folded, word| mix(folded ^ word));
    (mixed >> 11) as f64 / (1u64 << 53) as f64
}

fn mix(word: u64) -> u64 {
    let word = word.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let word = (word ^ (word >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    let word = (word ^ (word >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    word ^ (word >> 31)
}

#[cfg(test)]
mod tests {
    use super::draw;

    #[test]
    fn draws_are_spread_evenly_and_owe_nothing_to_their_neighbours() {
        let draws: Vec<f64> = (0..10_000).map(|step| draw(7, [0, step, 3])).collect();
        assert!(draws.iter().all(|value| (0.0..1.0).contains(value)));
        let mean = draws.iter().sum::<f64>() / draws.len() as f64;
        assert!((mean - 0.5).abs() < 0.02);
        let together: f64 = draws.windows(2).map(|pair| (pair[0] - 0.5) * (pair[1] - 0.5)).sum();
        assert!((together / draws.len() as f64).abs() < 0.01);
    }
}
