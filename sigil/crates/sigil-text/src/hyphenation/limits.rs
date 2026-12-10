//! Which words are offered to a hyphenator and which of the points it
//! gives are kept.
//!
//! Each limit is a fact about the word, not about the line it lands on, so
//! it is settled when the text is analysed and the whole text shares it. A
//! limit that depends on the line (hyphens on consecutive lines, the last
//! word of a block) is a break decision and belongs to the block's style.

use crate::unicode::is_upper_case;

/// The limits on hyphenating one word. Every length counts characters
/// (Unicode scalar values) of the word as the analysis cut it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct Limits {
    /// A word of fewer characters is never offered to the hyphenator.
    pub minimum_word_length: usize,
    /// The characters a point must leave on the line before the hyphen.
    pub minimum_letters_before: usize,
    /// The characters a point must carry to the next line.
    pub minimum_letters_after: usize,
    /// Whether a word that begins with an upper-case letter is offered.
    pub capitalized_words: bool,
}

impl Default for Limits {
    /// Words of five characters or more, two kept before a hyphen and three
    /// carried after it, capitalised words included.
    fn default() -> Self {
        Self {
            minimum_word_length: 5,
            minimum_letters_before: 2,
            minimum_letters_after: 3,
            capitalized_words: true,
        }
    }
}

impl Limits {
    /// Whether `word` is offered to the hyphenator at all.
    ///
    /// It must be at least the minimum word length, and long enough to hold
    /// the characters kept before and after a point together; and if it
    /// begins with an upper-case letter, capitalised words must be allowed.
    pub fn admits_word(&self, word: &str) -> bool {
        let length = word.chars().count();
        let long_enough =
            length >= self.minimum_word_length && length >= self.minimum_letters_before + self.minimum_letters_after;
        let capitalized = word.chars().next().is_some_and(is_upper_case);
        long_enough && (self.capitalized_words || !capitalized)
    }

    /// Whether the point the hyphenator gave at byte offset `point` of
    /// `word` is kept: it leaves at least the minimum before it and carries
    /// at least the minimum after it. A point that is not a character
    /// boundary strictly inside the word is never kept.
    pub fn keeps_point(&self, word: &str, point: usize) -> bool {
        if point == 0 || point >= word.len() || !word.is_char_boundary(point) {
            return false;
        }
        let (before, after) = word.split_at(point);
        before.chars().count() >= self.minimum_letters_before && after.chars().count() >= self.minimum_letters_after
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_word_is_admitted_by_its_length_and_case_and_a_point_by_what_it_leaves_either_side() {
        let without_capitals = Limits {
            capitalized_words: false,
            ..Limits::default()
        };
        let short = Limits {
            minimum_word_length: 2,
            minimum_letters_before: 1,
            minimum_letters_after: 1,
            ..Limits::default()
        };
        // Each word with whether it is admitted and which of its character
        // boundaries are kept.
        let table: [(Limits, &str, bool, &[usize]); 12] = [
            (Limits::default(), "hyphenation", true, &[2, 3, 4, 5, 6, 7, 8]),
            (Limits::default(), "four", false, &[]),
            // Five characters hold two before and three after exactly, so
            // the word is offered and its one point is kept.
            (Limits::default(), "fives", true, &[2]),
            (Limits::default(), "sixths", true, &[2, 3]),
            (Limits::default(), "Paris!", true, &[2, 3]),
            (without_capitals, "Paris!", false, &[2, 3]),
            (without_capitals, "paris!", true, &[2, 3]),
            // Characters, not bytes: "ü" is two bytes and one character.
            (Limits::default(), "übersetzen", true, &[3, 4, 5, 6, 7, 8]),
            // A letter outside the Basic Multilingual Plane is one character.
            (Limits::default(), "𝐚𝐛𝐜𝐝𝐞𝐟", true, &[8, 12]),
            (short, "a", false, &[]),
            (short, "ab", true, &[1]),
            (short, "abc", true, &[1, 2]),
        ];
        for (limits, word, admitted, kept) in table {
            assert_eq!(limits.admits_word(word), admitted, "{word:?} admitted");
            let points: Vec<usize> = (0..=word.len())
                .filter(|&point| limits.keeps_point(word, point))
                .collect();
            assert_eq!(points, kept, "{word:?} kept");
        }
    }
}
