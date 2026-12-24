//! Several letters of a text that its face draws as one glyph, and the share of
//! the glyph each has: as much as any other, from the side they are read from.

use std::ops::Range;

use crate::{Direction, OBJECT, direction, unicode};

/// The characters one cluster of glyphs draws, and where along their line it
/// does.
pub(crate) struct Shares {
    /// The byte each starts at, from the left of the glyph to its right.
    characters: Vec<usize>,
    from: f32,
    each: f32,
}

impl Shares {
    /// Of the characters `text` has in `cluster`, those that show nothing left
    /// out, in glyphs that reach along their line as far as `room` says.
    pub(crate) fn of(text: &str, cluster: Range<usize>, room: Range<f32>) -> Self {
        let own = &text[cluster.clone()];
        let shows = |at: &usize| {
            own[*at..].chars().next().is_some_and(|character| {
                character != OBJECT
                    && !character.is_control()
                    && !unicode::is_white_space(character)
                    && !unicode::is_ignorable(character)
            })
        };
        let mut characters: Vec<usize> = unicode::grapheme_boundaries(own).filter(shows).map(|at| cluster.start + at).collect();
        if characters.len() > 1 && direction::first_stated(own) == Some(Direction::Rtl) {
            characters.reverse();
        }
        let each = (room.end - room.start) / characters.len().max(1) as f32;
        Self { characters, from: room.start, each }
    }

    /// How many characters there are.
    pub(crate) fn len(&self) -> usize {
        self.characters.len()
    }

    /// The byte of each character and the room it has, from the left to the
    /// right.
    pub(crate) fn iter(&self) -> impl Iterator<Item = (usize, Range<f32>)> + '_ {
        let edge = |index: usize| self.from + self.each * index as f32;
        self.characters.iter().enumerate().map(move |(index, byte)| (*byte, edge(index)..edge(index + 1)))
    }
}
