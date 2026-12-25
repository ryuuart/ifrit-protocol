//! A world that has drawn other scenes draws one as a new world does.

mod common;

use common::{Opened, SIZE, object};
use sigil_core::Color;
use sigil_world::{Alpha, Ambient, Instances, Material, Mesh, Object, Place, Scene, Texel, Transmission, World};

/// The two kinds of surface that are drawn one after another, the farthest
/// first: one the frame is seen through, and one laid over it.
fn seen_through(color: Color) -> [Material; 2] {
    let plain = Material { color, roughness: 0.2, ..Material::default() };
    [
        Material { transmission: Some(Transmission::default()), ..plain.clone() },
        Material { alpha: Alpha::Blend, ..plain },
    ]
}

const RED: Color = Color::rgba(1.0, 0.2, 0.2, 0.6);
const GREEN: Color = Color::rgba(0.2, 1.0, 0.2, 0.6);
const BLUE: Color = Color::rgba(0.2, 0.2, 1.0, 0.6);

const HERE: Place = Place { translation: [0.0; 3], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };

fn ball(key: &str, material: Material, at: [f32; 3]) -> Object {
    Object { translation: at, ..object(key, Mesh::Sphere { radius: 1.0 }, material) }
}

fn lit(objects: Vec<Object>) -> Scene {
    Scene {
        background: Color::rgba(0.7, 0.7, 0.7, 1.0),
        ambient: Ambient { brightness: 900.0, ..Ambient::default() },
        objects,
        ..Scene::default()
    }
}

/// Draws `scenes` one after another and says where a frame is not what a new
/// world draws of its scene.
fn differing(opened: &Opened, scenes: &[Scene]) -> Vec<usize> {
    let mut kept = opened.world(SIZE, SIZE).unwrap();
    scenes
        .iter()
        .enumerate()
        .filter(|(_, scene)| kept.render(scene).unwrap() != opened.world(SIZE, SIZE).unwrap().render(scene).unwrap())
        .map(|(at, _)| at)
        .collect()
}

#[test]
fn what_is_seen_through_is_drawn_from_where_it_is_now() {
    let Some(opened) = Opened::new() else { return };
    for (kind, (moving, still)) in seen_through(RED).into_iter().zip(seen_through(BLUE)).enumerate() {
        let passing = |z: f32| {
            lit(vec![ball("moves", moving.clone(), [0.3, 0.0, z]), ball("still", still.clone(), [-0.3, 0.0, 0.0])])
        };
        assert_eq!(differing(&opened, &[passing(-1.0), passing(1.0)]), [], "an object passed another, kind {kind}");
        let places = |z: f32| {
            let at = |translation| Place { translation, ..HERE };
            let places = vec![at([0.3, 0.0, z]), at([-0.3, 0.0, 0.0])];
            let instances = Instances::new(places, Some(vec![RED, BLUE])).unwrap();
            lit(vec![Object { instances: Some(instances), ..ball("many", moving.clone(), [0.0; 3]) }])
        };
        assert_eq!(differing(&opened, &[places(-1.0), places(1.0)]), [], "a body passed another, kind {kind}");
    }
}

#[test]
fn bodies_as_far_off_as_each_other_are_drawn_in_the_scenes_order() {
    let Some(opened) = Opened::new() else { return };
    let kinds = |color| seen_through(color);
    for (kind, ((red, green), blue)) in kinds(RED).into_iter().zip(kinds(GREEN)).zip(kinds(BLUE)).enumerate() {
        let row = |first: Material| {
            vec![
                ball("a", first, [-0.5, 0.0, 0.0]),
                ball("b", green.clone(), [0.0; 3]),
                ball("c", blue.clone(), [0.5, 0.0, 0.0]),
            ]
        };
        let repainted = Material { color: Color::rgba(1.0, 0.6, 0.2, 0.6), ..red.clone() };
        let turned = |mut objects: Vec<Object>| {
            objects.reverse();
            objects
        };
        let scenes = [
            lit(row(red.clone())[..1].to_vec()),
            lit(row(red.clone())),
            lit(row(red.clone())),
            lit(row(repainted)),
            lit(turned(row(red.clone()))),
            lit(row(red)[1..].to_vec()),
        ];
        assert_eq!(differing(&opened, &scenes), [], "kind {kind}");
    }
}

/// Sixty sheets one behind another, each in a colour of its own, laid over what
/// is behind them, named from the farthest to the nearest or `backwards`.
fn crowd(backwards: bool) -> Scene {
    let turn = |index: u32| if backwards { 59 - index } else { index };
    let places = (0..60).map(turn).map(|index| Place { translation: [0.02 * index as f32 - 0.6, 0.0, 0.04 * index as f32 - 2.4], ..HERE });
    let shade = |index: u32| (index * 7 % 11) as f32 / 10.0;
    let colors = (0..60).map(turn).map(|index| Color::rgba(shade(index), shade(index + 4), shade(index + 8), 0.4));
    let instances = Instances::new(places.collect(), Some(colors.collect())).unwrap();
    let sheet = Mesh::Rectangle { width: 1.6, height: 1.6 };
    let material = Material { alpha: Alpha::Blend, ..common::unlit(Color::WHITE) };
    lit(vec![Object { instances: Some(instances), ..object("crowd", sheet, material) }])
}

#[test]
fn a_crowd_that_is_seen_through_is_drawn_the_farthest_first_in_the_first_frame_of_every_world() {
    let Some(opened) = Opened::new() else { return };
    let first = |index| opened.world(SIZE, SIZE).unwrap().render(&crowd(index % 2 == 1)).unwrap();
    let frames: Vec<_> = (0..60).map(first).collect();
    let odd = frames.iter().filter(|frame| **frame != frames[0]).count();
    assert_eq!(odd, 0, "of {} first frames", frames.len());
}

fn paint(world: &mut World, color: [u8; 4]) {
    world.set_texture("paint", 1, 1, color.to_vec(), Texel::Color).unwrap();
}

#[test]
fn a_texture_forgotten_and_given_again_is_what_every_body_wears() {
    let Some(opened) = Opened::new() else { return };
    let worn = Material { texture: Some("paint".to_owned()), ..common::unlit(Color::WHITE) };
    let sheet = || object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, worn.clone());
    let white = Instances::new(vec![HERE], Some(vec![Color::WHITE])).unwrap();
    for body in [sheet(), Object { instances: Some(white), ..sheet() }] {
        let scene = lit(vec![body]);
        let mut world = opened.world(SIZE, SIZE).unwrap();
        paint(&mut world, [255, 0, 0, 255]);
        let _ = world.render(&scene).unwrap();
        world.retain_textures(|_| false);
        for color in [[0, 255, 0, 255], [0, 0, 255, 255]] {
            paint(&mut world, color);
            assert_eq!(common::pixel(&world.render(&scene).unwrap(), SIZE / 2, SIZE / 2), color);
        }
    }
}
