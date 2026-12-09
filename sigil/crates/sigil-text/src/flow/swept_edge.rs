//! What a band holds of everything within a distance of one straight
//! edge.
//!
//! A disc rolled along an edge sweeps a capsule: the edge's two end discs
//! and the strip between them. The points within a margin of a filled
//! polygon are the polygon itself and the capsules of all its edges, so
//! a polygon's standoff in a band is its own occupancy there joined with
//! each capsule's. A capsule is convex, so its part in a band is one
//! stretch, and its two ends are found exactly.

use std::ops::Range;

use sigil_picture::kurbo::Point;

use crate::flow::Axis;

/// The along-stretch of the band `band` (measured across) within `margin`
/// of the edge from `from` to `to`, or `None` when the capsule does not
/// reach the band.
pub(crate) fn swept_edge(from: Point, to: Point, margin: f64, axis: Axis, band: Range<f64>) -> Option<Range<f64>> {
    let (from_along, from_across) = (axis.along(from), axis.across(from));
    let (to_along, to_across) = (axis.along(to), axis.across(to));
    let end = farthest(from_along, from_across, to_along, to_across, margin, &band)?;
    let start = -farthest(-from_along, from_across, -to_along, to_across, margin, &band)?;
    Some(start..end)
}

/// The greatest `along` of any point within `margin` of the edge whose
/// across coordinate lies in `band`.
///
/// Write a point of the edge at parameter `t`. The disc there reaches
/// furthest along at the across coordinate inside the band nearest its
/// centre, by `sqrt(margin² - gap²)` for a centre `gap` from the band. So
/// the answer is the greatest over `t` of `along(t) + reach(t)`: a line
/// plus a concave curve, which is concave and greatest at one of a few
/// places.
fn farthest(
    from_along: f64,
    from_across: f64,
    to_along: f64,
    to_across: f64,
    margin: f64,
    band: &Range<f64>,
) -> Option<f64> {
    let along_travel = to_along - from_along;
    let across_travel = to_across - from_across;
    let value = |parameter: f64| {
        let across = from_across + across_travel * parameter;
        let gap = (band.start - across).max(across - band.end).max(0.0);
        (gap <= margin).then(|| from_along + along_travel * parameter + (margin * margin - gap * gap).max(0.0).sqrt())
    };

    // 1. The candidates: the edge's ends, where its centre crosses each
    //    band edge and each band edge moved out by the margin (where the
    //    curve's pieces join and where the disc stops reaching).
    let mut parameters = vec![0.0, 1.0];
    if across_travel != 0.0 {
        let at = |across: f64| ((across - from_across) / across_travel).clamp(0.0, 1.0);
        parameters.extend([
            at(band.start - margin),
            at(band.start),
            at(band.end),
            at(band.end + margin),
        ]);
        // 2. Where the curve turns flat outside the band: the disc's
        //    boundary meets the band edge where its tangent runs along the
        //    edge, `margin` times the edge's along share of its length
        //    beyond the band edge, on the side the edge heads along.
        let beyond = margin * along_travel.abs() / along_travel.hypot(across_travel);
        if along_travel * across_travel > 0.0 {
            parameters.push(at(band.end + beyond));
        } else if along_travel * across_travel < 0.0 {
            parameters.push(at(band.start - beyond));
        }
    }
    parameters.into_iter().filter_map(value).reduce(f64::max)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn close(given: Option<Range<f64>>, wanted: Range<f64>) -> bool {
        given.is_some_and(|given| (given.start - wanted.start).abs() < 1e-9 && (given.end - wanted.end).abs() < 1e-9)
    }

    #[test]
    fn an_edge_crossing_the_band_stands_off_by_the_margin_on_both_sides() {
        let upright = swept_edge(
            Point::new(50.0, 0.0),
            Point::new(50.0, 100.0),
            10.0,
            Axis::Lines,
            40.0..60.0,
        );
        assert!(close(upright.clone(), 40.0..60.0), "{upright:?}");
    }

    #[test]
    fn a_diagonal_edge_stands_off_by_the_margin_square_to_it() {
        // The edge x + y = 100. A point a margin m square to it moves
        // m·√2 along a horizontal band.
        let margin = 10.0;
        let given = swept_edge(
            Point::new(100.0, 0.0),
            Point::new(0.0, 100.0),
            margin,
            Axis::Lines,
            50.0..50.0,
        )
        .unwrap();
        let wanted = 50.0 - margin * 2f64.sqrt()..50.0 + margin * 2f64.sqrt();
        assert!(close(Some(given.clone()), wanted), "{given:?}");
    }

    #[test]
    fn an_end_disc_reaches_a_band_above_by_its_chord_and_no_further() {
        // A level edge 6 below the band, margin 10: its end discs reach
        // the band by eight on either side.
        let level = swept_edge(
            Point::new(0.0, 16.0),
            Point::new(30.0, 16.0),
            10.0,
            Axis::Lines,
            0.0..10.0,
        );
        assert!(close(level, -8.0..38.0));
        assert!(
            swept_edge(
                Point::new(0.0, 25.0),
                Point::new(30.0, 25.0),
                10.0,
                Axis::Lines,
                0.0..10.0
            )
            .is_none()
        );
    }

    #[test]
    fn a_tilted_edge_below_the_band_reaches_furthest_where_its_disc_touches_tangent() {
        // The edge from (0, 20) to (100, 120) under the band ending at 0,
        // margin 30: the furthest point is where a disc's top meets the
        // band edge, found by a fine sweep of discs along the edge.
        let (from, to, margin) = (Point::new(0.0, 20.0), Point::new(100.0, 120.0), 30.0);
        let swept = (0..=100_000)
            .filter_map(|step| {
                let centre = from.lerp(to, f64::from(step) / 100_000.0);
                let gap = (centre.y - 0.0).max(0.0);
                (gap <= margin).then(|| centre.x + (margin * margin - gap * gap).sqrt())
            })
            .fold(f64::MIN, f64::max);
        let given = swept_edge(from, to, margin, Axis::Lines, -10.0..0.0).unwrap();
        assert!((given.end - swept).abs() < 1e-6, "{given:?} against {swept}");
        // The near end reaches back by the chord of its disc at the band edge.
        assert!(
            (given.start + (margin * margin - 20.0 * 20.0).sqrt()).abs() < 1e-9,
            "{given:?}"
        );
    }
}
