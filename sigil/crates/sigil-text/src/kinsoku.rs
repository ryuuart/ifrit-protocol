//! Kinsoku: the characters that may not open a line and those that may not
//! close one.
//!
//! A break that would put such a character at a line's edge is not a
//! break at all: Parley is told not to take it, so the character before
//! comes down to the next line with it, the push-out a reader expects.

/// Two sets of characters: those that may not open a line and those that
/// may not close one. The default holds neither and refuses no break.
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

    /// Whether `character` may not open a line.
    pub fn forbids_start(&self, character: char) -> bool {
        self.starts.binary_search(&character).is_ok()
    }

    /// Whether `character` may not close a line.
    pub fn forbids_end(&self, character: char) -> bool {
        self.ends.binary_search(&character).is_ok()
    }

    /// Whether it forbids nothing, so there is no break to refuse.
    pub fn is_empty(&self) -> bool {
        self.starts.is_empty() && self.ends.is_empty()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_set_beyond_the_basic_plane_holds_its_characters() {
        let table = Kinsoku::new(['\u{1F600}', 'b', 'b'], []);
        assert!(table.forbids_start('\u{1F600}') && table.forbids_start('b'));
        assert!(!table.forbids_end('b') && !table.is_empty());
        assert!(Kinsoku::default().is_empty());
    }
}
