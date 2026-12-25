//! What surrounds a scene and what every surface shows of it, read back
//! from the device: a sky and a ground, and an environment.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::{FRAC_PI_2, PI};

use common::{Opened, SIZE, WHITE, flat, light, near, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{
    Ambient, Camera, Clearcoat, Environment, Light, Material, Mesh, Object, Scene, Shadows, Sheen, Texel, Tonemap, Transmission, World,
};

const RED: [u8; 4] = [255, 0, 0, 255];
const GREEN: [u8; 4] = [0, 255, 0, 255];
const BLUE: [u8; 4] = [0, 0, 255, 255];
const YELLOW: [u8; 4] = [255, 255, 0, 255];
const CYAN: [u8; 4] = [0, 255, 255, 255];
const MAGENTA: [u8; 4] = [255, 0, 255, 255];
const BLACK: [u8; 4] = [0, 0, 0, 255];

/// How wide the panoramas here are, twice as wide as they are high.
const WIDE: u32 = 256;

fn panorama(color: impl Fn(u32, u32) -> [u8; 4]) -> Vec<u8> {
    (0..WIDE / 2).flat_map(|y| (0..WIDE).map(move |x| (x, y))).flat_map(|(x, y)| color(x, y)).collect()
}

/// Everything within an eighth of a turn of an axis in that axis's colour.
fn six_ways() -> Vec<u8> {
    panorama(|x, y| match (y * 4 / (WIDE / 2), (x * 8 / WIDE).div_ceil(2) % 4) {
        (0, _) => YELLOW,  // up
        (3, _) => CYAN,    // down
        (_, 2) => RED,     // -z, in the middle
        (_, 3) => GREEN,   // +x, right of the middle
        (_, 0) => BLUE,    // +z, at both edges
        _ => MAGENTA,      // -x
    })
}

/// What gives a world new pixels for its panorama.
type Giving = Box<dyn Fn(&mut World)>;

fn give(world: &mut World, name: &str, rgba: Vec<u8>) {
    world.set_texture(name, WIDE, WIDE / 2, rgba, Texel::Color).unwrap();
}

fn environment(brightness: f32) -> Environment {
    Environment {
        texture: "place".to_owned(),
        brightness,
        diffuse: 1.0,
        specular: 1.0,
        rotation: 0.0,
        shown: false,
    }
}

fn mirror() -> Material {
    Material { metallic: 1.0, roughness: 0.0, ..Material::default() }
}

fn matte() -> Material {
    Material { roughness: 1.0, specular: 0.0, ..Material::default() }
}

fn ball(material: Material) -> Object {
    object("ball", Mesh::Sphere { radius: 0.9 }, material)
}

fn sheet(material: Material) -> Object {
    object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, material)
}

/// `flat` with one body, under `surroundings`.
fn under(body: Object, surroundings: Environment) -> Scene {
    Scene { environment: Some(surroundings), objects: vec![body], ..flat() }
}

/// `flat` with one body, under a sky and a ground.
fn between(body: Object, sky: Color, ground: Option<Color>, brightness: f32) -> Scene {
    Scene { ambient: Ambient { color: sky, brightness, ground }, objects: vec![body], ..flat() }
}

/// A camera at the middle of everything, looking toward `target`.
fn looking(target: [f32; 3], up: [f32; 3]) -> Camera {
    Camera { position: [0.0; 3], target, up, fov: 1.0, ..Camera::default() }
}

fn most_apart(one: &[u8], other: &[u8]) -> u8 {
    one.iter().zip(other).map(|(one, other)| one.abs_diff(*other)).max().unwrap()
}

/// The pixel of a mirror ball that shows what lies in `direction`: with no
/// perspective a ball mirrors along twice the lean of its surface.
fn mirrored(direction: [f32; 3]) -> (u32, u32) {
    let unit = |way: [f32; 3]| way.map(|part| part / way.iter().map(|part| part * part).sum::<f32>().sqrt());
    let [x, y, z] = unit(direction);
    let half = unit([x, y, z + 1.0]);
    let at = |part: f32| (SIZE as f32 * (0.5 + 0.45 * part)) as u32;
    (at(half[0]), at(-half[1]))
}

#[test]
fn a_white_panorama_lights_as_ambient_light_of_its_brightness() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", panorama(|_, _| [255; 4]));
    for brightness in [0.0, 0.25 * WHITE, 0.5 * WHITE] {
        let ambient = world.render(&between(sheet(matte()), Color::WHITE, None, brightness)).unwrap();
        // The ambient light of a scene with an environment is left out.
        let mut scene = under(sheet(matte()), environment(brightness));
        scene.ambient.brightness = WHITE;
        let shown = world.render(&scene).unwrap();
        assert!(most_apart(&ambient, &shown) <= 2, "{:?} {:?}", pixel(&ambient, 32, 32), pixel(&shown, 32, 32));
        let [got, ..] = light(pixel(&shown, 32, 32));
        assert!((got - brightness / WHITE).abs() < 0.02, "{brightness} shows {got}");
    }
}

#[test]
fn a_mirror_shows_what_the_panorama_has_in_each_direction() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    let up = ([0.0, 1.0, 0.0], YELLOW);
    let down = ([0.0, -1.0, 0.0], CYAN);
    let (right, left, front, behind) = ([1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 0.6, -1.0]);
    for (rotation, round) in [
        (0.0, [(right, GREEN), (left, MAGENTA), (front, BLUE), (behind, RED)]),
        // Anticlockwise from above, what was behind comes to the left.
        (FRAC_PI_2, [(right, BLUE), (left, RED), (front, MAGENTA), (behind, GREEN)]),
        (-FRAC_PI_2, [(right, RED), (left, BLUE), (front, GREEN), (behind, MAGENTA)]),
        (PI, [(right, MAGENTA), (left, GREEN), (front, RED), (behind, BLUE)]),
    ] {
        let frame = world.render(&under(ball(mirror()), Environment { rotation, ..environment(WHITE) })).unwrap();
        for (direction, want) in [up, down].into_iter().chain(round) {
            let (x, y) = mirrored(direction);
            let got = pixel(&frame, x, y);
            assert!(near(got, want), "turned {rotation}, {direction:?} at {x},{y} shows {got:?}, not {want:?}");
        }
    }
}

/// What is all round weighed apart: so much of it scattered, and so much mirrored.
fn weighed(diffuse: f32, specular: f32) -> Environment {
    Environment { diffuse, specular, ..environment(0.5 * WHITE) }
}

#[test]
fn what_a_surface_scatters_of_the_surroundings_and_what_it_mirrors_are_weighed_apart() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", panorama(|_, _| [255; 4]));
    let mut middle = |material: fn() -> Material, around: Environment| {
        light(pixel(&world.render(&under(ball(material()), around)).unwrap(), 32, 32))[0]
    };
    for (diffuse, specular) in [(1.0, 1.0), (0.0, 1.0), (1.0, 0.0), (0.5, 1.5), (1.5, 0.5), (0.0, 0.0)] {
        for (material, weight) in [(matte as fn() -> Material, diffuse), (mirror, specular)] {
            let got = middle(material, weighed(diffuse, specular));
            assert!((got - 0.5 * weight).abs() < 0.02, "{diffuse} scattered and {specular} mirrored show {got}");
        }
    }
}

#[test]
fn every_layer_that_mirrors_the_surroundings_is_weighed_with_them_and_light_from_behind_with_what_is_scattered() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", panorama(|_, _| [255; 4]));
    let black = || Material { color: Color::BLACK, ..matte() };
    let coated = Material { clearcoat: Some(Clearcoat { factor: 1.0, roughness: 0.0 }), ..black() };
    let velvet = Material { sheen: Some(Sheen { color: Color::WHITE, roughness: 0.5 }), ..black() };
    let paper = Material { transmission: Some(Transmission { factor: 0.0, diffuse: 1.0, ..Transmission::default() }), ..matte() };
    for (material, mirrors) in [(coated, true), (velvet, true), (paper, false)] {
        let mut bright = |around: Environment| {
            let frame = world.render(&under(ball(material.clone()), around)).unwrap();
            frame.chunks(4).map(|pixel| f32::from(pixel[1])).sum::<f32>()
        };
        let (whole, scattered, mirrored) = (bright(weighed(1.0, 1.0)), bright(weighed(1.0, 0.0)), bright(weighed(0.0, 1.0)));
        assert!(whole > 1000.0);
        let (kept, gone) = if mirrors { (mirrored, scattered) } else { (scattered, mirrored) };
        assert!(kept == whole && gone < 0.01 * whole, "{material:?}: {whole}, {scattered} scattered and {mirrored} mirrored");
    }
}

#[test]
fn a_panorama_that_is_seen_is_as_bright_however_its_light_is_weighed_and_so_is_ambient_light_after_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    let away = Object { translation: [90.0, 0.0, 0.0], ..ball(matte()) };
    let seen = |diffuse, specular| Environment { shown: true, ..weighed(diffuse, specular) };
    let first = world.render(&under(away.clone(), seen(1.0, 1.0))).unwrap();
    assert!(world.render(&under(away, seen(0.2, 3.0))).unwrap() == first);
    let ambient = world.render(&between(ball(matte()), Color::WHITE, None, 0.5 * WHITE)).unwrap();
    let mut fresh = opened.world(SIZE, SIZE).unwrap();
    assert!(fresh.render(&between(ball(matte()), Color::WHITE, None, 0.5 * WHITE)).unwrap() == ambient);
}

#[test]
fn a_matte_body_is_lit_by_what_it_faces() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", panorama(|x, _| if x < WIDE / 2 { RED } else { BLUE }));
    let mut shown = |rotation| {
        let frame = world.render(&under(ball(matte()), Environment { rotation, ..environment(WHITE) })).unwrap();
        [6, 32, 57].map(|x| light(pixel(&frame, x, 32)))
    };
    let [left, middle, right] = shown(0.0);
    assert!(left[0] > 0.85 && left[2] < 0.15, "{left:?}");
    assert!((0.4..0.6).contains(&middle[0]) && (0.4..0.6).contains(&middle[2]), "{middle:?}");
    assert!(right[2] > 0.85 && right[0] < 0.15, "{right:?}");
    let [left, _, right] = shown(PI);
    assert!(left[2] > 0.85 && right[0] > 0.85, "{left:?} {right:?}");
}

#[test]
fn a_panorama_that_is_shown_is_seen_where_no_object_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    let grey = Color::rgb(0.5, 0.5, 0.5);
    let up = [0.0, 1.0, 0.0];
    let body = Object { translation: [0.0, 0.0, -50.0], ..object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, unlit(grey)) };
    for (camera, rotation, want) in [
        (looking([0.0, 0.0, -1.0], up), 0.0, RED),
        (looking([1.0, 0.0, 0.0], up), 0.0, GREEN),
        (looking([0.0, 0.0, 1.0], up), 0.0, BLUE),
        (looking([-1.0, 0.0, 0.0], up), 0.0, MAGENTA),
        (looking([0.0, 1.0, 0.0], [0.0, 0.0, 1.0]), 0.0, YELLOW),
        (looking([0.0, -1.0, 0.0], [0.0, 0.0, 1.0]), 0.0, CYAN),
        (looking([-1.0, 0.0, 0.0], up), FRAC_PI_2, RED),
        (looking([0.0, 0.0, -1.0], up), FRAC_PI_2, GREEN),
        (Camera { orthographic: Some(200.0), ..looking([0.0, 0.0, -1.0], up) }, 0.0, RED),
    ] {
        for background in [Color::rgb(0.2, 0.4, 0.6), Color { a: 0.0, ..Color::BLACK }] {
            let mut scene = under(body.clone(), Environment { rotation, shown: true, ..environment(WHITE) });
            scene.camera = camera.clone();
            scene.background = background;
            let ahead = camera.target == [0.0, 0.0, -1.0];
            let shown = world.render(&scene).unwrap();
            assert!(near(pixel(&shown, 4, 32), want), "{camera:?} shows {:?}, not {want:?}", pixel(&shown, 4, 32));
            // What stands before it hides it, however far off, and past the
            // camera's far.
            let middle = if ahead { [128, 128, 128, 255] } else { want };
            assert!(near(pixel(&shown, 32, 32), middle), "{:?}", pixel(&shown, 32, 32));

            scene.environment.as_mut().unwrap().shown = false;
            let unseen = world.render(&scene).unwrap();
            let got = pixel(&unseen, 4, 32);
            let want = [background.r, background.g, background.b, background.a].map(|part| (part * 255.0).round() as u8);
            assert!(near(got, want), "{got:?} is not the background {want:?}");
        }
    }
}

#[test]
fn a_panorama_that_is_shown_is_exposed_and_brought_into_range_as_a_mirror_shows_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", panorama(|_, _| [230, 128, 64, 255]));
    let half = Object { translation: [1.0, 0.0, -3.0], ..object("half", Mesh::Rectangle { width: 2.0, height: 9.0 }, mirror()) };
    for tonemap in [Tonemap::None, Tonemap::Tony, Tonemap::Aces, Tonemap::Reinhard] {
        for (exposure, bloom) in [(1.0, None), (2.5, None), (0.3, None), (2.5, Some(0.0))] {
            let mut scene = under(half.clone(), Environment { shown: true, ..environment(WHITE) });
            scene.camera = looking([0.0, 0.0, -1.0], [0.0, 1.0, 0.0]);
            (scene.tonemap, scene.exposure, scene.bloom) = (tonemap, exposure, bloom);
            let frame = world.render(&scene).unwrap();
            let (sky, mirror) = (pixel(&frame, 10, 32), pixel(&frame, 50, 32));
            assert!(near(sky, mirror), "{tonemap:?} at {exposure}: {sky:?} is seen and {mirror:?} mirrored");
        }
    }
}

#[test]
fn an_environment_is_right_in_the_first_frame_and_in_the_one_its_pixels_change_in() {
    let Some(opened) = Opened::new() else { return };
    let mut scene = under(ball(Material { metallic: 1.0, roughness: 0.4, ..Material::default() }), environment(WHITE));
    scene.environment.as_mut().unwrap().shown = true;
    scene.camera = Camera::default();
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    let first = world.render(&scene).unwrap();
    assert!(pixel(&first, 32, 32)[2] > 100, "{:?}", pixel(&first, 32, 32));
    for _ in 0..3 {
        assert_eq!(first, world.render(&scene).unwrap());
    }

    // Pixels set again on the name are seen in that frame, of the same size
    // and of another, as bytes and as a texture of the device.
    let (width, height) = (512, 256);
    let mut panoramas: Vec<Giving> = Vec::new();
    panoramas.push(Box::new(|world| give(world, "place", panorama(|_, y| if y < WIDE / 4 { GREEN } else { RED }))));
    panoramas.push(Box::new(move |world| {
        world.set_texture("place", width, height, [90, 160, 250, 255].repeat((width * height) as usize), Texel::Color).unwrap();
    }));
    let drawn = opened.drawn(WIDE, WIDE / 2, &six_ways());
    panoramas.push(Box::new(move |world| world.set_texture_from("place", &drawn, Texel::Color)));
    let mut before = first;
    for give in panoramas {
        give(&mut world);
        let kept = world.render(&scene).unwrap();
        assert!(most_apart(&before, &kept) > 60, "the new panorama is not seen");
        let mut fresh = opened.world(SIZE, SIZE).unwrap();
        give(&mut fresh);
        assert_eq!(kept, fresh.render(&scene).unwrap());
        before = kept;
    }
}

#[test]
fn a_world_that_kept_state_shows_an_environment_as_a_new_one_does() {
    let Some(opened) = Opened::new() else { return };
    let warm = |world: &mut World| {
        give(world, "place", six_ways());
        give(world, "other", panorama(|x, _| if x % 64 < 32 { GREEN } else { BLACK }));
    };
    let mut plain = flat();
    plain.camera = Camera::default();
    plain.ambient.brightness = 0.5 * WHITE;
    plain.background = Color::rgb(0.1, 0.2, 0.3);
    plain.objects = vec![
        Object { translation: [-0.9, 0.0, 0.0], ..object("matte", Mesh::Sphere { radius: 0.8 }, matte()) },
        Object { translation: [0.9, 0.0, 0.0], ..object("mirror", Mesh::Sphere { radius: 0.8 }, mirror()) },
    ];
    let with = |change: &dyn Fn(&mut Environment)| {
        let mut environment = Environment { shown: true, ..environment(WHITE) };
        change(&mut environment);
        Scene { environment: Some(environment), ..plain.clone() }
    };
    let ground = |ground| Scene {
        ambient: Ambient { color: Color::rgb(0.4, 0.6, 1.0), brightness: WHITE, ground },
        ..plain.clone()
    };
    let mut lit = with(&|_| {});
    lit.lights.push(Light::Directional {
        direction: [-0.3, -1.0, -0.5],
        color: Color::WHITE,
        illuminance: WHITE,
        angular_size: 0.0,
        shadows: Some(Shadows::default()),
    });
    lit.ambient.brightness = 3.0;
    let mut kept = opened.world(SIZE, SIZE).unwrap();
    warm(&mut kept);
    for (step, scene) in [
        plain.clone(),
        with(&|_| {}),
        with(&|environment| environment.rotation = 1.0),
        with(&|environment| environment.brightness = 0.2 * WHITE),
        with(&|environment| environment.shown = false),
        with(&|environment| environment.texture = "other".to_owned()),
        lit,
        plain.clone(),
        with(&|_| {}),
        ground(Some(Color::rgb(0.6, 0.3, 0.1))),
        ground(Some(Color::rgb(0.1, 0.3, 0.1))),
        ground(None),
        with(&|environment| environment.shown = false),
        ground(Some(Color::rgb(0.6, 0.3, 0.1))),
        plain.clone(),
    ]
    .into_iter()
    .enumerate()
    {
        let mut fresh = opened.world(SIZE, SIZE).unwrap();
        warm(&mut fresh);
        let new = fresh.render(&scene).unwrap();
        assert_eq!(kept.render(&scene).unwrap(), new, "step {step} is not what a new world shows");
        assert_eq!(fresh.render(&scene).unwrap(), new, "the first frame of step {step} is not the second");
    }

    // Pixels given while no scene looks at them are seen when one does.
    give(&mut kept, "place", panorama(|_, _| MAGENTA));
    let _ = kept.render(&plain).unwrap();
    let mut fresh = opened.world(SIZE, SIZE).unwrap();
    give(&mut fresh, "place", panorama(|_, _| MAGENTA));
    assert_eq!(kept.render(&with(&|_| {})).unwrap(), fresh.render(&with(&|_| {})).unwrap());
}

#[test]
fn a_panorama_is_kept_while_the_scene_names_it_and_forgotten_after() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    let scene = under(ball(mirror()), environment(WHITE));
    let shown = world.render(&scene).unwrap();
    world.retain_textures(|_| false);
    assert!(world.has_texture("place"));
    assert_eq!(world.render(&scene).unwrap(), shown);

    let _ = world.render(&flat()).unwrap();
    world.retain_textures(|_| false);
    assert!(!world.has_texture("place"));
    let refused = world.render(&scene).unwrap_err().to_string();
    assert!(refused.contains("'place'"), "{refused}");
    // A name given pixels anew shows those and nothing of what it had.
    give(&mut world, "place", panorama(|_, _| GREEN));
    let mut fresh = opened.world(SIZE, SIZE).unwrap();
    give(&mut fresh, "place", panorama(|_, _| GREEN));
    assert_eq!(world.render(&scene).unwrap(), fresh.render(&scene).unwrap());
}

#[test]
fn an_environment_that_cannot_be_shown_is_refused_and_changes_nothing() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    give(&mut world, "place", six_ways());
    world.set_texture("numbers", 2, 1, vec![128; 8], Texel::Data).unwrap();
    let scene = under(ball(mirror()), environment(WHITE));
    let shown = world.render(&scene).unwrap();
    for (wrong, names) in [
        (environment(f32::NAN), "brightness"),
        (environment(-1.0), "brightness"),
        (environment(f32::INFINITY), "brightness"),
        (Environment { diffuse: -1.0, ..environment(WHITE) }, "diffuse"),
        (Environment { specular: f32::INFINITY, ..environment(WHITE) }, "specular"),
        (Environment { rotation: f32::NAN, ..environment(WHITE) }, "rotation"),
        (Environment { texture: "numbers".to_owned(), ..environment(WHITE) }, "given as colour"),
        (Environment { texture: "nothing".to_owned(), ..environment(WHITE) }, "'nothing'"),
    ] {
        let mut refused = under(ball(matte()), wrong);
        refused.background = Color::WHITE;
        let said = world.render(&refused).unwrap_err().to_string();
        assert!(said.contains(names), "{said}");
        assert_eq!(world.render(&scene).unwrap(), shown);
    }
}

#[test]
fn a_panorama_of_any_size_surrounds_a_scene_and_what_is_see_through_gives_no_light() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let scene = under(sheet(matte()), environment(0.5 * WHITE));
    for (width, height) in [(1, 1), (3, 7), (640, 320), (5000, 40)] {
        for (alpha, want) in [(255, 0.5), (0, 0.0)] {
            let white = [255, 255, 255, alpha].repeat((width * height) as usize);
            world.set_texture("place", width, height, white, Texel::Color).unwrap();
            let [got, ..] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
            assert!((got - want).abs() < 0.02, "{width} by {height} at {alpha} lights {got}, not {want}");
        }
    }
}

#[test]
fn a_surface_is_lit_by_the_sky_and_the_ground_as_far_as_it_faces_each() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let (sky, ground) = (Color::rgb(0.0, 0.5, 1.0), Color::rgb(1.0, 0.5, 0.0));
    let sheet = |lean: f32| Object {
        // Leaning by this much, a sheet that faces the camera faces up.
        rotation: [(-lean / 2.0).sin(), 0.0, 0.0, (lean / 2.0).cos()],
        ..sheet(matte())
    };
    for (lean, share) in [(FRAC_PI_2, 1.0), (0.0, 0.5), (-FRAC_PI_2, 0.0), (0.5, 0.74), (-1.0, 0.079)] {
        let mut scene = between(sheet(lean), sky, Some(ground), WHITE);
        // From before the sheet, however it leans.
        scene.camera.position = [0.0, 5.0 * lean.sin(), 5.0 * lean.cos()];
        scene.camera.up = [0.0, lean.cos(), -lean.sin()];
        let [red, green, blue] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
        assert!((blue - share).abs() < 0.02 && (red - (1.0 - share)).abs() < 0.02, "leaning {lean}: {red} {blue}");
        assert!((green - 0.214).abs() < 0.01, "leaning {lean}: {green}");
    }
}

#[test]
fn a_mirror_shows_the_sky_over_the_ground() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let scene = between(ball(mirror()), Color::rgb(0.0, 0.0, 1.0), Some(Color::rgb(1.0, 0.0, 0.0)), WHITE);
    let frame = world.render(&scene).unwrap();
    for (direction, want) in [
        ([0.0, 1.0, 0.0], BLUE),
        ([0.9, 0.3, 0.3], BLUE),
        ([0.0, -1.0, 0.0], RED),
        ([-0.9, -0.3, 0.3], RED),
    ] {
        let (x, y) = mirrored(direction);
        assert!(near(pixel(&frame, x, y), want), "{direction:?} shows {:?}", pixel(&frame, x, y));
    }
    // They meet softly: from one row to the next neither is left at once.
    let blues: Vec<f32> = (20..44).map(|y| light(pixel(&frame, 32, y))[2]).collect();
    assert!(blues.windows(2).all(|pair| pair[0] >= pair[1] && pair[0] - pair[1] < 0.8), "{blues:?}");
}

#[test]
fn a_sky_and_a_ground_of_one_colour_are_one_light() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let color = Color::rgb(0.8, 0.6, 0.3);
    for material in [matte(), mirror(), Material::default()] {
        let one = world.render(&between(ball(material.clone()), color, None, 0.7 * WHITE)).unwrap();
        let two = world.render(&between(ball(material), color, Some(color), 0.7 * WHITE)).unwrap();
        assert!(most_apart(&one, &two) <= 1);
    }
}

#[test]
fn the_edge_of_a_mirror_ball_shows_what_is_behind_it() {
    let Some(opened) = Opened::new() else { return };
    let size = 256;
    let mut world = opened.world(size, size).unwrap();
    give(&mut world, "place", panorama(|_, y| if y < WIDE / 4 { [255; 4] } else { BLACK }));
    let mut scene = under(ball(mirror()), environment(WHITE));
    // Seen from a little above, all that is behind the lower half is ground.
    scene.camera = Camera { position: [0.0, 0.3, 3.0], ..Camera::default() };
    let frame = world.render(&scene).unwrap();
    let specks = (size * 5 / 8..size).flat_map(|y| (0..size).map(move |x| (x, y))).filter(|(x, y)| {
        frame[((y * size + x) * 4) as usize] > 8
    });
    assert_eq!(specks.collect::<Vec<_>>(), [], "specks of the sky on the lower edge");
}

/// The direction of a point of a panorama, by its share across and down.
fn toward(across: f32, down: f32) -> [f32; 3] {
    let (round, fallen) = ((across - 0.5) * 2.0 * PI, down * PI);
    [fallen.sin() * round.sin(), fallen.cos(), -fallen.sin() * round.cos()]
}

fn dot(one: [f32; 3], other: [f32; 3]) -> f32 {
    one.iter().zip(other).map(|(one, other)| one * other).sum()
}

#[test]
fn a_matte_body_is_lit_evenly_by_all_that_it_faces() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let sun = toward(0.8, 0.3);
    let around = |x: u32, y: u32| {
        let way = toward((x as f32 + 0.5) / WIDE as f32, (y as f32 + 0.5) / (WIDE / 2) as f32);
        // A room that is brighter above, and a small bright window in it.
        let room = (90.0 + 70.0 * way[1]) as u8;
        if dot(way, sun) > 0.97 { [255; 4] } else { [room, room, room, 255] }
    };
    give(&mut world, "place", panorama(around));
    let frame = world.render(&under(ball(matte()), environment(WHITE))).unwrap();
    let mut furthest = 0.0_f32;
    for (x, y) in (6..58).step_by(3).flat_map(|y| (6..58).step_by(3).map(move |x| (x, y))) {
        let at = |pixel: u32| (pixel as f32 + 0.5 - 32.0) / (32.0 * 0.9);
        let (right, up) = (at(x), -at(y));
        let ahead = 1.0 - right * right - up * up;
        if ahead < 0.2 {
            continue;
        }
        let faces = [right, up, ahead.sqrt()];
        // What falls on it from every point it faces, by how far it is turned
        // to that and how much of all that is round it the point fills.
        let (mut fallen, mut whole) = (0.0, 0.0);
        for (across, down) in (0..WIDE / 2).flat_map(|down| (0..WIDE).map(move |across| (across, down))) {
            let shares = ((across as f32 + 0.5) / WIDE as f32, (down as f32 + 0.5) / (WIDE / 2) as f32);
            let weight = dot(faces, toward(shares.0, shares.1)).max(0.0) * (shares.1 * PI).sin();
            fallen += weight * light(around(across, down))[0];
            whole += weight;
        }
        let want = fallen / whole;
        let encoded = if want <= 0.003_130_8 { want * 12.92 } else { 1.055 * want.powf(1.0 / 2.4) - 0.055 };
        furthest = furthest.max((f32::from(pixel(&frame, x, y)[0]) - encoded * 255.0).abs());
    }
    assert!(furthest < 1.5, "the body is {furthest} from what falls on it");
}
