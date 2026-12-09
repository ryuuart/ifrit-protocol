//! Where lines may go.
//!
//! A line of text is not always the full width of a rectangle. A [`Flow`]
//! is asked, one band at a time going down, which stretches of that band
//! text may fill, and a paragraph set in a flow puts a line in each
//! stretch. A column, a column with pictures cut out of it, and a shape
//! of an author's own are the same thing to the paragraph.

use sigil_picture::kurbo::{BezPath, Join, Stroke, StrokeOpts, stroke};

use crate::over_parley::band::{Edges, merge};

/// A stretch of a band open to text: where it starts along x and how long
/// it is.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Interval {
    pub start: f32,
    pub length: f32,
}

/// Somewhere text is set.
pub trait Flow {
    /// The widest any stretch can be. A word too wide for a narrower
    /// stretch waits for a wider one; a word too wide for this overflows.
    fn width(&self) -> f32;

    /// The stretches open to text in the band whose top is `top` below
    /// the flow's own top and which is `height` tall, left to right. An
    /// empty list is a band with no room, and the paragraph tries the next
    /// one down. `None` is the end of the flow: what is not yet set stays
    /// unset.
    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>>;

    /// Where the top of the band last asked for, `top` down the flow,
    /// stands on the page. A flow that is one column answers `top`; one
    /// that is several columns end to end answers where that column put
    /// it.
    fn page_top(&self, top: f32) -> f32 {
        top
    }
}

/// A column: every band is its full width, down to its height when it has
/// one.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Block {
    pub width: f32,
    pub height: Option<f32>,
}

impl Flow for Block {
    fn width(&self) -> f32 {
        self.width
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        if self.height.is_some_and(|limit| top + height > limit) {
            return None;
        }
        Some(vec![Interval {
            start: 0.0,
            length: self.width,
        }])
    }
}

/// A column with shapes cut out of it: text fills what the shapes leave,
/// on both sides of a shape that stands in the middle.
#[derive(Clone, Debug, PartialEq)]
pub struct Exclusions {
    width: f32,
    height: Option<f32>,
    shapes: Vec<Edges>,
    /// A stretch shorter than this is left empty.
    pub least: f32,
}

impl Exclusions {
    /// Curves are followed to within this many units.
    const TOLERANCE: f64 = 0.05;

    /// A column `width` wide with nothing cut out of it yet, endless
    /// unless `height` says where it stops.
    pub fn new(width: f32, height: Option<f32>) -> Self {
        Self {
            width,
            height,
            shapes: Vec::new(),
            least: 1.0,
        }
    }

    /// Cuts `shape` out, filled by the non-zero rule so a hole in it stays
    /// open to text, with `margin` kept clear all round it: text stands
    /// off by that distance in every direction, so a corner comes out
    /// round.
    pub fn exclude(&mut self, shape: &BezPath, margin: f32) {
        self.shapes.push(Edges::of(shape, Self::TOLERANCE));
        if margin > 0.0 {
            let style = Stroke::new(f64::from(margin) * 2.0).with_join(Join::Round);
            let around = stroke(shape.elements().iter().copied(), &style, &StrokeOpts::default(), Self::TOLERANCE);
            self.shapes.push(Edges::of(&around, Self::TOLERANCE));
        }
    }
}

impl Flow for Exclusions {
    fn width(&self) -> f32 {
        self.width
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        if self.height.is_some_and(|limit| top + height > limit) {
            return None;
        }
        let (from, to) = (f64::from(top), f64::from(top + height));
        let taken = merge(self.shapes.iter().flat_map(|shape| shape.occupied(from, to)).collect());
        let mut open = Vec::new();
        let mut cursor = 0.0_f64;
        let width = f64::from(self.width);
        for (start, end) in taken {
            if start > cursor {
                open.push((cursor, start.min(width)));
            }
            cursor = cursor.max(end);
        }
        if cursor < width {
            open.push((cursor, width));
        }
        Some(
            open.into_iter()
                .filter(|(start, end)| end - start >= f64::from(self.least) && *start < width)
                .map(|(start, end)| Interval {
                    start: start as f32,
                    length: (end - start) as f32,
                })
                .collect(),
        )
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use super::*;

    #[test]
    fn a_shape_in_the_middle_leaves_a_stretch_on_either_side() {
        let mut flow = Exclusions::new(100.0, Some(60.0));
        flow.exclude(&Rect::new(40.0, 10.0, 60.0, 30.0).to_path(0.1), 0.0);
        let stretch = |start, length| Interval { start, length };
        assert_eq!(flow.band(0.0, 10.0).unwrap(), [stretch(0.0, 100.0)]);
        assert_eq!(flow.band(10.0, 10.0).unwrap(), [stretch(0.0, 40.0), stretch(60.0, 40.0)]);
        assert_eq!(flow.band(29.0, 10.0).unwrap(), [stretch(0.0, 40.0), stretch(60.0, 40.0)]);
        assert_eq!(flow.band(30.0, 10.0).unwrap(), [stretch(0.0, 100.0)]);
        assert_eq!(flow.band(55.0, 10.0), None);
    }

    #[test]
    fn a_margin_stands_text_off_all_round_and_a_sliver_is_left_empty() {
        let mut flow = Exclusions::new(100.0, None);
        flow.exclude(&Rect::new(40.0, 10.0, 60.0, 30.0).to_path(0.1), 5.0);
        let beside = flow.band(15.0, 10.0).unwrap();
        assert!((beside[0].length - 35.0).abs() < 0.1 && (beside[1].start - 65.0).abs() < 0.1, "{beside:?}");
        // The margin reaches above the shape too.
        assert_eq!(flow.band(0.0, 6.0).unwrap().len(), 2);
        assert_eq!(flow.band(0.0, 4.0).unwrap().len(), 1);

        let mut tight = Exclusions::new(100.0, None);
        tight.exclude(&Rect::new(0.5, 0.0, 100.0, 10.0).to_path(0.1), 0.0);
        assert_eq!(tight.band(0.0, 10.0).unwrap(), []);
    }
}
