//! Kinsoku: the characters that may not open a line and those that may not
//! close one.
//!
//! A break that would put such a character at a line's edge is not a
//! break at all: analysis drops it, so the character before comes down to
//! the next line with it (the push-out a reader expects) and no breaker
//! has to know the rule.

use std::sync::LazyLock;

use crate::unicode::{is_full_width, line_end_prohibited, line_start_prohibited};

/// Two sets of characters: those that may not open a line and those that
/// may not close one. The default holds neither and drops no break.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash)]
pub struct Kinsoku {
    /// Sorted and without repeats, so a lookup is a binary search.
    starts: Vec<char>,
    ends: Vec<char>,
}

impl Kinsoku {
    /// The characters in `starts` may not open a line and those in `ends`
    /// may not close one.
    pub fn new(starts: impl IntoIterator<Item = char>, ends: impl IntoIterator<Item = char>) -> Self {
        let set = |characters: &mut dyn Iterator<Item = char>| {
            let mut set: Vec<char> = characters.collect();
            set.sort_unstable();
            set.dedup();
            set
        };
        Self {
            starts: set(&mut starts.into_iter()),
            ends: set(&mut ends.into_iter()),
        }
    }

    /// The Japanese set: every character whose line-break class forbids it
    /// to open (or close) a line, narrowed to those set in a full-width
    /// cell. That narrowing makes it the punctuation of the ideographic
    /// grid (the closing brackets, the small kana, the prolonged sound
    /// mark, the full-width stops and the opening brackets) and leaves
    /// ASCII punctuation, which carries the same classes, to the line
    /// breaking rules, which already keep it in place.
    ///
    /// The set is derived once from the property data and cloned for each
    /// caller.
    pub fn japanese() -> Self {
        static JAPANESE: LazyLock<Kinsoku> = LazyLock::new(|| {
            Kinsoku::new(
                line_start_prohibited().filter(|&character| is_full_width(character)),
                line_end_prohibited().filter(|&character| is_full_width(character)),
            )
        });
        JAPANESE.clone()
    }

    /// Whether `character` may not open a line.
    pub fn forbids_start(&self, character: char) -> bool {
        self.starts.binary_search(&character).is_ok()
    }

    /// Whether `character` may not close a line.
    pub fn forbids_end(&self, character: char) -> bool {
        self.ends.binary_search(&character).is_ok()
    }

    /// Whether it forbids nothing, so analysis has no break to drop.
    pub fn is_empty(&self) -> bool {
        self.starts.is_empty() && self.ends.is_empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_japanese_set_is_the_full_width_punctuation_of_the_grid() {
        let table = Kinsoku::japanese();
        for character in ['、', '。', '）', '」', '』', '！', '？', 'ー', 'ぁ', 'ッ'] {
            assert!(table.forbids_start(character), "{character} may not open a line");
        }
        for character in ['（', '「', '『', '【'] {
            assert!(table.forbids_end(character), "{character} may not close a line");
        }
        // A full-width cell is what the set is about: ASCII punctuation
        // carries the same line-break classes and is the line breaking
        // rules' business.
        for character in [',', '.', ')', '(', 'a'] {
            assert!(!table.forbids_start(character) && !table.forbids_end(character), "{character}");
        }
        assert_eq!(Kinsoku::japanese(), table, "one derivation, reused");
    }

    #[test]
    fn a_set_beyond_the_basic_plane_holds_its_characters() {
        let table = Kinsoku::new(['\u{1F600}', 'b', 'b'], []);
        assert!(table.forbids_start('\u{1F600}') && table.forbids_start('b'));
        assert!(!table.forbids_end('b') && !table.is_empty());
        assert!(Kinsoku::default().is_empty());
    }
}
