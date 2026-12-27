//! Several worlds on one device: each draws what it would draw if it were the
//! only one there, whatever the others show, come to show, or no longer do.

mod common;

use std::collections::BTreeMap;

use common::{Opened, SIZE, object, unlit};
use sigil_core::Color;
use sigil_world::{
    Alpha, Ambient, Camera, Environment, Instances, Light, Material, Mesh, Object, Place, Scene, Shadows, Texel, Transmission, World,
};

/// What a world shows in a frame of a number, one of each kind of scene the
/// renderer has other means for.
type Showing = fn(usize) -> Scene;

const KINDS: [(&str, Showing); 9] = [
    ("sheets", sheets),
    ("a sun", |frame| lit(frame, Light::Directional { direction: [-1.0, -2.0, -1.0], color: WARM, illuminance: 6_000.0, angular_size: 0.0, shadows: CASTING })),
    ("a lamp", |frame| lit(frame, Light::Point { position: [1.5, 3.0, 2.0], color: WARM, intensity: 200_000.0, range: None, radius: 0.0, shadows: CASTING })),
    ("a spot", |frame| {
        let (position, target, color) = ([-1.5, 3.0, 2.5], [0.0; 3], WARM);
        let cone = (0.3, 0.6);
        lit(frame, Light::Spot { position, target, color, intensity: 200_000.0, range: None, inner_cone_angle: cone.0, outer_cone_angle: cone.1, radius: 0.2, shadows: CASTING })
    }),
    ("a window", |frame| {
        lit(frame, Light::Rect { position: [0.0, 3.0, 2.0], target: [0.0; 3], width: 2.0, height: 1.0, color: WARM, intensity: 60_000.0, range: None, shadows: CASTING })
    }),
    ("glass", glass),
    ("a bloom", |frame| {
        let glowing = Material { emissive: [9.0, 4.0, 1.0], ..Material::default() };
        Scene { bloom: Some(0.3), objects: vec![turned(ball("glows", glowing, 0.5), frame), floor()], ..under_a_sky() }
    }),
    ("a panorama", |frame| {
        let around = Environment { texture: "card".to_owned(), brightness: 900.0, diffuse: 1.0, specular: 1.0, rotation: 0.3 * frame as f32, shown: true };
        let mirror = Material { metallic: 1.0, roughness: 0.2, ..Material::default() };
        Scene { environment: Some(around), objects: vec![ball("mirrors", mirror, 1.0), turned(cube(Color::WHITE), frame)], ..under_a_sky() }
    }),
    ("a crowd", crowd),
];

const WARM: Color = Color::rgb(1.0, 0.9, 0.7);
const CASTING: Option<Shadows> = Some(Shadows { samples: 32, normal_bias: None });

fn under_a_sky() -> Scene {
    Scene {
        camera: Camera { position: [0.0, 1.5, 5.0], ..Camera::default() },
        background: Color::rgb(0.2, 0.25, 0.3),
        ambient: Ambient { brightness: 200.0, ..Ambient::default() },
        ..Scene::default()
    }
}

fn floor() -> Object {
    Object { translation: [0.0, -1.0, 0.0], ..object("floor", Mesh::Box { size: [8.0, 0.1, 8.0], radius: 0.0 }, Material::default()) }
}

fn cube(color: Color) -> Object {
    let material = Material { color, roughness: 0.4, ..Material::default() };
    Object { translation: [1.2, 0.0, 0.4], ..object("cube", Mesh::Box { size: [0.8; 3], radius: 0.05 }, material) }
}

fn ball(key: &str, material: Material, radius: f32) -> Object {
    Object { translation: [-0.6, 0.0, 0.0], ..object(key, Mesh::Sphere { radius }, material) }
}

/// An object as it stands in a frame, elsewhere than in every other.
fn turned(object: Object, frame: usize) -> Object {
    let half = 0.2 + 0.15 * frame as f32;
    let [x, y, z] = object.translation;
    Object { rotation: [0.0, half.sin(), 0.0, half.cos()], translation: [x + 0.1 * frame as f32, y, z], ..object }
}

fn lit(frame: usize, light: Light) -> Scene {
    let dull = Material { color: Color::rgb(0.9, 0.3, 0.2), ..Material::default() };
    Scene { lights: vec![light], objects: vec![floor(), turned(ball("ball", dull, 0.6), frame), cube(WARM)], ..under_a_sky() }
}

/// Unlit sheets that wear a drawing, laid one over another.
fn sheets(frame: usize) -> Scene {
    let worn = Material { texture: Some("card".to_owned()), alpha: Alpha::Blend, double_sided: true, ..unlit(Color::WHITE) };
    let sheet = |index: usize| {
        let place = [0.3 * index as f32 - 0.3, 0.0, 0.5 * index as f32];
        turned(Object { translation: place, ..object(&index.to_string(), Mesh::Rectangle { width: 1.6, height: 2.0 }, worn.clone()) }, frame)
    };
    Scene { background: Color::TRANSPARENT, objects: (0..3).map(sheet).collect(), ..under_a_sky() }
}

fn glass(frame: usize) -> Scene {
    let clear = Material { roughness: 0.1, transmission: Some(Transmission { thickness: 0.5, ..Transmission::default() }), ..Material::default() };
    let behind = Object { translation: [0.3, 0.2, -1.5], ..cube(Color::rgb(0.9, 0.2, 0.1)) };
    Scene { objects: vec![turned(ball("glass", clear, 0.8), frame), behind, floor()], ..under_a_sky() }
}

/// One see-through body at many places, each in a colour of its own.
fn crowd(frame: usize) -> Scene {
    let place = |index: usize| {
        let (across, along) = (0.7 * index as f32 + 0.1 * frame as f32).sin_cos();
        Place { translation: [1.4 * across, 0.1 * index as f32 - 0.6, 1.4 * along], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] }
    };
    let colors = (0..12).map(|index| Color::rgba(0.08 * index as f32, 0.5, 1.0 - 0.08 * index as f32, 0.5)).collect();
    let many = Instances::new((0..12).map(place).collect(), Some(colors)).unwrap();
    let sheer = Material { alpha: Alpha::Blend, ..Material::default() };
    Scene { objects: vec![Object { instances: Some(many), ..object("crowd", Mesh::Sphere { radius: 0.4 }, sheer) }], ..under_a_sky() }
}

/// A world given the drawing that some of the scenes wear.
fn world(opened: &Opened) -> World {
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let texel = |x: u32, y: u32| [(8 * x) as u8, (16 * y) as u8, 200, if (x / 4 + y / 4).is_multiple_of(3) { 0 } else { 255 }];
    let card = (0..16).flat_map(|y| (0..32).flat_map(move |x| texel(x, y))).collect();
    world.set_texture("card", 32, 16, card, Texel::Color).unwrap();
    world
}

#[test]
fn each_of_many_worlds_draws_what_it_draws_when_it_stands_alone() {
    let Some(together) = Opened::new() else { return };
    let mut worlds: Vec<World> = KINDS.iter().map(|_| world(&together)).collect();
    let mut frames = vec![Vec::new(); KINDS.len()];
    for frame in 0..4 {
        for (at, (_, scene)) in KINDS.iter().enumerate() {
            frames[at].push(worlds[at].render(&scene(frame)).unwrap());
        }
    }
    for ((name, scene), frames) in KINDS.iter().zip(frames) {
        let alone = Opened::new().unwrap();
        let mut alone = world(&alone);
        for (frame, drawn) in frames.iter().enumerate() {
            assert!(*drawn == alone.render(&scene(frame)).unwrap(), "{name} in frame {frame}");
            assert!(drawn.chunks(4).any(|pixel| *pixel != drawn[..4]), "{name} shows something");
        }
        assert!(frames[0] != frames[1], "{name} moves");
    }
}

#[test]
fn a_world_among_others_draws_what_a_new_one_does_after_a_change_a_removal_and_the_same_again() {
    let Some(opened) = Opened::new() else { return };
    let mut worlds: Vec<World> = KINDS.iter().map(|_| world(&opened)).collect();
    let fewer = |scene: Scene| Scene { objects: scene.objects[1..].to_vec(), lights: Vec::new(), ..scene };
    let histories: [(&str, &dyn Fn(Showing) -> Scene); 6] = [
        ("first", &|scene| scene(0)),
        ("changed", &|scene| scene(1)),
        ("told the same", &|scene| scene(1)),
        ("with less in it", &|scene| fewer(scene(1))),
        ("told the same again", &|scene| fewer(scene(1))),
        ("whole again", &|scene| scene(0)),
    ];
    for (happened, told) in histories {
        for (world_of, (name, scene)) in worlds.iter_mut().zip(KINDS) {
            let scene = told(scene);
            let drawn = world_of.render(&scene).unwrap();
            assert!(drawn == world(&opened).render(&scene).unwrap(), "{name}, {happened}");
        }
    }
}

#[test]
fn worlds_that_come_go_and_change_their_size_leave_the_others_as_they_were() {
    let Some(opened) = Opened::new() else { return };
    let mut worlds: BTreeMap<usize, World> = (0..KINDS.len()).map(|at| (at, world(&opened))).collect();
    let mut sizes = [SIZE; KINDS.len()];
    for round in 0..2 * KINDS.len() {
        // One goes, one comes in the place of another, and one is of another size.
        let _ = worlds.remove(&(round % KINDS.len()));
        let comes = (round + 4) % KINDS.len();
        sizes[comes] = SIZE;
        let _ = worlds.insert(comes, world(&opened));
        let other = (round + 6) % KINDS.len();
        if let Some(world) = worlds.get_mut(&other) {
            sizes[other] = if sizes[other] == SIZE { 40 } else { SIZE };
            world.resize(sizes[other], SIZE).unwrap();
        }
        for (at, world_of) in &mut worlds {
            let (name, scene) = KINDS[*at];
            let mut new = world(&opened);
            new.resize(sizes[*at], SIZE).unwrap();
            assert!(world_of.render(&scene(round)).unwrap() == new.render(&scene(round)).unwrap(), "{name} in round {round}");
        }
    }
}
