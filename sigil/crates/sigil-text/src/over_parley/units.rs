//! Which cluster and which word each glyph of a layout belongs to.
//!
//! Both are numbered from the text and not from where the glyphs landed, so
//! a word keeps its number however the lines break and whichever way its
//! script reads.

use crate::over_parley::Layout;

/// For every byte of `text`, and one past the last, the number of the word
/// it lies in, and how many words there are.
///
/// A word is a stretch of characters with no white space in it. White space
/// counts with the word before it, and with the first word when it leads
/// the text. Text with no spaces between its words, as Chinese and Japanese
/// are written, is one word a stretch.
pub(crate) fn words(text: &str) -> (Vec<usize>, usize) {
    let mut at = Vec::with_capacity(text.len() + 1);
    let mut count = 0;
    let mut current = 0;
    let mut inside = false;
    for character in text.chars() {
        if character.is_whitespace() {
            inside = false;
        } else if !inside {
            inside = true;
            current = count;
            count += 1;
        }
        at.extend(std::iter::repeat_n(current, character.len_utf8()));
    }
    at.push(current);
    (at, count)
}

/// Fills in every run's cluster and word numbers from the bytes its glyphs
/// came from.
pub(crate) fn number(layout: &mut Layout, text: &str) {
    let mut starts: Vec<usize> = layout.runs.iter().flat_map(|run| run.text.iter().copied()).collect();
    starts.sort_unstable();
    starts.dedup();
    let (word_at, words) = words(text);
    for run in &mut layout.runs {
        run.clusters = run
            .text
            .iter()
            .map(|byte| starts.binary_search(byte).unwrap_or_default())
            .collect();
        run.words = run
            .text
            .iter()
            .map(|byte| word_at.get(*byte).copied().unwrap_or_default())
            .collect();
    }
    layout.clusters = starts.len();
    // White space alone is of the first word, which it is all there is of.
    layout.words = words.max(usize::from(!starts.is_empty()));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn white_space_alone_is_the_one_word_its_glyphs_are_of() {
        use crate::over_parley::{Paragraph, testing};
        for (text, count) in [("", 0), (" ", 1), ("\t", 1), (" \n ", 1), (" a", 1)] {
            let layout = Paragraph::new(text, crate::over_parley::Style::default()).layout(&mut testing::fonts());
            assert_eq!(layout.words, count, "{text:?}");
            assert!(layout.glyphs().iter().all(|glyph| glyph.word < count), "{text:?}");
        }
    }

    #[test]
    fn words_are_what_white_space_parts() {
        let table = [
            ("", vec![0], 0),
            ("ab", vec![0, 0, 0], 1),
            ("a b", vec![0, 0, 1, 1], 2),
            (" a", vec![0, 0, 0], 1),
            ("a\n\tb ", vec![0, 0, 0, 1, 1, 1], 2),
            ("é x", vec![0, 0, 0, 1, 1], 2),
        ];
        for (text, at, count) in table {
            assert_eq!(words(text), (at, count), "{text:?}");
        }
    }
}
