//! The paths made for a brush, or beside one, through the crate's public interface.

use std::f64::consts::{FRAC_PI_2, FRAC_PI_4, PI};

use sigil_brush::kurbo::{BezPath, Line, PathSeg, Point, Shape};
use sigil_brush::{Drive, Hatch, Input, Stroke, hatch, ribbon};

fn path(data: &str) -> BezPath {
    BezPath::from_svg(data).unwrap()
}

fn lines(cut: &BezPath) -> Vec<Line> {
    cut.segments()
        .map(|segment| match segment {
            PathSeg::Line(line) => line,
            other => panic!("{other:?} is no line"),
        })
        .collect()
}

#[test]
fn lines_stand_at_multiples_of_the_spacing_and_end_at_the_regions_edge() {
    let level = Hatch { spacing: vec![10.0], ..Hatch::default() };
    let cut = lines(&hatch(&path("M5 5H65V45H5Z"), &level).unwrap());
    let ends: Vec<_> = cut.iter().map(|line| (line.p0.x, line.p1.x, line.p0.y)).collect();
    assert_eq!(ends, [(5.0, 65.0, 10.0), (5.0, 65.0, 20.0), (5.0, 65.0, 30.0), (5.0, 65.0, 40.0)]);

    // A region that is moved is hatched by the same lines.
    let aside = lines(&hatch(&path("M8 9H68V49H8Z"), &level).unwrap());
    assert_eq!(aside.iter().map(|line| line.p0.y).collect::<Vec<_>>(), [10.0, 20.0, 30.0, 40.0]);

    // They run the way they are told.
    let square = path("M0 0H40V40H0Z");
    for angle in [FRAC_PI_4, FRAC_PI_2, -1.0, 2.5] {
        let cut = lines(&hatch(&square, &Hatch { angle, ..level.clone() }).unwrap());
        assert!(cut.len() >= 4);
        for line in cut {
            assert!(((line.p1 - line.p0).atan2() - angle).abs() < 1e-9);
            for end in [line.p0, line.p1] {
                assert!([end.x, end.y].iter().all(|at| (-1e-9..=40.0 + 1e-9).contains(at)));
                assert!([end.x, end.y].iter().any(|at| at.abs() < 1e-9 || (at - 40.0).abs() < 1e-9));
            }
        }
    }
}

#[test]
fn a_hole_and_a_bay_break_a_line_and_the_fill_rule_says_what_a_hole_is() {
    let level = Hatch { spacing: vec![10.0], ..Hatch::default() };
    let spans = |data: &str, even_odd: bool| -> Vec<(f64, f64)> {
        let cut = lines(&hatch(&path(data), &Hatch { even_odd, ..level.clone() }).unwrap());
        cut.iter().filter(|line| line.p0.y == 20.0).map(|line| (line.p0.x, line.p1.x)).collect()
    };
    let nested = "M0 0H40V40H0Z M10 10H30V30H10Z";
    assert_eq!((spans(nested, false), spans(nested, true)), (vec![(0.0, 40.0)], vec![(0.0, 10.0), (30.0, 40.0)]));
    // An open subpath is closed as a fill closes it.
    assert_eq!(spans("M0 0H40V40H0", false), [(0.0, 40.0)]);
    assert_eq!(spans("M0 0L20 40L40 0L40 60H0Z", false), [(0.0, 10.0), (30.0, 40.0)]);
    let round = hatch(&sigil_brush::kurbo::Circle::new((0.0, 0.0), 50.0).to_path(1e-4), &level).unwrap();
    for line in lines(&round) {
        assert!((line.p1.to_vec2().hypot() - 50.0).abs() < 0.06);
    }
}

#[test]
fn a_region_of_any_size_is_cut_by_its_curves() {
    for (radius, spacing) in [(0.02, 0.001), (0.2, 0.01), (50.0, 2.5), (1e6, 5e4)] {
        let circle = sigil_brush::kurbo::Circle::new((0.0, 0.0), radius).to_path(radius * 1e-6);
        let cut = hatch(&circle, &Hatch { spacing: vec![spacing], ..Hatch::default() }).unwrap();
        let long: f64 = lines(&cut).iter().map(|line| line.p0.distance(line.p1)).sum();
        // Lines a spacing apart share the area out between them.
        let expected: f64 = (-20..=20).map(|line| 2.0 * (radius * radius - (f64::from(line) * spacing).powi(2)).max(0.0).sqrt()).sum();
        assert!((long / expected - 1.0).abs() < 0.01, "{radius}: {long} for {expected}");
    }
}

#[test]
fn several_spacings_stand_across_the_region_and_a_jitter_leans_each_line_by_no_more_than_its_share() {
    let region = path("M0 1000H100V1400H0Z");
    let widening = Hatch { spacing: vec![5.0, 25.0], ..Hatch::default() };
    let places: Vec<f64> = lines(&hatch(&region, &widening).unwrap()).iter().map(|line| line.p0.y).collect();
    let gaps: Vec<f64> = places.windows(2).map(|pair| pair[1] - pair[0]).collect();
    assert_eq!(places[0], 1002.5);
    assert!(gaps.is_sorted() && gaps[0] < 5.5 && *gaps.last().unwrap() > 20.0);

    // However narrow it is, there is a line in it, however unevenly it is drawn.
    for seed in 0..20 {
        let bar = path("M20 20H280V24H20Z");
        let cut = lines(&hatch(&bar, &Hatch { spacing: vec![18.0, 18.0], jitter: 0.25, seed, ..Hatch::default() }).unwrap());
        assert!(cut.iter().any(|line| (line.p1.x - line.p0.x).abs() > 259.9), "{seed}: {cut:?}");
    }
    let narrow = Hatch { spacing: vec![50.0, 50.0], ..Hatch::default() };
    assert_eq!(lines(&hatch(&path("M0 3H9V7H0Z"), &narrow).unwrap()), [Line::new((0.0, 5.0), (9.0, 5.0))]);

    let uneven = Hatch { spacing: vec![10.0], jitter: 0.2, seed: 3, ..Hatch::default() };
    let cut = lines(&hatch(&region, &uneven).unwrap());
    let aside = |at: f64| (at - (at / 10.0).round() * 10.0).abs();
    let furthest = cut.iter().flat_map(|line| [aside(line.p0.y), aside(line.p1.y)]).fold(0.0, f64::max);
    assert!(furthest <= 2.0 + 1e-9 && furthest > 1.5, "{furthest}");
    assert!(cut.iter().any(|line| (line.p0.y - line.p1.y).abs() > 1.0));
    assert_eq!(hatch(&region, &uneven).unwrap(), hatch(&region, &uneven).unwrap());
    assert_ne!(hatch(&region, &uneven).unwrap(), hatch(&region, &Hatch { seed: 4, ..uneven }).unwrap());
}

#[test]
fn a_region_with_nothing_in_it_has_no_line_and_what_cannot_be_hatched_is_refused_by_name() {
    for data in ["", "M5 5Z", "M0 0H40Z", "M0 0H100Z"] {
        for angle in [0.0, 0.25 * PI] {
            assert!(hatch(&path(data), &Hatch { angle, ..Hatch::default() }).unwrap().elements().is_empty(), "{data}");
        }
    }
    // One that only touches a corner is no line either.
    let corner = Hatch { spacing: vec![7.07], angle: 0.25 * PI, ..Hatch::default() };
    assert!(lines(&hatch(&path("M0 0L100 0L50 80Z"), &corner).unwrap()).iter().all(|line| line.p0.distance(line.p1) > 1e-6));
    let refusal = |hatching: Hatch| hatch(&path("M0 0H40V40Z"), &hatching).unwrap_err().message().to_owned();
    for spacing in [vec![], vec![0.0], vec![2.0, f64::NAN], vec![1e-7], vec![1e-7, 1e-7]] {
        assert!(refusal(Hatch { spacing, ..Hatch::default() }).contains("'spacing'"));
    }
    assert!(refusal(Hatch { angle: f64::NAN, ..Hatch::default() }).contains("'angle'"));
    assert!(refusal(Hatch { jitter: -1.0, ..Hatch::default() }).contains("'jitter'"));
    assert!(hatch(&path("M0 0H1e999V4Z"), &Hatch::default()).is_err());
}

fn band(data: &str, width: &[f64], stroke: &Stroke) -> BezPath {
    ribbon(&path(data), width, &[], stroke).unwrap()
}

#[test]
fn a_ribbon_is_as_wide_as_it_is_told_square_at_its_ends_and_pointed_where_it_is_nothing() {
    let plain = band("M0 0H100", &[20.0], &Stroke::default());
    assert_eq!(plain.bounding_box(), sigil_brush::kurbo::Rect::new(0.0, -10.0, 100.0, 10.0));
    assert!((plain.area().abs() - 2000.0).abs() < 1e-9);

    let leaf = band("M0 0H100", &[0.0, 20.0, 0.0], &Stroke::default());
    let wide = |at: f64| (0..200).filter(|step| leaf.winding(Point::new(at, f64::from(*step) / 10.0 - 9.95)) != 0).count();
    let widths = [1.0, 25.0, 50.0, 75.0].map(wide);
    assert!(widths[0] < 10 && widths[1].abs_diff(widths[3]) <= 2 && (198..=200).contains(&widths[2]), "{widths:?}");

    // The width stands where it is told to, and a part is what the whole has there.
    let placed = Stroke { at: vec![0.0, 10.0, 100.0], ..Stroke::default() };
    assert!(band("M0 0H100", &[0.0, 20.0, 0.0], &placed).winding(Point::new(10.0, 9.8)) != 0);
    let half = Stroke { part: (0.0, 0.5), ..Stroke::default() };
    assert_eq!(band("M0 0H100", &[0.0, 20.0, 0.0], &half).bounding_box().x1, 50.0);
}

#[test]
fn a_ribbons_width_answers_the_hand() {
    let pressed = [Drive::new(Input::Pressure, [0.0, 1.0])];
    let of = |stroke: &Stroke| ribbon(&path("M0 0H100"), &[20.0], &pressed, stroke).unwrap().area().abs();
    assert!((of(&Stroke::default()) - 2000.0).abs() < 1e-6);
    assert!((of(&Stroke { pressure: vec![0.5], ..Stroke::default() }) - 1000.0).abs() < 1e-6);
    assert!((of(&Stroke { pressure: vec![0.0, 1.0], ..Stroke::default() }) - 1000.0).abs() < 1e-6);
    assert_eq!(of(&Stroke { pressure: vec![0.0], ..Stroke::default() }), 0.0);
}

#[test]
fn a_ribbon_goes_round_a_corner_in_an_arc_and_a_closed_path_is_a_ring() {
    let corner = band("M0 0H100V100", &[20.0], &Stroke::default());
    let inside = |outline: &BezPath, x: f64, y: f64| outline.winding(Point::new(x, y)) != 0;
    assert!(inside(&corner, 106.9, -6.9) && !inside(&corner, 107.3, -7.3));
    assert!(inside(&corner, 91.0, 9.0) && inside(&corner, 100.0, 0.0) && !inside(&corner, 89.0, 11.0));

    let ring = band("M0 0H100V100H0Z", &[20.0], &Stroke::default());
    assert!(inside(&ring, -6.9, -6.9) && !inside(&ring, -7.3, -7.3));
    assert!(inside(&ring, 0.0, 50.0) && !inside(&ring, 50.0, 50.0));

    let circle = sigil_brush::kurbo::Circle::new((0.0, 0.0), 100.0).to_path(1e-4);
    let round = ribbon(&circle, &[10.0], &[], &Stroke::default()).unwrap();
    assert!((round.area().abs() - PI * (105.0f64.powi(2) - 95.0f64.powi(2))).abs() < 2.0);
}

#[test]
fn a_ribbon_goes_round_the_tip_of_a_curve_that_turns_back_on_itself() {
    let covers = |outline: &BezPath, x: f64, y: f64| outline.winding(Point::new(x, y)) != 0;
    // The tip is at 150 across and 95 down, and the curve comes to it from below.
    let cusp = band("M80 200C220 60 80 60 220 200", &[50.0], &Stroke::default());
    for (x, y) in [(150.0, 71.0), (133.0, 78.0), (167.0, 78.0), (126.5, 95.0), (173.5, 95.0)] {
        assert!(covers(&cusp, x, y), "{x} {y}");
    }
    assert!(!covers(&cusp, 150.0, 69.0));
    // A bend as tight as that is gone round all the same.
    let bend = band("M80 200C220.5 60 79.5 60 220 200", &[50.0], &Stroke::default());
    assert!(covers(&bend, 150.0, 71.5) && covers(&bend, 133.5, 78.5));
}

#[test]
fn a_ring_wider_than_what_it_runs_round_has_no_hole_and_a_narrower_one_keeps_its_own() {
    let covers = |outline: &BezPath, x: f64, y: f64| outline.winding(Point::new(x, y)) != 0;
    let circle = sigil_brush::kurbo::Circle::new((0.0, 0.0), 10.0).to_path(1e-4);
    let square = path("M-10 -10H10V10H-10Z");
    for shape in [&circle, &square, &circle.reverse_subpaths(), &square.reverse_subpaths()] {
        for width in [20.5, 22.0, 40.0, 60.0, 200.0] {
            let band = ribbon(shape, &[width], &[], &Stroke::default()).unwrap();
            for step in 0..100 {
                let (x, y) = (f64::from(step % 10) * 2.0 - 9.0, f64::from(step / 10) * 2.0 - 9.0);
                assert!(covers(&band, x, y), "{width}: {x} {y}");
            }
        }
        for width in [[18.0, 18.0, 18.0], [4.0, 16.0, 4.0]] {
            assert!(!covers(&ribbon(shape, &width, &[], &Stroke::default()).unwrap(), 0.0, 0.0));
        }
    }
}

#[test]
fn a_corner_is_gone_round_in_no_more_pieces_than_can_be_seen_however_wide_the_band_is() {
    let wide = band("M0 0H10V10H0", &[1.6e13], &Stroke::default());
    assert!(wide.elements().len() < 5000);
}

#[test]
fn what_no_ribbon_can_be_made_of_is_refused_by_name_and_a_path_that_goes_nowhere_has_none() {
    let line = path("M0 0H100");
    let refusal = |width: &[f64], by: &[Drive], stroke: Stroke| ribbon(&line, width, by, &stroke).unwrap_err().message().to_owned();
    for width in [&[][..], &[-1.0], &[f64::NAN]] {
        assert!(refusal(width, &[], Stroke::default()).contains("'width'"));
    }
    assert!(refusal(&[1.0, 2.0], &[], Stroke { at: vec![0.0, 1.0, 2.0], ..Stroke::default() }).contains("'width'"));
    assert!(refusal(&[1.0], &[Drive::new(Input::Random, [1.0])], Stroke::default()).contains("'width_by'"));
    assert!(refusal(&[1.0], &[Drive::new(Input::Tilt, [])], Stroke::default()).contains("'width_by'"));
    for data in ["", "M5 5Z", "M5 5L5 5"] {
        assert!(band(data, &[10.0], &Stroke::default()).elements().is_empty());
    }
    let none = Stroke { part: (0.5, 0.5), ..Stroke::default() };
    assert!(band("M0 0H100", &[10.0], &none).elements().is_empty());
}
