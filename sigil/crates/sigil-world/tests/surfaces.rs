//! What the layers of a surface show, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::{FRAC_PI_2, FRAC_PI_4, PI};

use common::{Opened, SIZE, WHITE, flat, light, object, pixel};
use sigil_core::Color;
use sigil_world::{
    Ambient, Anisotropy, Clearcoat, Instances, Light, Material, Mesh, Object, Place, Scene, Transmission,
};

const BLACK: Color = Color::BLACK;

/// A sun behind the camera that a matte white surface facing it shows
/// `shown` of.
fn sun(shown: f32) -> Light {
    Light::Directional {
        direction: [0.0, 0.0, -1.0],
        color: Color::WHITE,
        illuminance: shown * WHITE * PI,
        shadows: false,
    }
}

/// `objects` under `light` alone.
fn under(light: Light, objects: Vec<Object>) -> Scene {
    Scene {
        ambient: Ambient { brightness: 0.0, ..Ambient::default() },
        lights: vec![light],
        objects,
        ..flat()
    }
}

fn ball(material: Material) -> Object {
    object("ball", Mesh::Sphere { radius: 0.9 }, material)
}

fn sheet(material: Material) -> Object {
    object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, material)
}

/// How bright a frame is at a pixel, as light.
fn bright(frame: &[u8], x: u32, y: u32) -> f32 {
    light(pixel(frame, x, y))[0]
}

#[test]
fn a_clearcoat_puts_a_sharp_shine_over_a_matte_surface() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |clearcoat: Option<Clearcoat>| {
        let look = Material { clearcoat, roughness: 1.0, color: Color::rgb(0.5, 0.5, 0.5), ..Material::default() };
        world.render(&under(sun(0.5), vec![ball(look)])).unwrap()
    };
    let bare = shown(None);
    let coated = shown(Some(Clearcoat { factor: 1.0, roughness: 0.1 }));
    let [middle, beside] = [32, 42].map(|x| (bright(&bare, x, 32), bright(&coated, x, 32)));
    assert!(middle.1 > middle.0 + 0.5, "the middle shows {middle:?}");
    // The coat mirrors a few parts in a hundred, which what is under it is
    // left without.
    assert!((0.85..1.0).contains(&(beside.1 / beside.0)), "beside it shows {beside:?}");

    // A rougher coat spreads its shine.
    let rough = shown(Some(Clearcoat { factor: 1.0, roughness: 0.6 }));
    assert!(bright(&rough, 32, 32) < middle.1 && bright(&rough, 38, 32) > bright(&coated, 38, 32) + 0.01);

    assert_eq!(shown(Some(Clearcoat { factor: 0.0, roughness: 0.1 })), bare);
}

#[test]
fn half_a_clearcoat_shines_half_as_much() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shine = |factor: f32| {
        let clearcoat = Some(Clearcoat { factor, roughness: 0.6 });
        let look = Material { clearcoat, color: BLACK, specular: 0.0, ..Material::default() };
        bright(&world.render(&under(sun(2.0), vec![ball(look)])).unwrap(), 32, 32)
    };
    let (whole, half) = (shine(1.0), shine(0.5));
    assert!(half > 0.02 && (1.85..2.15).contains(&(whole / half)), "{whole} is not twice {half}");
}

#[test]
fn what_a_surface_mirrors_head_on_is_its_iors_share_in_its_specular_and_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let plain = Material { color: BLACK, roughness: 0.6, ..Material::default() };
    let mut shown = |look: Material| light(pixel(&world.render(&under(sun(1.0), vec![ball(look)])).unwrap(), 32, 32));
    let [glass, ..] = shown(plain.clone());
    assert!(glass > 0.05, "{glass}");
    assert_eq!(shown(Material { specular: 0.0, ..plain.clone() }), [0.0; 3]);
    let near = |got: f32, times: f32| (got / glass / times - 1.0).abs() < 0.12;
    let [half, ..] = shown(Material { specular: 0.5, ..plain.clone() });
    assert!(near(half, 0.5), "{half} is not half of {glass}");
    // The share of an ior is ((ior - 1) / (ior + 1)) squared.
    let [diamond, ..] = shown(Material { ior: 2.42, ..plain.clone() });
    assert!(near(diamond, 4.31), "{diamond} is not 4.3 times {glass}");
    let [air, ..] = shown(Material { ior: 1.0, ..plain.clone() });
    assert_eq!(air, 0.0);
    let warm = Color::rgb(1.0, 0.735_36, 0.0);
    let [red, green, blue] = shown(Material { specular_color: warm, ..plain });
    assert!(near(red, 1.0) && near(green, 0.5) && blue == 0.0, "{red} {green} {blue} of {glass}");

    // A metal mirrors its own colour, whatever these say.
    let metal = Material { color: Color::rgb(0.5, 0.4, 0.3), metallic: 1.0, roughness: 0.6, ..Material::default() };
    let changed = Material { specular: 0.0, ior: 2.42, specular_color: warm, ..metal.clone() };
    assert_eq!(shown(changed), shown(metal));
}

/// A metal sheet close under a lamp, whose shine is a spot in its middle.
fn brushed(roughness: f32, strength: f32, rotation: f32) -> Scene {
    let lamp = Light::Point {
        position: [0.0, 0.0, 2.0],
        color: Color::WHITE,
        intensity: 0.02 * WHITE * PI * 4.0 * PI * 4.0,
        range: None,
        radius: 0.0,
        shadows: false,
    };
    let look = Material {
        color: Color::rgb(0.8, 0.8, 0.8),
        metallic: 1.0,
        roughness,
        anisotropy: Some(Anisotropy { strength, rotation }),
        ..Material::default()
    };
    under(lamp, vec![sheet(look)])
}

#[test]
fn anisotropy_draws_a_shine_out_along_the_way_it_is_turned() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |strength, rotation| world.render(&brushed(0.2, strength, rotation)).unwrap();
    let away = |frame: &[u8]| {
        [(12, 0), (0, -12), (9, -9), (9, 9)]
            .map(|(x, y): (i32, i32)| bright(frame, 32_u32.wrapping_add_signed(x), 32_u32.wrapping_add_signed(y)))
    };
    let [across, up, ..] = away(&shown(0.0, 0.0));
    assert!((across - up).abs() < 0.02, "a round shine is {across} across and {up} up");

    let [across, up, rising, falling] = away(&shown(0.7, 0.0));
    assert!(across > 4.0 * up && (rising - falling).abs() < 0.02, "{across} {up} {rising} {falling}");
    let [across, up, ..] = away(&shown(0.7, FRAC_PI_2));
    assert!(up > 4.0 * across, "{across} {up}");
    // Anticlockwise from the way the texture runs, which is to the right.
    let [.., rising, falling] = away(&shown(0.7, FRAC_PI_4));
    assert!(rising > 4.0 * falling, "{rising} {falling}");
}

#[test]
fn a_shine_hardly_drawn_out_is_the_round_one() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let round = world.render(&brushed(0.35, 0.0, 0.0)).unwrap();
    let mut plain = brushed(0.35, 0.0, 0.0);
    plain.objects[0].material.anisotropy = None;
    assert_eq!(world.render(&plain).unwrap(), round);
    let hardly = world.render(&brushed(0.35, 0.02, 0.0)).unwrap();
    let apart = round.iter().zip(&hardly).map(|(round, hardly)| round.abs_diff(*hardly)).max();
    assert!(apart <= Some(12), "the two are {apart:?} apart");
}

#[test]
fn a_surface_whose_texture_runs_no_way_is_drawn_out_some_way() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // One facing the way the renderer takes for want of any.
    let mut scene = brushed(0.2, 0.7, 0.0);
    scene.objects[0].mesh = Mesh::Triangles {
        positions: vec![[0.0, -9.0, 9.0], [0.0, -9.0, -9.0], [0.0, 9.0, 0.0]].into(),
        normals: vec![[1.0, 0.0, 0.0]; 3].into(),
        uvs: vec![[0.5; 2]; 3].into(),
        indices: vec![0, 1, 2].into(),
    };
    let turn = FRAC_PI_4;
    scene.objects[0].rotation = [0.0, -turn.sin(), 0.0, turn.cos()];
    let frame = world.render(&scene).unwrap();
    let (middle, corner) = (bright(&frame, 32, 32), bright(&frame, 8, 8));
    assert!(middle > 0.1 && corner < middle, "{middle} in the middle, {corner} in a corner");
}

/// One of every kind of surface.
fn kinds() -> Vec<Material> {
    let look = Material { color: Color::rgb(0.8, 0.3, 0.2), ..Material::default() };
    let metal = Material { metallic: 1.0, roughness: 0.3, ..look.clone() };
    vec![
        look.clone(),
        metal.clone(),
        Material { clearcoat: Some(Clearcoat::default()), ..look.clone() },
        Material { anisotropy: Some(Anisotropy { strength: 0.8, rotation: 0.6 }), ..metal.clone() },
        Material {
            clearcoat: Some(Clearcoat { factor: 0.6, roughness: 0.2 }),
            anisotropy: Some(Anisotropy { strength: 0.5, rotation: 0.0 }),
            ..metal
        },
        Material { transmission: Some(Transmission { factor: 0.0, diffuse: 0.7, ..Transmission::default() }), ..look.clone() },
        Material { specular: 0.2, specular_color: Color::rgb(0.2, 0.5, 1.0), ior: 1.8, ..look.clone() },
        Material { unlit: true, clearcoat: Some(Clearcoat::default()), ..look },
    ]
}

/// A lamp up to the left of the camera.
fn aside() -> Light {
    Light::Point {
        position: [-1.5, 1.5, 3.0],
        color: Color::WHITE,
        intensity: 0.4 * WHITE * PI * 4.0 * PI * 13.5,
        range: None,
        radius: 0.0,
        shadows: false,
    }
}

#[test]
fn surfaces_of_every_kind_share_a_frame() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let placed: Vec<Object> = kinds()
        .into_iter()
        .enumerate()
        .map(|(index, look)| Object {
            translation: [(index % 3) as f32 * 0.66 - 0.66, (index / 3) as f32 * 0.66 - 0.66, 0.0],
            ..object(&format!("ball {index}"), Mesh::Sphere { radius: 0.3 }, look)
        })
        .collect();
    let together = world.render(&under(aside(), placed.clone())).unwrap();
    let mut alone = vec![0; together.len()];
    for one in placed {
        let frame = world.render(&under(aside(), vec![one])).unwrap();
        for (sum, part) in alone.iter_mut().zip(frame) {
            *sum = part.max(*sum);
        }
    }
    let apart = together.iter().zip(&alone).map(|(one, other)| one.abs_diff(*other)).max();
    assert!(apart <= Some(1), "together they are {apart:?} from each drawn alone");
}

#[test]
fn bodies_in_colours_of_their_own_have_the_layers_of_their_object() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let colors = [Color::rgb(0.6, 0.1, 0.1), Color::rgb(0.1, 0.1, 0.6)];
    let places = [-0.5, 0.5].map(|x| Place { translation: [x, 0.0, 0.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] });
    for look in kinds() {
        let mesh = Mesh::Sphere { radius: 0.45 };
        let mut bodies = object("bodies", mesh.clone(), look.clone());
        bodies.instances = Some(Instances::new(places.to_vec(), Some(colors.to_vec())).unwrap());
        let single = |index: usize| Object {
            translation: places[index].translation,
            ..object(&format!("{index}"), mesh.clone(), Material { color: colors[index], ..look.clone() })
        };
        let kept = world.render(&under(aside(), vec![bodies])).unwrap();
        let apart = world.render(&under(aside(), vec![single(0), single(1)])).unwrap();
        let most = kept.iter().zip(&apart).map(|(one, other)| one.abs_diff(*other)).max();
        assert!(most <= Some(3), "{most:?} apart: {look:?}");
    }
}

#[test]
fn a_world_that_changes_a_surfaces_layers_draws_what_a_new_one_does() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let plain = under(aside(), vec![ball(kinds()[0].clone())]);
    let before = world.render(&plain).unwrap();
    for look in kinds().into_iter().skip(1) {
        let scene = under(aside(), vec![ball(look.clone())]);
        let fresh = opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap();
        assert_eq!(world.render(&scene).unwrap(), fresh, "{look:?}");
        assert_ne!(fresh, before, "{look:?} shows nothing of its own");
    }
    assert_eq!(world.render(&plain).unwrap(), before);
}

#[test]
fn light_from_behind_comes_through_a_leaf_and_a_body_in_its_way_blocks_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let behind = |shadows| Light::Directional {
        direction: [0.0, 0.0, 1.0],
        color: Color::WHITE,
        illuminance: 0.5 * WHITE * PI,
        shadows,
    };
    let leaf = |diffuse: f32| {
        let through = Transmission { factor: 0.0, diffuse, ..Transmission::default() };
        sheet(Material { transmission: Some(through), roughness: 1.0, ..Material::default() })
    };
    let blocking = || Object {
        translation: [0.5, 0.0, -1.0],
        ..object("block", Mesh::Box { size: [0.4, 0.4, 0.1] }, Material::default())
    };
    let mut shown = |diffuse, shadows| {
        let frame = world.render(&under(behind(shadows), vec![leaf(diffuse), blocking()])).unwrap();
        [bright(&frame, 16, 32), bright(&frame, 48, 32)]
    };
    assert_eq!(shown(0.0, false), [0.0; 2]);
    let [clear, blocked] = shown(0.8, false);
    assert!((0.36..0.44).contains(&clear) && blocked == clear, "{clear} {blocked}");
    let [clear, blocked] = shown(0.8, true);
    assert!((0.36..0.44).contains(&clear) && blocked == 0.0, "{clear} {blocked} with shadows");
}

#[test]
fn a_layer_measured_in_what_measures_nothing_is_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let through = |change: fn(&mut Transmission)| {
        let mut transmission = Transmission::default();
        change(&mut transmission);
        Material { transmission: Some(transmission), ..Material::default() }
    };
    let good = under(sun(0.5), vec![ball(Material::default())]);
    let before = world.render(&good).unwrap();
    for (look, says) in [
        (Material { specular: -0.1, ..Material::default() }, "specular of -0.1: it is a number from 0 to 1"),
        (Material { specular: f32::NAN, ..Material::default() }, "specular of NaN"),
        (Material { ior: 0.9, ..Material::default() }, "ior of 0.9: it is a finite number of at least 1"),
        (Material { ior: f32::INFINITY, ..Material::default() }, "ior of inf"),
        (
            Material { clearcoat: Some(Clearcoat { factor: 1.5, roughness: 0.0 }), ..Material::default() },
            "clearcoat's factor of 1.5",
        ),
        (
            Material { clearcoat: Some(Clearcoat { factor: 1.0, roughness: f32::NAN }), ..Material::default() },
            "clearcoat's roughness of NaN",
        ),
        (
            Material { anisotropy: Some(Anisotropy { strength: -1.0, rotation: 0.0 }), ..Material::default() },
            "anisotropy's strength of -1",
        ),
        (
            Material { anisotropy: Some(Anisotropy { strength: 1.0, rotation: f32::INFINITY }), ..Material::default() },
            "anisotropy's rotation of inf",
        ),
        (through(|it| it.factor = 2.0), "transmission's factor of 2"),
        (through(|it| it.diffuse = -0.5), "transmission's diffuse of -0.5"),
        (through(|it| it.thickness = -1.0), "transmission's thickness of -1"),
        (through(|it| it.attenuation_distance = 0.0), "transmission's attenuation distance of 0"),
    ] {
        let refused = world.render(&under(sun(0.5), vec![ball(look)])).unwrap_err().to_string();
        assert!(refused.contains("the object 'ball'") && refused.contains(says), "{refused}");
    }
    assert_eq!(world.render(&good).unwrap(), before);
}
