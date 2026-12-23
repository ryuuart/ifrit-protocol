//! What a stroke is made of, through the crate's public interface.

use sigil_brush::kurbo::{BezPath, Shape};
use sigil_brush::{Brush, Drive, Input, ScatterOver, Spacing, Stroke, lay};

fn path(data: &str) -> BezPath {
    BezPath::from_svg(data).unwrap()
}

fn grained() -> Brush {
    Brush {
        size: 20.0,
        dab: 0.1,
        spacing: Spacing::Share(0.5),
        bristles: 6,
        scatter: 0.2,
        density: 0.6,
        size_by: vec![Drive::new(Input::Random, [0.5, 1.5])],
        ..Brush::default()
    }
}

#[test]
fn dabs_stand_a_share_of_their_own_size_apart_from_end_to_end() {
    let brush = Brush { size: 8.0, spacing: Spacing::Share(0.25), ..Brush::default() };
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
fn a_spacing_in_units_stands_whatever_the_pressure_and_only_its_own_drive_moves_it() {
    let line = path("M0 5H100");
    let steps = |brush: &Brush, stroke: &Stroke| {
        let places = lay(&line, brush, stroke).unwrap().positions;
        places.windows(2).map(|pair| pair[1][0] - pair[0][0]).collect::<Vec<_>>()
    };
    let light = Stroke { pressure: vec![0.25], ..Stroke::default() };
    let even = |steps: Vec<f64>, apart: f64| {
        assert_eq!(steps.len(), (100.0 / apart) as usize);
        assert!(steps.iter().all(|step| (step - apart).abs() < 1e-9), "{steps:?}");
    };
    let pressed = || vec![Drive::new(Input::Pressure, [0.0, 1.0])];
    let bead = Brush { size: 28.0, spacing: Spacing::Units(2.0), size_by: pressed(), ..Brush::default() };
    even(steps(&bead, &light), 2.0);
    even(steps(&Brush { spacing_by: vec![Drive::new(Input::Pressure, [4.0, 0.0])], ..bead.clone() }, &light), 6.0);
    // A drive that brings it to nothing leaves an eighth of it.
    even(steps(&Brush { spacing_by: vec![Drive::new(Input::Pressure, [0.0])], ..bead }, &light), 0.25);
}

#[test]
fn a_drive_of_the_dab_moves_neither_the_spacing_nor_the_scatter_nor_the_lanes() {
    let whole = Brush { size: 20.0, dab: 0.2, bristles: 3, scatter: 0.4, spacing: Spacing::Share(0.5), ..Brush::default() };
    let small = Brush { dab_by: vec![Drive::new(Input::Speed, [1.0, 0.25])], ..whole.clone() };
    let quick = Stroke { speed: vec![1.0], ..Stroke::default() };
    let line = path("M0 0H100");
    let (whole, small) = (lay(&line, &whole, &quick).unwrap(), lay(&line, &small, &quick).unwrap());
    assert_eq!(whole.positions, small.positions);
    assert_eq!((whole.scales[0], small.scales[0]), ([4.0, 4.0], [1.0, 1.0]));
}

#[test]
fn a_count_lays_so_many_at_each_place_over_the_radius_or_the_area_of_the_scatter() {
    let of = |scatter_over| {
        let brush = Brush { size: 10.0, spacing: Spacing::Units(5.0), scatter: 1.0, scatter_over, count: 200, ..Brush::default() };
        lay(&path("M0 0H100"), &brush, &Stroke::default()).unwrap()
    };
    let within = |dabs: &sigil_brush::Dabs| {
        assert_eq!(dabs.len(), 21 * 200);
        let reach = |index: usize| {
            let [x, y] = dabs.positions[index];
            (x - 5.0 * (index / 200) as f64).hypot(y)
        };
        assert!((0..dabs.len()).all(|index| reach(index) <= 10.0));
        (0..dabs.len()).filter(|index| reach(*index) < 5.0).count() as f64 / dabs.len() as f64
    };
    // Half the radius holds a quarter of the area.
    assert!((within(&of(ScatterOver::Radius)) - 0.5).abs() < 0.03);
    assert!((within(&of(ScatterOver::Area)) - 0.25).abs() < 0.03);

    // More at a place leaves those it had where they were, and a streak lands or misses all of them.
    let few = Brush { count: 2, scatter: 0.3, ..grained() };
    let line = path("M0 0H100");
    let one = lay(&line, &Brush { count: 1, ..few.clone() }, &Stroke::default()).unwrap();
    let two = lay(&line, &few, &Stroke::default()).unwrap();
    assert!(one.positions.iter().all(|place| two.positions.contains(place)));
    let streaked = lay(&line, &Brush { count: 2, scatter: 0.0, streak: 1.0, ..few }, &Stroke::default()).unwrap();
    assert!(!streaked.is_empty() && streaked.positions.chunks(2).all(|pair| pair[0] == pair[1]));
}

#[test]
fn a_jitter_moves_each_dab_along_the_path_by_no_more_than_its_share_of_the_spacing() {
    let brush = Brush { spacing: Spacing::Units(10.0), jitter: 0.3, ..Brush::default() };
    let dabs = lay(&path("M0 0H4000"), &brush, &Stroke::default()).unwrap();
    let aside: Vec<f64> =
        dabs.positions.iter().enumerate().map(|(step, place)| place[0] - 10.0 * step as f64).collect();
    assert!(dabs.positions.iter().all(|place| place[1] == 0.0));
    let furthest = aside.iter().fold(0.0, |most: f64, aside| most.max(aside.abs()));
    assert!(furthest <= 3.0 + 1e-9 && furthest > 2.8, "{furthest}");
    assert!((aside.iter().sum::<f64>() / aside.len() as f64).abs() < 0.3);
}

#[test]
fn what_a_jitter_takes_past_the_end_of_a_path_gathers_nowhere() {
    let brush = Brush { spacing: Spacing::Units(10.0), jitter: 1.0, count: 200, ..Brush::default() };
    let circle = sigil_brush::kurbo::Circle::new((0.0, 0.0), 50.0).to_path(1e-6);
    for (line, ends) in [(path("M0 0H100"), [[0.0, 0.0], [100.0, 0.0]]), (circle, [[50.0, 0.0]; 2])] {
        let dabs = lay(&line, &brush, &Stroke::default()).unwrap();
        for end in ends {
            let there = dabs.positions.iter().filter(|at| (at[0] - end[0]).hypot(at[1] - end[1]) < 1e-3).count();
            assert!(there < 5, "{there} dabs of {} on {end:?}", dabs.len());
        }
        assert!(dabs.positions.iter().all(|at| at[0] < 100.0 + 1e-9));
    }
}

#[test]
fn an_offset_stands_the_way_the_pen_leans_as_far_as_its_drive_says() {
    use std::f64::consts::FRAC_PI_2;
    let brush = Brush { size: 20.0, offset: 0.5, offset_by: vec![Drive::new(Input::Tilt, [0.0, 1.0])], ..Brush::default() };
    let leaning = Stroke { tilt: vec![0.5], azimuth: vec![FRAC_PI_2], ..Stroke::default() };
    let first = |stroke: &Stroke| lay(&path("M10 10H100"), &brush, stroke).unwrap().positions[0];
    let [x, y] = first(&leaning);
    assert!((x - 10.0).abs() < 1e-9 && (y - 15.0).abs() < 1e-9);
    assert_eq!(first(&Stroke { azimuth: vec![1.0], ..Stroke::default() }), [10.0, 10.0]);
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
    let dry = |streak| Brush { bristles: 1, density: 0.4, streak, spacing: Spacing::Share(0.1), ..Brush::default() };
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
        spacing: Spacing::Share(1.0),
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
fn a_speed_is_worked_out_from_when_the_hand_was_where_and_felt_a_little_late() {
    let line = path("M0 0H100");
    let brush = Brush {
        spacing: Spacing::Units(10.0),
        flow_by: vec![Drive { input: Input::Speed, factors: vec![0.0, 1.0], over: (0.0, 1000.0) }],
        ..Brush::default()
    };
    // The speed at each ten units, the start left out, where a hand at rest covers nothing.
    let speeds = |seconds: Vec<f64>, at: Vec<f64>| -> Vec<f64> {
        let stroke = Stroke { seconds, at, ..Stroke::default() };
        lay(&line, &brush, &stroke).unwrap().opacities.into_iter().map(|flow| f64::from(flow) * 1000.0).collect()
    };
    // Ten units in every fiftieth of a second are five hundred a second, once the hand is up to it.
    let steady = speeds((0..=10).map(|reading| f64::from(reading) * 0.02).collect(), Vec::new());
    for (reading, speed) in steady.iter().enumerate() {
        let settled = 500.0 * (1.0 - (-0.02 * (reading + 1) as f64 / 0.04).exp());
        assert!((speed - settled).abs() < 0.1, "{speed} is not {settled}");
    }
    // The same way read at places of its own, two of them at one time, is as fast as it would be without the first.
    let twice = speeds(vec![0.0, 1.0, 1.0, 2.0], vec![0.0, 40.0, 50.0, 100.0]);
    assert!((twice[9] - 60.0).abs() < 0.1, "{twice:?}");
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
    let brush = Brush { spacing: Spacing::Share(1.0), ..Brush::default() };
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
    assert!(refusal(Brush { spacing: Spacing::Share(f64::NAN), ..Brush::default() }, plain()).contains("'spacing'"));
    assert!(refusal(Brush { density: 2.0, ..Brush::default() }, plain()).contains("'density'"));
    assert!(refusal(Brush { bristles: 0, ..Brush::default() }, plain()).contains("'bristles'"));
    assert!(refusal(Brush { bristles: usize::MAX / 2, ..Brush::default() }, plain()).contains("'bristles'"));
    assert!(refusal(Brush { spacing: Spacing::Share(1e-9), ..Brush::default() }, plain()).contains("'spacing'"));
    assert!(refusal(Brush { spacing: Spacing::Units(0.0), ..Brush::default() }, plain()).contains("'spacing'"));
    assert!(refusal(Brush { count: 0, ..Brush::default() }, plain()).contains("'count'"));
    assert!(refusal(Brush { count: usize::MAX, bristles: 2, ..Brush::default() }, plain()).contains("'count'"));
    assert!(refusal(Brush { jitter: -0.1, ..Brush::default() }, plain()).contains("'jitter'"));
    assert!(refusal(Brush { offset: f64::INFINITY, ..Brush::default() }, plain()).contains("'offset'"));
    assert!(ScatterOver::parse("disc").unwrap_err().message().contains("radius or area"));
    let empty = vec![Drive::new(Input::Pressure, [])];
    assert!(refusal(Brush { flow_by: empty, ..Brush::default() }, plain()).contains("'flow_by'"));
    let uneven = Stroke { pressure: vec![0.1, 0.2], at: vec![0.0, 1.0, 2.0], ..plain() };
    assert!(refusal(Brush::default(), uneven).contains("'pressure'"));
    let timed = |seconds| Stroke { seconds, ..plain() };
    assert!(refusal(Brush::default(), timed(vec![1.0])).contains("'seconds'"));
    assert!(refusal(Brush::default(), timed(vec![1.0, 0.5])).contains("'seconds'"));
    assert!(refusal(Brush::default(), Stroke { speed: vec![1.0], ..timed(vec![0.0, 1.0]) }).contains("not both"));
    assert!(refusal(Brush::default(), Stroke { at: vec![0.0, 1.0, 2.0], ..timed(vec![0.0, 1.0]) }).contains("'seconds'"));
    let broken = lay(&path("M0 0H1e999"), &Brush::default(), &plain());
    assert!(broken.is_err());
}
