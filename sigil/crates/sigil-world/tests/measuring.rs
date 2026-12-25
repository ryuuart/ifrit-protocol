//! Where things are in a kept scene, asked of it with nothing rendered: what
//! follows by hand, what a device draws there, and after any history what a
//! scene made afresh answers.

mod common;

use std::cell::Cell;
use std::collections::HashMap;
use std::f64::consts::FRAC_PI_2;

use common::histories::{Look, Said, Told, at, ball, happen, lamp, mount, thing};
use common::{Opened, SIZE, middle, pixel, unlit};
use fastrand::Rng;
use sigil_core::Color;
use sigil_world::{
    Camera, Error, Instances, Intersection, KeptScene, Material, Mesh, NodeId, Place, Placing, Projected, Property, Ray, Rotation, Setting, Tonemap, World,
};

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
fn a_ray_with_no_perspective_starts_on_the_plane_of_the_camera_however_far_off_is_still_seen() {
    for (near, starts) in [(0.1, 5.0), (0.0, 5.0), (-2.0, 7.0)] {
        for far in [10.0, 1.0e3, 1.0e5, 1.0e6, 1.0e7] {
            let mut scene = KeptScene::new();
            let _ = mount(&mut scene, None, vec![painted(Mesh::Sphere { radius: 1.0 }, Color::WHITE, false, None)]);
            let camera = Camera { position: [0.0, 0.0, 5.0], target: [0.0; 3], orthographic: Some(4.0), near, far, ..Camera::default() };
            let _ = mount(&mut scene, None, vec![Said::Camera(camera)]);
            let Ray { origin, direction } = scene.ray([48.0, 16.0], [64.0, 64.0]).unwrap();
            assert_eq!((origin, direction), ([1.0, 1.0, starts], [0.0, 0.0, -1.0]), "near {near}, far {far}");
            let met = scene.raycast_from([32.0, 32.0], [64.0, 64.0]).unwrap();
            assert!((met[0].distance - (starts - 1.0)).abs() < 1.0e-5, "{} away, near {near}, far {far}", met[0].distance);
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
fn a_point_exactly_beside_the_camera_is_told_as_off_the_frame_on_the_side_it_is_on() {
    let mut scene = KeptScene::new();
    let _ = mount(&mut scene, None, vec![Said::Camera(Camera { position: [0.0, 0.0, 5.0], ..Camera::default() })]);
    for (point, right, down) in [([0.0, 1.0, 5.0], None, Some(false)), ([0.0, -1.0, 5.0], None, Some(true)), ([1.0, 0.0, 5.0], Some(true), None),
        ([-1.0, 0.0, 5.0], Some(false), None), ([2.0, 1.0, 5.0], Some(true), Some(false)), ([0.0, 0.0, 5.0], None, None)] {
        let Projected { at: [x, y], in_front } = scene.project(point, [640.0, 360.0]).unwrap();
        assert!(!in_front && x.is_finite() && y.is_finite());
        assert!(!(0.0..=640.0).contains(&x) || !(0.0..=360.0).contains(&y), "{point:?} at {x}, {y}");
        assert!(right.is_none_or(|right| right == (x > 640.0)) && down.is_none_or(|down| down == (y > 360.0)), "{point:?} at {x}, {y}");
    }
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

fn boxed(scene: &KeptScene, node: NodeId, min: [f32; 3], max: [f32; 3]) {
    let bounds = scene.bounds(node).unwrap();
    near(bounds.min, min);
    near(bounds.max, max);
}

#[test]
fn the_box_of_a_group_holds_all_it_holds_after_one_of_them_moves() {
    let mut scene = KeptScene::new();
    let cube = || thing(Look { mesh: Mesh::Box { size: [1.0; 3], radius: 0.0 }, ..ball(1.0, Color::WHITE) });
    let inner = Said::Group(vec![cube(), Said::Light(lamp([99.0; 3], 1.0))]);
    let named = mount(&mut scene, None, vec![Said::Group(vec![cube(), inner, Said::Group(Vec::new())])]);
    let [outer, one, group, other, _, empty] = named[..] else { panic!("six things") };
    boxed(&scene, outer, [-0.5; 3], [0.5; 3]);
    let _ = scene.place(&[(other, at([2.0, 0.0, 0.0])), (group, turned([0.0; 3], [0.0, 0.0, FRAC_PI_2], [1.0, 3.0, 1.0]))]).unwrap();
    // It is as wide as 3 where it lies, turned a quarter about z.
    boxed(&scene, other, [-1.5, 1.5, -0.5], [1.5, 2.5, 0.5]);
    boxed(&scene, outer, [-1.5, -0.5, -0.5], [1.5, 2.5, 0.5]);
    let _ = scene.place(&[(outer, at([10.0, 0.0, 0.0])), (one, at([0.0, -5.0, 0.0]))]).unwrap();
    boxed(&scene, outer, [8.5, -5.5, -0.5], [11.5, 2.5, 0.5]);
    // What holds nothing that takes up room is a point.
    let _ = scene.place(&[(empty, at([1.0, 2.0, 3.0]))]).unwrap();
    boxed(&scene, empty, [11.0, 2.0, 3.0], [11.0, 2.0, 3.0]);
    // Many of one body take up all their places.
    let place = |x: f32| Place { translation: [x, 0.0, 0.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [2.0; 3] };
    let many = Instances::new(vec![place(-4.0), place(1.0)], None).unwrap();
    let _ = scene.set(vec![(one, Property::Instances(Some(many)))]).unwrap();
    boxed(&scene, one, [5.0, -6.0, -1.0], [12.0, -4.0, 1.0]);
    scene.release(&[group]).unwrap();
    boxed(&scene, outer, [5.0, -6.0, -1.0], [12.0, -4.0, 1.0]);
    assert_eq!(scene.bounds(other), Err(Error::Unknown(other)));
}

/// A body to mount in a material of its own, seen from both sides or one.
fn painted(mesh: Mesh, color: Color, double_sided: bool, instances: Option<Instances>) -> Said {
    thing(Look { mesh, material: Material { double_sided, ..unlit(color) }, instances })
}

fn sheet() -> Mesh {
    Mesh::Rectangle { width: 2.0, height: 2.0 }
}

/// Straight along z from a point.
fn along_z(x: f32, y: f32, z: f32) -> Ray {
    Ray { origin: [x, y, z], direction: [0.0, 0.0, -1.0] }
}

#[test]
fn a_ray_meets_bodies_the_nearest_first_each_once_where_it_is_met_first() {
    let mut scene = KeptScene::new();
    let named = mount(&mut scene, None, vec![thing(ball(1.0, Color::WHITE)); 3]);
    let _ = scene.place(&[(named[0], at([0.0, 0.0, -9.0])), (named[1], at([0.3, 0.0, 0.0])), (named[2], at([5.0, 0.0, 0.0]))]).unwrap();
    let met = scene.raycast(&along_z(0.3, 0.0, 5.0)).unwrap();
    assert_eq!(met.iter().map(|met| met.body).collect::<Vec<_>>(), [named[1], named[0]]);
    near([met[0].distance, 0.0, 0.0], [4.0, 0.0, 0.0]);
    near(met[0].point, [0.3, 0.0, 1.0]);
    near(met[0].normal, [0.0, 0.0, 1.0]);
    assert_eq!(met[0].instance, None);
    // Nothing is met beside them, past where the ray starts, or by a ray that starts within one, whose back is not seen.
    assert_eq!(scene.raycast(&along_z(0.0, 3.0, 5.0)).unwrap(), []);
    assert_eq!(scene.raycast(&along_z(0.0, 0.0, -20.0)).unwrap(), []);
    assert_eq!(scene.raycast(&along_z(0.3, 0.0, 0.0)).unwrap().len(), 1);
    // How long the way was given says nothing of how far off a body is.
    let long = Ray { origin: [0.3, 0.0, 5.0], direction: [0.0, 0.0, -20.0] };
    assert_eq!(scene.raycast(&long).unwrap(), met);
    let nowhere = Ray { origin: [0.0; 3], direction: [0.0; 3] };
    assert!(scene.raycast(&nowhere).unwrap_err().to_string().contains("goes some way"));
}

#[test]
fn a_ray_passes_over_what_is_not_seen_from_where_it_starts() {
    let mut scene = KeptScene::new();
    let single = mount(&mut scene, None, vec![Said::Group(vec![painted(sheet(), Color::WHITE, false, None)])]);
    let double = mount(&mut scene, None, vec![painted(sheet(), Color::WHITE, true, None)])[0];
    let _ = scene.place(&[(double, at([0.0, 0.0, -3.0]))]).unwrap();
    let from_behind = Ray { origin: [0.1, 0.2, -9.0], direction: [0.0, 0.0, 1.0] };
    let met = scene.raycast(&from_behind).unwrap();
    assert_eq!(met.iter().map(|met| met.body).collect::<Vec<_>>(), [double]);
    // The side that is met is the one the way it faces is told of.
    near(met[0].normal, [0.0, 0.0, -1.0]);
    let bodies = |scene: &KeptScene| scene.raycast(&along_z(0.1, 0.2, 5.0)).unwrap().iter().map(|met| met.body).collect::<Vec<_>>();
    assert_eq!(bodies(&scene), [single[1], double]);
    // One that is flattened to a line is not there, and one that was let go is no more.
    let _ = scene.place(&[(single[0], turned([0.0; 3], [0.0; 3], [1.0, 0.0, 1.0]))]).unwrap();
    assert_eq!(bodies(&scene), [double]);
    scene.release(&[double]).unwrap();
    assert_eq!(bodies(&scene), []);
}

#[test]
fn a_ray_names_the_place_at_which_it_meets_one_of_many() {
    let mut scene = KeptScene::new();
    let place = |x: f32, z: f32| Place { translation: [x, 0.0, z], rotation: [0.0, 0.0, 0.0, 1.0], scale: [0.5; 3] };
    let many = Instances::new(vec![place(-3.0, 0.0), place(0.0, -4.0), place(0.0, 0.0)], None).unwrap();
    let named = mount(&mut scene, None, vec![Said::Group(vec![thing(Look { instances: Some(many), ..ball(1.0, Color::WHITE) })])]);
    let _ = scene.place(&[(named[0], turned([1.0, 0.0, 0.0], [0.0; 3], [2.0; 3]))]).unwrap();
    let met = scene.raycast(&along_z(1.0, 0.0, 10.0)).unwrap();
    assert_eq!(met.iter().map(|met| (met.body, met.instance)).collect::<Vec<_>>(), [(named[1], Some(2)), (named[1], Some(1))]);
    near([met[0].distance, met[1].distance, 0.0], [9.0, 17.0, 0.0]);
}

#[test]
fn the_way_a_leaning_surface_faces_stays_square_to_it_under_an_uneven_scale() {
    let mut scene = KeptScene::new();
    let sheet = mount(&mut scene, None, vec![Said::Group(vec![painted(sheet(), Color::WHITE, false, None)])]);
    // A sheet that leans back by an eighth of a turn, drawn out to twice its depth, rises 1 for every 2 it goes back.
    let _ = scene.place(&[(sheet[1], turned([0.0; 3], [-FRAC_PI_2 / 2.0, 0.0, 0.0], [1.0; 3]))]).unwrap();
    let _ = scene.place(&[(sheet[0], turned([0.0; 3], [0.0; 3], [1.0, 1.0, 2.0]))]).unwrap();
    let met = scene.raycast(&along_z(0.0, 0.0, 5.0)).unwrap();
    near(met[0].normal, [0.0, 2.0 / 5.0_f32.sqrt(), 1.0 / 5.0_f32.sqrt()]);
}

#[test]
fn a_ray_between_two_triangles_or_through_a_corner_meets_the_surface() {
    let mut scene = KeptScene::new();
    let _ = mount(&mut scene, None, vec![painted(sheet(), Color::WHITE, false, None)]);
    let camera = Camera { position: [0.37, -0.21, 7.3], target: [0.37, -0.21, 0.0], ..Camera::default() };
    let _ = mount(&mut scene, None, vec![Said::Camera(camera)]);
    for step in 0..=1000 {
        let across = step as f32 / 500.0 - 1.0;
        // Both ways across the sheet, one of which is the side its two triangles share, and its corners.
        for point in [[across, across, 0.0], [across, -across, 0.0]] {
            let seen = scene.project(point, [900.0, 700.0]).unwrap().at;
            let edge = step == 0 || step == 1000;
            assert!(edge || scene.raycast_from(seen, [900.0, 700.0]).unwrap().len() == 1, "missed at {point:?}");
            let straight = scene.raycast(&along_z(point[0], point[1], 3.0)).unwrap();
            assert_eq!(straight.len(), 1, "missed at {point:?}");
        }
    }
}

const COLORS: [Color; 6] = [Color::rgb(1.0, 0.0, 0.0), Color::rgb(0.0, 1.0, 0.0), Color::rgb(0.0, 0.0, 1.0), Color::rgb(1.0, 1.0, 0.0),
    Color::rgb(0.0, 1.0, 1.0), Color::rgb(1.0, 0.0, 1.0)];

#[test]
fn a_ray_meets_a_triangle_however_small_it_is() {
    for side in [1.0e-2f32, 3.0e-4, 1.0e-6] {
        let positions = vec![[0.0; 3], [side.into(), 0.0, 0.0], [0.0, side.into(), 0.0]];
        let mesh = Mesh::triangles(positions, None, vec![[0.0; 2]; 3], vec![0, 1, 2]).unwrap();
        let mut scene = KeptScene::new();
        let _ = mount(&mut scene, None, vec![painted(mesh, Color::WHITE, false, None)]);
        let met = scene.raycast(&along_z(side / 4.0, side / 4.0, 1.0)).unwrap();
        assert_eq!(met.iter().map(|met| met.normal).collect::<Vec<_>>(), [[0.0, 0.0, 1.0]], "a side of {side}");
    }
}

/// At how many pixels of a frame another body is drawn than is met first, each
/// known by its colour, with every body that is met told to `met_at`.
fn drawn_otherwise(world: &mut World, scene: &mut KeptScene, bodies: &[NodeId], met_at: &mut [u32; 6]) -> u32 {
    let frame = world.render_kept(scene).unwrap();
    let mut differs = 0;
    for y in 0..SIZE {
        for x in 0..SIZE {
            let shown = pixel(&frame, x, y);
            let met = scene.raycast_from([x as f32 + 0.5, y as f32 + 0.5], [SIZE as f32; 2]).unwrap();
            let body = met.first().map(|met| bodies.iter().position(|body| *body == met.body).unwrap());
            let want = body.map_or(Color::BLACK, |body| COLORS[body]);
            body.into_iter().for_each(|body| met_at[body] += 1);
            // Where two meet a pixel is part of each, and is neither's colour.
            let whole = shown[..3].iter().all(|part| *part < 8 || *part > 247);
            let same = common::near(shown, [want.r, want.g, want.b, 1.0].map(|part| (part * 255.0) as u8));
            differs += u32::from(whole && !same);
        }
    }
    differs
}

#[test]
fn what_is_met_at_each_pixel_is_what_is_drawn_there() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let place = |x: f32| Place { translation: [x, 0.3, 0.0], rotation: [0.2, 0.0, 0.3, 1.0], scale: [1.0, 1.6, 0.7] };
    let many = Instances::new(vec![place(-0.8), place(0.6)], None).unwrap();
    let point = [[-1.0, -1.0, 0.0], [1.0, -1.0, 0.3], [0.0, 1.0, -0.2]];
    let triangle = Mesh::Triangles {
        positions: point.into(),
        normals: [[0.0, 0.0, 1.0]; 3].into(),
        uvs: [[0.0; 2]; 3].into(),
        indices: [0, 1, 2].into(),
    };
    let mut met_at = [0; 6];
    for seed in 0..24 {
        let mut chance = Rng::with_seed(seed);
        let [red, green, blue, yellow, cyan, pink] = COLORS;
        let bodies = vec![
            painted(Mesh::Sphere { radius: 0.7 }, red, false, None),
            painted(Mesh::Box { size: [1.4, 0.5, 0.9], radius: 0.1 }, green, false, Some(many.clone())),
            painted(sheet(), blue, false, None),
            painted(triangle.clone(), yellow, true, None),
            painted(Mesh::Torus { minor: 0.2, major: 0.8 }, cyan, false, None),
            painted(Mesh::Cylinder { radius: 0.4, height: 1.1 }, pink, true, None),
        ];
        let mut scene = KeptScene::new();
        scene.set_setting(Setting { background: Color::BLACK, tonemap: Tonemap::None, ..Setting::default() }).unwrap();
        // Of every other scene the camera is so near that some of it is cut off, and of one in three it has no perspective.
        let camera = Camera {
            position: [0.5, 0.8, 4.0],
            near: if seed % 2 == 0 { 0.1 } else { 3.6 },
            far: 4.6,
            fov: 1.0,
            orthographic: (seed % 3 == 0).then_some(4.0),
            ..Camera::default()
        };
        let named = mount(&mut scene, None, vec![Said::Group(bodies), Said::Camera(camera)]);
        let mut part = |most: f32| (2.0 * chance.f32() - 1.0) * most;
        let mut places = vec![(named[0], turned([0.0; 3], [part(0.4).into(), part(0.4).into(), 0.0], [1.2, 0.8, 1.0]))];
        for (index, body) in named[1..7].iter().enumerate() {
            // Some are mirrored.
            let side = if part(1.0) > 0.0 && index != 0 { -1.0 } else { 1.0 };
            let turns = [part(3.0).into(), part(3.0).into(), part(3.0).into()];
            places.push((*body, turned([part(1.1), part(1.1), part(1.1)], turns, [side, 1.0, 1.0])));
        }
        let _ = scene.place(&places).unwrap();
        let differs = drawn_otherwise(&mut world, &mut scene, &named[1..7], &mut met_at);
        assert!(differs < 10, "scene {seed} is met otherwise than it is drawn at {differs} pixels");
    }
    assert!(met_at.iter().all(|met| *met > 500), "each is met somewhere: {met_at:?}");
}

#[test]
fn a_body_that_a_scale_of_0_flattens_is_met_where_it_is_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let place = |x: f32| Place { translation: [x, 0.0, 0.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0, 1.0, 0.0] };
    let many = Instances::new(vec![place(-1.2), place(1.2)], None).unwrap();
    let mut met_at = [0; 6];
    for seed in 0..12 {
        let mut chance = Rng::with_seed(seed);
        let [red, green, blue, yellow, cyan, pink] = COLORS;
        let cube = Mesh::Box { size: [0.9; 3], radius: 0.0 };
        let mut scene = KeptScene::new();
        scene.set_setting(Setting { background: Color::BLACK, tonemap: Tonemap::None, ..Setting::default() }).unwrap();
        let camera = Camera { position: [0.5, 0.8, 4.0], fov: 1.0, ..Camera::default() };
        let named = mount(&mut scene, None, vec![
            painted(Mesh::Sphere { radius: 0.6 }, red, false, None),
            painted(cube.clone(), green, false, None),
            painted(sheet(), blue, false, None),
            painted(Mesh::Box { size: [0.5; 3], radius: 0.0 }, yellow, false, Some(many.clone())),
            Said::Group(vec![painted(cube, cyan, false, None), painted(Mesh::Torus { minor: 0.2, major: 0.5 }, pink, true, None)]),
            Said::Camera(camera),
        ]);
        let mut part = |most: f32| (2.0 * chance.f32() - 1.0) * most;
        let mut somewhere = |scale| turned([part(1.0), part(1.0), part(1.0)], [part(1.2).into(), part(1.2).into(), part(1.2).into()], scale);
        // Beside each other, since of two in one plane which is drawn over the other is the renderer's to say.
        let mut beside = |x: f32| Placing { position: [x, 0.0, 0.0], ..somewhere([1.0; 3]) };
        let (held_at, ring_at) = (beside(-0.8), beside(0.8));
        let (ball, cube, sheet, dots, group, held, ring) = (named[0], named[1], named[2], named[3], named[4], named[5], named[6]);
        let _ = scene.place(&[
            (ball, somewhere([1.0, 1.0, 0.0])),
            (cube, somewhere([1.0, 0.0, 1.0])),
            // One that has no depth to lose, and is seen from the front for being mirrored twice.
            (sheet, somewhere([-0.6, -0.6, 0.0])),
            (dots, somewhere([1.0; 3])),
            // What it holds is turned and then flattened, all in one plane.
            (group, somewhere([1.0, 1.0, 0.0])),
            (held, held_at),
            (ring, ring_at),
        ]).unwrap();
        let differs = drawn_otherwise(&mut world, &mut scene, &[ball, cube, sheet, dots, held, ring], &mut met_at);
        assert!(differs < 10, "scene {seed} is met otherwise than it is drawn at {differs} pixels");
    }
    assert!(met_at.iter().all(|met| *met > 200), "each is met somewhere: {met_at:?}");
}

#[test]
fn a_body_with_no_depth_left_faces_as_its_sheet_does_and_one_with_no_width_either_is_not_met() {
    let mut scene = KeptScene::new();
    let shapes = [sheet(), Mesh::Box { size: [1.0; 3], radius: 0.0 }, Mesh::Sphere { radius: 0.5 }, Mesh::Torus { minor: 0.2, major: 0.4 }];
    for shape in shapes {
        for double_sided in [false, true] {
            let body = mount(&mut scene, None, vec![painted(shape.clone(), Color::WHITE, double_sided, None)])[0];
            let seen = |scene: &KeptScene, across: f32| scene.raycast(&along_z(across, 0.1, 5.0)).unwrap();
            let across = 0.35;
            for (turn, z) in [(0.0, 1.0), (0.7, 0.7_f32.cos())] {
                let _ = scene.place(&[(body, turned([0.0; 3], [0.0, turn, 0.0], [1.0, 1.0, 0.0]))]).unwrap();
                let met = seen(&scene, across);
                assert_eq!(met.len(), 1, "{shape:?} turned by {turn}");
                near(met[0].normal, [turn.sin() as f32, 0.0, z]);
                near(met[0].point, [across, 0.1, -across * (turn as f32).tan()]);
            }
            for scale in [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0; 3]] {
                let _ = scene.place(&[(body, turned([across, 0.1, 0.0], [0.4, 0.7, 0.2], scale))]).unwrap();
                assert_eq!(seen(&scene, across), []);
            }
            // However small, what has all its sides is met.
            let _ = scene.place(&[(body, turned([across, 0.1, 0.0], [0.4, 0.7, 0.2], [1.0e-15; 3]))]).unwrap();
            if !matches!(shape, Mesh::Torus { .. }) {
                assert_eq!(seen(&scene, across).len(), 1, "{shape:?}");
            }
            scene.release(&[body]).unwrap();
        }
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

#[test]
fn after_any_history_a_ray_meets_what_it_meets_in_a_scene_made_afresh() {
    let met = Cell::new(0);
    over_histories(|chance, scene, afresh, pairs, _| {
        let names: HashMap<NodeId, NodeId> = pairs.iter().copied().collect();
        for _ in 0..4 {
            let mut point = || [0.0; 3].map(|_: f32| 3.0 * chance.f32() - 1.5);
            let (start, end) = (point(), point());
            let ray = Ray { origin: start.map(|part| part * 3.0), direction: [0, 1, 2].map(|axis| end[axis] - 3.0 * start[axis]) };
            let here = scene.raycast(&ray).unwrap();
            met.set(met.get() + here.len());
            let there: Vec<_> = here.iter().map(|met| Intersection { body: names[&met.body], ..*met }).collect();
            assert_eq!(there, afresh.raycast(&ray).unwrap());
            assert_eq!(scene.raycast_from([30.0, 20.0], [90.0, 60.0]).unwrap().len(), afresh.raycast_from([30.0, 20.0], [90.0, 60.0]).unwrap().len());
        }
    });
    assert!(met.get() > 100, "the rays met {}", met.get());
}

#[test]
fn after_any_history_a_thing_takes_up_what_it_does_in_a_scene_made_afresh() {
    over_histories(|_, scene, afresh, pairs, _| {
        for (here, there) in pairs {
            match scene.bounds(*here) {
                Ok(bounds) => assert_eq!(Ok(bounds), afresh.bounds(*there)),
                Err(error) => assert!(matches!(error, Error::NoSpace { .. })),
            }
        }
    });
}
