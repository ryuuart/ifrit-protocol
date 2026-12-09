//! A word: what analysis knows of the text between two places a line may
//! break, before any font is touched.

use std::ops::Range;

use unicode_bidi::Level;

/// The text between two places a line may break, as analysis found it.
///
/// Its content is measured apart from the white space after it, so a
/// justified line can stretch the space and not the letters. Every place a
/// hyphen may be drawn ends a word of its own, so a breaker only ever
/// breaks between words.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Word {
    /// The content: no trailing white space, and no typed soft hyphen at
    /// its end. Empty for a word that is nothing but white space or a hard
    /// break.
    pub text: Range<usize>,
    /// Where the next word begins: past a typed soft hyphen and the
    /// trailing white space, hard breaks included.
    pub end: usize,
    /// The bidirectional level of the word's first character; odd reads
    /// right to left.
    pub level: Level,
    /// The text demands that a line end after this word.
    pub mandatory_break: bool,
    /// Its trailing white space holds a tab.
    pub tab: bool,
    /// A line that ends here draws a hyphen: the word ended at a typed soft
    /// hyphen or at a point a hyphenator gave.
    pub hyphen: bool,
    /// It opens with a character set in a full-width cell: a place a line
    /// may break with no glue, where a justified line may still widen.
    pub ideographic: bool,
    /// For an inline slot, its index into the paragraph's placeholders.
    /// Such a word has no glyphs; it is as wide as its record.
    pub placeholder: Option<usize>,
}

impl Word {
    /// Everything the word takes of the text: its content, a typed soft
    /// hyphen and its trailing white space.
    pub fn range(&self) -> Range<usize> {
        self.text.start..self.end
    }
}
