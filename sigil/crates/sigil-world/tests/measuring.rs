//! Where things are in a kept scene, asked of it with nothing rendered: what
//! follows by hand, what a device draws there, and after any history what a
//! scene made afresh answers.

mod common;

use std::f64::consts::FRAC_PI_2;

use common::histories::{Look, Said, Told, at, ball, happen, lamp, mount, thing};
use common::{Opened, SIZE, middle, unlit};
use fastrand::Rng;
use sigil_core::Color;
use sigil_world::{Camera, Error, KeptScene, NodeId, Placing, Projected, Ray, Rotation};

fn turned(position: [f32; 3], turns: [f64; 3], scale: [f32; 3]) -> Placing {
    Placing { position, rotation: Rotation::Turns(turns), scale }
}

fn near(got: [f32; 3], want: [f32; 3]) {
    let apart = got.iter().zip(want).map(|(got, want)| (got - want).abs()).fold(0.0, f32::max);
    let size = want.iter().fold(1.0, |most: f32, part| most.max(part.abs()));
    assert!(apart <= 2.0e-5 * size, "{got:?} and not {want:?}");
}

/// Three groups in each other with a ball in the last, by name.
fn nested(scene: &mut KeptScene) -> Vec<NodeId> {
    let inner = Said::Group(vec![thing(ball(0.5, Color::WHITE))]);
    mount(scene, None, vec![Said::Group(vec![Said::Group(vec![inner])])])
}

#[test]
fn a_body_three_groups_deep_is_where_the_product_of_their_places_takes_it() {
    let mut scene = KeptScene::new();
    let [outer, middle, inner, body] = nested(&mut scene)[..] else { panic!("three groups and a body") };
    let places = [
        (outer, turned([10.0, 0.0, 0.0], [0.0, 0.0, FRAC_PI_2], [2.0; 3])),
        (middle, turned([1.0, 0.0, 0.0], [0.0, FRAC_PI_2, 0.0], [1.0, 3.0, 1.0])),
        (inner, turned([0.0, 1.0, 0.0], [FRAC_PI_2, 0.0, 0.0], [1.0; 3])),
        (body, at([0.0, 0.0, 1.0])),
    ];
    let _ = scene.place(&places).unwrap();
    // The body's (0, 0, 1) is turned about x to (0, -1, 0) and moved to (0, 0, 0). Scaled, turned about y and moved it is
    // (1, 0, 0), twice that (2, 0, 0), turned about z (0, 2, 0), and moved (10, 2, 0).
    near(scene.to_global(body, [0.0; 3]).unwrap(), [10.0, 2.0, 0.0]);
    near(scene.to_global(inner, [0.0; 3]).unwrap(), [4.0, 2.0, 0.0]);
    near(scene.to_global(outer, [1.0, 0.0, 0.0]).unwrap(), [10.0, 2.0, 0.0]);
    // It is true of the write before it, with nothing rendered between.
    let _ = scene.place(&[(outer, at([0.0; 3])), (body, at([0.0; 3]))]).unwrap();
    near(scene.to_global(body, [0.0; 3]).unwrap(), [1.0, 3.0, 0.0]);
}

#[test]
fn a_point_taken_to_a_things_own_space_and_back_is_that_point() {
    let mut scene = KeptScene::new();
    let nodes = nested(&mut scene);
    let places: Vec<_> = nodes.iter().map(|node| (*node, turned([1.0, 2.0, -3.0], [0.3, 1.1, -2.0], [1.5, 0.5, -2.0]))).collect();
    let _ = scene.place(&places).unwrap();
    for node in nodes {
        near(scene.to_global(node, scene.to_local(node, [4.0, 5.0, 6.0]).unwrap()).unwrap(), [4.0, 5.0, 6.0]);
        near(scene.to_local(node, scene.to_global(node, [0.4, 0.5, 0.6]).unwrap()).unwrap(), [0.4, 0.5, 0.6]);
    }
}

#[test]
fn what_has_no_space_or_was_let_go_is_refused() {
    let mut scene = KeptScene::new();
    let nodes = nested(&mut scene);
    let light = mount(&mut scene, None, vec![Said::Light(lamp([1.0; 3], 100.0))])[0];
    assert_eq!(scene.to_global(light, [0.0; 3]), Err(Error::NoSpace { node: light, is: "a light" }));
    // One flattened by what holds it is somewhere, but no point of it is at one of the scene.
    let _ = scene.place(&[(nodes[1], turned([1.0, 0.0, 0.0], [0.0; 3], [1.0, 0.0, 1.0]))]).unwrap();
    near(scene.to_global(nodes[3], [0.0, 9.0, 0.0]).unwrap(), [1.0, 0.0, 0.0]);
    assert_eq!(scene.to_local(nodes[3], [0.0; 3]), Err(Error::Flattened(nodes[3])));
    scene.release(&nodes[..1]).unwrap();
    assert_eq!(scene.to_global(nodes[3], [0.0; 3]), Err(Error::Unknown(nodes[3])));
}

/// Cameras of each kind, none of which looks along an axis.
fn cameras() -> [Camera; 3] {
    let camera = Camera { position: [2.0, 3.0, 6.0], target: [0.2, 0.1, -0.3], fov: 0.7, ..Camera::default() };
    let flat = Camera { orthographic: Some(5.0), ..camera.clone() };
    // One with no perspective may show what is behind it.
    [camera, flat.clone(), Camera { near: -20.0, ..flat }]
}

#[test]
fn a_ray_through_where_a_point_is_seen_goes_through_the_point() {
    let mut scene = KeptScene::new();
    let arm = mount(&mut scene, None, vec![Said::Group(cameras().map(Said::Camera).to_vec())]);
    let _ = scene.place(&[(arm[0], turned([1.0, -1.0, 0.5], [0.3, 0.4, 0.2], [1.0; 3]))]).unwrap();
    let size = [300.0, 200.0];
    for camera in &arm[1..] {
        scene.look_through(Some(*camera)).unwrap();
        for point in [[0.0; 3], [1.0, 0.5, -0.5], [-0.7, 0.9, 1.1]] {
            let Projected { at, in_front } = scene.project(point, size).unwrap();
            assert!(in_front && at[0] > 0.0 && at[0] < 300.0 && at[1] > 0.0 && at[1] < 200.0, "{at:?}");
            let Ray { origin, direction } = scene.ray(at, size).unwrap();
            let along: f32 = (0..3).map(|axis| (point[axis] - origin[axis]) * direction[axis]).sum();
            assert!(along > 0.0);
            near([0, 1, 2].map(|axis| origin[axis] + direction[axis] * along), point);
        }
    }
}

#[test]
fn a_point_is_seen_by_how_high_and_wide_the_frame_is_and_is_in_front_or_not() {
    let mut scene = KeptScene::new();
    // A quarter turn takes in as far up as it is away, and no camera is as one that says nothing, five units off.
    let camera = Camera { position: [0.0, 0.0, 5.0], fov: FRAC_PI_2 as f32, near: 1.0, ..Camera::default() };
    let _ = mount(&mut scene, None, vec![Said::Camera(camera)]);
    let seen = |point| scene.project(point, [400.0, 200.0]).unwrap();
    assert_eq!(seen([0.0; 3]), Projected { at: [200.0, 100.0], in_front: true });
    let Projected { at: [x, y], .. } = seen([5.0, 5.0, 0.0]);
    assert!((x - 300.0).abs() < 1.0e-3 && y.abs() < 1.0e-3, "{x}, {y}");
    // As near as its near is in front, nearer is not, nor is what is behind it, and beside it there are numbers too.
    let fronts = [4.0, 4.01, 5.0, 9.0].map(|z| seen([0.5, 0.0, z]));
    assert_eq!(fronts.map(|seen| seen.in_front), [true, false, false, false]);
    assert!(fronts.iter().all(|seen| seen.at.iter().all(|part| part.is_finite())));
    assert!(scene.project([0.0; 3], [400.0, 0.0]).unwrap_err().to_string().contains("shows no scene"));
}

#[test]
fn a_point_is_seen_on_the_pixels_where_a_body_there_is_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = KeptScene::new();
    let dot = Look { material: unlit(Color::WHITE), ..ball(0.25, Color::WHITE) };
    let things = [Said::Group(vec![thing(dot)])].into_iter().chain(cameras().map(Said::Camera));
    let named = mount(&mut scene, None, things.collect());
    for (camera, place) in named[2..].iter().zip([[0.9, 0.2, -1.0], [-0.8, 0.6, 0.5], [0.3, -1.1, 0.4]]) {
        scene.look_through(Some(*camera)).unwrap();
        let _ = scene.place(&[(named[0], turned([0.3, 0.1, 0.0], [0.5, 1.0, 0.2], [1.2; 3])), (named[1], at(place))]).unwrap();
        let [x, y] = scene.project(scene.to_global(named[1], [0.0; 3]).unwrap(), [SIZE as f32; 2]).unwrap().at;
        let [across, down] = middle(&world.render_kept(&mut scene).unwrap());
        assert!((x - across).abs() < 0.6 && (y - down).abs() < 0.6, "{x}, {y} and drawn at {across}, {down}");
    }
}

/// Has anything happen to scenes, and compares what each answers with what
/// one made afresh of the same things does, by the names in both.
fn over_histories(compare: impl Fn(&mut Rng, &KeptScene, &KeptScene, &[(NodeId, NodeId)], &Told)) {
    for seed in 0..40 {
        let mut chance = Rng::with_seed(seed);
        let (mut scene, mut told) = (KeptScene::new(), Told::default());
        for _ in 0..12 {
            for _ in 0..chance.usize(1..6) {
                happen(&mut chance, &mut scene, &mut told);
            }
            if scene.camera().is_err() {
                continue;
            }
            let (afresh, names) = told.afresh();
            let mut pairs: Vec<_> = names.into_iter().collect();
            pairs.sort();
            compare(&mut chance, &scene, &afresh, &pairs, &told);
        }
    }
}

#[test]
fn after_any_history_a_thing_is_where_it_is_in_a_scene_made_afresh() {
    over_histories(|_, scene, afresh, pairs, _| {
        for (here, there) in pairs {
            for point in [[0.0; 3], [1.0, -2.0, 0.5]] {
                match scene.to_global(*here, point) {
                    Ok(at) => assert_eq!(Ok(at), afresh.to_global(*there, point)),
                    Err(error) => assert!(matches!(error, Error::NoSpace { .. })),
                }
            }
        }
    });
}

#[test]
fn after_any_history_a_point_is_seen_where_a_scene_made_afresh_shows_it() {
    over_histories(|chance, scene, afresh, _, _| {
        let point = [0.0; 3].map(|_: f32| 4.0 * chance.f32() - 2.0);
        let at = [chance.f32() * 90.0, chance.f32() * 60.0];
        let size = [90.0, 60.0];
        assert_eq!(scene.project(point, size), afresh.project(point, size));
        assert_eq!(scene.ray(at, size), afresh.ray(at, size));
    });
}
