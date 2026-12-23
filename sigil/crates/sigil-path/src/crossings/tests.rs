use std::f64::consts::{PI, SQRT_2, TAU};

use kurbo::{ParamCurve, PathEl, Shape};

use super::*;
use crate::testing::{Scatter, ellipse, near, square, svg};

fn trefoil() -> BezPath {
    let mut path = BezPath::new();
    for step in 0..240 {
        let turn = f64::from(step) * TAU / 240.0;
        let point = Point::new(
            100.0 * (turn.sin() + 2.0 * (2.0 * turn).sin()),
            100.0 * (turn.cos() - 2.0 * (2.0 * turn).cos()),
        );
        if step == 0 { path.move_to(point) } else { path.line_to(point) }
    }
    path.close_path();
    path
}

/// Whether the passes along `path` go over and under in turn, all the way round.
fn alternates(crossings: &[Crossing], path: usize) -> bool {
    let mut passes: Vec<(f64, bool)> = Vec::new();
    for crossing in crossings {
        for (pass, over) in [(&crossing.over, true), (&crossing.under, false)] {
            if pass.path == path {
                passes.push((pass.distance, over));
            }
        }
    }
    passes.sort_by(|one, other| one.0.total_cmp(&other.0));
    (0..passes.len()).all(|index| passes[index].1 != passes[(index + 1) % passes.len()].1)
}

#[test]
fn two_lines_cross_where_they_meet_and_the_first_goes_over() {
    let found = crossings(&[&svg("M0 0 L10 0"), &svg("M4 -3 L4 3")], 1.0).unwrap();
    let [crossing] = &found[..] else { panic!("{found:?}") };
    assert_eq!(crossing.point, Point::new(4.0, 0.0));
    assert_eq!((crossing.over.path, crossing.under.path), (0, 1));
    near(crossing.over.distance, 4.0, 1e-9);
    near(crossing.under.distance, 3.0, 1e-9);
    let patch = crossing.over.patch.bounding_box();
    near(patch.x0, 4.0 - 0.5 * MARGIN, 1e-9);
    near(patch.x1, 4.0 + 0.5 * MARGIN, 1e-9);
}

#[test]
fn a_shallow_crossing_takes_a_longer_patch() {
    let found = crossings(&[&svg("M-50 0 L50 0"), &svg("M-50 -50 L50 50")], 2.0).unwrap();
    near(found[0].over.patch.bounding_box().width(), 2.0 * (1.0 + SQRT_2) * MARGIN, 1e-9);
}

#[test]
fn a_trefoil_goes_over_and_under_itself_in_turn() {
    let knot = trefoil();
    let found = crossings(&[&knot], 20.0).unwrap();
    assert_eq!(found.len(), 3);
    assert!(alternates(&found, 0));
    for crossing in &found {
        for pass in [&crossing.over, &crossing.under] {
            let (point, _) = sigil_picture::sample(&knot, pass.distance).unwrap();
            near((point - crossing.point).hypot(), 0.0, 0.05);
        }
    }
}

#[test]
fn rings_link_wherever_they_start_and_whichever_way_they_run() {
    // The rings meet where one's own curves join, and where neither's do.
    for turn in [0.0, 0.3, PI / 2.0] {
        let ring = |x: f64, y: f64| {
            kurbo::Affine::translate((x, y)) * kurbo::Affine::rotate(turn) * ellipse(0.0, 0.0, 50.0)
        };
        let rings = [ring(0.0, 0.0), ring(50.0, 0.0).reverse_subpaths(), ring(25.0, 40.0)];
        let found = crossings(&rings.each_ref(), 6.0).unwrap();
        assert_eq!(found.len(), 6, "{turn}");
        for path in 0..3 {
            assert!(alternates(&found, path), "{turn} {path}");
        }
    }
}

#[test]
fn the_subpaths_of_one_path_are_strands_of_it() {
    let mut rings = ellipse(0.0, 0.0, 50.0);
    rings.extend(ellipse(60.0, 0.0, 50.0));
    let found = crossings(&[&rings], 6.0).unwrap();
    assert_eq!(found.len(), 2);
    for crossing in &found {
        for pass in [&crossing.over, &crossing.under] {
            let (point, _) = sigil_picture::sample(&rings, pass.distance).unwrap();
            near((point - crossing.point).hypot(), 0.0, 0.05);
        }
    }
}

#[test]
fn a_star_of_chords_that_meet_at_its_tips_crosses_only_between_them() {
    let tip = |index: i32| {
        let turn = f64::from(index) * TAU / 7.0;
        Point::new(100.0 * turn.cos(), 100.0 * turn.sin())
    };
    let chords: Vec<BezPath> = (0..7).map(|chord| kurbo::Line::new(tip(2 * chord), tip(2 * chord + 2)).to_path(0.0)).collect();
    let found = crossings(&chords.iter().collect::<Vec<_>>(), 5.0).unwrap();
    assert_eq!(found.len(), 7);
    let mut closed = BezPath::new();
    closed.move_to(tip(0));
    (1..7).for_each(|index| closed.line_to(tip(2 * index)));
    closed.close_path();
    let found = crossings(&[&closed], 5.0).unwrap();
    assert_eq!(found.len(), 7);
    assert!(alternates(&found, 0));
}

#[test]
fn a_crossing_at_a_corner_of_both_is_found_once() {
    let found = crossings(&[&svg("M-10 0 L0 0 L10 0"), &svg("M0 -10 L0 0 L0 10")], 1.0).unwrap();
    assert_eq!(found.len(), 1);
    assert_eq!(found[0].point, Point::ORIGIN);
    near(found[0].over.distance, 10.0, 1e-9);
}

#[test]
fn strands_that_touch_end_or_run_along_do_not_cross() {
    for (what, one, other) in [
        ("a corner touching", "M0 0 L10 0", "M0 5 L5 0 L10 5"),
        ("an end on the other", "M0 0 L10 0", "M5 0 L5 5"),
        ("ends together", "M0 0 L10 0", "M10 0 L20 5"),
        ("along each other", "M0 0 L10 0", "M2 0 L8 0"),
        ("apart", "M0 0 L10 0", "M0 1 L10 1"),
    ] {
        assert_eq!(crossings(&[&svg(one), &svg(other)], 1.0).unwrap(), [], "{what}");
    }
    let touching = [ellipse(0.0, 0.0, 50.0), ellipse(100.0, 0.0, 50.0)];
    assert_eq!(crossings(&touching.each_ref(), 1.0).unwrap(), []);
}

#[test]
fn strands_that_share_a_stretch_cross_once_if_they_part_on_the_other_side() {
    for (what, one, other, count) in [
        ("parts on the other side", "M0 0 L10 0", "M0 -5 L2 0 L8 0 L10 5", 1),
        ("run against each other", "M0 0 L10 0", "M10 5 L8 0 L2 0 L0 -5", 1),
        ("parts on the side it came from", "M0 0 L10 0", "M0 5 L2 0 L8 0 L10 5", 0),
        ("round a corner of both", "M0 0 L5 0 L5 5", "M0 -5 L2 0 L5 0 L5 3 L0 8", 1),
        ("ends on the stretch", "M0 0 L10 0", "M0 -5 L2 0 L8 0", 0),
        ("folds back on itself", "M0 0 L10 0 L0 0 L0 5", "M20 0 L20 5", 0),
        ("one shape twice", "M0 0 L10 0 L10 10 Z", "M10 10 L0 0 L10 0 Z", 0),
        ("one side of two squares", "M0 0 L10 0 L10 10 L0 10 Z", "M10 0 L20 0 L20 10 L10 10 Z", 0),
    ] {
        let found = crossings(&[&svg(one), &svg(other)], 1.0).unwrap();
        assert_eq!(found.len(), count, "{what}");
        for crossing in found {
            near(crossing.point.y, 0.0, if what.starts_with("round") { 5.0 } else { 1e-9 });
        }
    }
    // One circle, and the same one with its curves cut in other places.
    let circle = ellipse(0.0, 0.0, 50.0);
    let cut = BezPath::from_path_segments(circle.segments().flat_map(|curve| [curve.subsegment(0.0..0.3), curve.subsegment(0.3..1.0)]));
    assert_eq!(crossings(&[&circle, &cut], 1.0).unwrap(), []);
}

#[test]
fn a_strand_across_a_shared_side_crosses_both_and_they_do_not_cross() {
    let squares = [square(0.0, 0.0, 10.0), square(10.0, 0.0, 10.0)];
    for others in [vec!["M5 5 L15 5"], vec!["M5 0 L15 10", "M5 10 L15 0"], vec!["M5 5 L15 5", "M5 0 L15 10", "M5 10 L15 0"]] {
        let others: Vec<BezPath> = others.into_iter().map(svg).collect();
        let paths: Vec<&BezPath> = squares.iter().chain(&others).collect();
        let found = crossings(&paths, 1.0).unwrap();
        assert!(found.iter().all(|crossing| crossing.over.path.max(crossing.under.path) > 1), "{found:?}");
        assert_eq!(found.len(), others.len() * 2 + others.len() * (others.len() - 1) / 2);
    }
}

#[test]
fn three_strands_through_one_place_cross_in_pairs_and_go_in_turn() {
    // Every ring passes through both places where any two of them meet.
    let rings: Vec<BezPath> = [-30.0_f64, 0.0, 45.0].iter().map(|x| ellipse(*x, 0.0, x.hypot(40.0))).collect();
    let found = crossings(&rings.iter().collect::<Vec<_>>(), 2.0).unwrap();
    assert_eq!(found.len(), 6);
    for crossing in &found {
        near(crossing.point.x, 0.0, 0.05);
        near(crossing.point.y.abs(), 40.0, 0.05);
    }
    for path in 0..3 {
        assert!(alternates(&found, path), "{path}");
    }
}

/// A closed path of `count` lines or curves between scattered points.
fn tangle(scatter: &mut Scatter, count: usize, curved: bool, mut point: impl FnMut(&mut Scatter) -> Point) -> BezPath {
    let mut path = BezPath::new();
    path.move_to(point(scatter));
    for _ in 1..count {
        if curved { path.curve_to(point(scatter), point(scatter), point(scatter)) } else { path.line_to(point(scatter)) }
    }
    path.close_path();
    path
}

#[test]
fn closed_strands_cross_an_even_number_of_times_and_always_go_in_turn() {
    let mut scatter = Scatter(3);
    for round in 0..2000 {
        // On a grid so coarse that corners, sides and crossings coincide.
        let snapped = round % 2 == 0;
        let point = |scatter: &mut Scatter| {
            let place = Point::new(scatter.next(), scatter.next());
            if snapped { (place.to_vec2() / 20.0).round().to_point() } else { place }
        };
        let curved = round % 4 > 1;
        let paths = [6, 5, 4].map(|count| tangle(&mut scatter, count, curved, point));
        let found = crossings(&paths.each_ref(), 0.01).unwrap();
        for (one, other) in [(0, 1), (0, 2), (1, 2)] {
            let count = found.iter().filter(|crossing| {
                let (over, under) = (crossing.over.path, crossing.under.path);
                (over.min(under), over.max(under)) == (one, other)
            });
            assert_eq!(count.count() % 2, 0, "round {round}, paths {one} and {other}");
        }
        for path in 0..3 {
            assert!(alternates(&found, path), "round {round}, path {path}");
        }
    }
}

#[test]
fn a_patch_stops_half_way_to_the_next_crossing() {
    let rail = svg("M0 0 L100 0");
    let found = crossings(&[&rail, &svg("M40 -9 L40 9"), &svg("M44 -9 L44 9")], 30.0).unwrap();
    let ends = |pass: &Pass| (pass.patch.bounding_box().x0, pass.patch.bounding_box().x1);
    assert_eq!((found[0].over.path, found[1].under.path), (0, 0));
    near(ends(&found[0].over).1, 42.0, 1e-9);
    near(ends(&found[1].under).0, 42.0, 1e-9);
}

#[test]
fn a_patch_runs_past_the_start_of_a_closed_strand() {
    let square = svg("M0 0 L10 0 L10 10 L0 10 Z");
    let found = crossings(&[&square, &svg("M1 -5 L1 5")], 4.0).unwrap();
    let patch = &found[0].over.patch;
    assert_eq!(sigil_picture::subpaths(patch).len(), 1);
    near(sigil_picture::length(patch), 4.0 * MARGIN, 1e-6);
    near(patch.bounding_box().y1, 2.0 * MARGIN - 1.0, 1e-6);
}

#[test]
fn a_curve_stays_a_curve_in_its_patch() {
    let found = crossings(&[&ellipse(0.0, 0.0, 50.0), &svg("M0 -80 L0 80")], 10.0).unwrap();
    assert_eq!(found.len(), 2);
    let crossing = &found[0];
    let ring = if crossing.over.path == 0 { &crossing.over } else { &crossing.under };
    assert!(ring.patch.elements().iter().any(|element| matches!(element, PathEl::CurveTo(..))));
    assert!(ring.patch.elements().iter().all(|element| !matches!(element, PathEl::LineTo(_))));
}

#[test]
fn nothing_crosses_nothing_and_a_width_that_cannot_serve_is_refused() {
    assert_eq!(crossings(&[], 1.0).unwrap(), []);
    assert_eq!(crossings(&[&BezPath::new(), &svg("M3 3"), &svg("M3 3 Z")], 1.0).unwrap(), []);
    for width in [0.0, -1.0, f64::NAN, f64::INFINITY] {
        assert!(crossings(&[], width).unwrap_err().message().contains("'width'"));
    }
    let mut endless = BezPath::new();
    endless.move_to((0.0, 0.0));
    endless.line_to((f64::INFINITY, 0.0));
    assert!(crossings(&[&endless], 1.0).is_err());
}

#[test]
fn something_far_larger_beside_two_circles_does_not_move_where_they_cross() {
    let (one, other) = (ellipse(0.0, 0.0, 5.0), ellipse(6.0, 0.0, 5.0));
    for length in [1e2, 1e4, 1e6] {
        let line = svg(&format!("M0 100 L{length} 100"));
        for crossing in crossings(&[&one, &other, &line], 1.0).unwrap() {
            near(crossing.point.x, 3.0, 2e-3);
            near(crossing.point.y.abs(), 4.0, 2e-3);
        }
    }
}

#[test]
fn two_small_squares_cross_whatever_lies_beside_them() {
    let (one, other) = (square(0.0, 0.0, 1.0), square(0.5, 0.5, 1.0));
    for length in [10.0, 1e5, 1e10] {
        let line = svg(&format!("M0 -3 L{length} -3"));
        assert_eq!(crossings(&[&one, &other, &line], 0.1).unwrap().len(), 2, "{length}");
    }
}
