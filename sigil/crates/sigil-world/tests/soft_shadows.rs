//! The shadows of lights that have a size, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::{FRAC_1_SQRT_2, PI};

use common::{SIZE, WHITE, Opened, flat, light, object, pixel};
use sigil_core::Color;
use sigil_world::{
    Ambient, Anisotropy, Clearcoat, Light, Material, Mesh, Object, Scene, Shadows, Sheen, Transmission, World,
};

/// How far over the sheet every light here stands.
const HIGH: f32 = 6.0;

const LUMENS: f32 = 0.5 * WHITE * PI * 4.0 * PI * HIGH * HIGH;

fn casting() -> Option<Shadows> {
    Some(Shadows::default())
}

fn matte() -> Material {
    Material { color: Color::WHITE, roughness: 1.0, ..Material::default() }
}

/// A sheet as large as the frame, seen straight on, and what is over it.
fn sheet(look: Material, over: Vec<Object>, lights: Vec<Light>) -> Scene {
    let mut scene = flat();
    scene.ambient = Ambient { brightness: 0.0, ..Ambient::default() };
    scene.objects = vec![object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, look)];
    scene.objects.extend(over);
    scene.lights = lights;
    scene
}

/// A board over the left half of the sheet, whose edge runs up the middle of
/// the frame: near the sheet at the bottom, and far from it at the top.
fn leaning_board() -> Object {
    let (low, high) = (0.15_f32, 2.15_f32);
    let half = (high - low).atan2(2.0) / 2.0;
    Object {
        translation: [-2.0, 0.0, (low + high) / 2.0],
        rotation: [half.sin(), 0.0, 0.0, half.cos()],
        ..object("board", Mesh::Box { size: [4.0, 2.0_f32.hypot(high - low), 0.01], radius: 0.0 }, matte())
    }
}

/// The lights that have a size, each as large as `radius` all round.
fn sized(radius: f32, shadows: Option<Shadows>) -> [(&'static str, Light); 5] {
    let (color, position, target) = (Color::WHITE, [0.0, 0.0, HIGH], [0.0; 3]);
    let sun = Light::Directional {
        direction: [0.0, 0.0, -1.0],
        color,
        illuminance: 0.5 * WHITE * PI,
        angular_size: 2.0 * (radius / HIGH).atan(),
        shadows,
    };
    let lamp = Light::Point { position, color, intensity: LUMENS, range: None, radius, shadows };
    let spot = Light::Spot {
        position,
        target,
        color,
        intensity: LUMENS,
        range: None,
        inner_cone_angle: 0.6,
        outer_cone_angle: 0.7,
        radius,
        shadows,
    };
    let (width, height) = (2.0 * radius, 2.0 * radius);
    let window = Light::Rect { position, target, width, height, color, intensity: LUMENS / 4.0, range: None, shadows };
    let disc = Light::Disk { position, target, radius, color, intensity: LUMENS / 4.0, range: None, shadows };
    [("a sun", sun), ("a lamp", lamp), ("a spot", spot), ("a window", window), ("a disc", disc)]
}

/// How many pixels of a row, right of the middle, are neither lit whole nor
/// not at all: half of how wide the edge of the shadow is there.
fn edge(frame: &[u8], row: u32) -> usize {
    let lit = |x| light(pixel(frame, x, row))[0];
    let whole = lit(SIZE - 1);
    assert!(whole > 0.3, "the far side of the frame is lit, not {whole}");
    (SIZE / 2..SIZE).filter(|x| lit(*x) < 0.96 * whole).count()
}

const TOP: u32 = 6;
const BOTTOM: u32 = SIZE - 7;

#[test]
fn a_light_with_a_size_casts_a_shadow_wider_far_from_its_caster_than_near_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut edges = |light| {
        let frame = world.render(&sheet(matte(), vec![leaning_board()], vec![light])).unwrap();
        (edge(&frame, BOTTOM), edge(&frame, TOP))
    };
    for (what, light) in sized(1.0, casting()) {
        let (near, far) = edges(light);
        assert!(near <= 2 && far >= 6, "{what}'s shadow has an edge of {near} pixels near its caster and {far} far from it");
    }
    // One twice as large casts a shadow whose edge is about twice as wide.
    for ((what, small), (_, large)) in sized(0.4, casting()).into_iter().zip(sized(0.8, casting())) {
        let ((_, small), (_, large)) = (edges(small), edges(large));
        assert!((1.6 * small as f32..2.6 * small as f32).contains(&(large as f32)), "{what}: {small} and {large} pixels");
    }
}

#[test]
fn a_wide_shadow_is_as_smooth_as_it_is_with_the_most_samples() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let most = Some(Shadows { samples: Shadows::MOST_SAMPLES, ..Shadows::default() });
    for ((what, light), (_, smooth)) in sized(1.0, casting()).into_iter().zip(sized(1.0, most)) {
        let [shown, smooth] = [light, smooth]
            .map(|light| world.render(&sheet(matte(), vec![leaning_board()], vec![light])).unwrap());
        // Where the edge of the shadow is, and it is widest.
        let edge: Vec<_> = (0..SIZE / 2)
            .flat_map(|y| (0..SIZE).map(move |x| (x, y)))
            .filter(|(x, y)| (20..200).contains(&pixel(&smooth, *x, *y)[0]))
            .map(|(x, y)| f32::from(pixel(&shown, x, y)[0]) - f32::from(pixel(&smooth, x, y)[0]))
            .collect();
        let apart = (edge.iter().map(|apart| apart * apart).sum::<f32>() / edge.len() as f32).sqrt();
        assert!(edge.len() > 100 && apart < 3.0, "{what}'s shadow is {apart} of 255 off a smooth one");
    }
}

/// A lamp, a spot and a sun whose light comes in low over a floor with a ball,
/// a board that leans and a post on it, each with a `radius` seen from the floor.
fn low(kind: usize, radius: f32, aside: [f32; 2]) -> Scene {
    // The light, and the ways across and up it, seen from the middle of the floor.
    let (from, across, up) = ([-4.0, 0.0, 2.2], [0.0, 1.0, 0.0], [0.482, 0.0, 0.876]);
    let position = [0, 1, 2].map(|part| from[part] + across[part] * aside[0] + up[part] * aside[1]);
    let (color, target, shadows) = (Color::WHITE, [0.0; 3], casting());
    let away = position.iter().map(|part| part * part).sum::<f32>();
    let intensity = 0.7 * WHITE * PI * 4.0 * PI * away;
    let light = match kind {
        0 => Light::Directional {
            direction: position.map(|part| -part),
            color,
            illuminance: 0.7 * WHITE * PI,
            angular_size: 2.0 * (radius / away.sqrt()).atan(),
            shadows,
        },
        1 => Light::Point { position, color, intensity, range: None, radius, shadows },
        _ => Light::Spot {
            position,
            target,
            color,
            intensity,
            range: None,
            inner_cone_angle: 0.8,
            outer_cone_angle: 0.9,
            radius,
            shadows,
        },
    };
    let over = vec![
        Object { translation: [-0.5, 0.45, 0.25], ..object("ball", Mesh::Sphere { radius: 0.25 }, matte()) },
        Object {
            translation: [0.45, -0.4, 0.2],
            rotation: [0.0, -0.3, 0.0, 0.954],
            ..object("board", Mesh::Box { size: [0.7, 0.6, 0.04], radius: 0.0 }, matte())
        },
        Object { translation: [-0.6, -0.5, 0.3], ..object("post", Mesh::Box { size: [0.08, 0.08, 0.6], radius: 0.0 }, matte()) },
    ];
    let mut scene = sheet(matte(), over, vec![light]);
    scene.camera.position = [0.0, -2.0, 4.0];
    scene.camera.orthographic = Some(2.4);
    scene
}

/// How much light a grey frame shows at each pixel.
fn lit(frame: &[u8]) -> Vec<f32> {
    frame.chunks(4).map(|pixel| light([pixel[0]; 4])[0]).collect()
}

/// The light of a scene under many lights with no size that lie all over a disc
/// so large, each told how far across and up it is from the middle.
fn summed(world: &mut World, radius: f32, sharp: impl Fn([f32; 2]) -> Scene) -> Vec<f32> {
    const PARTS: usize = 80;
    let mut summed = vec![];
    for part in 0..PARTS {
        let out = radius * ((part as f32 + 0.5) / PARTS as f32).sqrt();
        let (down, along) = (part as f32 * 2.399_963).sin_cos();
        let shown = lit(&world.render(&sharp([out * along, out * down])).unwrap());
        summed.resize(shown.len(), 0.0);
        for (sum, lit) in summed.iter_mut().zip(shown) {
            *sum += lit / PARTS as f32;
        }
    }
    summed
}

#[test]
fn a_soft_shadow_is_the_sum_of_sharp_ones_from_all_over_a_light_that_comes_in_low() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    for (kind, what) in ["a sun", "a lamp", "a spot"].into_iter().enumerate() {
        let shown = lit(&world.render(&low(kind, 0.4, [0.0; 2])).unwrap());
        let summed = summed(&mut world, 0.4, |aside| low(kind, 0.0, aside));
        let apart: Vec<_> = shown.iter().zip(&summed).map(|(lit, sum)| lit - sum).collect();
        // A surface that leaned into its own shadow would be darker all over.
        let mean = apart.iter().sum::<f32>() / apart.len() as f32;
        assert!(mean.abs() < 0.004, "under {what} the scene is {mean} off as bright as it should be");
        let spread = (apart.iter().map(|apart| apart * apart).sum::<f32>() / apart.len() as f32).sqrt();
        assert!(spread < 0.016, "the shadows of {what} are {spread} off the sum of those from all over it");
    }
}

/// The lights that are round, over the sheet, as `sized` has them, but so far
/// `aside` of its middle.
fn round(kind: usize, radius: f32, aside: [f32; 2]) -> Light {
    let from = [aside[0], aside[1], HIGH];
    match sized(radius, casting())[kind].1.clone() {
        Light::Directional { color, illuminance, angular_size, shadows, .. } => {
            Light::Directional { direction: from.map(|part| -part), color, illuminance, angular_size, shadows }
        }
        Light::Point { color, intensity, range, radius, shadows, .. } => {
            Light::Point { position: from, color, intensity, range, radius, shadows }
        }
        Light::Spot { target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows, .. } => {
            Light::Spot { position: from, target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows }
        }
        Light::Rect { .. } | Light::Disk { .. } => unreachable!("it has one face"),
    }
}

#[test]
fn the_shadow_of_a_disc_of_light_is_the_sum_of_those_from_small_ones_all_over_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let under = |[across, up]: [f32; 2], radius: f32| {
        let light = Light::Disk {
            position: [across, up, HIGH],
            target: [across, up, 0.0],
            radius,
            color: Color::WHITE,
            intensity: LUMENS / 4.0,
            range: None,
            shadows: casting(),
        };
        sheet(matte(), vec![leaning_board()], vec![light])
    };
    let shown = lit(&world.render(&under([0.0; 2], 0.8)).unwrap());
    let sum = summed(&mut world, 0.8, |aside| under(aside, 0.02));
    let off = (shown.iter().zip(&sum).map(|(lit, sum)| (lit - sum).powi(2)).sum::<f32>() / sum.len() as f32).sqrt();
    assert!(off < 0.02, "the light is {off} off what it should be");
}

#[test]
fn the_shadows_of_a_row_of_slats_run_into_each_other_as_under_the_sum_of_sharp_lights() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    // Seen from under them, with gaps half as wide as they are.
    let slats: Vec<_> = (0..17)
        .map(|at| Object {
            translation: [(at as f32 - 8.0) * 0.36, 0.0, 2.0],
            ..object(&format!("slat {at}"), Mesh::Box { size: [0.24, 6.0, 0.02], radius: 0.0 }, matte())
        })
        .collect();
    let scene = |light| {
        let mut scene = sheet(matte(), slats.clone(), vec![light]);
        scene.camera.position = [0.0, 0.0, 1.5];
        scene
    };
    // How much light each column has, so that grain is no part of it.
    let across = |lit: &[f32]| -> Vec<f32> {
        (0..SIZE as usize).map(|x| lit.iter().skip(x).step_by(SIZE as usize).sum::<f32>() / SIZE as f32).collect()
    };
    for (kind, what) in ["a sun", "a lamp", "a spot"].into_iter().enumerate() {
        let shown = across(&lit(&world.render(&scene(round(kind, 0.8, [0.0; 2]))).unwrap()));
        let sum = across(&summed(&mut world, 0.8, |aside| scene(round(kind, 0.0, aside))));
        let off = (shown.iter().zip(&sum).map(|(lit, sum)| (lit - sum).powi(2)).sum::<f32>() / SIZE as f32).sqrt();
        assert!(off < 0.03, "under {what} the light is {off} off what it should be");
    }
}

#[test]
fn more_samples_bring_a_soft_shadow_nearer_to_what_it_should_be() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    for (kind, what) in ["a sun", "a lamp", "a spot"].into_iter().enumerate() {
        let sum = summed(&mut world, 0.8, |aside| low(kind, 0.0, aside));
        let mut off = |samples| {
            let mut scene = low(kind, 0.8, [0.0; 2]);
            for light in &mut scene.lights {
                let (Light::Directional { shadows, .. }
                | Light::Point { shadows, .. }
                | Light::Spot { shadows, .. }
                | Light::Rect { shadows, .. }
                | Light::Disk { shadows, .. }) = light;
                *shadows = Some(Shadows { samples, ..Shadows::default() });
            }
            let shown = lit(&world.render(&scene).unwrap());
            (shown.iter().zip(&sum).map(|(lit, sum)| (lit - sum).powi(2)).sum::<f32>() / sum.len() as f32).sqrt()
        };
        let (few, most) = (off(8), off(Shadows::MOST_SAMPLES));
        assert!(few > 1.3 * most, "under {what} the light is {few} off with eight samples and {most} with the most");
    }
}

/// How much two parts of a frame that lie side by side, each four pixels wide and
/// high, differ in how far off they are from what they should be, at the most.
fn step(shown: &[f32], sum: &[f32]) -> f32 {
    const PART: usize = 4;
    let (wide, parts) = (SIZE as usize, SIZE as usize / PART);
    let off = |x: usize, y: usize| {
        let within = (0..PART * PART).map(|at| (y * PART + at / PART) * wide + x * PART + at % PART);
        within.map(|at| shown[at] - sum[at]).sum::<f32>() / (PART * PART) as f32
    };
    let mut most = 0.0_f32;
    for y in 0..parts {
        for x in 1..parts {
            most = most.max((off(x, y) - off(x - 1, y)).abs()).max((off(y, x) - off(y, x - 1)).abs());
        }
    }
    most
}

#[test]
fn a_wide_shadow_has_no_edge_in_it_that_the_sum_of_sharp_ones_has_not() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    // The sheet seen from straight above, from under all that is high.
    let seen = |over: Vec<Object>, light, [x, y]: [f32; 2], wide| {
        let mut scene = sheet(matte(), over, vec![light]);
        scene.camera.position = [x, y, 1.5];
        scene.camera.target = [x, y, 0.0];
        scene.camera.orthographic = Some(wide);
        scene
    };
    // Behind a ring that lies on the sheet, under a low sun.
    let ring = Object {
        translation: [0.0, 0.0, 0.12],
        rotation: [FRAC_1_SQRT_2, 0.0, 0.0, FRAC_1_SQRT_2],
        ..object("ring", Mesh::Torus { minor: 0.12, major: 0.5 }, matte())
    };
    let behind = |angular_size, aside: [f32; 2]| {
        let direction = [6.0 - 0.2 * aside[1], -aside[0], -1.3 - 0.98 * aside[1]];
        let light = Light::Directional { direction, color: Color::WHITE, illuminance: 2.0 * WHITE * PI, angular_size, shadows: casting() };
        seen(vec![ring.clone()], light, [1.1, 0.0], 0.9)
    };
    let shown = lit(&world.render(&behind(0.28, [0.0; 2])).unwrap());
    let sum = summed(&mut world, 6.1 * 0.14_f32.tan(), |aside| behind(0.0, aside));
    let step_behind = step(&shown, &sum);
    assert!(step_behind < 0.08, "the shadow behind a ring has a step of {step_behind} in it");
    // Beside a ball under a board, under a very large lamp.
    let high = vec![
        Object { translation: [0.0, 0.0, 1.8], ..object("board", Mesh::Box { size: [2.4, 1.6, 0.05], radius: 0.0 }, matte()) },
        Object { translation: [-0.4, -0.3, 0.3], ..object("ball", Mesh::Sphere { radius: 0.3 }, matte()) },
    ];
    let beside = |radius, aside: [f32; 2]| {
        // The ways across and up the lamp, seen from the middle of the sheet.
        let (across, up) = ([0.707, -0.707, 0.0], [0.6, 0.6, 0.53]);
        let position = [0, 1, 2].map(|part| [-2.0, -2.0, 4.5][part] + across[part] * aside[0] + up[part] * aside[1]);
        let light = Light::Point { position, color: Color::WHITE, intensity: 1.5 * LUMENS, range: None, radius, shadows: casting() };
        seen(high.clone(), light, [-0.8, -0.95], 0.8)
    };
    let shown = lit(&world.render(&beside(1.4, [0.0; 2])).unwrap());
    let sum = summed(&mut world, 1.4, |aside| beside(0.0, aside));
    let step_beside = step(&shown, &sum);
    assert!(step_beside < 0.08, "the shadow beside a ball has a step of {step_beside} in it");
}

#[test]
fn a_light_with_no_size_casts_a_sharp_shadow_that_asks_for_no_samples() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    // A window always has a size.
    for kind in 0..3 {
        let mut shown = |samples| {
            let shadows = Some(Shadows { samples, ..Shadows::default() });
            let (what, light) = sized(0.0, shadows)[kind].clone();
            (what, world.render(&sheet(matte(), vec![leaning_board()], vec![light])).unwrap())
        };
        let (what, frame) = shown(48);
        assert!(edge(&frame, TOP) <= 2 && edge(&frame, BOTTOM) <= 2, "{what}'s shadow is sharp all along");
        assert_eq!(frame, shown(1).1, "{what} with no size has the renderer's own shadow, however many samples it is given");
    }
}

/// A board over the whole sheet that the camera, which is under it, does not
/// see, and the scene it is in. `side` is which side of the sheet the camera is
/// on, over it or under, and the sheet faces that way.
fn covered(look: Material, light: Light, side: f32) -> Scene {
    let board = Object {
        translation: [0.0, 0.0, 4.0],
        ..object("board", Mesh::Box { size: [30.0, 30.0, 0.01], radius: 0.0 }, matte())
    };
    let mut scene = sheet(look, vec![board], vec![light]);
    if side < 0.0 {
        scene.objects[0].rotation = [0.0, 1.0, 0.0, 0.0];
    }
    scene.camera.position = [0.0, 0.0, side * 3.0];
    scene.camera.far = 6.0;
    scene
}

#[test]
fn every_surface_wholly_in_a_soft_shadow_gets_nothing_of_the_light() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let sheen = Some(Sheen { color: Color::WHITE, roughness: 0.4 });
    let coat = Some(Clearcoat { factor: 1.0, roughness: 0.1 });
    let looks = [
        ("matte", 1.0, matte()),
        ("polished", 1.0, Material { roughness: 0.2, metallic: 1.0, ..matte() }),
        ("one that mirrors nothing", 1.0, Material { specular: 0.0, roughness: 0.3, ..matte() }),
        ("brushed", 1.0, Material {
            anisotropy: Some(Anisotropy { strength: 0.8, rotation: 0.3 }),
            roughness: 0.4,
            metallic: 1.0,
            ..matte()
        }),
        ("a cloth", 1.0, Material { sheen, ..matte() }),
        ("lacquered", 1.0, Material { clearcoat: coat, ..matte() }),
        ("a lacquered cloth", 1.0, Material { clearcoat: coat, sheen, ..matte() }),
        // Seen from behind, by the light that comes through it.
        ("a leaf", -1.0, Material {
            transmission: Some(Transmission { factor: 0.0, diffuse: 0.8, ..Transmission::default() }),
            ..matte()
        }),
    ];
    for (surface, side, look) in looks {
        let kinds = sized(0.5, casting()).into_iter().zip(sized(0.5, None));
        for ((what, casts), (_, casts_none)) in kinds {
            let mut middle = |light| {
                let frame = world.render(&covered(look.clone(), light, side)).unwrap();
                pixel(&frame, SIZE / 2 + 1, SIZE / 2 + 1)
            };
            let (dark, lit) = (middle(casts), middle(casts_none));
            assert!(lit[0] > 40, "{surface} under {what} that casts no shadow shows {lit:?}");
            assert!(dark[..3].iter().all(|part| *part <= 1), "{surface} wholly in the shadow of {what} shows {dark:?}");
        }
    }
}

#[test]
fn what_is_within_a_ball_of_light_casts_no_shadow() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut lit = |under: f32, across: f32| {
        let shade = Object {
            translation: [0.0, 0.0, HIGH - under],
            ..object("shade", Mesh::Box { size: [across, across, 0.05], radius: 0.0 }, matte())
        };
        let [_, (_, lamp), ..] = sized(0.5, casting());
        let mut scene = sheet(matte(), vec![shade], vec![lamp]);
        scene.camera.position = [0.0, 0.0, 3.0];
        light(pixel(&world.render(&scene).unwrap(), 32, 32))[0]
    };
    assert!(lit(0.3, 0.4) > 0.45, "a bulb inside the light it gives is not in its way");
    assert!(lit(1.0, 3.0) < 0.05, "a shade under the light is");
}

#[test]
fn what_holds_a_bulb_from_outside_its_light_shades_only_where_it_is_outside() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    // An arm that reaches from within the ball of the light far out to one side.
    let arm = Object {
        translation: [1.4, 0.0, HIGH - 0.4],
        ..object("arm", Mesh::Box { size: [3.2, 0.5, 0.05], radius: 0.0 }, matte())
    };
    let [_, (_, lamp), ..] = sized(0.5, casting());
    let mut scene = sheet(matte(), vec![arm], vec![lamp]);
    scene.camera.position = [0.0, 0.0, 3.0];
    let held = light(pixel(&world.render(&scene).unwrap(), 32, 32))[0];
    scene.objects.truncate(1);
    let bare = light(pixel(&world.render(&scene).unwrap(), 32, 32))[0];
    assert!(held > 0.7 * bare, "under the light {held} is left of {bare}");
}

#[test]
fn a_shadow_is_dark_at_the_foot_of_its_caster_under_a_low_window() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    // A strip that reaches down to the sheet, and a board that stands on it.
    let strip = |shadows| Light::Rect {
        position: [-4.0, 0.0, 1.2],
        target: [0.0, 0.0, 1.2],
        width: 3.0,
        height: 0.3,
        color: Color::WHITE,
        intensity: LUMENS,
        range: None,
        shadows,
    };
    let board = Object {
        translation: [-1.0, 0.0, 0.75],
        ..object("board", Mesh::Box { size: [0.1, 1.2, 1.5], radius: 0.0 }, matte())
    };
    let mut lit = |shadows| {
        let mut scene = sheet(matte(), vec![board.clone()], vec![strip(shadows)]);
        scene.camera.position = [-0.7, 0.0, 8.0];
        scene.camera.target = [-0.7, 0.0, 0.0];
        scene.camera.orthographic = Some(0.4);
        let frame = world.render(&scene).unwrap();
        // From a hair behind the board to a third of a unit off.
        let behind = (12..SIZE - 4).flat_map(|x| (20..SIZE - 20).map(move |y| (x, y)));
        behind.map(|(x, y)| light(pixel(&frame, x, y))[0]).sum::<f32>()
    };
    let share = lit(casting()) / lit(None);
    assert!(share < 0.02, "behind the foot of the board {share} of the light comes through");
}

#[test]
fn a_shade_just_outside_a_ball_of_light_keeps_the_light_in() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let radius = 0.5;
    // Four walls round the light, and a bulb that fills nearly all of it.
    let walls = (0..4).map(|side| {
        let (across, deep) = [(1.0, 0.0), (0.0, 1.0), (-1.0, 0.0), (0.0, -1.0)][side];
        let off = 1.2 * radius;
        Object {
            translation: [across * off, deep * off, HIGH],
            ..object(&format!("wall {side}"), Mesh::Box {
                size: [if deep == 0.0 { 0.02 } else { 2.0 * off }, if across == 0.0 { 0.02 } else { 2.0 * off }, 6.0],
                radius: 0.0,
            }, matte())
        }
    });
    let bulb = Object {
        translation: [0.0, 0.0, HIGH],
        ..object("bulb", Mesh::Sphere { radius: 0.95 * radius }, matte())
    };
    let shade: Vec<_> = walls.chain([bulb]).collect();
    // The camera is between the light and the sheet, of which it sees the corners.
    let mut corners = |light, over: Vec<Object>| {
        let mut scene = sheet(matte(), over, vec![light]);
        scene.objects[0].mesh = Mesh::Rectangle { width: 40.0, height: 40.0 };
        scene.camera.position = [0.0, 0.0, 4.0];
        scene.camera.orthographic = Some(24.0);
        let frame = world.render(&scene).unwrap();
        [(1, 1), (32, 1), (62, 32), (62, 62)].map(|(x, y)| pixel(&frame, x, y)[0])
    };
    for (what, light) in sized(radius, casting()).into_iter().skip(1).take(2) {
        // A spot as wide as a renderer has them, so that it lights what the lamp does.
        let light = match light {
            Light::Spot { position, target, color, intensity, range, radius, shadows, .. } => {
                let (inner_cone_angle, outer_cone_angle) = (1.4, 1.5);
                Light::Spot { position, target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows }
            }
            light => light,
        };
        let (open, shaded) = (corners(light.clone(), vec![]), corners(light, shade.clone()));
        assert!(open.iter().all(|part| *part > 20), "{what} with no shade lights the corners: {open:?}");
        assert!(shaded.iter().all(|part| *part <= 1), "{what} in its shade lets light by: {shaded:?}");
    }
}

#[test]
fn a_window_casts_the_shadows_it_was_given_beside_another_in_the_same_place() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut shown = |lights| world.render(&sheet(matte(), vec![leaning_board()], lights)).unwrap();
    let window = |shadows| sized(1.0, shadows)[3].1.clone();
    // Back to back with the first, so that it lights nothing here.
    let behind = |shadows| match window(shadows) {
        Light::Rect { position, width, height, color, intensity, range, shadows, .. } => {
            Light::Rect { position, target: [0.0, 0.0, 2.0 * HIGH], width, height, color, intensity, range, shadows }
        }
        _ => unreachable!(),
    };
    let few = Some(Shadows { samples: 4, ..Shadows::default() });
    let lifted = Some(Shadows { normal_bias: Some(20.0), ..Shadows::default() });
    for (what, own) in [("none", None), ("its own", casting())] {
        let alone = shown(vec![window(own)]);
        for other in [None, casting(), few, lifted] {
            assert!(shown(vec![behind(other), window(own)]) == alone, "a window with {what} beside one with {other:?}");
            assert!(shown(vec![window(own), behind(other)]) == alone, "a window with {what} before one with {other:?}");
        }
    }
}

#[test]
fn a_kept_scene_draws_the_soft_shadow_a_fresh_one_does() {
    let Some(opened) = Opened::new() else { return };
    let mut kept = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let moved = |light: Light| match light {
        Light::Directional { color, illuminance, angular_size, shadows, .. } => {
            Light::Directional { direction: [0.2, 0.1, -1.0], color, illuminance, angular_size, shadows }
        }
        Light::Point { color, intensity, range, radius, shadows, .. } => {
            Light::Point { position: [0.8, 0.4, 5.0], color, intensity, range, radius, shadows }
        }
        Light::Spot { target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows, .. } => {
            let position = [0.8, 0.4, 5.0];
            Light::Spot { position, target, color, intensity, range, inner_cone_angle, outer_cone_angle, radius, shadows }
        }
        Light::Rect { target, width, height, color, intensity, range, shadows, .. } => {
            Light::Rect { position: [0.8, 0.4, 5.0], target, width, height, color, intensity, range, shadows }
        }
        Light::Disk { target, radius, color, intensity, range, shadows, .. } => {
            Light::Disk { position: [0.8, 0.4, 5.0], target, radius, color, intensity, range, shadows }
        }
    };
    let few = Some(Shadows { samples: 8, normal_bias: Some(3.0) });
    for kind in 0..5 {
        let one = |radius, shadows| sized(radius, shadows)[kind].1.clone();
        let steps = [
            ("made", vec![one(1.0, casting())]),
            ("moved", vec![moved(one(1.0, casting()))]),
            ("resized", vec![moved(one(0.3, casting()))]),
            ("with other shadows", vec![moved(one(0.3, few))]),
            ("with none", vec![moved(one(0.3, None))]),
            ("with shadows again", vec![one(0.6, casting())]),
            ("removed", vec![]),
            ("back", vec![one(0.6, casting())]),
        ];
        for (step, lights) in steps {
            let what = sized(1.0, None)[kind].0;
            let scene = sheet(matte(), vec![leaning_board()], lights);
            let fresh = opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap();
            assert!(kept.render(&scene).unwrap() == fresh, "{what} {step} is drawn as it would be anew");
        }
    }
}

#[test]
fn more_lights_that_cast_shadows_than_the_device_has_maps_for_are_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let layers = world.device().0.limits().max_texture_array_layers as usize;
    let [(_, sun), (_, lamp), (_, spot), (_, window), _] = sized(1.0, casting());
    let mut refused = |lights| world.render(&sheet(matte(), vec![], lights)).unwrap_err().to_string();
    let mut lamps = vec![lamp; layers / 6];
    lamps.push(window);
    let told = refused(lamps);
    assert!(told.contains(&format!("{} point lights", layers / 6 + 1)) && told.contains(&format!("for {}", layers / 6)), "{told}");
    // Each sun takes four of the maps the spots have theirs from.
    let mut spots = vec![spot; layers - 3];
    spots.push(sun);
    let told = refused(spots);
    assert!(told.contains(&format!("{} spot lights and 1 suns", layers - 3)) && told.contains(&format!("{} spot lights,", layers - 4)), "{told}");
}

#[test]
fn a_light_whose_shadows_are_no_shadows_is_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut refused = |light| world.render(&sheet(matte(), vec![], vec![light])).unwrap_err().to_string();
    let [(_, sun), (_, lamp), ..] = sized(1.0, Some(Shadows { samples: 0, ..Shadows::default() }));
    assert!(refused(lamp).contains("from 1 to 256"));
    let Light::Directional { direction, color, illuminance, .. } = sun else { unreachable!() };
    let wide = Light::Directional { direction, color, illuminance, angular_size: PI, shadows: None };
    assert!(refused(wide).contains("angular size"));
    let [_, _, _, (_, window), _] = sized(1.0, Some(Shadows { normal_bias: Some(f32::NAN), ..Shadows::default() }));
    assert!(refused(window).contains("normal bias"));
}
