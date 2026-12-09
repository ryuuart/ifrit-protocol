//! Words as Unicode divides a text into them: runs of letters, of digits,
//! and each space and mark of punctuation as a word of its own. Text written without
//! spaces between words (Chinese, Japanese, Thai and their neighbours) is
//! divided by ICU's dictionaries.

use icu_segmenter::WordSegmenter;
use icu_segmenter::options::WordBreakInvariantOptions;

/// The byte offsets between the words of `text`, in order: the first is 0
/// and the last is the length of the text, and the words are the ranges
/// between neighbours, spaces and punctuation included. An empty text
/// answers with 0 alone.
pub fn word_boundaries(text: &str) -> impl Iterator<Item = usize> + '_ {
    WordSegmenter::new_dictionary(WordBreakInvariantOptions::default()).segment_str(text)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn digits_with_a_decimal_point_are_one_word() {
        let boundaries: Vec<usize> = word_boundaries("pi 3.14").collect();
        assert_eq!(boundaries, [0, 2, 3, 7]);
    }
}
