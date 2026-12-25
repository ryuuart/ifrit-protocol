//! The soft shine of fibres along a surface, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::PI;

use common::{SIZE, WHITE, Opened, flat, light, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{
    Alpha, Anisotropy, Clearcoat, Instances, Light, Material, Mesh, Object, Place, Scene, Shadows, Sheen, Tonemap,
    Transmission,
};

fn sheen(color: Color, roughness: f32) -> Option<Sheen> {
    Some(Sheen { color, roughness })
}

/// A matte cloth of one grey.
fn cloth(tone: f32, sheen: Option<Sheen>) -> Material {
    Material {
        color: Color::rgb(tone, tone, tone),
        roughness: 1.0,
        specular: 0.0,
        sheen,
        ..Material::default()
    }
}

/// A sun from where the scene is seen.
fn sun(shown: f32) -> Light {
    Light::Directional {
        direction: [0.0, 0.0, -1.0],
        color: Color::WHITE,
        illuminance: shown * WHITE * PI,
        angular_size: 0.0,
        shadows: None,
    }
}

/// A ball as wide as nine tenths of the frame, in the dark.
fn ball(material: Material) -> Scene {
    let mut scene = flat();
    scene.ambient.brightness = 0.0;
    scene.objects.push(object("ball", Mesh::Sphere { radius: 0.9 }, material));
    scene
}

/// The light of the pixel whose middle is nearest `across` of the way from
/// the middle of such a ball to its edge.
fn shown(frame: &[u8], across: f32) -> [f32; 3] {
    light(pixel(frame, (32.0 + across * 0.9 * 32.0) as u32, 32))
}

/// How far apart two frames are at the most, a byte.
fn apart(one: &[u8], other: &[u8]) -> u8 {
    one.iter().zip(other).map(|(one, other)| one.abs_diff(*other)).max().unwrap_or(0)
}

#[test]
fn a_sheen_shines_at_the_rim_in_its_own_colour_and_further_in_the_rougher_it_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut lit = |sheen| {
        let mut scene = ball(cloth(0.0, sheen));
        scene.lights.push(sun(1.0));
        world.render(&scene).unwrap()
    };
    let gold = Color::rgb(1.0, 0.7, 0.0);
    let (fine, coarse) = (lit(sheen(gold, 0.3)), lit(sheen(gold, 0.9)));
    let [middle, ..] = shown(&fine, 0.0);
    let [red, green, blue] = shown(&fine, 0.95);
    assert!(red > middle + 0.05, "{red} at the rim and {middle} in the middle");
    // The tint is 0.448 of green in light, and none of blue.
    assert!((green / red - 0.448).abs() < 0.03 && blue < 0.002, "{red} {green} {blue}");
    // How bright it is halfway in, for how bright it is at the rim.
    let spread = |frame: &[u8]| shown(frame, 0.6)[0] / shown(frame, 0.95)[0];
    assert!(spread(&coarse) > 2.0 * spread(&fine), "{} and {}", spread(&coarse), spread(&fine));
    assert!(lit(None).chunks(4).all(|pixel| pixel[..3] == [0; 3]), "black cloth with no sheen shows light");
}

#[test]
fn a_black_sheen_is_none() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut lit = |sheen| {
        let mut scene = ball(Material { specular: 1.0, roughness: 0.3, ..cloth(0.6, sheen) });
        scene.ambient.brightness = 0.2 * WHITE;
        scene.lights.push(sun(0.5));
        world.render(&scene).unwrap()
    };
    let none = lit(None);
    assert_eq!(none, lit(sheen(Color::BLACK, 0.5)));
    assert_ne!(none, lit(sheen(Color::rgb(0.5, 0.5, 0.5), 0.5)));
}

#[test]
fn every_kind_of_light_shines_on_a_sheen() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let far = 40.0;
    let lumens = WHITE * PI * 4.0 * PI * far * far;
    let lamp = Light::Point {
        position: [0.0, 0.0, far],
        color: Color::WHITE,
        intensity: lumens,
        range: None,
        radius: 0.0,
        shadows: None,
    };
    let spot = Light::Spot {
        position: [0.0, 0.0, far],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens,
        range: None,
        inner_cone_angle: 0.3,
        outer_cone_angle: 0.4,
        radius: 0.0,
        shadows: None,
    };
    // A rectangle as small as this from as far is a lamp that faces the
    // ball, and gives as much there for a quarter of the lumens.
    let rectangle = Light::Rect {
        position: [0.0, 0.0, far],
        target: [0.0; 3],
        width: 1.0,
        height: 1.0,
        color: Color::WHITE,
        intensity: lumens / 4.0,
        range: None,
        shadows: None,
    };
    let mut lit = |light: Light| {
        let mut scene = ball(cloth(0.0, sheen(Color::WHITE, 0.6)));
        scene.lights.push(light);
        world.render(&scene).unwrap()
    };
    let by_sun = lit(sun(1.0));
    assert!(shown(&by_sun, 0.9)[0] > 0.1);
    // So is a disc.
    let disc = Light::Disk {
        position: [0.0, 0.0, far],
        target: [0.0; 3],
        radius: 0.5,
        color: Color::WHITE,
        intensity: lumens / 4.0,
        range: None,
        shadows: None,
    };
    for light in [lamp, spot, rectangle, disc] {
        let by_light = lit(light.clone());
        for across in [0.0, 0.5, 0.8, 0.9] {
            let (want, got) = (shown(&by_sun, across)[0], shown(&by_light, across)[0]);
            assert!((want - got).abs() < 0.03, "{light:?} shows {got} at {across}, and a sun as bright {want}");
        }
    }
}

#[test]
fn a_wide_rectangle_shines_on_a_sheen_as_the_pieces_it_is_cut_into_do() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // Three units square, beside the ball and near it, whole and in 36.
    let mut lit = |cut: i32| {
        let size = 3.0 / cut as f32;
        let mut scene = ball(cloth(0.5, sheen(Color::WHITE, 0.5)));
        for piece in 0..cut * cut {
            let along = |step: i32| (step as f32 + 0.5) * size - 1.5;
            let (side, up) = (along(piece % cut), along(piece / cut));
            scene.lights.push(Light::Rect {
                position: [2.0, up, side],
                target: [0.0, up, side],
                width: size,
                height: size,
                color: Color::WHITE,
                intensity: 40.0 * WHITE / (cut * cut) as f32,
                range: None,
                shadows: None,
            });
        }
        world.render(&scene).unwrap()
    };
    let (whole, pieces) = (lit(1), lit(6));
    assert!(shown(&whole, 0.9)[0] > 0.1);
    for across in [-0.9, -0.5, 0.0, 0.5, 0.8, 0.9] {
        let (want, got) = (shown(&pieces, across)[0], shown(&whole, across)[0]);
        assert!((want - got).abs() < 0.03, "{got} at {across}, and {want} from its pieces");
    }
}

#[test]
fn bodies_of_many_colours_are_drawn_with_a_sheen_as_each_would_be_alone() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let place = |index: usize| Place {
        translation: [(index % 6) as f32 * 0.32 - 0.8, (index / 6) as f32 * 0.32 - 0.8, 0.0],
        rotation: [0.0, 0.0, 0.0, 1.0],
        scale: [1.0; 3],
    };
    // Bodies drawn together are coloured in whole parts of 255.
    let tint = |index: usize| Color::rgb(index as f32 * 7.0 / 255.0, 0.4, 1.0 - index as f32 * 7.0 / 255.0);
    let body = |sheen| object("body", Mesh::Sphere { radius: 0.15 }, cloth(1.0, sheen));
    let mut scene = flat();
    scene.lights.push(sun(0.5));
    let mut frames = Vec::new();
    for sheen in [None, sheen(Color::rgb(1.0, 0.8, 0.5), 0.6), None] {
        let instances = Instances::new((0..36).map(place).collect(), Some((0..36).map(tint).collect())).unwrap();
        scene.objects = vec![Object { instances: Some(instances), ..body(sheen) }];
        let together = world.render(&scene).unwrap();
        scene.objects = (0..36)
            .map(|index| Object {
                key: index.to_string(),
                translation: place(index).translation,
                material: Material { color: tint(index), ..body(sheen).material },
                ..body(sheen)
            })
            .collect();
        assert_eq!(together, world.render(&scene).unwrap(), "{sheen:?}");
        frames.push(together);
    }
    assert!(frames[0] == frames[2] && apart(&frames[0], &frames[1]) > 20);
    // Bodies with a sheen, each its own, beside bodies with none.
    for (index, object) in scene.objects.iter_mut().enumerate() {
        object.material.sheen = (index % 2 == 0).then(|| Sheen { color: tint(35 - index), roughness: index as f32 / 35.0 });
    }
    let mixed = world.render(&scene).unwrap();
    assert_eq!(mixed, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
    for index in [1, 3, 35] {
        let [x, y, _] = place(index).translation;
        let at = |part: f32| (32.0 + part * 32.0) as u32;
        assert_eq!(pixel(&mixed, at(x), at(-y)), pixel(&frames[0], at(x), at(-y)), "body {index} has no sheen");
    }
}

#[test]
fn a_spot_shines_on_a_sheen_only_inside_its_cone_and_a_lamp_within_its_range() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = ball(cloth(0.0, sheen(Color::WHITE, 0.6)));
    scene.lights.push(Light::Spot {
        position: [0.0, 0.0, 10.0],
        target: [-0.9, 0.0, 0.0],
        color: Color::WHITE,
        intensity: WHITE * PI * 4.0 * PI * 100.0,
        range: None,
        inner_cone_angle: 0.06,
        outer_cone_angle: 0.08,
        radius: 0.0,
        shadows: None,
    });
    let frame = world.render(&scene).unwrap();
    assert!(shown(&frame, -0.9)[0] > 0.05 && shown(&frame, 0.9) == [0.0; 3]);
    scene.lights = vec![Light::Point {
        position: [0.0, 0.0, 10.0],
        color: Color::WHITE,
        intensity: WHITE * PI * 4.0 * PI * 100.0,
        range: Some(5.0),
        radius: 0.0,
        shadows: None,
    }];
    assert_eq!(shown(&world.render(&scene).unwrap(), 0.9), [0.0; 3]);
}

#[test]
fn a_sheen_does_not_shine_with_light_that_is_blocked() {
    let Some(opened) = Opened::new() else { return };
    let position = [6.0, 0.0, 6.0];
    let lumens = WHITE * PI * 4.0 * PI * 72.0;
    let lights: [&dyn Fn(bool) -> Light; 3] = [
        &|shadows| Light::Directional {
            direction: [-1.0, 0.0, -1.0],
            color: Color::WHITE,
            illuminance: WHITE * PI,
            angular_size: 0.0,
            shadows: shadows.then(Shadows::default),
        },
        &|shadows| Light::Point { position, color: Color::WHITE, intensity: lumens, range: None, radius: 0.0, shadows: shadows.then(Shadows::default) },
        &|shadows| Light::Spot {
            position,
            target: [0.0; 3],
            color: Color::WHITE,
            intensity: lumens,
            range: None,
            inner_cone_angle: 0.4,
            outer_cone_angle: 0.5,
            radius: 0.0,
            shadows: shadows.then(Shadows::default),
        },
    ];
    for light in lights {
        let mut world = opened.world(SIZE, SIZE).unwrap();
        // A board out of the frame stands between the light and the ball.
        let mut scene = ball(cloth(0.0, sheen(Color::WHITE, 0.6)));
        scene.objects.push(Object {
            translation: [3.0, 0.0, 3.0],
            rotation: [0.0, (PI / 8.0).sin(), 0.0, (PI / 8.0).cos()],
            ..object("board", Mesh::Box { size: [2.6, 2.6, 0.1], radius: 0.0 }, cloth(0.0, None))
        });
        let mut most = |shadows| {
            scene.lights = vec![light(shadows)];
            let frame = world.render(&scene).unwrap();
            (0..19).map(|step| shown(&frame, step as f32 / 20.0)[0]).fold(0.0, f32::max)
        };
        let (open, blocked) = (most(false), most(true));
        assert!(open > 0.1 && blocked < 0.002, "{:?} shows {blocked} where it is blocked and {open} where not", light(true));
    }
}

#[test]
fn light_from_every_side_is_sent_back_and_never_more_than_all_of_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut under = |tone: f32, sheen| {
        let mut scene = ball(cloth(tone, sheen));
        scene.ambient.brightness = 0.8 * WHITE;
        world.render(&scene).unwrap()
    };
    for roughness in [0.0, 0.2, 0.5, 1.0] {
        let white = under(1.0, sheen(Color::WHITE, roughness));
        let black = under(0.0, sheen(Color::WHITE, roughness));
        for across in [0.0, 0.4, 0.7, 0.9, 0.95] {
            // What the sheen sends is what the cloth under it does not get.
            let [got, ..] = shown(&white, across);
            assert!((0.77..0.83).contains(&got), "{got} of 0.8 at {across}, {roughness} rough");
        }
        let (rim, middle) = (shown(&black, 0.95)[0], shown(&black, 0.0)[0]);
        assert!(rim > middle && rim < 0.82, "{rim} at the rim and {middle} in the middle, {roughness} rough");
    }
}

#[test]
fn lamps_on_every_side_show_a_sheen_as_the_ambient_light_does() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    for (tone, roughness) in [(0.0, 0.4), (0.0, 0.8), (1.0, 0.8)] {
        let mut scene = ball(cloth(tone, sheen(Color::WHITE, roughness)));
        scene.ambient.brightness = 0.5 * WHITE;
        let ambient = world.render(&scene).unwrap();
        scene.ambient.brightness = 0.0;
        // Spread evenly over a ball far off, by turning a golden angle each.
        let (count, far) = (240, 100.0);
        scene.lights = (0..count)
            .map(|index| {
                let up = 1.0 - (index as f32 + 0.5) * 2.0 / count as f32;
                let (turn, level) = (index as f32 * 2.399_963, (1.0 - up * up).sqrt());
                Light::Point {
                    position: [level * turn.cos(), up, level * turn.sin()].map(|part| part * far),
                    color: Color::WHITE,
                    // Each stands for its part of all the ways there are.
                    intensity: 0.5 * WHITE * (4.0 * PI / count as f32) * 4.0 * PI * far * far,
                    range: None,
                    radius: 0.0,
                    shadows: None,
                }
            })
            .collect();
        let lamps = world.render(&scene).unwrap();
        for across in [0.0, 0.5, 0.8, 0.9] {
            let (want, got) = (shown(&ambient, across)[0], shown(&lamps, across)[0]);
            // Over white, what the light took from the cloth is counted by
            // the lamps and not by the ambient light, so those show less.
            let least = if tone > 0.0 { want - 0.15 } else { want - 0.04 };
            assert!((least..want + 0.04).contains(&got), "{got} from lamps and {want} at {across}, {tone} {roughness}");
        }
    }
}

#[test]
fn a_clear_coat_over_a_sheen_keeps_its_own_shine() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut lit = |sheen, clearcoat, tone| {
        let mut scene = ball(Material { clearcoat, ..cloth(tone, sheen) });
        scene.ambient.brightness = 0.5 * WHITE;
        world.render(&scene).unwrap()
    };
    let coat = Some(Clearcoat::default());
    let velvet = sheen(Color::WHITE, 0.6);
    for across in [0.0, 0.5, 0.9] {
        let [bare, ..] = shown(&lit(None, coat, 0.0), across);
        let [sheened, ..] = shown(&lit(velvet, None, 0.0), across);
        let [both, ..] = shown(&lit(velvet, coat, 0.0), across);
        assert!(both > bare && both < bare + sheened + 0.01, "{both} of {bare} and {sheened} at {across}");
    }
}

#[test]
fn a_sheen_is_in_range_under_every_tonemap_and_unlit_surfaces_keep_their_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let teal = Color::rgb(0.1, 0.6, 0.5);
    let velvet = sheen(Color::rgb(0.9, 0.6, 0.8), 0.5);
    for tonemap in [
        Tonemap::None,
        Tonemap::Reinhard,
        Tonemap::ReinhardLuminance,
        Tonemap::Aces,
        Tonemap::AgX,
        Tonemap::Tony,
        Tonemap::Neutral,
    ] {
        let mut scene = ball(cloth(0.3, velvet));
        scene.tonemap = tonemap;
        scene.lights.push(sun(0.6));
        // An unlit surface with a sheen has none.
        let label = Material { sheen: velvet, ..unlit(teal) };
        scene.objects.push(Object {
            translation: [-0.9, 0.9, 1.0],
            ..object("label", Mesh::Rectangle { width: 0.2, height: 0.2 }, label)
        });
        let mut rims = Vec::new();
        for exposure in [0.5, 1.0, 2.0] {
            scene.exposure = exposure;
            let frame = world.render(&scene).unwrap();
            rims.push(shown(&frame, 0.9)[0]);
            let got = pixel(&frame, 3, 3);
            assert!(common::near(got, [26, 153, 128, 255]), "{tonemap:?} shows {got:?} for an unlit label");
        }
        assert!(rims[0] > 0.01 && rims.is_sorted() && rims[0] < rims[2], "{tonemap:?} shows {rims:?}");
        scene.exposure = 1.0;
        scene.bloom = Some(0.3);
        let bloomed = world.render(&scene).unwrap();
        assert!(shown(&bloomed, 0.9)[0] > 0.01);
        assert_eq!(bloomed, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
    }
}

#[test]
fn a_world_that_drew_another_sheen_draws_what_a_new_one_does() {
    let Some(opened) = Opened::new() else { return };
    let mut kept = opened.world(SIZE, SIZE).unwrap();
    let velvet = sheen(Color::rgb(0.9, 0.4, 0.2), 0.4);
    let mut frames = Vec::new();
    for sheen in [None, velvet, sheen(Color::rgb(0.2, 0.4, 0.9), 0.8), None, sheen(Color::BLACK, 0.8), velvet] {
        let mut scene = ball(cloth(0.4, sheen));
        scene.lights.push(sun(0.6));
        let frame = kept.render(&scene).unwrap();
        assert_eq!(frame, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap(), "{sheen:?}");
        frames.push(frame);
    }
    assert!(frames[0] == frames[3] && frames[0] == frames[4] && frames[1] == frames[5]);
    assert!(apart(&frames[0], &frames[1]) > 20 && apart(&frames[1], &frames[2]) > 20);
}

#[test]
fn a_sheen_is_as_see_through_as_its_surface_and_is_on_both_sides_of_one() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // A sheet turned most of the way from where it is seen.
    let mut shown = |alpha, coverage: f32, turn: f32| {
        let look = Material {
            color: Color::rgba(0.0, 0.0, 0.0, coverage),
            double_sided: true,
            alpha,
            ..cloth(0.0, sheen(Color::WHITE, 0.8))
        };
        let mut scene = flat();
        scene.ambient.brightness = 0.0;
        scene.objects.push(Object {
            rotation: [0.0, (turn / 2.0).sin(), 0.0, (turn / 2.0).cos()],
            ..object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, look)
        });
        scene.lights.push(sun(1.0));
        pixel(&world.render(&scene).unwrap(), 32, 32)
    };
    let (whole, half) = (shown(Alpha::Opaque, 1.0, 1.2), shown(Alpha::Blend, 0.5, 1.2));
    assert!((whole[0] / 2).abs_diff(half[0]) <= 2, "{half:?} of {whole:?}");
    let mut lit = |alpha, coverage, turn| light(shown(alpha, coverage, turn))[0];
    let whole = light(whole)[0];
    assert!(whole > 0.05);
    assert_eq!(lit(Alpha::Mask(0.5), 0.4, 1.2), 0.0);
    assert!((lit(Alpha::Mask(0.5), 0.6, 1.2) - whole).abs() < 0.005);
    assert!((lit(Alpha::Opaque, 1.0, PI + 1.2) - whole).abs() < 0.005);
}

#[test]
fn a_sheen_whose_roughness_is_no_share_is_refused_and_the_next_scene_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    for roughness in [-0.1, 1.5, f32::NAN] {
        let refused = world.render(&ball(cloth(0.4, sheen(Color::WHITE, roughness)))).unwrap_err().to_string();
        assert!(refused.contains("'ball'") && refused.contains("sheen's roughness"), "{refused}");
    }
    let mut scene = ball(cloth(0.4, sheen(Color::WHITE, 1.0)));
    scene.lights.push(sun(0.5));
    assert_eq!(world.render(&scene).unwrap(), opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
}

#[test]
fn a_sheen_under_a_sky_shines_with_the_sky_above_and_with_the_ground_below() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut scene = ball(cloth(0.0, sheen(Color::WHITE, 0.8)));
    scene.ambient.brightness = WHITE;
    scene.ambient.color = Color::rgb(0.0, 0.0, 1.0);
    scene.ambient.ground = Some(Color::rgb(1.0, 0.0, 0.0));
    let frame = world.render(&scene).unwrap();
    let [red_above, _, blue_above] = light(pixel(&frame, 32, 6));
    let [red_below, _, blue_below] = light(pixel(&frame, 32, 57));
    assert!(blue_above > 0.1 && blue_above > 2.0 * red_above, "{red_above} {blue_above}");
    assert!(red_below > 0.1 && red_below > 2.0 * blue_below, "{red_below} {blue_below}");
}

#[test]
fn a_sheen_shines_over_every_other_thing_a_surface_can_have() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let dark = Material { roughness: 0.4, ..cloth(0.0, None) };
    let glass = Transmission { factor: 0.5, diffuse: 0.5, thickness: 0.2, ..Transmission::default() };
    for (what, material) in [
        ("a clear coat", Material { clearcoat: Some(Clearcoat { factor: 0.5, roughness: 0.3 }), ..dark.clone() }),
        ("metal", Material { metallic: 1.0, ..dark.clone() }),
        ("a brushed surface", Material { anisotropy: Some(Anisotropy { strength: 0.8, rotation: 0.3 }), ..dark.clone() }),
        ("glass", Material { transmission: Some(glass), ..dark }),
    ] {
        let mut lit = |sheen| {
            let mut scene = ball(Material { sheen, ..material.clone() });
            scene.lights.push(sun(0.8));
            let frame = world.render(&scene).unwrap();
            [shown(&frame, 0.0)[0], shown(&frame, 0.9)[0]]
        };
        let ([middle, rim], [plain, edge]) = (lit(sheen(Color::WHITE, 0.4)), lit(None));
        assert!(rim > edge + 0.05 && middle < plain + 0.02, "{what} shows {middle} and {rim}, not {plain} and {edge}");
    }
}
