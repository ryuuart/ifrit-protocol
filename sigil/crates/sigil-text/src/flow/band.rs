//! What a layout asks a flow, and the trait that answers it.
//!
//! A layout fills a flow one band at a time: a strip across the stacking
//! axis as deep as the line about to be set. It asks which stretches of
//! that strip text may fill, and puts one line slot in each.

use crate::flow::Interval;

/// One band a layout asks about, with everything about it that its number
/// alone does not say.
///
/// Bands stack at distances the layout accumulates, not at `index` times
/// a height: as soon as the blocks of a text lead differently or stand
/// apart, only the layout knows where the next band starts. The block
/// fields are for a flow that wants them (a grid, a notch cut for one
/// block); the ready-made flows ignore them.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Band {
    /// The band's ordinal from zero. Each index is first asked for in
    /// ascending order without gaps; a band asked for again keeps its
    /// index.
    pub index: usize,
    /// The band's near edge along the stacking axis, measured from the
    /// flow's own start edge: down from the top for lines, left from the
    /// right for columns.
    pub start: f32,
    /// The band's thickness across the stacking axis: the line's height,
    /// or a column's width in a vertical flow.
    pub depth: f32,
    /// The baseline's offset below the near edge.
    pub ascent: f32,
    /// Which block of the text is being set in this band.
    pub block: usize,
    /// The band's place from zero inside that block.
    pub line_in_block: usize,
}

impl Band {
    /// The band `index` of a passage of one pitch: bands `depth` deep
    /// stacked edge to edge from the start, all in one block. This is
    /// where a caller with no block model puts them.
    pub fn uniform(index: usize, depth: f32, ascent: f32) -> Self {
        Self {
            index,
            start: index as f32 * depth,
            depth,
            ascent,
            block: 0,
            line_in_block: index,
        }
    }
}

/// Somewhere text is set: asked band by band which intervals of the band
/// text may fill, each interval one line slot.
///
/// A flow answers from the request alone. The same band may be asked for
/// more than once in one layout, with another start, depth or block (a
/// breaker that reads past the end of a block asks for the band below it,
/// and the next block asks for it again under its own pitch), so a flow
/// that counted its calls or remembered the band it last answered would
/// answer wrongly. That is why `band` takes `&self`.
pub trait Flow {
    /// The intervals of `band` open to text, in reading order. `None` is
    /// the end of the flow: the band lies past it, and what is not yet set
    /// stays unset. An empty list is a band with no room, and the layout
    /// tries the next band.
    fn band(&self, band: &Band) -> Option<Vec<Interval>>;

    /// Whether every band yields one interval of the same length. An
    /// optimal breaker merges paths that reached one break on different
    /// line numbers when their futures cannot differ, which keeps its
    /// work bounded by the measure rather than by the paragraph.
    fn uniform(&self) -> bool {
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_uniform_band_starts_its_index_times_its_depth_from_the_start() {
        let band = Band::uniform(4, 20.0, 15.0);
        assert_eq!(band.start, 80.0);
        assert_eq!((band.block, band.line_in_block), (0, 4));
    }
}
