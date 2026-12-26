use std::f64::consts::PI;

use super::*;
use crate::testing::{Scatter, ellipse, lissajous, near, square, svg};

const EVERY: [Operation; 4] = [Operation::Unite, Operation::Intersect, Operation::Subtract, Operation::Exclude];

fn filled(operation: Operation, paths: &[&BezPath]) -> BezPath {
    let paths: Vec<_> = paths.iter().map(|path| (*path, Fill::NonZero)).collect();
    combine(operation, &paths).unwrap()
}

fn written(path: &BezPath) -> String {
    path.to_svg()
}

#[test]
fn two_squares_keep_what_each_operation_says() {
    let (one, other) = (square(0.0, 0.0, 10.0), square(5.0, 5.0, 10.0));
    for (operation, area) in EVERY.into_iter().zip([175.0, 25.0, 75.0, 150.0]) {
        near(filled(operation, &[&one, &other]).area(), area, 1e-6);
    }
    near(filled(Operation::Subtract, &[&other, &one]).area(), 75.0, 1e-6);
}

#[test]
fn more_than_two_paths_are_combined_at_once() {
    let paths = [square(0.0, 0.0, 10.0), square(4.0, 0.0, 10.0), square(8.0, 0.0, 10.0)];
    let paths: Vec<&BezPath> = paths.iter().collect();
    for (operation, area) in EVERY.into_iter().zip([180.0, 20.0, 40.0, 100.0]) {
        near(filled(operation, &paths).area(), area, 1e-6);
    }
}

#[test]
fn circles_overlap_in_a_lens_whose_edge_is_still_curves() {
    let (one, other) = (ellipse(0.0, 0.0, 50.0), ellipse(50.0, 0.0, 50.0));
    let lens = 2500.0 * (2.0 * PI / 3.0 - 3.0_f64.sqrt() / 2.0);
    let result = filled(Operation::Intersect, &[&one, &other]);
    near(result.area(), lens, 0.5);
    assert!(result.elements().iter().all(|element| !matches!(element, PathEl::LineTo(_))), "{}", written(&result));
    assert!(result.elements().len() < 12);
    let circle = one.area();
    near(filled(Operation::Unite, &[&one, &other]).area(), 2.0 * circle - lens, 0.5);
}

#[test]
fn a_path_with_nothing_in_it_fills_nothing() {
    let (none, square) = (BezPath::new(), square(1.0, 1.0, 2.0));
    for (operation, area) in EVERY.into_iter().zip([4.0, 0.0, 4.0, 4.0]) {
        near(filled(operation, &[&square, &none]).area(), area, 1e-9);
        assert_eq!(filled(operation, &[&none, &none]), BezPath::new());
        assert_eq!(filled(operation, &[]), BezPath::new());
        // A point and a line drawn there and back have no area either.
        assert_eq!(filled(operation, &[&svg("M3 3 Z"), &svg("M0 0 L9 0")]), BezPath::new());
    }
    assert_eq!(filled(Operation::Subtract, &[&none, &square]), BezPath::new());
}

#[test]
fn each_path_is_read_by_its_own_fill_rule() {
    let star = svg("M50 0 L79 91 L2 35 L98 35 L21 91 Z");
    let all = square(0.0, 0.0, 100.0);
    let area = |star_rule, rule| {
        combine(Operation::Intersect, &[(&star, star_rule), (&all, rule)]).unwrap().area()
    };
    let (whole, arms) = (area(Fill::NonZero, Fill::EvenOdd), area(Fill::EvenOdd, Fill::NonZero));
    // The middle, a pentagon, is what the two readings differ by.
    let middle = svg("M38.84615 35 L61.15385 35 L68.08678 56.75507 L50 69.90909 L31.91322 56.75507 Z").area().abs();
    near(whole - arms, middle, 1e-2);
}

#[test]
fn paths_run_against_each_other_are_united_all_the_same() {
    let (one, other) = (square(0.0, 0.0, 10.0), square(5.0, 0.0, 10.0).reverse_subpaths());
    near(filled(Operation::Unite, &[&one, &other]).area(), 150.0, 1e-6);
}

#[test]
fn a_hole_runs_against_what_holds_it() {
    let result = filled(Operation::Subtract, &[&square(0.0, 0.0, 30.0), &square(10.0, 10.0, 10.0)]);
    let areas: Vec<f64> = sigil_picture::subpaths(&result).iter().map(Shape::area).collect();
    assert_eq!(areas, [900.0, -100.0]);
}

#[test]
fn cells_side_by_side_become_one_outline_with_no_corner_along_an_edge() {
    let cells: Vec<BezPath> = (0..3).map(|cell| square(f64::from(cell), 0.0, 1.0)).collect();
    let row = filled(Operation::Unite, &cells.iter().collect::<Vec<_>>());
    assert_eq!(row.elements().len(), 5, "{}", written(&row));
    assert_eq!(row.bounding_box(), kurbo::Rect::new(0.0, 0.0, 3.0, 1.0));
}

#[test]
fn an_open_subpath_is_closed_as_a_fill_closes_it() {
    near(filled(Operation::Unite, &[&svg("M0 0 L10 0 L10 10")]).area(), 50.0, 1e-9);
}

#[test]
fn the_size_of_the_paths_does_not_matter() {
    for size in [1e-200, 1e-6, 1.0, 1e9, 1e100] {
        let (one, other) = (square(0.0, 0.0, size), square(size / 2.0, 0.0, size));
        let result = filled(Operation::Intersect, &[&one, &other]);
        let bounds = result.bounding_box();
        near(bounds.width() / size, 0.5, 1e-8);
        near(bounds.height() / size, 1.0, 1e-8);
    }
}

#[test]
fn a_path_combined_with_itself_is_itself_or_nothing() {
    let star = svg("M50 0 L79 91 L2 35 L98 35 L21 91 Z");
    let whole = filled(Operation::Unite, &[&star]).area();
    near(filled(Operation::Unite, &[&star, &star]).area(), whole, 1e-3);
    near(filled(Operation::Intersect, &[&star, &star]).area(), whole, 1e-3);
    assert_eq!(filled(Operation::Subtract, &[&star, &star]), BezPath::new());
    assert_eq!(filled(Operation::Exclude, &[&star, &star]), BezPath::new());
}

#[test]
fn a_coordinate_that_is_not_finite_is_refused() {
    let mut path = square(0.0, 0.0, 1.0);
    path.line_to((f64::NAN, 0.0));
    assert!(combine(Operation::Unite, &[(&path, Fill::NonZero)]).unwrap_err().message().contains("finite"));
}

#[test]
fn a_curve_that_bends_both_ways_fills_what_its_lines_fill() {
    let curved = svg("M98.97 90 C88.06 40 39.31 20 10 90 C50.69 80 40 94.2 81.84 20 Z");
    let mut lines = BezPath::new();
    kurbo::flatten(curved.elements().iter().copied(), 1e-4, |element| lines.push(element));
    near(filled(Operation::Unite, &[&curved]).area(), filled(Operation::Unite, &[&lines]).area(), 0.05);
}

#[test]
fn tangled_paths_keep_the_sums_areas_have() {
    let mut scatter = Scatter(7);
    for round in 0..400 {
        let mut tangle = |curved: bool| {
            let mut path = BezPath::new();
            path.move_to((scatter.next(), scatter.next()));
            for _ in 0..6 {
                let mut point = || Point::new(scatter.next(), scatter.next());
                if curved { path.curve_to(point(), point(), point()) } else { path.line_to(point()) }
            }
            path.close_path();
            path
        };
        let (one, other) = (tangle(round % 2 == 0), tangle(round % 4 < 2));
        let area = |operation| filled(operation, &[&one, &other]).area();
        let alone = |path| filled(Operation::Unite, &[path]).area();
        let [united, shared, cut, excluded] = EVERY.map(area);
        near(united + shared, alone(&one) + alone(&other), 0.05);
        near(cut + shared, alone(&one), 0.05);
        near(united - shared, excluded, 0.05);
    }
}

#[test]
fn a_curve_less_itself_is_nothing_and_what_is_cut_apart_goes_back_together() {
    let blob = svg("M0 0C40 -30 60 30 100 0C130 40 70 50 100 100C60 70 40 130 0 100Z");
    for shape in [ellipse(0.0, 0.0, 50.0), ellipse(100.0, 100.0, 50.0), blob] {
        assert_eq!(filled(Operation::Subtract, &[&shape, &shape]), BezPath::new());
        assert_eq!(filled(Operation::Exclude, &[&shape, &shape]), BezPath::new());
        let half = square(-60.0, -260.0, 330.0);
        let (kept, left) = (filled(Operation::Intersect, &[&shape, &half]), filled(Operation::Subtract, &[&shape, &half]));
        let whole = filled(Operation::Unite, &[&kept, &left]);
        assert_eq!(sigil_picture::subpaths(&whole).len(), 1);
        near(whole.area(), shape.area().abs(), 0.1);
    }
    // A thin strip that was drawn is no such remainder, and nor is a small square.
    let strip = kurbo::Rect::new(0.0, 0.0, 100.0, 0.1).to_path(0.0);
    near(filled(Operation::Unite, &[&strip]).area(), 10.0, 1e-6);
    let mut beside = square(0.0, 0.0, 1000.0);
    beside.extend(square(1010.0, 0.0, 0.02));
    assert_eq!(sigil_picture::subpaths(&filled(Operation::Unite, &[&beside])).len(), 2);
}

#[test]
fn two_circles_cut_and_put_together_leave_no_crumb() {
    let mut scatter = Scatter(5);
    for round in 0..500 {
        let mut circle = || ellipse(scatter.next() / 2.0, scatter.next() / 2.0, 10.0 + 0.3 * scatter.next());
        let (one, other) = (circle(), circle());
        let (cut, shared) = (filled(Operation::Subtract, &[&one, &other]), filled(Operation::Intersect, &[&one, &other]));
        let whole = filled(Operation::Unite, &[&cut, &shared]);
        assert_eq!(sigil_picture::subpaths(&whole).len(), 1, "round {round}: {}", written(&whole));
        near(whole.area(), one.area(), 0.02);
        assert_eq!(filled(Operation::Intersect, &[&cut, &other]), BezPath::new(), "round {round}");
        assert_eq!(filled(Operation::Subtract, &[&shared, &other]), BezPath::new(), "round {round}");
    }
}

#[test]
fn a_ring_cut_across_and_put_together_has_its_hole() {
    let ring = filled(Operation::Subtract, &[&ellipse(0.0, 0.0, 50.0), &ellipse(0.0, 0.0, 30.0)]);
    let half = ellipse(40.0, 10.0, 35.0);
    let (kept, left) = (filled(Operation::Intersect, &[&ring, &half]), filled(Operation::Subtract, &[&ring, &half]));
    let whole = filled(Operation::Unite, &[&kept, &left]);
    let areas: Vec<f64> = sigil_picture::subpaths(&whole).iter().map(Shape::area).collect();
    assert_eq!(areas.len(), 2, "{areas:?}");
    near(whole.area(), ring.area(), 0.05);
}

#[test]
fn a_curve_parted_where_it_crosses_itself_leaves_no_edge_too_short_to_head_anywhere() {
    let mut scatter = Scatter(5);
    let tangled = (0..40).map(|_| {
        let mut path = BezPath::new();
        let mut point = || Point::new(scatter.next(), scatter.next());
        path.move_to(point());
        (0..4).for_each(|_| path.curve_to(point(), point(), point()));
        path
    });
    for path in [lissajous(5.0, 4.0), lissajous(7.0, 4.0)].into_iter().chain(tangled) {
        let united = filled(Operation::Unite, &[&path]);
        let bounds = united.bounding_box();
        for edge in united.segments() {
            let cubic = edge.to_cubic();
            let reach = [cubic.p1, cubic.p2, cubic.p3].iter().map(|point| (*point - cubic.p0).hypot()).fold(0.0, f64::max);
            assert!(reach > 1e-9 * bounds.width().max(bounds.height()), "{edge:?} of {}", path.to_svg());
        }
        for outline in sigil_picture::subpaths(&united) {
            let edges: Vec<_> = outline.segments().collect();
            assert!(edges.windows(2).all(|pair| pair[0].end() == pair[1].start()));
            assert_eq!(edges[0].start(), edges[edges.len() - 1].end());
        }
    }
}
