//! How a world is lit, and the shadows its lights cast, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::{FRAC_PI_4, PI};

use common::{SIZE, WHITE, Opened, flat, light, object, pixel};
use sigil_core::Color;
use sigil_world::{Ambient, Camera, Light, Material, Mesh, Object, Scene, Shadows, Tonemap};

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
        shadows: None,
    };
    let spot = |distance: f32, shadows: bool| Light::Spot {
        position: [0.0, 0.0, distance],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens(distance),
        range: None,
        inner_cone_angle: 0.4,
        outer_cone_angle: 0.5,
        radius: 0.0,
        shadows: shadows.then(Shadows::default),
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
        shadows: None,
    };
    let lamp = |z: f32, range: Option<f32>, share: f32| Light::Point {
        position: [0.0, 0.0, z],
        color: Color::WHITE,
        intensity: lumens(z) * share,
        range,
        radius: 0.0,
        shadows: None,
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
            shadows: None,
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
            at("ground", Mesh::Box { size: long([6.0, 0.4, 6.0]), radius: 0.0 }, 0.9, [0.0, -0.2, 0.0]),
            at("ball", Mesh::Sphere { radius: 0.6 * unit }, 0.7, [-0.8, 0.6, 0.3]),
            at("block", Mesh::Box { size: long([0.7, 1.2, 0.7]), radius: 0.0 }, 0.7, [0.9, 0.6, -0.4]),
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
    let sun = |shadows: bool| Light::Directional {
        direction: [-0.6, -1.0, -0.4],
        color: Color::WHITE,
        illuminance: 0.8 * WHITE * PI,
        angular_size: 0.0,
        shadows: shadows.then(Shadows::default),
    };
    let lamp = |shadows: bool| Light::Point {
        position: [2.4, 0.9, 1.6],
        color: Color::WHITE,
        intensity: lumens,
        range: Some(7.0),
        radius: 0.0,
        shadows: shadows.then(Shadows::default),
    };
    let spot = |shadows: bool| Light::Spot {
        position: [2.0, 2.6, 2.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens,
        range: None,
        inner_cone_angle: 0.5,
        outer_cone_angle: 0.7,
        radius: 0.0,
        shadows: shadows.then(Shadows::default),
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
        angular_size: 0.0,
        shadows: Some(Shadows::default()),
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
fn a_long_board_out_of_the_frame_shades_what_its_near_end_is_over_whatever_lights_it() {
    let Some(opened) = Opened::new() else { return };
    let (color, position) = (Color::WHITE, [0.0, 0.0, 12.0]);
    let intensity = 0.5 * WHITE * PI * 4.0 * PI * 144.0;
    let shadows = Some(Shadows::default());
    let lights = [
        Light::Directional { direction: [0.0, 0.0, -1.0], color, illuminance: 0.5 * WHITE * PI, angular_size: 0.0, shadows },
        Light::Point { position, color, intensity, range: None, radius: 0.0, shadows },
        Light::Spot {
            position,
            target: [0.0; 3],
            color,
            intensity,
            range: None,
            inner_cone_angle: 0.4,
            outer_cone_angle: 0.5,
            radius: 0.0,
            shadows,
        },
    ];
    for lamp in lights {
        let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
        scene.lights.push(lamp.clone());
        let mut world = opened.world(SIZE, SIZE).unwrap();
        let mut shown = |scene: &Scene| light(pixel(&world.render(scene).unwrap(), 32, 32))[0];
        let open = shown(&scene);
        // It is behind the camera, and its middle far off to the side.
        let board = object("board", Mesh::Box { size: [40.0, 4.0, 0.1], radius: 0.0 }, Material::default());
        scene.objects.push(Object { translation: [19.0, 0.0, 8.0], ..board });
        let shaded = shown(&scene);
        assert!(open > 0.45 && shaded < 0.01, "{lamp:?} shows {open} and {shaded} under the board");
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
            shadows: None,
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

/// A rectangle of light at `position` that faces `target`, as bright all
/// over as a white sheet that shows `shown`.
fn rectangle(position: [f32; 3], target: [f32; 3], [width, height]: [f32; 2], shown: f32) -> Light {
    // A face sends out pi times what it shows for each part of its area.
    Light::Rect {
        position,
        target,
        width,
        height,
        color: Color::WHITE,
        intensity: shown * WHITE * PI * width * height,
        range: None,
        shadows: None,
    }
}

/// How bright a frame is at a pixel, as light.
fn bright(frame: &[u8], x: u32, y: u32) -> f32 {
    light(pixel(frame, x, y))[0]
}

#[test]
fn a_rectangle_of_light_lights_what_its_face_is_turned_to_and_less_from_afar() {
    let Some(opened) = Opened::new() else { return };
    let shown = |light: Light, camera: Camera| {
        let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
        scene.camera = camera;
        scene.lights.push(light);
        // Every one is the first frame of its world.
        bright(&opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap(), 32, 32)
    };
    // A sheet close before a wide face is lit as brightly as the face is.
    let wide = shown(rectangle([0.0, 0.0, 6.0], [0.0; 3], [400.0, 400.0], 0.5), Camera::default());
    assert!((0.48..0.56).contains(&wide), "before a wide face it shows {wide}");
    let away = shown(rectangle([0.0, 0.0, 6.0], [0.0, 0.0, 9.0], [400.0, 400.0], 0.5), Camera::default());
    assert_eq!(away, 0.0);
    // A small one falls off with the square of the distance, and has no end:
    // what falls on the sheet is the face's light over the angle it fills.
    for (distance, camera) in [
        (4.0_f32, Camera::default()),
        (4.0, flat().camera),
        (4.0, Camera { far: 5.5, ..Camera::default() }),
        (3000.0, Camera { far: 6.0, ..Camera::default() }),
    ] {
        let side = distance / 10.0;
        let small = shown(rectangle([0.0, 0.0, distance], [0.0; 3], [side, side], 125.0), camera);
        assert!((0.37..0.45).contains(&small), "{side} wide and {distance} off it shows {small}");
    }
    let near = shown(rectangle([0.0, 0.0, 6.0], [0.0; 3], [1.0, 1.0], 80.0), Camera::default());
    let far = shown(rectangle([0.0, 0.0, 12.0], [0.0; 3], [1.0, 1.0], 80.0), Camera::default());
    assert!((3.6..4.4).contains(&(near / far)), "{near} from 6 and {far} from 12");
    let mut ended = rectangle([0.0, 0.0, 6.0], [0.0; 3], [1.0, 1.0], 80.0);
    if let Light::Rect { range, .. } = &mut ended {
        *range = Some(5.0);
    }
    assert_eq!(shown(ended, Camera::default()), 0.0);
}

#[test]
fn a_smooth_surface_mirrors_a_rectangle_of_light_as_wide_as_it_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mirror = Material { metallic: 1.0, roughness: 0.05, ..Material::default() };
    let mut scene = flat();
    scene.ambient.brightness = 0.0;
    scene.objects.push(object("mirror", Mesh::Rectangle { width: 9.0, height: 9.0 }, mirror));
    // The frame is two units across and has no perspective, so what is
    // mirrored in it is as large as it is.
    let mut spread = |light: Light| {
        scene.lights = vec![light];
        let frame = world.render(&scene).unwrap();
        let across = (0..SIZE).filter(|x| bright(&frame, *x, 32) > 0.2).count();
        [across, (0..SIZE).filter(|y| bright(&frame, 32, *y) > 0.2).count()]
    };
    let [across, up] = spread(rectangle([0.0, 0.0, 1.0], [0.0; 3], [1.5, 0.5], 0.5));
    assert!((44..=52).contains(&across) && (13..=20).contains(&up), "{across} across and {up} up");
    let [across, up] = spread(rectangle([0.0, 0.0, 1.0], [0.0; 3], [0.5, 1.5], 0.5));
    assert!((44..=52).contains(&up) && (13..=20).contains(&across), "{across} across and {up} up");
}

/// A disc of light at `position` that faces the origin, as bright all over as
/// a white sheet that shows `shown`.
fn disc(position: [f32; 3], radius: f32, shown: f32) -> Light {
    Light::Disk {
        position,
        target: [0.0; 3],
        radius,
        color: Color::WHITE,
        intensity: shown * WHITE * PI * PI * radius * radius,
        range: None,
        shadows: None,
    }
}

#[test]
fn a_disc_of_light_lights_a_surface_by_how_much_of_what_it_sees_the_disc_fills() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    scene.camera = flat().camera;
    for (distance, radius, shown) in [(2.0_f32, 1.0_f32, 1.5), (1.0, 2.0, 0.6), (4.0, 0.2, 200.0)] {
        // Before the middle of a disc that is the square of the sine of the angle it reaches to.
        let want = shown * radius * radius / (radius * radius + distance * distance);
        scene.lights = vec![disc([0.0, 0.0, distance], radius, shown)];
        let got = bright(&world.render(&scene).unwrap(), 32, 32);
        assert!((got / want - 1.0).abs() < 0.03, "{radius} wide and {distance} off it shows {got} and not {want}");
        // What it gives is what a rectangle as large gives from far off.
        let side = radius * PI.sqrt();
        let far = [0.0, 0.0, 20.0 * radius];
        let mut from = |light| {
            scene.lights = vec![light];
            bright(&world.render(&scene).unwrap(), 32, 32)
        };
        let (round, square) = (from(disc(far, radius, 200.0)), from(rectangle(far, [0.0; 3], [side, side], 200.0)));
        assert!((round / square - 1.0).abs() < 0.02, "{round} and {square}");
    }
    // Behind it nothing is lit.
    let Light::Disk { position, radius, color, intensity, range, shadows, .. } = disc([0.0, 0.0, 2.0], 1.0, 1.0) else { unreachable!() };
    scene.lights = vec![Light::Disk { position, target: [0.0, 0.0, 9.0], radius, color, intensity, range, shadows }];
    assert_eq!(bright(&world.render(&scene).unwrap(), 32, 32), 0.0);
}

#[test]
fn a_smooth_surface_mirrors_a_disc_of_light_round() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mirror = Material { metallic: 1.0, roughness: 0.05, ..Material::default() };
    let mut scene = flat();
    scene.ambient.brightness = 0.0;
    scene.objects.push(object("mirror", Mesh::Rectangle { width: 9.0, height: 9.0 }, mirror));
    scene.lights = vec![disc([0.0, 0.0, 1.0], 0.6, 0.5)];
    let frame = world.render(&scene).unwrap();
    // 0.6 of the way from the middle of the frame to its edge.
    for turn in 0..24 {
        let (up, across) = (turn as f32 * PI / 12.0).sin_cos();
        let at = |out: f32| bright(&frame, (32.0 + 32.0 * out * across) as u32, (32.0 + 32.0 * out * up) as u32);
        let (within, without) = (at(0.5), at(0.72));
        assert!(within > 0.35 && without < 0.12, "{turn} of 24 of the way round: {within} within and {without} without");
    }
}

#[test]
fn many_rectangles_of_light_that_come_at_once_light_the_frame_they_come_in() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    let bare = world.render(&scene).unwrap();
    for count in [1, 40, 3, 0] {
        let one = rectangle([0.0, 0.0, 4.0], [0.0; 3], [0.4, 0.4], 125.0 / count.max(1) as f32);
        scene.lights = vec![one; count];
        let kept = world.render(&scene).unwrap();
        assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
        if count == 0 {
            assert_eq!(kept, bare);
        } else {
            let shown = bright(&kept, 32, 32);
            assert!((0.37..0.45).contains(&shown), "{count} rectangles show {shown}");
        }
    }
}

#[test]
fn a_lamp_with_a_radius_is_mirrored_larger_and_lights_a_matte_surface_as_a_point_does() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // Dim enough that the glare round a mirrored point is a few pixels wide.
    let intensity = 0.01 * WHITE * PI * 4.0 * PI * 9.0;
    let point = |radius| Light::Point {
        position: [0.0, 0.0, 3.0],
        color: Color::WHITE,
        intensity,
        range: None,
        radius,
        shadows: None,
    };
    let spot = |radius| Light::Spot {
        position: [0.0, 0.0, 3.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity,
        range: None,
        inner_cone_angle: 0.6,
        outer_cone_angle: 0.8,
        radius,
        shadows: None,
    };
    let lights: [&dyn Fn(f32) -> Light; 2] = [&point, &spot];
    for lamp in lights {
        let dull = Material { roughness: 1.0, specular: 0.0, ..Material::default() };
        let smooth = Material { metallic: 1.0, roughness: 0.1, ..Material::default() };
        let mut shown = |look: &Material, radius: f32| {
            let mut scene = flat();
            scene.ambient.brightness = 0.0;
            scene.objects.push(object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, look.clone()));
            scene.lights = vec![lamp(radius)];
            let kept = world.render(&scene).unwrap();
            assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
            kept
        };
        let lit = shown(&dull, 0.0);
        assert!(bright(&lit, 32, 32) > 0.008);
        assert_eq!(lit, shown(&dull, 0.5));
        // How wide the lamp's image is, at half of its brightest.
        let mirrored = |frame: Vec<u8>| {
            let row: Vec<f32> = (0..SIZE).map(|x| bright(&frame, x, 32)).collect();
            let most = row.iter().copied().fold(0.0, f32::max);
            assert!(most > 0.02, "{most}");
            row.iter().filter(|shown| **shown > most / 2.0).count()
        };
        let (small, large) = (mirrored(shown(&smooth, 0.0)), mirrored(shown(&smooth, 0.5)));
        // Mirrored with no perspective it is as wide as it is: half the frame.
        assert!((1..=16).contains(&small) && (28..=44).contains(&large), "{small} and {large}: {:?}", lamp(0.5));
    }
}

#[test]
fn a_light_of_no_size_is_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let sun = Light::Directional { direction: [0.0, -1.0, 0.0], color: Color::WHITE, illuminance: 1.0, angular_size: 0.0, shadows: None };
    let lamp = Light::Point {
        position: [0.0; 3],
        color: Color::WHITE,
        intensity: 1.0,
        range: None,
        radius: -1.0,
        shadows: None,
    };
    for (light, says) in [
        (lamp, "radius of -1: it is a finite number of 0 or more"),
        (rectangle([0.0, 0.0, 1.0], [0.0; 3], [0.0, 1.0], 1.0), "width of 0: it is a finite number of more than 0"),
        (rectangle([0.0, 0.0, 1.0], [0.0; 3], [1.0, f32::NAN], 1.0), "height of NaN"),
    ] {
        let mut scene = matte(Color::WHITE, Ambient::default());
        scene.lights = vec![sun.clone(), light];
        let refused = world.render(&scene).unwrap_err().to_string();
        assert!(refused.starts_with("light 2 of the scene") && refused.contains(says), "{refused}");
    }
}

#[test]
fn a_rectangles_width_runs_level_however_nearly_straight_down_it_faces() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mirror = Material { metallic: 1.0, roughness: 0.05, ..Material::default() };
    for lean in [0.2_f32, 0.03, 0.002] {
        // Leaning to the right, so the level way across its face is into the
        // frame, which is seen from straight above.
        let light = rectangle([-lean, 1.0, 0.0], [0.0; 3], [1.5, 0.5], 0.5);
        let sheet = Object {
            rotation: [-FRAC_PI_4.sin(), 0.0, 0.0, FRAC_PI_4.cos()],
            ..object("mirror", Mesh::Rectangle { width: 9.0, height: 9.0 }, mirror.clone())
        };
        let scene = Scene {
            camera: Camera { position: [0.0, 3.0, 0.0], up: [0.0, 0.0, -1.0], ..flat().camera },
            ambient: Ambient { brightness: 0.0, ..Ambient::default() },
            lights: vec![light],
            objects: vec![sheet],
            ..flat()
        };
        let frame = world.render(&scene).unwrap();
        let lit = |line: &dyn Fn(u32) -> (u32, u32)| (0..SIZE).filter(|at| bright(&frame, line(*at).0, line(*at).1) > 0.2).count();
        let (across, up) = (lit(&|at| (at, 32)), lit(&|at| (32, at)));
        assert!(up > 2 * across && across > 8, "leaning {lean} it is {across} across and {up} up");
    }
}

#[test]
fn more_suns_than_can_be_drawn_are_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let suns = |count: usize| {
        let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
        let illuminance = 0.5 * WHITE * PI / count as f32;
        scene.lights = vec![Light::Directional { direction: [0.0, 0.0, -1.0], color: Color::WHITE, illuminance, angular_size: 0.0, shadows: None }; count];
        scene
    };
    let shown = bright(&world.render(&suns(10)).unwrap(), 32, 32);
    assert!((shown - 0.5).abs() < 0.02, "ten suns show {shown}");
    let refused = world.render(&suns(11)).unwrap_err().to_string();
    assert!(refused.contains("11 suns") && refused.contains("10"), "{refused}");
}
