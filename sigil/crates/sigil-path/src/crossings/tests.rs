use std::f64::consts::{PI, TAU};

use kurbo::{ParamCurve, ParamCurveNearest, PathEl, Shape};

use super::*;
use crate::testing::{Scatter, ellipse, near, square, svg};

/// The crossings of strands that go over and under in turn.
fn in_turn(paths: &[&BezPath], width: f64) -> Result<Vec<Crossing>> {
    crossings(paths, &[width], |crossing| crossing.first_over)
}

/// The pass that goes over, and the one that goes under.
fn passes(crossing: &Crossing) -> (&Pass, &Pass) {
    let [first, second] = &crossing.passes;
    if crossing.first_over { (first, second) } else { (second, first) }
}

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
        for (pass, over) in crossing.passes.iter().zip([crossing.first_over, !crossing.first_over]) {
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
    let found = in_turn(&[&svg("M0 0 L10 0"), &svg("M4 -3 L4 3")], 1.0).unwrap();
    let [crossing] = &found[..] else { panic!("{found:?}") };
    assert_eq!(crossing.point, Point::new(4.0, 0.0));
    let [first, second] = &crossing.passes;
    assert_eq!((first.path, second.path, crossing.first_over), (0, 1, true));
    near(first.distance, 4.0, 1e-9);
    near(second.distance, 3.0, 1e-9);
    near(first.share, 0.4, 1e-9);
    near(second.share, 0.5, 1e-9);
}

#[test]
fn a_trefoil_goes_over_and_under_itself_in_turn() {
    let knot = trefoil();
    let found = in_turn(&[&knot], 20.0).unwrap();
    assert_eq!(found.len(), 3);
    assert!(alternates(&found, 0));
    for crossing in &found {
        for pass in &crossing.passes {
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
        let found = in_turn(&rings.each_ref(), 6.0).unwrap();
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
    let found = in_turn(&[&rings], 6.0).unwrap();
    assert_eq!(found.len(), 2);
    for crossing in &found {
        for pass in &crossing.passes {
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
    let found = in_turn(&chords.iter().collect::<Vec<_>>(), 5.0).unwrap();
    assert_eq!(found.len(), 7);
    let mut closed = BezPath::new();
    closed.move_to(tip(0));
    (1..7).for_each(|index| closed.line_to(tip(2 * index)));
    closed.close_path();
    let found = in_turn(&[&closed], 5.0).unwrap();
    assert_eq!(found.len(), 7);
    assert!(alternates(&found, 0));
}

#[test]
fn a_crossing_at_a_corner_of_both_is_found_once() {
    let found = in_turn(&[&svg("M-10 0 L0 0 L10 0"), &svg("M0 -10 L0 0 L0 10")], 1.0).unwrap();
    assert_eq!(found.len(), 1);
    assert_eq!(found[0].point, Point::ORIGIN);
    near(found[0].passes[0].distance, 10.0, 1e-9);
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
        assert_eq!(in_turn(&[&svg(one), &svg(other)], 1.0).unwrap(), [], "{what}");
    }
    let touching = [ellipse(0.0, 0.0, 50.0), ellipse(100.0, 0.0, 50.0)];
    assert_eq!(in_turn(&touching.each_ref(), 1.0).unwrap(), []);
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
        let found = in_turn(&[&svg(one), &svg(other)], 1.0).unwrap();
        assert_eq!(found.len(), count, "{what}");
        for crossing in found {
            near(crossing.point.y, 0.0, if what.starts_with("round") { 5.0 } else { 1e-9 });
        }
    }
    // One circle, and the same one with its curves cut in other places.
    let circle = ellipse(0.0, 0.0, 50.0);
    let cut = BezPath::from_path_segments(circle.segments().flat_map(|curve| [curve.subsegment(0.0..0.3), curve.subsegment(0.3..1.0)]));
    assert_eq!(in_turn(&[&circle, &cut], 1.0).unwrap(), []);
}

#[test]
fn a_strand_across_a_shared_side_crosses_both_and_they_do_not_cross() {
    let squares = [square(0.0, 0.0, 10.0), square(10.0, 0.0, 10.0)];
    for others in [vec!["M5 5 L15 5"], vec!["M5 0 L15 10", "M5 10 L15 0"], vec!["M5 5 L15 5", "M5 0 L15 10", "M5 10 L15 0"]] {
        let others: Vec<BezPath> = others.into_iter().map(svg).collect();
        let paths: Vec<&BezPath> = squares.iter().chain(&others).collect();
        let found = in_turn(&paths, 1.0).unwrap();
        assert!(found.iter().all(|crossing| crossing.passes[1].path > 1), "{found:?}");
        assert_eq!(found.len(), others.len() * 2 + others.len() * (others.len() - 1) / 2);
    }
}

#[test]
fn three_strands_through_one_place_cross_in_pairs_and_go_in_turn() {
    // Every ring passes through both places where any two of them meet.
    let rings: Vec<BezPath> = [-30.0_f64, 0.0, 45.0].iter().map(|x| ellipse(*x, 0.0, x.hypot(40.0))).collect();
    let found = in_turn(&rings.iter().collect::<Vec<_>>(), 2.0).unwrap();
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
        let found = in_turn(&paths.each_ref(), 0.01).unwrap();
        for (one, other) in [(0, 1), (0, 2), (1, 2)] {
            let count = found.iter().filter(|crossing| {
                (crossing.passes[0].path, crossing.passes[1].path) == (one, other)
            });
            assert_eq!(count.count() % 2, 0, "round {round}, paths {one} and {other}");
        }
        for path in 0..3 {
            assert!(alternates(&found, path), "round {round}, path {path}");
        }
    }
}

#[test]
fn crossings_come_by_the_lower_strand_and_then_along_it() {
    let mut scatter = Scatter(5);
    let paths = [9, 7, 8].map(|count| tangle(&mut scatter, count, false, |scatter| Point::new(scatter.next(), scatter.next())));
    let found = in_turn(&paths.each_ref(), 1.0).unwrap();
    assert!(found.len() > 5, "{}", found.len());
    let place = |pass: &Pass| (pass.path, pass.distance);
    for (index, crossing) in found.iter().enumerate() {
        assert_eq!(crossing.index, index);
        assert!(place(&crossing.passes[0]) < place(&crossing.passes[1]));
        for pass in &crossing.passes {
            near(pass.share * sigil_picture::length(&paths[pass.path]), pass.distance, 1e-2);
        }
    }
    assert!(found.windows(2).all(|pair| place(&pair[0].passes[0]) <= place(&pair[1].passes[0])));
}

#[test]
fn a_rule_is_asked_of_each_crossing_in_its_order_and_says_which_goes_over() {
    let rings = [ellipse(0.0, 0.0, 50.0), ellipse(50.0, 0.0, 50.0), ellipse(25.0, 40.0, 50.0)];
    let turns = in_turn(&rings.each_ref(), 6.0).unwrap();
    let mut asked = Vec::new();
    // Each ring over the next, which no order of drawing whole rings can show.
    let found = crossings(&rings.each_ref(), &[6.0], |crossing| {
        asked.push((crossing.index, crossing.first_over));
        crossing.passes[1].path - crossing.passes[0].path == 1
    })
    .unwrap();
    assert_eq!(asked, turns.iter().map(|crossing| (crossing.index, crossing.first_over)).collect::<Vec<_>>());
    for crossing in &found {
        let (over, under) = passes(crossing);
        assert_eq!(under.path, (over.path + 1) % 3);
    }
}

/// How far in from the edges of two bands a point has to be to be looked at.
const INSIDE: f64 = 0.05;

/// Which strand is seen at a point where the bands of `paths` are drawn one
/// after another and the crossings again, each in its turn. `None` where
/// the point is on no band or at the edge of one.
fn seen(paths: &[BezPath], found: &[Crossing], width: f64, point: Point) -> Option<usize> {
    let gap = |path: &BezPath| path.segments().map(|segment| segment.nearest(point, 1e-6).distance_sq.sqrt()).fold(f64::INFINITY, f64::min);
    if paths.iter().any(|path| (gap(path) - width / 2.0).abs() < INSIDE) {
        return None;
    }
    let mut top = (0..paths.len()).rev().find(|index| gap(&paths[*index]) < width / 2.0)?;
    let mut drawn: Vec<&Crossing> = found.iter().collect();
    drawn.sort_by_key(|crossing| crossing.turn);
    for crossing in drawn {
        let (over, under) = passes(crossing);
        if gap(&over.patch) < width / 2.0 && under.area.winding(point) != 0 {
            top = over.path;
        }
    }
    Some(top)
}

/// The points of a grid over a rectangle.
fn grid(left: f64, top: f64, right: f64, bottom: f64, step: f64) -> impl Iterator<Item = Point> {
    let count = move |from: f64, to: f64| ((to - from) / step) as usize;
    (0..count(top, bottom)).flat_map(move |row| (0..count(left, right)).map(move |column| Point::new(left + step * column as f64, top + step * row as f64)))
}

#[test]
fn the_strand_that_goes_over_is_seen_all_over_the_meeting_whatever_crosses_beside_it() {
    // A long strand under a shallow one, which has others across it close by.
    let paths = ["M0 0 L100 0", "M0 -12 L100 12", "M44 -20 L44 20", "M57 -20 L57 20"].map(svg);
    for upper in [0, 1] {
        for across in [false, true] {
            let found = crossings(&paths.each_ref(), &[6.0], |crossing| match crossing.passes[1].path {
                1 => upper == 0,
                _ => across,
            })
            .unwrap();
            assert_eq!(found.len(), 5);
            for point in grid(1.0, -10.0, 99.0, 10.0, 0.5) {
                let on = |index: usize| paths[index].segments().any(|segment| segment.nearest(point, 1e-6).distance_sq < 9.0);
                let top = if (on(2) || on(3)) && !across { 2 + usize::from(on(3)) } else if on(0) && on(1) { upper } else { continue };
                if let Some(seen) = seen(&paths, &found, 6.0, point) {
                    assert_eq!(seen, top, "{upper} over, {across}, at {point:?}");
                }
            }
        }
    }
}

#[test]
fn of_three_strands_through_one_place_what_lies_on_top_is_drawn_last() {
    let paths = ["M-50 0 L50 0", "M-30 -40 L30 40", "M-30 40 L30 -40"].map(svg);
    for heights in [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]] {
        let found = crossings(&paths.each_ref(), &[8.0], |crossing| heights[crossing.passes[0].path] > heights[crossing.passes[1].path]).unwrap();
        for point in grid(-20.0, -20.0, 20.0, 20.0, 0.5) {
            let on = |index: &usize| paths[*index].segments().any(|segment| segment.nearest(point, 1e-6).distance_sq < 16.0);
            if let Some(seen) = seen(&paths, &found, 8.0, point) {
                assert_eq!(Some(seen), (0..3).filter(on).max_by_key(|index| heights[*index]), "{heights:?} at {point:?}");
            }
        }
    }
}

#[test]
fn strands_that_never_part_change_over_half_way_between_two_crossings() {
    let wave = |phase: f64| {
        let point = |step: i32| Point::new(f64::from(step) * 0.5, 2.0 * (f64::from(step) * TAU / 80.0 + phase).sin());
        let mut path = BezPath::new();
        path.move_to(point(-10));
        (-9..=250).for_each(|step| path.line_to(point(step)));
        path
    };
    let paths = [wave(0.0), wave(PI)];
    let found = in_turn(&paths.each_ref(), 10.0).unwrap();
    assert_eq!(found.len(), 7);
    // They cross at every twentieth unit, and lie over one another between.
    for (index, crossing) in found.iter().enumerate() {
        near(crossing.point.x, 20.0 * index as f64, 0.01);
        let (over, _) = passes(crossing);
        for along in [-8.0, 0.0, 8.0] {
            let point = Point::new(crossing.point.x + along, 0.1);
            assert_eq!(seen(&paths, &found, 10.0, point), Some(over.path), "{index} {along}");
        }
    }
    // Two areas share a little at the place, so no line is left between them.
    let between = Point::new(10.0, 0.0);
    assert_eq!(found.iter().filter(|crossing| passes(crossing).1.area.winding(between) != 0).count(), 2);
}

#[test]
fn an_area_is_as_wide_as_its_own_strand_and_a_patch_reaches_clear_of_the_other() {
    let (level, upright) = (svg("M0 0 L200 0"), svg("M100 -100 L100 100"));
    let found = crossings(&[&level, &upright], &[40.0, 4.0], |crossing| crossing.first_over).unwrap();
    let [first, second] = found[0].passes.each_ref().map(|pass| (pass.area.bounding_box(), pass.patch.bounding_box()));
    near(first.0.height(), 50.0, 1e-6);
    near(second.0.width(), 5.0, 1e-6);
    // Each patch runs out past the edges of the other's area, and stays by the crossing.
    assert!(first.1.x0 < second.0.x0 && first.1.x1 > second.0.x1 && first.1.width() < 80.0, "{first:?}");
    assert!(second.1.y0 < first.0.y0 && second.1.y1 > first.0.y1 && second.1.height() < 80.0, "{second:?}");
}

#[test]
fn a_patch_runs_past_the_start_of_a_closed_strand() {
    let square = svg("M0 0 L10 0 L10 10 L0 10 Z");
    let found = in_turn(&[&square, &svg("M1 -5 L1 5")], 1.0).unwrap();
    let patch = &found[0].passes[0].patch;
    assert_eq!(sigil_picture::subpaths(patch).len(), 1);
    let bounds = patch.bounding_box();
    // The line runs beside the last side of the square to five below its corner.
    assert!(bounds.x0 <= 0.0 && bounds.x1 > 2.0 && bounds.y1 > 5.5 && bounds.y1 < 6.5, "{bounds:?}");
}

#[test]
fn a_curve_stays_a_curve_in_its_patch() {
    let found = in_turn(&[&ellipse(0.0, 0.0, 50.0), &svg("M0 -80 L0 80")], 10.0).unwrap();
    assert_eq!(found.len(), 2);
    let crossing = &found[0];
    let ring = &crossing.passes[0];
    assert!(ring.patch.elements().iter().any(|element| matches!(element, PathEl::CurveTo(..))));
    assert!(ring.patch.elements().iter().all(|element| !matches!(element, PathEl::LineTo(_))));
}

#[test]
fn nothing_crosses_nothing_and_a_width_that_cannot_serve_is_refused() {
    assert_eq!(in_turn(&[], 1.0).unwrap(), []);
    assert_eq!(in_turn(&[&BezPath::new(), &svg("M3 3"), &svg("M3 3 Z")], 1.0).unwrap(), []);
    for width in [0.0, -1.0, f64::NAN, f64::INFINITY] {
        assert!(in_turn(&[], width).unwrap_err().message().contains("'width'"));
    }
    let line = svg("M0 0H9");
    for widths in [&[][..], &[1.0; 3]] {
        let refused = crossings(&[&line, &line], widths, |crossing| crossing.first_over).unwrap_err();
        assert!(refused.message().contains("'width' is one number, or one for each of the 2 paths"), "{refused:?}");
    }
    let mut endless = BezPath::new();
    endless.move_to((0.0, 0.0));
    endless.line_to((f64::INFINITY, 0.0));
    assert!(in_turn(&[&endless], 1.0).is_err());
}

#[test]
fn something_far_larger_beside_two_circles_does_not_move_where_they_cross() {
    let (one, other) = (ellipse(0.0, 0.0, 5.0), ellipse(6.0, 0.0, 5.0));
    for length in [1e2, 1e4, 1e6] {
        let line = svg(&format!("M0 100 L{length} 100"));
        for crossing in in_turn(&[&one, &other, &line], 1.0).unwrap() {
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
        assert_eq!(in_turn(&[&one, &other, &line], 0.1).unwrap().len(), 2, "{length}");
    }
}
