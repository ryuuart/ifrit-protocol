//! Where things are in a kept scene, asked of it with no device and nothing
//! rendered, and the same after any history as of one made afresh.

mod common;

use std::f64::consts::FRAC_PI_2;

use common::histories::{Said, Told, at, ball, happen, lamp, mount, thing};
use fastrand::Rng;
use sigil_core::Color;
use sigil_world::{Error, KeptScene, NodeId, Placing, Rotation};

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
