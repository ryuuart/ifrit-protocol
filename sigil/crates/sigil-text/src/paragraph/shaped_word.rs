//! A shaped word: what shaping adds to a word, its glyphs in one or more
//! segments, its width, the width of its glue and the hyphen it draws if a
//! line ends there.

use std::ops::Range;
use std::sync::Arc;

use smallvec::SmallVec;

use crate::shape::Shaped;

/// How a segment stands relative to the line it is set on.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum SegmentForm {
    /// Along the line: every segment of a horizontal paragraph.
    #[default]
    Flow,
    /// Upright in a column, shaped top to bottom.
    Upright,
    /// On its side in a column: shaped as a horizontal line and turned a
    /// quarter clockwise.
    Sideways,
    /// Shaped as a horizontal line and set upright across a column, taking
    /// its face's ascent and descent along the column.
    TateChuYoko,
}

/// One stretch of a word shaped in one go: one shaping style, one script,
/// one direction, one face, and in a column one form.
#[derive(Clone, Debug, PartialEq)]
pub struct Segment {
    /// The glyphs, shared with every segment that shaped alike.
    pub shaped: Arc<Shaped>,
    /// The paragraph text this segment shaped. A glyph's cluster is a byte
    /// offset into that text as shaped, which a case mapping that changes
    /// a text's length moves away from the paragraph's own offsets.
    pub text: Range<usize>,
    /// Where the segment's pen starts, measured from the word's start along
    /// the line. For a tate-chu-yoko segment it is the segment's baseline
    /// inside the box it takes along the column.
    pub offset: f32,
    /// How the segment stands.
    pub form: SegmentForm,
}

/// What shaping adds to a [`Word`](super::Word): the two widths a breaker
/// reads, the segments a painter draws and the hyphen a line that ends here
/// draws.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct ShapedWord {
    /// The advance of the content.
    pub width: f32,
    /// The advance of the trailing white space, the style's word spacing
    /// included and never below zero.
    pub space_width: f32,
    /// The hyphen drawn after the word when a line ends at it, for a word
    /// whose `hyphen` is set; shaped once for each style and shared.
    pub hyphen: Option<Arc<Shaped>>,
    /// Nearly every word is one segment, so one is held in place and only a
    /// word cut by a change of style, script, direction or face allocates.
    pub(crate) segments: SmallVec<[Segment; 1]>,
}

impl ShapedWord {
    /// The word's segments in text order. Empty for an inline slot and for
    /// a word with no content.
    pub fn segments(&self) -> &[Segment] {
        &self.segments
    }
}
