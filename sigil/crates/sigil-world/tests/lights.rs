//! How a world is lit, and the shadows its lights cast, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::PI;

use common::{SIZE, WHITE, Opened, flat, light, object, pixel};
use sigil_core::Color;
use sigil_world::{Ambient, Camera, Light, Material, Mesh, Object, Scene, Tonemap};

/// A matte sheet that fills the frame, under nothing but ambient light.
fn matte(color: Color, ambient: Ambient) -> Scene {
    let mut scene = flat();
    scene.ambient = ambient;
    let look = Material {
        color,
        roughness: 1.0,
        ..Material::default()
    };
    scene.objects.push(object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, look));
    scene
}

#[test]
fn ambient_light_shows_a_surface_in_its_own_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let grey = Color::rgb(0.62, 0.68, 0.78);
    let warm = Color::rgb(1.0, 0.5, 0.25);
    let (half, full) = (0.5 * WHITE, WHITE);
    // The surface, the light, and what of the light comes back.
    for (surface, tint, brightness, shown) in [
        (Color::WHITE, Color::WHITE, half, [0.5, 0.5, 0.5]),
        // A colour of light that changes is seen in the frame it changes in.
        (Color::WHITE, warm, full, [1.0, 0.214, 0.051]),
        (grey, Color::WHITE, half, [0.171, 0.21, 0.285]),
        (grey, Color::WHITE, 0.0, [0.0, 0.0, 0.0]),
    ] {
        let scene = matte(surface, Ambient { color: tint, brightness, ground: None });
        let kept = world.render(&scene).unwrap();
        let got = light(pixel(&kept, 32, 32));
        // A matte surface that is not white mirrors a few parts in a hundred too.
        assert!(
            got.iter().zip(shown).all(|(got, want)| (want - 0.01..=want + 0.04).contains(got)),
            "{surface:?} under {brightness} of {tint:?} shows {got:?}, not {shown:?}"
        );
        // What a world has rendered before leaves nothing behind.
        assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
    }
}

#[test]
fn a_light_with_no_range_falls_off_with_distance_alone() {
    let Some(opened) = Opened::new() else { return };
    // Lumens go out over a whole ball, and a matte surface sends one part
    // in pi of the light it is given each way.
    let shown = 0.5;
    let lumens = |distance: f32| shown * WHITE * PI * 4.0 * PI * distance * distance;
    let point = |distance: f32, range| Light::Point {
        position: [0.0, 0.0, distance],
        color: Color::WHITE,
        intensity: lumens(distance),
        range,
        radius: 0.0,
        shadows: false,
    };
    let spot = |distance: f32, shadows| Light::Spot {
        position: [0.0, 0.0, distance],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens(distance),
        range: None,
        inner_cone_angle: 0.4,
        outer_cone_angle: 0.5,
        radius: 0.0,
        shadows,
    };
    for (lamp, lit) in [
        (point(3.0, None), true),
        (point(2000.0, None), true),
        (point(2000.0, Some(20.0)), false),
        (spot(3.0, false), true),
        (spot(2000.0, true), true),
    ] {
        let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
        let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
        scene.lights.push(lamp.clone());
        let [got, ..] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
        let want = if lit { shown } else { 0.0 };
        assert!((want - 0.01..=want + 0.04).contains(&got), "{lamp:?} shows {got}, not {want}");
    }
}

#[test]
fn a_light_lights_the_first_frame_a_world_draws() {
    let Some(opened) = Opened::new() else { return };
    // Half of white, however far off the light stands.
    let lumens = |distance: f32| 0.5 * WHITE * PI * 4.0 * PI * distance * distance;
    let spot = Light::Spot {
        position: [0.0, 0.0, 5.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens(5.0),
        range: None,
        inner_cone_angle: 0.4,
        outer_cone_angle: 0.5,
        radius: 0.0,
        shadows: false,
    };
    let lamp = |z: f32, range: Option<f32>, share: f32| Light::Point {
        position: [0.0, 0.0, z],
        color: Color::WHITE,
        intensity: lumens(z) * share,
        range,
        radius: 0.0,
        shadows: false,
    };
    for (what, lights) in [
        ("a spot", vec![spot]),
        ("a lamp that ends", vec![lamp(1.5, Some(6.2), 1.0)]),
        ("a lamp with no end", vec![lamp(1.5, None, 1.0)]),
        // As many lamps, all over the frame, as together give that light.
        ("forty lamps", (0..40).map(|_| lamp(3.0, None, 1.0 / 40.0)).collect()),
    ] {
        let back = Camera { position: [0.0, 0.0, 6.34], fov: 0.61, ..Camera::default() };
        for camera in [Camera::default(), back, flat().camera] {
            let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
            let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
            scene.camera = camera;
            scene.lights = lights.clone();
            let [shown, ..] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
            assert!((0.48..0.54).contains(&shown), "{what} shows {shown} from {:?}", scene.camera);
        }
    }
}

#[test]
fn many_lights_that_come_at_once_all_light_the_frame_they_come_in() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    scene.camera = Camera::default();
    for count in [1, 0, 40, 200, 3] {
        let lamp = |index: usize| Light::Point {
            position: [(index as f32).cos(), (index as f32).sin(), 3.0],
            color: Color::WHITE,
            intensity: 0.5 * WHITE * PI * 4.0 * PI * 9.0 / count as f32,
            range: None,
            radius: 0.0,
            shadows: false,
        };
        scene.lights = (0..count).map(lamp).collect();
        let kept = world.render(&scene).unwrap();
        let fresh = opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap();
        let apart = kept.iter().zip(&fresh).map(|(kept, fresh)| kept.abs_diff(*fresh)).max();
        assert!(apart <= Some(1), "{count} lamps are {apart:?} from what a new world shows");
    }
}

/// A ground with bodies on it, seen from above under one light, with every
/// length `unit` times what it is.
fn stood(unit: f32, light: &Light) -> Scene {
    let long = |point: [f32; 3]| point.map(|part| part * unit);
    let matte = |tone: f32| Material { color: Color::rgb(tone, tone, tone), roughness: 1.0, ..Material::default() };
    let at = |key: &str, mesh: Mesh, tone: f32, translation: [f32; 3]| Object {
        translation: long(translation),
        ..object(key, mesh, matte(tone))
    };
    Scene {
        camera: Camera {
            position: long([1.5, 5.0, 6.0]),
            near: 0.1 * unit,
            far: 100.0 * unit,
            ..Camera::default()
        },
        ambient: Ambient { brightness: 0.0, ..Ambient::default() },
        lights: vec![match light.clone() {
            Light::Point { position, color, intensity, range, radius, shadows } => Light::Point {
                position: long(position),
                intensity: intensity * unit * unit,
                range: range.map(|range| range * unit),
                color,
                radius: radius * unit,
                shadows,
            },
            Light::Spot { position, target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows } => Light::Spot {
                position: long(position),
                target: long(target),
                intensity: intensity * unit * unit,
                range: range.map(|range| range * unit),
                color,
                inner_cone_angle,
                outer_cone_angle,
                radius: radius * unit,
                shadows,
            },
            sun => sun,
        }],
        objects: vec![
            at("ground", Mesh::Box { size: long([6.0, 0.4, 6.0]) }, 0.9, [0.0, -0.2, 0.0]),
            at("ball", Mesh::Sphere { radius: 0.6 * unit }, 0.7, [-0.8, 0.6, 0.3]),
            at("block", Mesh::Box { size: long([0.7, 1.2, 0.7]) }, 0.7, [0.9, 0.6, -0.4]),
        ],
        tonemap: Tonemap::None,
        ..Scene::default()
    }
}

#[test]
fn shadows_are_the_same_whatever_unit_a_scene_is_in() {
    let Some(opened) = Opened::new() else { return };
    let (width, height) = (320, 240);
    let lumens = 0.8 * WHITE * PI * 4.0 * PI * 9.0;
    let sun = |shadows| Light::Directional {
        direction: [-0.6, -1.0, -0.4],
        color: Color::WHITE,
        illuminance: 0.8 * WHITE * PI,
        shadows,
    };
    let lamp = |shadows| Light::Point {
        position: [2.4, 0.9, 1.6],
        color: Color::WHITE,
        intensity: lumens,
        range: Some(7.0),
        radius: 0.0,
        shadows,
    };
    let spot = |shadows| Light::Spot {
        position: [2.0, 2.6, 2.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens,
        range: None,
        inner_cone_angle: 0.5,
        outer_cone_angle: 0.7,
        radius: 0.0,
        shadows,
    };
    let lights: [&dyn Fn(bool) -> Light; 3] = [&sun, &lamp, &spot];
    for light in lights {
        let mut world = opened.world(width, height).unwrap();
        let mut shown = |unit: f32, shadows: bool| world.render(&stood(unit, &light(shadows))).unwrap();
        let apart = |one: &[u8], other: &[u8]| {
            one.chunks(4).zip(other.chunks(4)).filter(|(one, other)| one[0].abs_diff(other[0]) > 12).count()
        };
        let metre = shown(1.0, true);
        // The bodies cast shadows, and those are of the same places at any
        // size, but for a pixel here and there along their edges.
        let cast = apart(&metre, &shown(1.0, false));
        assert!((500..15000).contains(&cast), "{:?} casts on {cast} pixels", light(true));
        // A map of a sun's shadows is no less than a unit across, which is
        // coarse for a scene that is smaller.
        let small = !matches!(light(true), Light::Directional { .. });
        for unit in [0.01, 0.1, 30.0, 400.0].into_iter().filter(|unit| small || *unit > 1.0) {
            let other = apart(&metre, &shown(unit, true));
            assert!(other < 60, "{:?} at {unit} is another picture in {other} pixels", light(true));
        }
    }
}

#[test]
fn a_suns_shadows_follow_the_scene_as_it_grows_and_shrinks() {
    let Some(opened) = Opened::new() else { return };
    let sun = Light::Directional {
        direction: [-0.6, -1.0, -0.4],
        color: Color::WHITE,
        illuminance: 0.8 * WHITE * PI,
        shadows: true,
    };
    let mut far = stood(1.0, &sun);
    far.objects[2].translation[2] = -60.0;
    let mut looked = stood(1.0, &sun);
    let mut shallow = stood(1.0, &sun);
    shallow.camera.far = 0.0;
    looked.camera.target = looked.camera.position;
    let mut kept = opened.world(160, 120).unwrap();
    for scene in [stood(1.0, &sun), far, stood(300.0, &sun), looked, shallow, stood(1.0, &sun)] {
        let fresh = opened.world(160, 120).unwrap().render(&scene);
        assert_eq!(kept.render(&scene).ok(), fresh.ok());
    }
}

#[test]
fn a_spots_light_is_whole_in_its_inner_cone_and_gone_outside_its_outer_one() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    let mut shown = |inner_cone_angle: f32| {
        // The frame is two units across, so a pixel is a thirty-second of one.
        scene.lights = vec![Light::Spot {
            position: [0.0, 0.0, 4.0],
            target: [0.0; 3],
            color: Color::WHITE,
            intensity: 0.5 * WHITE * PI * 4.0 * PI * 16.0,
            range: None,
            inner_cone_angle,
            outer_cone_angle: 0.2,
            radius: 0.0,
            shadows: false,
        }];
        let frame = world.render(&scene).unwrap();
        [32, 43, 55, 60].map(|x| light(pixel(&frame, x, 32))[0])
    };
    let [middle, near, edge, outside] = shown(0.0);
    assert!(near < 0.8 * middle && edge < 0.1 * near && outside == 0.0, "{middle} {near} {edge} {outside}");
    for (inner, whole) in [(0.16, false), (0.2, true)] {
        let [middle, near, edge, outside] = shown(inner);
        assert!(near > 0.95 * middle && outside == 0.0, "{middle} {near} {outside}");
        assert_eq!(edge > 0.9 * middle, whole, "{edge} of {middle} at the edge of a cone whole to {inner}");
    }
}
