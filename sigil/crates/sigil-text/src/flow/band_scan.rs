//! The stretches of one band a set of polygons occupies.
//!
//! Every outline a flow stands off ends here, flattened to polygons. The
//! answer is read in the axis's own coordinates, so lines and columns
//! share it.

use std::ops::Range;

use sigil_picture::kurbo::Point;
use sigil_picture::peniko::Fill;

use crate::flow::Axis;

/// The slack a band scan works to: a hundredth of a unit, finer than any
/// standoff a reader can see and coarse enough that a scanline never lands
/// exactly on a vertex.
pub(crate) const BAND_EPSILON: f64 = 0.01;

/// The along-stretches `polygons` occupy within the band `band`, measured
/// across, each polygon closed from its last point to its first. Unmerged.
///
/// 1. Three scanlines (just inside each edge of the band, and its middle)
///    are filled under `fill`, so holes and concave gaps stay open.
/// 2. Every edge adds the stretch it travels within the band, which
///    catches what falls between the scanlines, such as the tip of a star.
pub(crate) fn band_occupancy(polygons: &[Vec<Point>], fill: Fill, axis: Axis, band: Range<f64>) -> Vec<Range<f64>> {
    let mut occupied = Vec::new();
    let edges = || {
        polygons.iter().flat_map(|polygon| {
            let following = polygon.iter().cycle().skip(1);
            polygon.iter().zip(following).map(|(from, to)| (*from, *to))
        })
    };

    let scanlines = [
        band.start + BAND_EPSILON,
        (band.start + band.end) * 0.5,
        band.end - BAND_EPSILON,
    ];
    let mut crossings: Vec<(f64, i32)> = Vec::new();
    for scanline in scanlines {
        crossings.clear();
        for (from, to) in edges() {
            let (from_across, to_across) = (axis.across(from), axis.across(to));
            if from_across == to_across {
                continue;
            }
            // Half-open, lower end in and upper end out, so a vertex two
            // edges share is counted once.
            let rising = to_across > from_across;
            let (low, high) = if rising {
                (from_across, to_across)
            } else {
                (to_across, from_across)
            };
            if scanline < low || scanline >= high {
                continue;
            }
            let fraction = (scanline - from_across) / (to_across - from_across);
            let along = axis.along(from) + fraction * (axis.along(to) - axis.along(from));
            crossings.push((along, if rising { 1 } else { -1 }));
        }
        crossings.sort_by(|left, right| left.0.total_cmp(&right.0).then(left.1.cmp(&right.1)));
        let mut winding = 0;
        let mut parity = false;
        let mut opened: Option<f64> = None;
        for &(along, turn) in &crossings {
            winding += turn;
            parity = !parity;
            let now_inside = match fill {
                Fill::EvenOdd => parity,
                Fill::NonZero => winding != 0,
            };
            match (opened, now_inside) {
                (None, true) => opened = Some(along),
                (Some(start), false) => {
                    occupied.push(start..along);
                    opened = None;
                }
                _ => {}
            }
        }
    }

    for (from, to) in edges() {
        let (from_across, to_across) = (axis.across(from), axis.across(to));
        if from_across.max(to_across) <= band.start || from_across.min(to_across) >= band.end {
            continue;
        }
        let (mut start_fraction, mut end_fraction) = (0.0, 1.0);
        if from_across != to_across {
            let near = (band.start - from_across) / (to_across - from_across);
            let far = (band.end - from_across) / (to_across - from_across);
            start_fraction = near.min(far).clamp(0.0, 1.0);
            end_fraction = near.max(far).clamp(0.0, 1.0);
        }
        let from_along = axis.along(from);
        let travel = axis.along(to) - from_along;
        let start = from_along + start_fraction * travel;
        let end = from_along + end_fraction * travel;
        occupied.push(start.min(end)..start.max(end));
    }
    occupied
}

/// `spans` sorted, every pair that touches or overlaps made one.
pub(crate) fn merge(mut spans: Vec<Range<f64>>) -> Vec<Range<f64>> {
    spans.sort_by(|left, right| left.start.total_cmp(&right.start).then(left.end.total_cmp(&right.end)));
    let mut merged: Vec<Range<f64>> = Vec::with_capacity(spans.len());
    for span in spans {
        match merged.last_mut() {
            Some(last) if span.start <= last.end => last.end = last.end.max(span.end),
            _ => merged.push(span),
        }
    }
    merged
}

#[cfg(test)]
mod tests {
    use super::*;

    fn square_with_hole() -> Vec<Vec<Point>> {
        let square = |from: f64, to: f64| {
            vec![
                Point::new(from, from),
                Point::new(to, from),
                Point::new(to, to),
                Point::new(from, to),
            ]
        };
        // Both wound the same way: a hole under even-odd, filled under
        // non-zero.
        vec![square(0.0, 100.0), square(20.0, 80.0)]
    }

    #[test]
    fn the_fill_rule_decides_whether_a_hole_stays_open() {
        let polygons = square_with_hole();
        let even_odd = merge(band_occupancy(&polygons, Fill::EvenOdd, Axis::Lines, 40.0..60.0));
        assert_eq!(even_odd, [0.0..20.0, 80.0..100.0]);
        let non_zero = merge(band_occupancy(&polygons, Fill::NonZero, Axis::Lines, 40.0..60.0));
        assert_eq!(non_zero, [0.0..100.0]);
    }

    #[test]
    fn columns_read_the_same_polygons_turned() {
        let polygons = vec![vec![
            Point::new(10.0, 50.0),
            Point::new(30.0, 50.0),
            Point::new(30.0, 70.0),
            Point::new(10.0, 70.0),
        ]];
        let down = merge(band_occupancy(&polygons, Fill::NonZero, Axis::Columns, 15.0..25.0));
        assert_eq!(down, [50.0..70.0]);
        assert!(band_occupancy(&polygons, Fill::NonZero, Axis::Columns, 30.0..40.0).is_empty());
    }

    #[test]
    fn touching_spans_merge_and_apart_ones_do_not() {
        assert_eq!(merge(vec![5.0..8.0, 0.0..5.0, 9.0..10.0]), [0.0..8.0, 9.0..10.0]);
    }
}
