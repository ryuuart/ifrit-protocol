//! Where a pen lands on a contour interval: a phase walks a run round a
//! closed contour, a contour closed only in geometry wraps when told to,
//! and a negative scale walks the contour backwards.

use std::f64::consts::PI;
use std::sync::Arc;

use sigil_picture::kurbo::{Arc as Sweep, Circle, Point, Shape, Vec2};

use crate::flow::{Contour, Interval};

/// A closed circle about the origin as one contour interval, and its
/// length.
fn circle_interval(radius: f64) -> (Interval, f32) {
    let contour = Contour::of(&Circle::new((0.0, 0.0), radius).to_path(1e-3)).remove(0);
    let length = contour.length();
    (Interval::along(Arc::new(contour)), length)
}

fn distance(from: Point, to: Point) -> f64 {
    (to - from).hypot()
}

#[test]
fn a_phase_walks_the_run_round_a_closed_contour_without_a_new_layout() {
    // The marquee: one layout, and a phase that places every glyph again.
    // Crossing the seam must not fall off: the run walks through the end
    // and out of the start.
    let (interval, length) = circle_interval(150.0);
    let at_zero = interval.place_within(0.0, 0.0, None).unwrap().point;
    let near_seam = interval.place_within(0.0, length * 0.98, None).unwrap().point;
    let past_seam = interval.place_within(0.0, length * 1.02, None).unwrap().point;
    // Every one of them is on the circle,
    for point in [at_zero, near_seam, past_seam] {
        assert!((point.to_vec2().hypot() - 150.0).abs() <= 0.5, "{point:?}");
    }
    // and a phase past the seam is a short step from the phase before it,
    // not a jump back to the start.
    assert!(distance(near_seam, past_seam) < f64::from(length) * 0.1);
    assert!(distance(at_zero, near_seam) > 1.0);
}

#[test]
fn a_geometrically_closed_contour_wraps_when_it_says_so() {
    // An arc a tenth of a degree short of a full turn is a common spelling
    // of a ring and is not closed. It clamps unless told to wrap.
    let sweep = Sweep::new((0.0, 0.0), (100.0, 100.0), 0.0, 359.9_f64.to_radians(), 0.0);
    let contours = Contour::of(&sweep.to_path(1e-3));
    assert_eq!(contours.len(), 1);
    let contour = Arc::new(contours.into_iter().next().unwrap());
    assert!(!contour.closed());

    let clamping = Interval::along(contour.clone());
    let wrapping = match clamping.clone() {
        Interval::Curved {
            contour,
            start,
            scale,
            length,
            ..
        } => Interval::Curved {
            contour,
            start,
            wrap: true,
            scale,
            length,
        },
        straight => straight,
    };
    assert_eq!(
        clamping.place_within(-40.0, 0.0, None),
        None,
        "a pen before the start reports that it was held"
    );
    let clamped = clamping.place(-40.0, 0.0, None).point;
    let wrapped = wrapping.place_within(-40.0, 0.0, None).unwrap().point;
    assert!(distance(clamped, wrapped) > 10.0);
    assert!((wrapped.to_vec2().hypot() - 100.0).abs() <= 1.0);
}

#[test]
fn a_negative_advance_scale_walks_the_contour_backwards() {
    // How a run reads right way up along the lower half of a ring: the
    // whole run turns round once, rather than each letter turning over.
    let (forward, length) = circle_interval(120.0);
    let Interval::Curved { contour, .. } = &forward else {
        unreachable!("a circle interval is curved");
    };
    let backward = Interval::Curved {
        contour: contour.clone(),
        start: 100.0,
        wrap: false,
        scale: -1.0,
        length,
    };

    let ahead = forward.place(100.0, 0.0, None);
    let behind = backward.place(0.0, 0.0, None);
    // The same point on the contour,
    assert!(distance(ahead.point, behind.point) <= 0.01);
    // faced the other way.
    assert!((behind.tangent + ahead.tangent).hypot() <= 1e-4);
    // And the pen still travels forward through the text: a later pen
    // sits further back along the contour.
    let later = backward.place(30.0, 0.0, None).point;
    let earlier = forward.place(70.0, 0.0, None).point;
    assert!(distance(later, earlier) <= 0.01);
}

#[test]
fn a_snapped_tangent_leaves_the_point_exact() {
    let (interval, _) = circle_interval(100.0);
    let exact = interval.place(37.0, 0.0, None);
    let snapped = interval.place(37.0, 0.0, std::num::NonZeroU32::new(8));
    assert_eq!(snapped.point, exact.point);
    let step = (snapped.tangent.y.atan2(snapped.tangent.x) / (PI / 4.0)).round() * (PI / 4.0);
    assert!((snapped.tangent - Vec2::new(step.cos(), step.sin())).hypot() < 1e-6);
}
