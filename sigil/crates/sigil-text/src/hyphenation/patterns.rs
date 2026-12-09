//! Liang's method over a table of patterns in TeX's format: where a word
//! may break, found by matching every piece of it against patterns of
//! letters with weights between them.
//!
//! A table is text. Patterns are separated by white space; each is letters
//! with digits between them, the digit before a letter weighing the place
//! before it, and a full stop standing for the edge of the word. A percent
//! sign opens a comment that runs to the end of its line. A token reading
//! `exceptions` begins the exceptions: whole words spelled with a hyphen at
//! each place they may break, which are answered as spelled instead of by
//! the patterns. A table proposes places only; it never respells a word.

use std::collections::HashMap;
use std::fmt;

use icu_locale_core::LanguageIdentifier;
use sigil_core::{Error, Result};

use super::Hyphenator;
use super::language::coverage;
use crate::unicode::{is_letter, is_white_space, lowercase_character};

/// The marker of a word's edge inside a pattern.
const EDGE: char = '.';

/// One entry of a table as read from its token: the lower-cased letters
/// and the values that go with them, or what is wrong with the token.
type Entry<Value> = std::result::Result<(Box<[char]>, Box<[Value]>), &'static str>;

/// A table of hyphenation patterns and exceptions for one language.
///
/// Letters are matched one character at a time, lower-cased, whatever their
/// script: the table says which language it is for, and it is the table,
/// not this method, that knows the alphabet it was written over.
#[derive(Clone, PartialEq, Eq)]
pub struct Patterns {
    language: LanguageIdentifier,
    /// A pattern's letters, edge markers included, to one weight for each
    /// place between them and at either end.
    patterns: HashMap<Box<[char]>, Box<[u8]>>,
    /// An exception's lower-cased letters to the letter indices it may
    /// break before.
    exceptions: HashMap<Box<[char]>, Box<[usize]>>,
    /// The most letters any pattern holds, past which no piece of a word
    /// is looked up.
    longest: usize,
}

impl Patterns {
    /// Reads `table` as the patterns and exceptions of `language`.
    ///
    /// Fails, saying where, if a pattern holds a character that is neither
    /// a letter, a digit nor a full stop, two digits in a row or no letter
    /// at all; if an exception holds a character that is neither a letter
    /// nor a hyphen, or a hyphen that does not stand between two letters;
    /// or if the table holds neither a pattern nor an exception. A pattern
    /// that repeats another's letters replaces it.
    pub fn parse(language: LanguageIdentifier, table: &str) -> Result<Self> {
        let mut patterns = HashMap::new();
        let mut exceptions = HashMap::new();
        let mut in_exceptions = false;
        // A comment ends at a line feed or a carriage return; lines are
        // counted by line feeds alone.
        let mut line_number = 1;
        for line in table.split_inclusive(['\n', '\r']) {
            let content = line.split(['%', '\n', '\r']).next().unwrap_or_default();
            for token in content.split(is_white_space).filter(|token| !token.is_empty()) {
                let wrong = |problem: &str| {
                    Error::new(format!(
                        "the hyphenation table for {language} has {problem} in '{token}' on line {line_number}"
                    ))
                };
                if token == "exceptions" {
                    in_exceptions = true;
                } else if in_exceptions {
                    let (letters, breaks) = read_exception(token).map_err(wrong)?;
                    exceptions.insert(letters, breaks);
                } else {
                    let (letters, weights) = read_pattern(token).map_err(wrong)?;
                    patterns.insert(letters, weights);
                }
            }
            if line.ends_with('\n') {
                line_number += 1;
            }
        }
        if patterns.is_empty() && exceptions.is_empty() {
            return Err(Error::new(format!(
                "the hyphenation table for {language} holds no pattern and no exception"
            )));
        }
        let longest = patterns.keys().map(|letters| letters.len()).max().unwrap_or(0);
        Ok(Self {
            language,
            patterns,
            exceptions,
            longest,
        })
    }

    /// The language the table is for. It answers a word whose language
    /// names every subtag this one does.
    pub fn language(&self) -> &LanguageIdentifier {
        &self.language
    }

    /// How many patterns the table holds.
    pub fn pattern_count(&self) -> usize {
        self.patterns.len()
    }
}

impl fmt::Debug for Patterns {
    /// The language and how much the table holds, not its contents.
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Patterns")
            .field("language", &format_args!("{}", self.language))
            .field("patterns", &self.patterns.len())
            .field("exceptions", &self.exceptions.len())
            .finish()
    }
}

/// One pattern: its letters, lower-cased, and one weight for each place
/// between them and at either end, a place with no digit weighing zero.
fn read_pattern(token: &str) -> Entry<u8> {
    let mut letters = Vec::new();
    let mut weights = vec![0];
    let mut after_digit = false;
    for character in token.chars() {
        if character.is_ascii_digit() {
            if after_digit {
                return Err("two digits in a row");
            }
            if let Some(weight) = weights.last_mut() {
                *weight = character as u8 - b'0';
            }
            after_digit = true;
            continue;
        }
        if character != EDGE && !is_letter(character) {
            return Err("a character that is neither a letter, a digit nor a full stop");
        }
        letters.push(lowercase_character(character));
        weights.push(0);
        after_digit = false;
    }
    if letters.is_empty() {
        return Err("no letter");
    }
    Ok((letters.into(), weights.into()))
}

/// One exception: its letters, lower-cased, and the index of each letter a
/// hyphen stands before.
fn read_exception(token: &str) -> Entry<usize> {
    let mut letters = Vec::new();
    let mut breaks = Vec::new();
    for character in token.chars() {
        if character == '-' {
            if letters.is_empty() || breaks.last() == Some(&letters.len()) {
                return Err("a hyphen that does not stand between two letters");
            }
            breaks.push(letters.len());
        } else if is_letter(character) {
            letters.push(lowercase_character(character));
        } else {
            return Err("a character that is neither a letter nor a hyphen");
        }
    }
    if breaks.last() == Some(&letters.len()) {
        return Err("a hyphen that does not stand between two letters");
    }
    Ok((letters.into(), breaks.into()))
}

impl Hyphenator for Patterns {
    /// The places the table breaks `word`, when `language` is covered by
    /// the table's. A word holding any character that is not a letter (a
    /// digit, an apostrophe, a hyphen of its own) gets none: the patterns
    /// were made over letters, and a match across anything else would be a
    /// coincidence.
    fn break_points(&self, word: &str, language: Option<&LanguageIdentifier>) -> Vec<usize> {
        if language
            .and_then(|language| coverage(&self.language, language))
            .is_none()
        {
            return Vec::new();
        }

        // 1. Lower-case the word a character at a time, keeping the byte
        //    offset each letter came from, so a place found among the
        //    lowered letters names a place in the word as it was given.
        let mut letters = Vec::with_capacity(word.len() + 2);
        let mut offsets = Vec::with_capacity(word.len());
        letters.push(EDGE);
        for (offset, character) in word.char_indices() {
            if !is_letter(character) {
                return Vec::new();
            }
            letters.push(lowercase_character(character));
            offsets.push(offset);
        }
        if offsets.is_empty() {
            return Vec::new();
        }

        // 2. A word the table spells out is answered as spelled.
        if let Some(breaks) = self.exceptions.get(&letters[1..]) {
            return breaks
                .iter()
                .filter_map(|&letter| offsets.get(letter).copied())
                .collect();
        }

        // 3. Pad the word with an edge marker either side, so a pattern
        //    that begins or ends at an edge matches only there.
        letters.push(EDGE);
        let padded = letters;

        // 4. Look up every piece of the padded word in the table. Each
        //    pattern found lays its weights over the places it spans, and
        //    each place keeps the greatest weight laid over it. `weights[i]`
        //    is the place before `padded[i]`.
        let mut weights = vec![0u8; padded.len() + 1];
        for start in 0..padded.len() {
            let longest = self.longest.min(padded.len() - start);
            for length in 1..=longest {
                let Some(pattern) = self.patterns.get(&padded[start..start + length]) else {
                    continue;
                };
                for (index, &weight) in pattern.iter().enumerate() {
                    let place = &mut weights[start + index];
                    *place = (*place).max(weight);
                }
            }
        }

        // 5. An odd weight is a break. The place before `padded[i]` is
        //    before the word's letter `i - 1`, so it lands at that letter's
        //    offset. The places considered run from before the word's
        //    second letter to before its second-last.
        (2..padded.len().saturating_sub(2))
            .filter(|&index| weights[index] % 2 == 1)
            .map(|index| offsets[index - 1])
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use icu_locale_core::langid;

    use super::*;

    #[test]
    fn a_table_that_does_not_parse_says_what_and_where() {
        let table = [
            (
                "a1b\nc'4d",
                "'c'4d' on line 2",
                "neither a letter, a digit nor a full stop",
            ),
            ("a12b", "'a12b' on line 1", "two digits in a row"),
            ("1a\n\n3", "'3' on line 3", "no letter"),
            ("a1b exceptions ta-ble2", "'ta-ble2'", "neither a letter nor a hyphen"),
            ("exceptions -table", "'-table'", "does not stand between two letters"),
            ("exceptions ta--ble", "'ta--ble'", "does not stand between two letters"),
            ("exceptions table-", "'table-'", "does not stand between two letters"),
            ("% only a comment\n", "holds no pattern", "no exception"),
        ];
        for (text, place, problem) in table {
            let message = Patterns::parse(langid!("en"), text).unwrap_err().to_string();
            assert!(
                message.contains(place) && message.contains(problem),
                "{text:?}: {message}"
            );
        }
    }

    #[test]
    fn a_place_is_weighed_by_the_greatest_pattern_laid_over_it() {
        // "b1c" opens the place before "c" and "ab2c" over it closes it
        // again; "c3d" opens the place after "c".
        let patterns = Patterns::parse(langid!("en"), "b1c ab2c c3d").unwrap();
        assert_eq!(patterns.break_points("abcde", Some(&langid!("en"))), [3]);
        assert_eq!(
            format!("{patterns:?}"),
            "Patterns { language: en, patterns: 3, exceptions: 0 }"
        );
    }

    #[test]
    fn a_pattern_at_an_edge_matches_only_there() {
        let patterns = Patterns::parse(langid!("en"), ".ab1c ab3cd.").unwrap();
        let english = Some(&langid!("en"));
        assert_eq!(patterns.break_points("abcxx", english), [2]);
        assert_eq!(patterns.break_points("xxabcd", english), [4]);
        assert!(patterns.break_points("xabcx", english).is_empty());
    }

    #[test]
    fn no_point_falls_before_the_second_letter_or_after_the_second_last() {
        let patterns = Patterns::parse(langid!("en"), "1a 1b 1c 1d").unwrap();
        assert_eq!(patterns.break_points("abcd", Some(&langid!("en"))), [1, 2]);
    }
}
