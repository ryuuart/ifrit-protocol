//! Which stretches of a band a shape occupies.
//!
//! A band is the strip a line of text stands in: everything between two
//! heights. Text flows round a shape by asking, band by band, where the
//! shape is, and filling what is left.

use sigil_picture::kurbo::{BezPath, Line, PathEl, Point, flatten};

/// A filled shape as straight edges, ready to be asked about bands.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Edges(Vec<Line>);

impl Edges {
    /// The edges of `path` filled by the non-zero rule, every sub-path
    /// closed, curves flattened to within `tolerance`.
    pub(crate) fn of(path: &BezPath, tolerance: f64) -> Self {
        let mut edges = Vec::new();
        let mut start = Point::ZERO;
        let mut last = Point::ZERO;
        flatten(path.elements().iter().copied(), tolerance, |element| match element {
            PathEl::MoveTo(point) => {
                if last != start {
                    edges.push(Line::new(last, start));
                }
                start = point;
                last = point;
            }
            PathEl::LineTo(point) => {
                edges.push(Line::new(last, point));
                last = point;
            }
            PathEl::ClosePath => {
                if last != start {
                    edges.push(Line::new(last, start));
                }
                last = start;
            }
            PathEl::QuadTo(..) | PathEl::CurveTo(..) => {}
        });
        if last != start {
            edges.push(Line::new(last, start));
        }
        Self(edges)
    }

    /// The stretches along x the shape occupies anywhere between `top` and
    /// `bottom`, left to right, none touching the next.
    ///
    /// A point of the shape inside the band lies below either an edge that
    /// crosses the band or the band's top where that is already inside the
    /// shape, so the edges' extents within the band and the stretches of
    /// the top that are inside cover all of it and nothing more.
    pub(crate) fn occupied(&self, top: f64, bottom: f64) -> Vec<(f64, f64)> {
        let mut spans = Vec::new();
        let mut crossings: Vec<(f64, i32)> = Vec::new();
        for edge in &self.0 {
            let (upper, lower) = if edge.p0.y <= edge.p1.y { (edge.p0, edge.p1) } else { (edge.p1, edge.p0) };
            // An edge that only touches the band from outside is not in it.
            if lower.y > top && upper.y < bottom {
                let at = |y: f64| {
                    if lower.y == upper.y {
                        upper.x
                    } else {
                        upper.x + (lower.x - upper.x) * (y - upper.y) / (lower.y - upper.y)
                    }
                };
                let (from, to) = if lower.y == upper.y {
                    (upper.x, lower.x)
                } else {
                    (at(upper.y.max(top)), at(lower.y.min(bottom)))
                };
                spans.push((from.min(to), from.max(to)));
            }
            // An edge crosses the top when its ends lie on either side of
            // it, the upper end counting as above when it sits exactly on.
            if upper.y <= top && lower.y > top {
                let x = upper.x + (lower.x - upper.x) * (top - upper.y) / (lower.y - upper.y);
                crossings.push((x, if edge.p0.y <= edge.p1.y { 1 } else { -1 }));
            }
        }
        crossings.sort_by(|left, right| left.0.total_cmp(&right.0));
        let mut winding = 0;
        let mut entered = 0.0;
        for (x, turn) in crossings {
            if winding == 0 {
                entered = x;
            }
            winding += turn;
            if winding == 0 {
                spans.push((entered, x));
            }
        }
        merge(spans)
    }
}

/// Overlapping and touching stretches joined, left to right.
pub(crate) fn merge(mut spans: Vec<(f64, f64)>) -> Vec<(f64, f64)> {
    spans.sort_by(|left, right| left.0.total_cmp(&right.0));
    let mut merged: Vec<(f64, f64)> = Vec::new();
    for (from, to) in spans {
        match merged.last_mut() {
            Some(last) if from <= last.1 => last.1 = last.1.max(to),
            _ => merged.push((from, to)),
        }
    }
    merged
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Rect, Shape};

    use super::*;

    #[test]
    fn a_band_meets_a_shape_where_any_of_it_lies_between_the_heights() {
        let square = Edges::of(&Rect::new(10.0, 10.0, 30.0, 30.0).to_path(0.1), 0.1);
        let table = [
            ((0.0, 5.0), vec![]),
            ((0.0, 12.0), vec![(10.0, 30.0)]),
            ((15.0, 20.0), vec![(10.0, 30.0)]),
            ((28.0, 40.0), vec![(10.0, 30.0)]),
            ((10.0, 20.0), vec![(10.0, 30.0)]),
            ((0.0, 10.0), vec![]),
            ((30.0, 40.0), vec![]),
        ];
        for ((top, bottom), occupied) in table {
            assert_eq!(square.occupied(top, bottom), occupied, "band {top} to {bottom}");
        }
    }

    #[test]
    fn a_band_through_a_round_shape_is_as_wide_as_its_widest_part_inside() {
        let disc = Edges::of(&Circle::new((50.0, 50.0), 20.0).to_path(0.01), 0.01);
        let near_top = disc.occupied(30.0, 34.0);
        let through = disc.occupied(48.0, 52.0);
        assert_eq!(near_top.len(), 1);
        // Four units below the top of a circle of radius twenty the chord
        // is twenty-four wide; through the middle it is the diameter.
        assert!((near_top[0].1 - near_top[0].0 - 24.0).abs() < 0.2, "{near_top:?}");
        assert!((through[0].1 - through[0].0 - 40.0).abs() < 0.1, "{through:?}");
    }

    #[test]
    fn a_hole_stays_open_and_two_shapes_side_by_side_stay_two() {
        let mut ring = Rect::new(0.0, 0.0, 100.0, 100.0).to_path(0.1);
        // The inner square is wound the other way, so it is a hole.
        ring.extend(BezPath::from_vec(vec![
            PathEl::MoveTo(Point::new(20.0, 20.0)),
            PathEl::LineTo(Point::new(20.0, 80.0)),
            PathEl::LineTo(Point::new(80.0, 80.0)),
            PathEl::LineTo(Point::new(80.0, 20.0)),
            PathEl::ClosePath,
        ]));
        let ring = Edges::of(&ring, 0.1);
        assert_eq!(ring.occupied(40.0, 60.0), [(0.0, 20.0), (80.0, 100.0)]);
        assert_eq!(ring.occupied(10.0, 30.0), [(0.0, 100.0)]);
    }
}
