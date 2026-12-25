//! One body at many places, each in a colour of its own.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use common::{Opened, SIZE, WHITE, flat, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{
    Alpha, Anisotropy, Clearcoat, Counts, Instances, Light, Material, Mesh, Object, Place, Scene, Shadows, Sheen, Texel,
    Transmission, World,
};

/// How many places are side by side, and one over another.
const ACROSS: usize = 4;

fn place(at: usize) -> Place {
    let [column, row] = [at % ACROSS, at / ACROSS].map(|at| at as f32 * 0.5 - 0.75);
    Place { translation: [column, row, 0.0], rotation: [0.2, 0.1, 0.0, 1.0], scale: [0.2, 0.24, 0.2] }
}

fn colors(seed: u64) -> Vec<Color> {
    let mut chance = fastrand::Rng::with_seed(seed);
    let mut byte = || f32::from(chance.u8(..)) / 255.0;
    (0..ACROSS * ACROSS).map(|_| Color::rgba(byte(), byte(), byte(), byte())).collect()
}

/// A room with a lamp whose shadows fall on a wall behind what is in it.
fn room(objects: Vec<Object>) -> Scene {
    let mut scene = flat();
    scene.background = Color::rgb(0.1, 0.2, 0.3);
    scene.ambient.brightness = 0.3 * WHITE;
    scene.lights.push(Light::Directional {
        direction: [0.4, -0.5, -1.0],
        color: Color::WHITE,
        illuminance: 2000.0,
        angular_size: 0.0,
        shadows: Some(Shadows::default()),
    });
    let mut wall = object("wall", Mesh::Rectangle { width: 4.0, height: 4.0 }, Material::default());
    wall.translation[2] = -0.6;
    scene.objects.push(wall);
    scene.objects.extend(objects);
    scene
}

fn crowd(mesh: &Mesh, material: &Material, colors: &[Color]) -> Object {
    let places = (0..colors.len()).map(place).collect();
    let instances = Some(Instances::new(places, Some(colors.to_vec())).unwrap());
    Object { instances, ..object("crowd", mesh.clone(), material.clone()) }
}

/// The same bodies as so many objects, each in a material of its own colour.
fn apart(mesh: &Mesh, material: &Material, colors: &[Color]) -> Vec<Object> {
    let one = |(at, color): (usize, &Color)| {
        let Place { translation, rotation, scale } = place(at);
        let material = Material { color: *color, ..material.clone() };
        Object { translation, rotation, scale, ..object(&at.to_string(), mesh.clone(), material) }
    };
    colors.iter().enumerate().map(one).collect()
}

/// A drawing that is whole at the left and see-through at the right.
fn dress(world: &mut World) {
    let texels = (0..64 * 64).flat_map(|at| [250, 180, 210, 255 - (at % 64) as u8 * 4]).collect();
    world.set_texture("fading", 64, 64, texels, Texel::Color).unwrap();
}

fn alike(got: &[u8], want: &[u8], what: &str) {
    let most = got.iter().zip(want).map(|(got, want)| got.abs_diff(*want)).max().unwrap();
    let others = got.iter().zip(want).filter(|(got, want)| got != want).count();
    // The curve of a colour is drawn on the device for a place and here for a material.
    assert!(most <= 1 && others * 100 < got.len(), "{what}: {others} parts are others, by {most} at most");
}

#[test]
fn bodies_in_colours_of_their_own_are_drawn_as_so_many_bodies_in_materials_of_those_colours() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    dress(&mut world);
    let ball = Mesh::Sphere { radius: 1.0 };
    let fading = Material { texture: Some("fading".to_owned()), ..Material::default() };
    let kinds = [
        ("matte", Material::default()),
        ("a mirror", Material { metallic: 1.0, roughness: 0.2, ..Material::default() }),
        ("textured", fading.clone()),
        ("unlit", unlit(Color::BLACK)),
        ("unlit and textured", Material { unlit: true, ..fading.clone() }),
        ("cut out", Material { alpha: Alpha::Mask(0.5), ..fading.clone() }),
        ("cut out and unlit", Material { alpha: Alpha::Mask(0.4), unlit: true, ..Material::default() }),
        ("see-through", Material { alpha: Alpha::Blend, ..fading }),
        ("see-through and unlit", Material { alpha: Alpha::Blend, unlit: true, ..Material::default() }),
        ("glass", Material { transmission: Some(Transmission::default()), roughness: 0.1, ..Material::default() }),
        ("velvet", Material { sheen: Some(Sheen { color: Color::rgb(0.9, 0.8, 1.0), roughness: 0.5 }), ..Material::default() }),
        ("lacquered", Material { clearcoat: Some(Clearcoat::default()), ..Material::default() }),
        ("brushed", Material { anisotropy: Some(Anisotropy { strength: 0.7, rotation: 0.4 }), metallic: 1.0, ..Material::default() }),
    ];
    for (seed, (what, material)) in (0..).zip(kinds) {
        let colors = colors(seed);
        let got = world.render(&room(vec![crowd(&ball, &material, &colors)])).unwrap();
        let want = world.render(&room(apart(&ball, &material, &colors))).unwrap();
        alike(&got, &want, what);
        let bare = world.render(&room(Vec::new())).unwrap();
        assert!(got.iter().zip(&bare).filter(|(got, bare)| got.abs_diff(**bare) > 20).count() > 500, "{what} is hardly seen");
    }
}

#[test]
fn a_body_that_is_cut_out_or_seen_through_casts_the_shadow_of_its_own_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let sheet = Mesh::Rectangle { width: 2.0, height: 2.0 };
    for alpha in [Alpha::Mask(0.5), Alpha::Blend] {
        // Seen from the light's side, so that what is on the wall is the shadow: a body to the left of the frame, whose
        // colour is there or not.
        let mut shadowed = |alphas: [f32; 2]| {
            let colors = alphas.map(|alpha| Color::rgba(1.0, 1.0, 1.0, alpha)).to_vec();
            let mut crowd = crowd(&sheet, &Material { alpha, color: Color::BLACK, ..Material::default() }, &colors);
            let at = |x: f32| Place { translation: [x, 0.0, 3.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [0.4; 3] };
            crowd.instances = Some(Instances::new(vec![at(-2.7), at(-1.7)], Some(colors)).unwrap());
            let mut scene = room(vec![crowd]);
            scene.lights[0] = Light::Directional {
                direction: [0.6, 0.0, -1.0],
                color: Color::WHITE,
                illuminance: 2000.0,
                angular_size: 0.0,
                shadows: Some(Shadows::default()),
            };
            let frame = world.render(&scene).unwrap();
            // Each shadow falls 2.16 to the right of its body.
            [-2.7f32, -1.7].map(|x| pixel(&frame, ((x + 2.16 + 1.0) * 32.0) as u32, 32)[0])
        };
        let [whole, none] = shadowed([1.0, 0.0]);
        assert!(none > whole + 60, "{alpha:?}: {whole} in the shadow of one that is there, {none} in that of one that is not");
        let [none, whole] = shadowed([0.0, 1.0]);
        assert!(none > whole + 60, "{alpha:?}: {whole} in the shadow of one that is there, {none} in that of one that is not");
    }
}

#[test]
fn a_colour_that_changes_makes_and_writes_no_material() {
    let Some(opened) = Opened::new() else { return };
    let ball = Mesh::Sphere { radius: 1.0 };
    for material in [Material::default(), unlit(Color::WHITE)] {
        let mut world = opened.world(SIZE, SIZE).unwrap();
        let _ = world.render(&room(vec![crowd(&ball, &material, &colors(1))])).unwrap();
        let before = world.counts();
        let kept = world.render(&room(vec![crowd(&ball, &material, &colors(2))])).unwrap();
        assert_eq!(world.counts(), before, "colours were given a material");
        let mut fresh = opened.world(SIZE, SIZE).unwrap();
        assert!(kept == fresh.render(&room(vec![crowd(&ball, &material, &colors(2))])).unwrap());

        // It wears the material's own colour with none at its places, and theirs again with some.
        let mut plain = crowd(&ball, &material, &colors(2));
        let places = (0..ACROSS * ACROSS).map(place).collect::<Vec<_>>();
        plain.instances = Some(Instances::new(places, None).unwrap());
        let plain = room(vec![plain]);
        assert!(world.render(&plain).unwrap() == fresh.render(&plain).unwrap());
        assert!(world.render(&room(vec![crowd(&ball, &material, &colors(2))])).unwrap() == kept);
        // One material of the object's own colour, and none made again.
        assert_eq!(world.counts(), Counts { painted: before.painted + 1, ..world.counts() });
    }
}
