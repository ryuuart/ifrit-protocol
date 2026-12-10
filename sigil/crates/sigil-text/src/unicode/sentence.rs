//! Sentences: where each begins, as Unicode's sentence boundaries have it.
//! A full stop followed by a lower-case letter ends no sentence.

use icu_segmenter::SentenceSegmenter;
use icu_segmenter::options::SentenceBreakInvariantOptions;

/// The byte offset where each sentence of `text` begins, in order. The
/// first is 0 and the end of the text is not one, so the sentence holding
/// an offset begins at the last entry not past it. An empty text has no
/// sentences.
pub fn sentence_starts(text: &str) -> impl Iterator<Item = usize> + '_ {
    SentenceSegmenter::new(SentenceBreakInvariantOptions::default())
        .segment_str(text)
        .filter(move |&boundary| boundary < text.len())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_sentence_begins_after_the_space_that_follows_its_terminator() {
        let starts: Vec<usize> = sentence_starts("Go. Now").collect();
        assert_eq!(starts, [0, 4]);
    }
}
