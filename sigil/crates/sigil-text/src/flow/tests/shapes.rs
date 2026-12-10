//! The shapes an exclusion cuts out: the margin as a disc and not a
//! square, an image's alpha with the threshold that decides what counts as
//! ink, and a shape that moves answered where it stands.

use sigil_picture::Image;
use sigil_picture::kurbo::{BezPath, Circle, Rect, Shape, Vec2};
use sigil_picture::peniko::Fill;

use crate::flow::{Band, Coverage, Exclusion, Exclusions, Filled, Flow, Interval, ellipse};

const SIDE: f64 = 400.0;

/// The half-plane x + y >= SIDE: one straight boundary at 45 degrees, so
/// the standoff a margin buys is a plain perpendicular distance.
fn diagonal_half_plane() -> Filled {
    let mut wedge = BezPath::new();
    wedge.move_to((SIDE, 0.0));
    wedge.line_to((SIDE, SIDE));
    wedge.line_to((0.0, SIDE));
    wedge.close_path();
    Filled::new(&wedge, Fill::NonZero)
}

fn origin_and_length(interval: &Interval) -> (f64, f64) {
    match interval {
        Interval::Straight { origin, length, .. } => (origin.x, f64::from(*length)),
        Interval::Curved { .. } => panic!("an exclusion flow hands out straight intervals"),
    }
}

/// Where the first free interval ends on band `index` of pitch `pitch`.
fn free_end_at(flow: &Exclusions, index: usize, pitch: f32) -> Option<f64> {
    let out = flow.band(&Band::uniform(index, pitch, pitch * 0.8))?;
    let (origin, length) = origin_and_length(out.first()?);
    Some(origin + length)
}

/// An image whose alpha ramps left to right across `width`, so the column
/// where a threshold cuts is a number the caller can work out.
fn alpha_ramp(width: u32, height: u32) -> Image {
    let rgba = (0..height)
        .flat_map(|_| 0..width)
        .flat_map(|x| {
            let alpha = (255.0 * f64::from(x) / f64::from(width.saturating_sub(1).max(1))).round() as u8;
            [0, 0, 0, alpha]
        })
        .collect();
    Image::from_rgba8(width, height, rgba).unwrap()
}

fn square(side: f64) -> Rect {
    Rect::new(0.0, 0.0, side, side)
}

#[test]
fn a_margin_on_a_diagonal_edge_is_the_distance_it_asks_for_and_not_its_diagonal() {
    let (margin, pitch, band) = (20.0, 4.0, 25); // the band [100, 104]
    let bare = Exclusions::new(square(SIDE)).exclude(Exclusion::new(diagonal_half_plane()));
    let stood = Exclusions::new(square(SIDE)).exclude(Exclusion::new(diagonal_half_plane()).margin(margin));
    let bare_end = free_end_at(&bare, band, pitch).unwrap();
    let stood_end = free_end_at(&stood, band, pitch).unwrap();

    // The band's own depth is what the bare answer already gives up, so
    // the standoff is what the margin took on top of it, measured square
    // to the edge: on a 45-degree edge, the distance along over root two.
    let standoff = (bare_end - stood_end) / 2f64.sqrt();
    assert!((standoff - margin).abs() <= 1.5, "the margin is a disc: {standoff}");
    assert!(
        standoff < margin * 2f64.sqrt() - 3.0,
        "a square would stand off margin times root two"
    );
}

#[test]
fn a_rectangles_corner_is_rounded_by_its_margin() {
    let margin = 30.0;
    let block = Rect::new(200.0, 100.0, 300.0, 200.0);
    let flow = Exclusions::new(square(SIDE)).exclude(Exclusion::new(block).margin(margin));

    // A band level with the rectangle: the whole margin stands beside it.
    let level = flow.band(&Band::uniform(30, 5.0, 4.0)).unwrap(); // the band [150, 155]
    assert!((origin_and_length(&level[0]).1 - (block.x0 - margin)).abs() <= 0.5);

    // A band most of the way up the margin above it: the disc has almost
    // run out, so far less than the margin stands beside the corner.
    let above = flow.band(&Band::uniform(15, 5.0, 4.0)).unwrap(); // the band [75, 80]
    let length = origin_and_length(&above[0]).1;
    assert!(length > block.x0 - margin && length < block.x0, "{length}");
}

#[test]
fn a_soft_alpha_edge_admits_words_up_to_the_threshold() {
    let ramp = alpha_ramp(100, 100);
    let free_end_at_threshold = |threshold| {
        let flow = Exclusions::new(Rect::new(0.0, 0.0, 200.0, 100.0)).exclude(Exclusion::new(Coverage::new(
            ramp.clone(),
            square(100.0),
            threshold,
        )));
        free_end_at(&flow, 10, 4.0).unwrap()
    };
    // The ramp is ink where its alpha passes the threshold, so the free
    // room ahead of it is that fraction of the picture's width.
    for (threshold, wanted) in [(0.25, 25.0), (0.5, 50.0), (0.75, 75.0)] {
        let given = free_end_at_threshold(threshold);
        assert!((given - wanted).abs() <= 3.0, "threshold {threshold}: {given}");
    }
}

#[test]
fn a_moving_shape_is_answered_where_it_stands_this_pass() {
    let mut flow = Exclusions::new(square(SIDE)).exclude(Exclusion::new(diagonal_half_plane()).margin(8.0));
    let at_rest = free_end_at(&flow, 25, 4.0).unwrap();
    // Rigid motion: the shape keeps everything it measured and the flow
    // asks it about a band moved back by the offset.
    flow.exclusions[0].offset = Vec2::new(40.0, 0.0);
    assert!((free_end_at(&flow, 25, 4.0).unwrap() - (at_rest + 40.0)).abs() <= 0.5);
    flow.exclusions[0].offset = Vec2::new(-30.0, 0.0);
    assert!((free_end_at(&flow, 25, 4.0).unwrap() - (at_rest - 30.0)).abs() <= 0.5);
}

#[test]
fn a_circles_margin_is_exact_however_large_the_circle_is() {
    // A circle answered off its outline, against the same circle answered
    // in closed form.
    let (frame, radius, margin) = (6000.0, 2400.0, 60.0);
    let centre = (frame * 0.5, frame * 0.5);
    let exact = Exclusions::new(square(frame)).exclude(Exclusion::new(Circle::new(centre, radius)).margin(margin));
    let drawn = Exclusions::new(square(frame))
        .exclude(Exclusion::new(Filled::new(&Circle::new(centre, radius).to_path(1e-3), Fill::NonZero)).margin(margin));
    for band in (40..110).step_by(10) {
        let wanted = free_end_at(&exact, band, 40.0).unwrap();
        let given = free_end_at(&drawn, band, 40.0).unwrap();
        assert!((given - wanted).abs() <= 2.0, "band {band}: {given} against {wanted}");
    }
}

#[test]
fn an_oval_grows_by_the_margin_on_both_of_its_axes() {
    // A disc's growth of an oval is not an oval: scaling the two axes
    // until the long one has grown by the margin grows the short one by
    // less. Both have to grow by exactly the margin.
    let margin = 25.0;
    let oval = Rect::new(100.0, 200.0, 500.0, 300.0);
    let flow =
        Exclusions::new(Rect::new(0.0, 0.0, 800.0, 600.0)).exclude(Exclusion::shared(ellipse(oval)).margin(margin));

    // The band through the oval's middle: the free room ahead of it is the
    // long axis grown by the whole margin.
    let middle = flow.band(&Band::uniform(50, 5.0, 4.0)).unwrap(); // the band [250, 255]
    assert!((origin_and_length(&middle[0]).1 - (oval.x0 - margin)).abs() <= 1.0);

    // The bands above it: occupied until the margin above the oval's top
    // has run out, and clear beyond it.
    let takes_from_the_band = |band_start: f64| {
        let out = flow
            .band(&Band::uniform((band_start / 2.0) as usize, 2.0, 1.0))
            .unwrap();
        let free: f64 = out.iter().map(|interval| origin_and_length(interval).1).sum();
        free < 800.0 - 1.0
    };
    assert!(takes_from_the_band(oval.y0 - margin + 4.0));
    assert!(!takes_from_the_band(oval.y0 - margin - 6.0));
}

#[test]
fn a_rectangles_flat_side_stands_off_by_exactly_the_margin() {
    let margin = 18.0;
    let block = Rect::new(240.0, 100.0, 320.0, 220.0);
    let flow = Exclusions::new(square(SIDE)).exclude(Exclusion::new(block).margin(margin));
    let out = flow.band(&Band::uniform(30, 5.0, 4.0)).unwrap(); // the band [150, 155]
    assert_eq!(out.len(), 2);
    assert_eq!(origin_and_length(&out[0]).1, block.x0 - margin);
    assert_eq!(origin_and_length(&out[1]).0, block.x1 + margin);
}
