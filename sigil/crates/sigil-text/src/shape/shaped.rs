//! A segment of text as glyphs: which glyphs, where, and which text each
//! came from.

use sigil_picture::Glyph;

use crate::fonts::Face;

/// One segment's glyphs, placed relative to where the segment starts.
///
/// Across a line the origin is the segment's start on the baseline, x runs
/// right and y down, and the glyphs come in the order they sit on the line
/// whichever way the text reads. Down a column the origin is the segment's
/// top on the column's centre line, y runs down the column, and each
/// glyph's x is where its horizontal origin sits, which roughly centres it
/// on the column.
///
/// The three per-glyph lists are parallel: the glyph, the distance it moves
/// the pen, and the byte offset into the shaped text of the cluster it
/// belongs to. Shaped segments are shared: a cache hands out the same one
/// to every request that reads alike.
#[derive(Clone, Debug, PartialEq)]
pub struct Shaped {
    /// The face the glyphs are in.
    pub face: Face,
    /// The em size they were shaped at.
    pub size: f32,
    /// The condensation they were shaped at, which the glyphs are drawn
    /// with too.
    pub scale_x: f32,
    /// Whether they run down a column.
    pub vertical: bool,
    /// Each glyph and where it sits.
    pub glyphs: Vec<Glyph>,
    /// How far each glyph moves the pen along the line or column, its
    /// cluster's letter spacing included on the cluster's last glyph.
    pub advances: Vec<f32>,
    /// For each glyph, the byte offset in the text where its cluster
    /// starts. Glyphs of one cluster share it; a ligature's glyph names the
    /// first of the characters it joins.
    pub clusters: Vec<usize>,
    /// How far the whole segment moves the pen: the sum of the advances.
    pub advance: f32,
}

impl Shaped {
    /// A segment with no glyphs.
    pub(crate) fn empty(face: Face, size: f32, scale_x: f32, vertical: bool) -> Self {
        Self {
            face,
            size,
            scale_x,
            vertical,
            glyphs: Vec::new(),
            advances: Vec::new(),
            clusters: Vec::new(),
            advance: 0.0,
        }
    }
}
