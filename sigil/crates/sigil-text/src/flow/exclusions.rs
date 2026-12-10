//! A rectangle with shapes cut out of it, read in lines or in columns.
//!
//! Each band subtracts what every shape near it occupies, grown by its
//! margin and moved by its offset, so a line (or a column) shortens or
//! splits into several intervals round the shapes. A column is a line
//! turned a quarter turn, and the [`Axis`] is the whole of the difference.

use std::ops::Range;
use std::sync::Arc;

use sigil_picture::kurbo::{Point, Rect, Vec2};

use crate::flow::band_scan::BAND_EPSILON;
use crate::flow::{Axis, Band, Flow, FlowShape, Interval};

/// One area text flows round: a shape, how far text stands off it, and
/// where it has moved to.
///
/// The offset is rigid motion and costs the shape nothing: the flow asks
/// the shape about a band moved back by it and moves the answer forward,
/// so a drifting figure keeps everything it measured. The shape is shared,
/// so an exclusion clones cheaply.
#[derive(Clone, Debug)]
pub struct Exclusion {
    pub shape: Arc<dyn FlowShape>,
    /// The standoff, as a disc. A negative margin is read as none.
    pub margin: f64,
    pub offset: Vec2,
}

impl Exclusion {
    /// `shape` where it stands, with no margin.
    pub fn new(shape: impl FlowShape + 'static) -> Self {
        Self::shared(Arc::new(shape))
    }

    /// A shape already shared, with no margin.
    pub fn shared(shape: Arc<dyn FlowShape>) -> Self {
        Self {
            shape,
            margin: 0.0,
            offset: Vec2::ZERO,
        }
    }

    /// The exclusion with text standing `margin` off the shape.
    pub fn margin(mut self, margin: f64) -> Self {
        self.margin = margin;
        self
    }

    /// The exclusion moved by `offset`.
    pub fn offset(mut self, offset: Vec2) -> Self {
        self.offset = offset;
        self
    }
}

/// A rectangle with exclusions cut out of it.
///
/// Lines stack down from the top, the pen on a baseline `ascent` below
/// each band's top. Columns advance right to left from the right edge, the
/// pen on each band's central axis, which is what a glyph shaped for
/// vertical text centres itself on. A flow ends when a band would pass the
/// far edge (the bottom, or the left).
#[derive(Clone, Debug)]
pub struct Exclusions {
    pub bounds: Rect,
    pub axis: Axis,
    pub exclusions: Vec<Exclusion>,
    /// Intervals shorter than this much pen travel are dropped: the
    /// slivers left between shapes, too short to hold a word.
    pub minimum_interval: f32,
}

impl Exclusions {
    /// The default shortest interval kept.
    pub const MINIMUM_INTERVAL: f32 = 8.0;

    /// Lines across `bounds`, nothing cut out yet.
    pub fn new(bounds: Rect) -> Self {
        Self {
            bounds,
            axis: Axis::Lines,
            exclusions: Vec::new(),
            minimum_interval: Self::MINIMUM_INTERVAL,
        }
    }

    /// Columns down `bounds`, nothing cut out yet.
    pub fn columns(bounds: Rect) -> Self {
        Self {
            axis: Axis::Columns,
            ..Self::new(bounds)
        }
    }

    /// The flow with `exclusion` cut out too.
    pub fn exclude(mut self, exclusion: Exclusion) -> Self {
        self.exclusions.push(exclusion);
        self
    }

    /// The flow keeping only intervals at least `length` long.
    pub fn minimum_interval(mut self, length: f32) -> Self {
        self.minimum_interval = length;
        self
    }
}

impl Flow for Exclusions {
    fn band(&self, band: &Band) -> Option<Vec<Interval>> {
        let axis = self.axis;
        let depth = f64::from(band.depth);
        // 1. Where the band lies across the stack, and where its pen runs.
        let (across, pen_axis) = match axis {
            Axis::Columns => {
                let end = self.bounds.x1 - f64::from(band.start);
                let start = end - depth;
                if start < self.bounds.x0 - BAND_EPSILON {
                    return None;
                }
                (start..end, end - depth * 0.5)
            }
            Axis::Lines => {
                let start = self.bounds.y0 + f64::from(band.start);
                let end = start + depth;
                if end > self.bounds.y1 + BAND_EPSILON {
                    return None;
                }
                (start..end, start + f64::from(band.ascent))
            }
        };

        // 2. Take every nearby shape's stretches away from the whole band.
        let mut available = vec![axis.along_extent(self.bounds)];
        for exclusion in &self.exclusions {
            let offset = exclusion.offset.to_point();
            let (offset_along, offset_across) = (axis.along(offset), axis.across(offset));
            let margin = exclusion.margin.max(0.0);
            let reach = axis.across_extent(exclusion.shape.bounds());
            if reach.end + offset_across + margin <= across.start || reach.start + offset_across - margin >= across.end
            {
                continue;
            }
            let moved = across.start - offset_across..across.end - offset_across;
            for occupied in exclusion.shape.occupied(axis, moved, margin) {
                subtract(
                    &mut available,
                    occupied.start + offset_along..occupied.end + offset_along,
                );
            }
            if available.is_empty() {
                break;
            }
        }

        // 3. What is left, long enough to hold something, is the band's
        //    intervals.
        let intervals = available
            .into_iter()
            .filter(|span| span.end - span.start >= f64::from(self.minimum_interval))
            .map(|span| {
                let length = (span.end - span.start) as f32;
                match axis {
                    Axis::Columns => Interval::column(Point::new(pen_axis, span.start), length),
                    Axis::Lines => Interval::line(Point::new(span.start, pen_axis), length),
                }
            })
            .collect();
        Some(intervals)
    }
}

/// `excluded` taken out of every sorted, disjoint span of `available`.
fn subtract(available: &mut Vec<Range<f64>>, excluded: Range<f64>) {
    let mut remaining = Vec::with_capacity(available.len() + 1);
    for span in available.drain(..) {
        if excluded.end <= span.start || excluded.start >= span.end {
            remaining.push(span);
            continue;
        }
        if excluded.start > span.start {
            remaining.push(span.start..excluded.start);
        }
        if excluded.end < span.end {
            remaining.push(excluded.end..span.end);
        }
    }
    *available = remaining;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_subtraction_splits_trims_or_removes_a_span() {
        let mut spans = vec![0.0..100.0];
        subtract(&mut spans, 40.0..60.0);
        assert_eq!(spans, [0.0..40.0, 60.0..100.0]);
        subtract(&mut spans, -10.0..10.0);
        assert_eq!(spans, [10.0..40.0, 60.0..100.0]);
        subtract(&mut spans, 30.0..200.0);
        assert_eq!(spans, [10.0..30.0]);
    }
}
