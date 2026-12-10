//! A shape text stands off, and the two answered in closed form: a
//! rectangle and a circle.
//!
//! A shape is asked one question: which stretches of a band it occupies,
//! along the flow's axis, when grown by a margin. The margin is a disc,
//! never a square: it asks for every point within that distance of the
//! shape, so a diagonal edge stands text off by exactly the margin and a
//! corner comes out round. Every shape owes that meaning, because a
//! caller asking two shapes for the same standoff is asking one question.

use std::fmt;
use std::ops::Range;

use sigil_picture::kurbo::{Circle, Rect};

use crate::flow::Axis;

/// A shape text stands off.
///
/// The same question is put to a rectangle, a photograph's alpha and
/// whatever a caller writes, so a new kind of shape is a new
/// implementation. A shape answers in its own space; an exclusion's
/// offset moves the band and the answer, never the shape.
pub trait FlowShape: fmt::Debug + Send + Sync {
    /// The along-stretches of the band `band`, measured across, that the
    /// shape grown by `margin` occupies. `margin` is never negative. The
    /// stretches need not be sorted or apart; the flow merges them.
    fn occupied(&self, axis: Axis, band: Range<f64>, margin: f64) -> Vec<Range<f64>>;

    /// The shape's own extent, margin excluded.
    fn bounds(&self) -> Rect;
}

/// How far along a disc of radius `margin` reaches at a band
/// `distance_across` from the shape: the whole radius where the band
/// overlaps the shape across, the rest of the chord beyond it, and `None`
/// where the disc does not reach the band.
fn disc_reach(margin: f64, distance_across: f64) -> Option<f64> {
    if margin <= 0.0 {
        Some(0.0)
    } else if distance_across <= 0.0 {
        Some(margin)
    } else if distance_across >= margin {
        None
    } else {
        Some((margin * margin - distance_across * distance_across).sqrt())
    }
}

/// How far the band `band` stands from the across range `near..far`, zero
/// where they overlap.
fn across_gap(band: &Range<f64>, near: f64, far: f64) -> f64 {
    if band.end < near {
        near - band.end
    } else if band.start > far {
        band.start - far
    } else {
        0.0
    }
}

/// An axis-aligned rectangle, its margin rounding the corners.
impl FlowShape for Rect {
    fn occupied(&self, axis: Axis, band: Range<f64>, margin: f64) -> Vec<Range<f64>> {
        let across = axis.across_extent(*self);
        let along = axis.along_extent(*self);
        if margin <= 0.0 && (band.end <= across.start || band.start >= across.end) {
            return Vec::new();
        }
        match disc_reach(margin, across_gap(&band, across.start, across.end)) {
            Some(reach) => vec![along.start - reach..along.end + reach],
            None => Vec::new(),
        }
    }

    fn bounds(&self) -> Rect {
        *self
    }
}

/// A circle, answered with one square root a band: grown by a disc, a
/// circle is a circle with the margin added to its radius.
impl FlowShape for Circle {
    fn occupied(&self, axis: Axis, band: Range<f64>, margin: f64) -> Vec<Range<f64>> {
        let radius = self.radius + margin;
        let centre_along = axis.along(self.center);
        let centre_across = axis.across(self.center);
        // The widest chord within the band: through the centre when the
        // band holds it, else at the band edge nearest it.
        let distance = across_gap(&band, centre_across, centre_across);
        if distance >= radius {
            return Vec::new();
        }
        let half_chord = (radius * radius - distance * distance).sqrt();
        vec![centre_along - half_chord..centre_along + half_chord]
    }

    fn bounds(&self) -> Rect {
        Rect::from_center_size(self.center, (self.radius * 2.0, self.radius * 2.0))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_rectangle_touched_by_a_band_edge_without_a_margin_is_not_in_it() {
        let block = Rect::new(10.0, 10.0, 30.0, 30.0);
        let table = [
            (0.0..5.0, vec![]),
            (0.0..12.0, vec![10.0..30.0]),
            (28.0..40.0, vec![10.0..30.0]),
            (0.0..10.0, vec![]),
            (30.0..40.0, vec![]),
        ];
        for (band, occupied) in table {
            assert_eq!(
                block.occupied(Axis::Lines, band.clone(), 0.0),
                occupied,
                "band {band:?}"
            );
        }
    }

    #[test]
    fn a_circle_band_off_its_centre_is_its_chord_at_the_nearer_edge() {
        let disc = Circle::new((50.0, 50.0), 20.0);
        // Four units below the top the chord is twenty-four wide.
        assert_eq!(disc.occupied(Axis::Lines, 30.0..34.0, 0.0), [38.0..62.0]);
        assert_eq!(disc.occupied(Axis::Lines, 40.0..60.0, 5.0), [25.0..75.0]);
        assert!(disc.occupied(Axis::Lines, 0.0..29.0, 0.0).is_empty());
    }
}
