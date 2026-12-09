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
/// and the values that go with them; `None` for an entry that holds a
/// character no word given points can hold, so it can never match; or what
/// is wrong with the token.
type Entry<Value> = std::result::Result<Option<(Box<[char]>, Box<[Value]>)>, &'static str>;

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
    /// How many patterns and exceptions were left out because they can
    /// never match.
    skipped: usize,
}

impl Patterns {
    /// Reads `table` as the patterns and exceptions of `language`.
    ///
    /// A pattern holding a character that is neither a letter, a digit nor
    /// a full stop, or an exception holding one that is neither a letter nor
    /// a hyphen (an apostrophe, a combining mark), is left out and counted
    /// in [`skipped`](Self::skipped): a word holding such a character gets
    /// no points, so the entry could never match. A pattern that repeats
    /// another's letters replaces it.
    ///
    /// Fails, saying where, if a pattern holds two digits in a row or
    /// nothing but digits; if an exception holds a hyphen that does not
    /// stand between two of its characters; or if the table holds no
    /// pattern and no exception that can match.
    pub fn parse(language: LanguageIdentifier, table: &str) -> Result<Self> {
        let mut patterns = HashMap::new();
        let mut exceptions = HashMap::new();
        let mut in_exceptions = false;
        let mut skipped = 0;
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
                    match read_exception(token).map_err(wrong)? {
                        Some((letters, breaks)) => _ = exceptions.insert(letters, breaks),
                        None => skipped += 1,
                    }
                } else {
                    match read_pattern(token).map_err(wrong)? {
                        Some((letters, weights)) => _ = patterns.insert(letters, weights),
                        None => skipped += 1,
                    }
                }
            }
            if line.ends_with('\n') {
                line_number += 1;
            }
        }
        if patterns.is_empty() && exceptions.is_empty() {
            return Err(Error::new(format!(
                "the hyphenation table for {language} holds no pattern and no exception that can match \
                 ({skipped} left out for holding a character that is not a letter)"
            )));
        }
        let longest = patterns.keys().map(|letters| letters.len()).max().unwrap_or(0);
        Ok(Self {
            language,
            patterns,
            exceptions,
            longest,
            skipped,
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

    /// How many patterns and exceptions of the text were left out because
    /// they hold a character that is not a letter and so can never match.
    pub fn skipped(&self) -> usize {
        self.skipped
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
            .field("skipped", &self.skipped)
            .finish()
    }
}

/// One pattern: its letters, lower-cased, and one weight for each place
/// between them and at either end, a place with no digit weighing zero.
fn read_pattern(token: &str) -> Entry<u8> {
    let mut letters = Vec::new();
    let mut weights = vec![0];
    let mut after_digit = false;
    let mut matchable = true;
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
        matchable &= character == EDGE || is_letter(character);
        letters.push(lowercase_character(character));
        weights.push(0);
        after_digit = false;
    }
    if letters.is_empty() {
        return Err("nothing but digits");
    }
    Ok(matchable.then(|| (letters.into(), weights.into())))
}

/// One exception: its letters, lower-cased, and the index of each letter a
/// hyphen stands before.
fn read_exception(token: &str) -> Entry<usize> {
    let mut letters = Vec::new();
    let mut breaks = Vec::new();
    let mut matchable = true;
    for character in token.chars() {
        if character == '-' {
            if letters.is_empty() || breaks.last() == Some(&letters.len()) {
                return Err("a hyphen that does not stand between two characters");
            }
            breaks.push(letters.len());
        } else {
            matchable &= is_letter(character);
            letters.push(lowercase_character(character));
        }
    }
    if breaks.last() == Some(&letters.len()) {
        return Err("a hyphen that does not stand between two characters");
    }
    Ok(matchable.then(|| (letters.into(), breaks.into())))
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
            ("a1b\nc12d", "'c12d' on line 2", "two digits in a row"),
            ("1a\n\n3", "'3' on line 3", "nothing but digits"),
            ("exceptions -table", "'-table'", "does not stand between two characters"),
            (
                "exceptions ta--ble",
                "'ta--ble'",
                "does not stand between two characters",
            ),
            ("exceptions l'ex-", "'l'ex-'", "does not stand between two characters"),
            ("% only a comment\n", "holds no pattern", "no exception"),
            ("1j' 2l'1 exceptions aujourd'hui", "holds no pattern", "3 left out"),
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
    fn an_entry_that_can_never_match_is_left_out_and_counted() {
        // An apostrophe, a hyphen inside a pattern, a digit inside an
        // exception and a combining mark: none can stand in a word that
        // gets points.
        let table = "1j' a1b 2l'1 c-1d e\u{301}1f\nexceptions ta-ble l'ex-cep-tion ta-ble2";
        let patterns = Patterns::parse(langid!("fr"), table).unwrap();
        assert_eq!((patterns.pattern_count(), patterns.skipped()), (1, 6));
        assert_eq!(patterns.break_points("aabb", Some(&langid!("fr"))), [2]);
        assert_eq!(patterns.break_points("table", Some(&langid!("fr"))), [2]);
    }

    #[test]
    fn a_place_is_weighed_by_the_greatest_pattern_laid_over_it() {
        // "b1c" opens the place before "c" and "ab2c" over it closes it
        // again; "c3d" opens the place after "c".
        let patterns = Patterns::parse(langid!("en"), "b1c ab2c c3d").unwrap();
        assert_eq!(patterns.break_points("abcde", Some(&langid!("en"))), [3]);
        assert_eq!(
            format!("{patterns:?}"),
            "Patterns { language: en, patterns: 3, exceptions: 0, skipped: 0 }"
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
