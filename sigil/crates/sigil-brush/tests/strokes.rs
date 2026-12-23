//! What a stroke is made of, through the crate's public interface.

use sigil_brush::kurbo::BezPath;
use sigil_brush::{Brush, Drive, Input, Stroke, lay};

fn path(data: &str) -> BezPath {
    BezPath::from_svg(data).unwrap()
}

fn grained() -> Brush {
    Brush {
        size: 20.0,
        dab: 0.1,
        spacing: 0.5,
        bristles: 6,
        scatter: 0.2,
        density: 0.6,
        size_by: vec![Drive::new(Input::Random, [0.5, 1.5])],
        ..Brush::default()
    }
}

#[test]
fn dabs_stand_a_share_of_their_own_size_apart_from_end_to_end() {
    let brush = Brush { size: 8.0, spacing: 0.25, ..Brush::default() };
    let dabs = lay(&path("M0 5H100"), &brush, &Stroke::default()).unwrap();
    assert_eq!(dabs.len(), 51);
    for (index, position) in dabs.positions.iter().enumerate() {
        assert!((position[0] - 2.0 * index as f64).abs() < 1e-9 && position[1] == 5.0);
    }
    assert!(dabs.scales.iter().all(|scale| *scale == [8.0, 8.0]));
    assert!(dabs.opacities.iter().all(|opacity| *opacity == 1.0));

    // A brush pressed to half its size lays its dabs half as far apart.
    let halved = Brush { size_by: vec![Drive::new(Input::Pressure, [0.0, 1.0])], ..brush };
    let light = Stroke { pressure: vec![0.5], ..Stroke::default() };
    let dabs = lay(&path("M0 5H100"), &halved, &light).unwrap();
    assert_eq!((dabs.len(), dabs.scales[0]), (101, [4.0, 4.0]));
}

#[test]
fn a_seed_answers_the_same_dabs_and_another_answers_others() {
    let line = path("M0 0C40 80 80 -80 120 0");
    let of = |seed| lay(&line, &grained(), &Stroke { seed, ..Stroke::default() }).unwrap();
    assert_eq!(of(4), of(4));
    assert_ne!(of(4), of(5));
}

#[test]
fn a_part_of_a_stroke_is_what_the_whole_has_there() {
    let line = path("M0 0C40 80 80 -80 120 0");
    let of = |part| lay(&line, &grained(), &Stroke { part, ..Stroke::default() }).unwrap();
    let (whole, first, rest) = (of((0.0, 1.0)), of((0.0, 0.4)), of((0.4, 1.0)));
    assert!(!first.is_empty() && !rest.is_empty());
    assert_eq!([first.positions, rest.positions].concat(), whole.positions);
}

#[test]
fn a_part_that_ends_where_it_starts_or_before_holds_nothing_and_a_point_is_one_dab_of_any_other() {
    let of = |data, part| lay(&path(data), &Brush::default(), &Stroke { part, ..Stroke::default() }).unwrap().len();
    for part in [(0.0, 0.0), (0.5, 0.5), (0.6, 0.4), (0.0, -1.0), (1.0, 2.0)] {
        assert_eq!((of("M0 0H40", part), of("M5 5H5", part)), (0, 0), "{part:?}");
    }
    for part in [(0.0, 1.0), (0.0, 0.1), (-1.0, 2.0)] {
        assert_eq!((of("M5 5H5", part), of("M5 5Z", part)), (1, 1), "{part:?}");
    }
}

#[test]
fn a_stroke_covers_no_more_than_its_brush_says() {
    // Half the size, for the lanes and the dab in them, and the scatter
    // past it; and a dab grown by chance as far as it is.
    let brush = grained();
    let most = brush.size * (0.5 + brush.scatter + brush.dab * 0.25) + 1e-9;
    let dabs = lay(&path("M0 0H4000"), &brush, &Stroke::default()).unwrap();
    let edges = dabs.positions.iter().zip(&dabs.scales).map(|(place, scale)| place[1].abs() + scale[0] / 2.0);
    let furthest = edges.fold(0.0, f64::max);
    assert!(furthest <= most, "{furthest} is past {most}");
    assert!(furthest > most * 0.85, "{furthest} is far within {most}");
}

#[test]
fn density_is_the_share_of_dabs_that_land_and_a_streak_holds_it() {
    let line = path("M0 0H4000");
    let dry = |streak| Brush { bristles: 1, density: 0.4, streak, spacing: 0.1, ..Brush::default() };
    let of = |streak| lay(&line, &dry(streak), &Stroke::default()).unwrap();
    let gaps = |streak| {
        of(streak).positions.windows(2).filter(|pair| pair[1][0] - pair[0][0] > 1.5).count()
    };
    for streak in [0.0, 2.0] {
        let share = of(streak).len() as f64 / 4001.0;
        assert!((share - 0.4).abs() < 0.08, "{share} landed with a streak of {streak}");
    }
    assert!(gaps(2.0) * 5 < gaps(0.0));
}

#[test]
fn a_drive_reads_what_the_hand_did() {
    let line = path("M0 0H100");
    let driven = |input, over| Brush {
        flow_by: vec![Drive { input, factors: vec![0.0, 1.0], over }],
        spacing: 1.0,
        ..Brush::default()
    };
    let flows = |brush: &Brush, stroke: &Stroke| lay(&line, brush, stroke).unwrap().opacities;
    let rising = vec![0.0, 1.0];

    // Eleven places ten apart, the first of which covers nothing and is not laid.
    let tenths: Vec<f32> = (1..=10).map(|tenth| tenth as f32 / 10.0).collect();
    let near = |flows: Vec<f32>| {
        assert_eq!(flows.len(), 10);
        assert!(flows.iter().zip(&tenths).all(|(flow, tenth)| (flow - tenth).abs() < 1e-6), "{flows:?}");
    };
    near(flows(&driven(Input::Progress, (0.0, 1.0)), &Stroke::default()));
    near(flows(&driven(Input::Distance, (0.0, 100.0)), &Stroke::default()));
    near(flows(&driven(Input::Pressure, (0.0, 1.0)), &Stroke { pressure: rising.clone(), ..Stroke::default() }));
    near(flows(&driven(Input::Tilt, (0.0, 1.0)), &Stroke { tilt: rising, ..Stroke::default() }));
    near(flows(&driven(Input::Speed, (0.0, 600.0)), &Stroke { speed: vec![0.0, 600.0], ..Stroke::default() }));

    // A brush's own pressure stands where the hand's was not observed.
    let own = Brush { pressure: vec![0.0, 1.0], ..driven(Input::Pressure, (0.0, 1.0)) };
    near(flows(&own, &Stroke::default()));
    assert_eq!(flows(&own, &Stroke { pressure: vec![0.5], ..Stroke::default() }), [0.5; 11]);

    // Observed at distances of their own, here all of the rise in the last half.
    let late = Stroke { pressure: vec![0.0, 0.0, 1.0], at: vec![0.0, 50.0, 100.0], ..Stroke::default() };
    let flows = flows(&driven(Input::Pressure, (0.0, 1.0)), &late);
    assert_eq!((flows.len(), flows[4]), (5, 1.0));
    assert!(flows.is_sorted() && flows[0] < 0.2);
}

#[test]
fn a_dab_turns_with_the_path_or_stands_and_takes_the_pens_own_turn() {
    use std::f64::consts::{FRAC_PI_2, PI};
    let down = path("M0 0V50");
    let nib = Brush { roundness: 0.2, rotate: 0.5, ..Brush::default() };
    let first = |brush: &Brush, stroke: &Stroke| {
        let dabs = lay(&down, brush, stroke).unwrap();
        (dabs.rotations[0], dabs.scales[0])
    };
    assert_eq!(first(&nib, &Stroke::default()), (FRAC_PI_2 + 0.5, [10.0, 2.0]));
    let still = Brush { follow: false, ..nib };
    assert_eq!(first(&still, &Stroke::default()).0, 0.5);
    let held = Brush {
        rotate_by: vec![Drive { input: Input::Azimuth, factors: vec![-PI, PI], over: (-PI, PI) }],
        roundness_by: vec![Drive::new(Input::Tilt, [1.0, 2.0])],
        ..still
    };
    let (rotation, scale) = first(&held, &Stroke { azimuth: vec![1.0], tilt: vec![1.0], ..Stroke::default() });
    assert!((rotation - 1.5).abs() < 1e-9);
    assert_eq!(scale, [10.0, 4.0]);
}

#[test]
fn each_subpath_is_a_stroke_and_one_that_goes_nowhere_is_a_dab() {
    let brush = Brush { spacing: 1.0, ..Brush::default() };
    let dabs = lay(&path("M0 0H20 M100 0H120 M50 50L50 50"), &brush, &Stroke::default()).unwrap();
    let places: Vec<[f64; 2]> = dabs.positions;
    assert_eq!(places, [[0.0, 0.0], [10.0, 0.0], [20.0, 0.0], [100.0, 0.0], [110.0, 0.0], [120.0, 0.0], [50.0, 50.0]]);
    assert!(lay(&BezPath::new(), &brush, &Stroke::default()).unwrap().is_empty());
}

#[test]
fn what_no_stroke_can_be_made_of_is_refused_by_name() {
    let line = path("M0 0H100");
    let refusal = |brush: Brush, stroke: Stroke| lay(&line, &brush, &stroke).unwrap_err().message().to_owned();
    let plain = Stroke::default;
    assert!(refusal(Brush { size: 0.0, ..Brush::default() }, plain()).contains("'size'"));
    assert!(refusal(Brush { spacing: f64::NAN, ..Brush::default() }, plain()).contains("'spacing'"));
    assert!(refusal(Brush { density: 2.0, ..Brush::default() }, plain()).contains("'density'"));
    assert!(refusal(Brush { bristles: 0, ..Brush::default() }, plain()).contains("'bristles'"));
    assert!(refusal(Brush { bristles: usize::MAX / 2, ..Brush::default() }, plain()).contains("'bristles'"));
    assert!(refusal(Brush { spacing: 1e-9, ..Brush::default() }, plain()).contains("'spacing'"));
    let empty = vec![Drive::new(Input::Pressure, [])];
    assert!(refusal(Brush { flow_by: empty, ..Brush::default() }, plain()).contains("'flow_by'"));
    let uneven = Stroke { pressure: vec![0.1, 0.2], at: vec![0.0, 1.0, 2.0], ..plain() };
    assert!(refusal(Brush::default(), uneven).contains("'pressure'"));
    let broken = lay(&path("M0 0H1e999"), &Brush::default(), &plain());
    assert!(broken.is_err());
}
