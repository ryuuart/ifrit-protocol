//! Grapheme clusters: what a reader takes for one character. A base and
//! its combining marks, a Hangul syllable, a pair of regional indicators
//! and an emoji joined by zero-width joiners are each one cluster, and
//! anything that cuts text apart lands between clusters.

use icu_segmenter::GraphemeClusterSegmenter;

/// The byte offsets between the grapheme clusters of `text`, in order:
/// the first is 0 and the last is the length of the text, and the clusters
/// are the ranges between neighbours. An empty text answers with 0 alone.
pub fn grapheme_boundaries(text: &str) -> impl Iterator<Item = usize> + '_ {
    GraphemeClusterSegmenter::new().segment_str(text)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_emoji_joined_by_zero_width_joiners_is_one_cluster() {
        let family = "\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}";
        let boundaries: Vec<usize> = grapheme_boundaries(family).collect();
        assert_eq!(boundaries, [0, family.len()]);
    }
}
