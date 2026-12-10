//! The ready-made flows: a rectangle's bands, a rectangle with shapes cut
//! out of it in lines and in columns, outlines with fill rules and holes,
//! and shapes that move.

use std::f64::consts::PI;
use std::sync::Arc;

use sigil_picture::Image;
use sigil_picture::kurbo::{BezPath, Circle, Point, Rect, Shape, Vec2};
use sigil_picture::peniko::Fill;

use crate::flow::{Band, Coverage, Exclusion, Exclusions, Filled, Flow, Interval};

/// The bands of a passage of one pitch.
fn band(index: usize, pitch: f32, ascent: f32) -> Band {
    Band::uniform(index, pitch, ascent)
}

/// A straight interval's origin, direction and length.
fn straight(interval: &Interval) -> (Point, Vec2, f32) {
    match interval {
        Interval::Straight {
            origin,
            direction,
            length,
        } => (*origin, *direction, *length),
        Interval::Curved { .. } => panic!("a flow of rectangles hands out straight intervals"),
    }
}

/// Where a straight interval ends along x.
fn end_x(interval: &Interval) -> f64 {
    let (origin, _, length) = straight(interval);
    origin.x + f64::from(length)
}

/// The classic self-intersecting five-pointed star, every second vertex
/// of a pentagon.
fn pentagram(centre: Point, radius: f64) -> BezPath {
    let mut path = BezPath::new();
    for index in 0..5 {
        let angle = -PI / 2.0 + f64::from(index) * 4.0 * PI / 5.0;
        let point = centre + Vec2::new(radius * angle.cos(), radius * angle.sin());
        if index == 0 {
            path.move_to(point);
        } else {
            path.line_to(point);
        }
    }
    path.close_path();
    path
}

/// Two circles about one centre: a ring under the even-odd rule.
fn donut(centre: Point, outer: f64, inner: f64) -> BezPath {
    let mut path = Circle::new(centre, outer).to_path(1e-3);
    path.extend(Circle::new(centre, inner).to_path(1e-3));
    path
}

#[test]
fn a_block_hands_out_one_full_width_band_per_line_until_it_runs_out() {
    let flow = Rect::new(10.0, 20.0, 310.0, 120.0);
    let out = flow.band(&band(0, 20.0, 15.0)).unwrap();
    assert_eq!(out.len(), 1);
    let (origin, _, length) = straight(&out[0]);
    assert_eq!(origin, Point::new(10.0, 35.0), "top plus ascent");
    assert_eq!(length, 300.0);
    assert!(flow.band(&band(4, 20.0, 15.0)).is_some(), "the last fitting line");
    assert_eq!(flow.band(&band(5, 20.0, 15.0)), None);
}

#[test]
fn an_exclusion_splits_a_line_around_a_circle() {
    let flow =
        Exclusions::new(Rect::new(0.0, 0.0, 400.0, 200.0)).exclude(Exclusion::new(Circle::new((200.0, 100.0), 50.0)));
    // A band through the circle's centre: two intervals around x in
    // [150, 250].
    let out = flow.band(&band(4, 20.0, 15.0)).unwrap();
    assert_eq!(out.len(), 2);
    assert_eq!(straight(&out[0]).0.x, 0.0);
    assert!(straight(&out[0]).2 <= 150.0);
    assert!(straight(&out[1]).0.x >= 250.0 - 1.0);
    // A band wholly above the circle is the full width.
    let out = flow.band(&band(0, 20.0, 15.0)).unwrap();
    assert_eq!(out.len(), 1);
    assert_eq!(straight(&out[0]).2, 400.0);
}

#[test]
fn an_exclusion_rectangle_blocks_a_whole_band() {
    let flow =
        Exclusions::new(Rect::new(0.0, 0.0, 300.0, 100.0)).exclude(Exclusion::new(Rect::new(0.0, 30.0, 300.0, 50.0)));
    // The band [25, 50] overlaps it.
    assert_eq!(flow.band(&band(1, 25.0, 18.0)).unwrap(), []);
}

#[test]
fn a_path_exclusion_respects_its_fill_rule() {
    // A pentagram's centre is filled under non-zero and hollow under
    // even-odd; the band through the centre blocks or opens accordingly.
    let centre = Point::new(200.0, 150.0);
    let centre_intervals = |fill| {
        let flow = Exclusions::new(Rect::new(0.0, 0.0, 400.0, 300.0))
            .exclude(Exclusion::new(Filled::new(&pentagram(centre, 100.0), fill)));
        flow.band(&band(29, 5.0, 4.0)).unwrap()
    };

    let non_zero = centre_intervals(Fill::NonZero);
    // A solid star: the two stretches either side of it.
    assert_eq!(non_zero.len(), 2);
    assert!(end_x(&non_zero[0]) < centre.x - 55.0);
    assert!(straight(&non_zero[1]).0.x > centre.x + 55.0);

    let even_odd = centre_intervals(Fill::EvenOdd);
    // A hollow centre pentagon: a third interval opens inside the star.
    assert_eq!(even_odd.len(), 3);
    assert!(straight(&even_odd[1]).0.x > centre.x - 40.0);
    assert!(end_x(&even_odd[1]) < centre.x + 40.0);
}

#[test]
fn a_compound_path_keeps_its_hole_available() {
    let flow = Exclusions::new(Rect::new(0.0, 0.0, 400.0, 300.0)).exclude(Exclusion::new(Filled::new(
        &donut(Point::new(200.0, 150.0), 100.0, 50.0),
        Fill::EvenOdd,
    )));
    let out = flow.band(&band(14, 10.0, 8.0)).unwrap(); // the band [140, 150]
    assert_eq!(out.len(), 3);
    // The middle interval sits inside the hole.
    assert!(straight(&out[1]).0.x > 145.0);
    assert!(end_x(&out[1]) < 255.0);
    assert!(straight(&out[1]).2 > 60.0);
}

#[test]
fn a_path_exclusions_tip_between_scanlines_still_blocks() {
    // A wedge pointing left whose tip falls between the band's sample
    // scanlines: the extents of its edges still block the tip.
    let mut wedge = BezPath::new();
    wedge.move_to((100.0, 103.0));
    wedge.line_to((300.0, 96.0));
    wedge.line_to((300.0, 111.0));
    wedge.close_path();
    let flow =
        Exclusions::new(Rect::new(0.0, 0.0, 400.0, 300.0)).exclude(Exclusion::new(Filled::new(&wedge, Fill::NonZero)));
    let out = flow.band(&band(10, 10.0, 8.0)).unwrap(); // the band [100, 110]
    assert!(!out.is_empty());
    // Nothing may be placed across the tip.
    assert!(end_x(&out[0]) <= 100.0 + 0.5);
}

#[test]
fn a_path_exclusions_offset_moves_it_without_measuring_it_again() {
    let star = Arc::new(Filled::new(&pentagram(Point::new(200.0, 150.0), 100.0), Fill::NonZero));
    let mut flow = Exclusions::new(Rect::new(0.0, 0.0, 800.0, 300.0)).exclude(Exclusion::shared(star.clone()));
    let at_rest = flow.band(&band(29, 5.0, 4.0)).unwrap();
    flow.exclusions[0].offset = Vec2::new(300.0, 0.0);
    let moved = flow.band(&band(29, 5.0, 4.0)).unwrap();
    assert_eq!(at_rest.len(), moved.len());
    for (rest, there) in at_rest.iter().zip(&moved) {
        // An edge bordering the star shifts by exactly the offset; an
        // edge of the flow's rectangle stays.
        let (rest_start, there_start) = (straight(rest).0.x, straight(there).0.x);
        assert!(there_start == rest_start || (there_start - (rest_start + 300.0)).abs() < 0.01);
        let (rest_end, there_end) = (end_x(rest), end_x(there));
        assert!(there_end == rest_end || (there_end - (rest_end + 300.0)).abs() < 0.01);
    }
    // The flow and the test share the one shape: nothing was rebuilt.
    assert_eq!(Arc::strong_count(&star), 2);
}

/// The pen spans of one band in the pen's own direction: the one answer a
/// flow gives, whichever way its lines run.
fn pen_spans(flow: &Exclusions, index: usize, pitch: f32, ascent: f32, columns: bool) -> Vec<(f64, f64)> {
    flow.band(&band(index, pitch, ascent))
        .unwrap_or_default()
        .iter()
        .map(|interval| {
            let (origin, _, length) = straight(interval);
            let start = if columns { origin.y } else { origin.x };
            (start, start + f64::from(length))
        })
        .collect()
}

/// The same rectangle a quarter turn later. A line flow's bands count
/// down from the top and a column flow's count left from the right, so a
/// shape `a` from the top of one sits `a` from the right of the other, and
/// its along coordinate changes axis.
fn turned(rect: Rect, across_extent: f64) -> Rect {
    Rect::new(across_extent - rect.y1, rect.x0, across_extent - rect.y0, rect.x1)
}

#[test]
fn an_exclusion_cuts_a_column_exactly_as_it_cuts_a_line() {
    // A column is a line turned a quarter turn. Turn the flow and the
    // shape together and every band answers with the same pen spans.
    let (along, across, pitch, ascent) = (400.0, 200.0, 20.0, 15.0);
    let shape = Rect::new(150.0, 50.0, 250.0, 110.0);
    let lines = Exclusions::new(Rect::new(0.0, 0.0, along, across)).exclude(Exclusion::new(shape).margin(4.0));
    let columns = Exclusions::columns(Rect::new(0.0, 0.0, across, along))
        .exclude(Exclusion::new(turned(shape, across)).margin(4.0));

    let mut saw_a_split = false;
    for index in 0..12 {
        let line_spans = pen_spans(&lines, index, pitch, ascent, false);
        let column_spans = pen_spans(&columns, index, pitch, ascent, true);
        assert_eq!(line_spans, column_spans, "band {index}");
        saw_a_split |= line_spans.len() == 2;
    }
    assert!(saw_a_split, "the shape must have split some band in two");
}

#[test]
fn an_exclusion_shortens_the_column_it_crosses() {
    // A shape over the head of a column moves the pen down past it, and
    // the column beside it runs clean.
    let flow = Exclusions::columns(Rect::new(0.0, 0.0, 200.0, 300.0))
        .exclude(Exclusion::new(Rect::new(160.0, 0.0, 200.0, 120.0)));

    let out = flow.band(&band(0, 20.0, 0.0)).unwrap(); // the column x in [180, 200]
    assert_eq!(out.len(), 1);
    let (origin, direction, length) = straight(&out[0]);
    assert_eq!(origin.x, 190.0, "the column's central axis");
    assert_eq!(direction, Vec2::new(0.0, 1.0));
    assert_eq!(origin.y, 120.0, "the pen starts below the shape");
    assert_eq!(length, 180.0);

    let out = flow.band(&band(2, 20.0, 0.0)).unwrap(); // clear of the shape
    assert_eq!(out.len(), 1);
    assert_eq!(straight(&out[0]).0.y, 0.0);
    assert_eq!(straight(&out[0]).2, 300.0);

    // Columns run out at the left edge, as lines run out at the bottom.
    assert_eq!(flow.band(&band(10, 20.0, 0.0)), None);
}

#[test]
fn a_flow_shape_splits_a_column() {
    // The same flattening and fill rule read down a column: a donut in a
    // column's way leaves its head, its hole and its foot open.
    let flow = Exclusions::columns(Rect::new(0.0, 0.0, 300.0, 400.0)).exclude(Exclusion::new(Filled::new(
        &donut(Point::new(150.0, 200.0), 100.0, 50.0),
        Fill::EvenOdd,
    )));

    let out = flow.band(&band(7, 20.0, 0.0)).unwrap(); // the column x in [140, 160]
    assert_eq!(out.len(), 3);
    for interval in &out {
        let (origin, direction, _) = straight(interval);
        assert_eq!(origin.x, 150.0, "all three on one axis");
        assert_eq!(direction.y, 1.0);
    }
    let ends = |interval: &Interval| {
        let (origin, _, length) = straight(interval);
        (origin.y, origin.y + f64::from(length))
    };
    assert_eq!(ends(&out[0]).0, 0.0);
    assert!(straight(&out[0]).2 < 105.0, "the head stops above the ring");
    assert!(ends(&out[1]).0 > 145.0, "the middle one is the hole");
    assert!(ends(&out[1]).1 < 255.0);
    assert!(ends(&out[2]).0 > 295.0, "the foot resumes below the ring");
    assert!((ends(&out[2]).1 - 400.0).abs() < 1e-4);

    // A column clear of the donut runs the whole height.
    let out = flow.band(&band(0, 20.0, 0.0)).unwrap();
    assert_eq!(out.len(), 1);
    assert_eq!(straight(&out[0]).2, 400.0);
}

#[test]
fn an_exclusion_wider_than_the_frame_leaves_the_band_with_nothing() {
    // The band is handed out (the flow has not run out of room) and every
    // interval on it is gone, which is a different answer from no band.
    let flow = Exclusions::new(Rect::new(0.0, 0.0, 300.0, 200.0))
        .exclude(Exclusion::new(Rect::new(-500.0, 40.0, 800.0, 80.0)).margin(10.0));
    assert_eq!(flow.band(&band(2, 20.0, 15.0)).unwrap(), []); // the band [40, 60]
    // The band above it, past the margin, is whole.
    let out = flow.band(&band(0, 20.0, 15.0)).unwrap();
    assert_eq!(out.len(), 1);
    assert_eq!(straight(&out[0]).2, 300.0);
}

#[test]
fn an_images_alpha_is_read_the_columns_way_too() {
    // Ink over the top half of a picture standing in a 200-tall box, read
    // as columns: every column starts below it.
    let rgba = (0..20u32)
        .flat_map(|y| (0..20u32).map(move |_| y))
        .flat_map(|y| [0, 0, 0, if y < 10 { 255 } else { 0 }])
        .collect();
    let half = Image::from_rgba8(20, 20, rgba).unwrap();
    let columns = Exclusions::columns(Rect::new(0.0, 0.0, 200.0, 400.0)).exclude(Exclusion::new(Coverage::new(
        half,
        Rect::new(0.0, 0.0, 200.0, 200.0),
        0.5,
    )));

    let out = columns.band(&band(2, 20.0, 0.0)).unwrap();
    assert_eq!(out.len(), 1);
    let (origin, direction, length) = straight(&out[0]);
    assert_eq!(direction.y, 1.0);
    assert!((origin.y - 100.0).abs() <= 2.0, "the ink ends halfway down: {origin:?}");
    assert!((length - 300.0).abs() <= 2.0, "{length}");
}
