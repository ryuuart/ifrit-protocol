//! Light split into its colours, held to the measures of glTF: by a thin film
//! over a surface, and by glass that bends one colour further than another.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f64::consts::PI;

use common::{Opened, SIZE, WHITE, flat, light, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{Environment, Iridescence, Material, Mesh, Object, Scene, Texel, Transmission, World};

/// A sheet past every edge of the frame, turned `aside` about the axis up the frame.
fn sheet(material: Material, aside: f64) -> Object {
    let half = aside as f32 / 2.0;
    Object { rotation: [0.0, half.sin(), 0.0, half.cos()], ..object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, material) }
}

/// What the middle of a sheet shows with half of all light all round it, over that half.
fn mirrored(world: &mut World, material: Material, aside: f64) -> [f64; 3] {
    world.set_texture("white", 2, 1, vec![255; 8], Texel::Color).unwrap();
    let environment = Environment {
        texture: "white".to_owned(),
        brightness: 0.5 * WHITE,
        diffuse: 1.0,
        specular: 1.0,
        rotation: 0.0,
        shown: false,
    };
    let scene = Scene { environment: Some(environment), objects: vec![sheet(material, aside)], ..flat() };
    light(pixel(&world.render(&scene).unwrap(), 32, 32)).map(|part| f64::from(part) * 2.0)
}

fn schlick(head_on: f64, along: f64) -> f64 {
    head_on + (1.0 - head_on) * (1.0 - along).powi(5)
}

/// What a film mirrors by the sums glTF's `KHR_materials_iridescence` gives, over a surface that mirrors `head_on`.
fn by_the_measure(film: Iridescence, head_on: [f64; 3], along: f64) -> [f64; 3] {
    let (ior, thickness) = (f64::from(film.ior), f64::from(film.thickness) * 1.0e-9);
    let inside = (1.0 - (1.0 - along * along) / (ior * ior)).sqrt();
    let face = schlick(((ior - 1.0) / (ior + 1.0)).powi(2), along);
    let under = head_on.map(|part| (1.0 + part.sqrt()) / (1.0 - part.sqrt()));
    let floor = under.map(|under| schlick(((under - ior) / (under + ior)).powi(2), inside));
    let late = under.map(|under| if under < ior { 2.0 * PI } else { PI });
    let settled = floor.map(|floor| (1.0 - face).powi(2) * floor / (1.0 - face * floor));
    let eye = |turn: f64| {
        let phase = 2.0 * PI * turn * 2.0 * ior * thickness * inside;
        let bump = |peak: f64, place: f64, width: f64, late: f64| {
            peak * (2.0 * PI * width).sqrt() * (place * phase + turn * late).cos() * (-width * phase * phase).exp() / 1.0685e-7
        };
        let x = bump(5.4856e-13, 1.6810e6, 4.3278e9, late[0]) + bump(9.7470e-14, 2.2399e6, 4.5282e9, late[0]);
        let y = bump(4.4201e-13, 1.7953e6, 9.3046e9, late[1]);
        let z = bump(5.2481e-13, 2.2084e6, 6.6121e9, late[2]);
        [
            3.2404542 * x - 1.5371385 * y - 0.4985314 * z,
            -0.9692660 * x + 1.8760108 * y + 0.0415560 * z,
            0.0556434 * x - 0.2040259 * y + 1.0572252 * z,
        ]
    };
    let waves = [eye(1.0), eye(2.0)];
    std::array::from_fn(|part| {
        let root = (face * floor[part]).sqrt();
        let wave = settled[part] - (1.0 - face);
        let sum = face + settled[part] + 2.0 * wave * (root * waves[0][part] + root * root * waves[1][part]);
        sum.clamp(0.0, 1.0)
    })
}

#[test]
fn a_film_over_metal_mirrors_the_colours_the_measure_gives_at_every_thickness_and_angle() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // A byte of a colour is what it is decoded to.
    let steel = Color::rgb(0.8, 0.75, 0.7);
    let head_on = [steel.r, steel.g, steel.b].map(|part| f64::from(((part + 0.055) / 1.055).powf(2.4)));
    let mut shown = Vec::new();
    for thickness in [150.0, 320.0, 560.0] {
        for aside in [0.0, 0.5, 0.9] {
            let film = Iridescence { ior: 1.33, thickness, ..Iridescence::default() };
            let look = Material { color: steel, metallic: 1.0, roughness: 0.0, iridescence: Some(film), ..Material::default() };
            let (got, want) = (mirrored(&mut world, look, aside), by_the_measure(film, head_on, aside.cos()));
            for (got, want) in got.iter().zip(want) {
                assert!((got - want).abs() < 0.03, "{thickness} thick seen {aside} aside: {got} and not {want}");
            }
            shown.push(got);
        }
    }
    // The colour turns with how thick it is and with the angle.
    let apart = |one: [f64; 3], other: [f64; 3]| one.iter().zip(other).map(|(one, other)| (one - other).abs()).fold(0.0, f64::max);
    assert!(apart(shown[0], shown[3]) > 0.08 && apart(shown[3], shown[6]) > 0.1 && apart(shown[3], shown[5]) > 0.1, "{shown:?}");
}

#[test]
fn a_film_over_what_is_no_metal_mirrors_the_colours_the_measure_gives() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    for thickness in [120.0, 250.0, 400.0] {
        // Black scatters nothing, so what is seen is what is mirrored.
        let film = Iridescence { ior: 1.8, thickness, ..Iridescence::default() };
        let look = Material { color: Color::BLACK, roughness: 0.0, iridescence: Some(film), ..Material::default() };
        let (got, want) = (mirrored(&mut world, look, 0.4), by_the_measure(film, [0.04; 3], 0.4_f64.cos()));
        for (got, want) in got.iter().zip(want) {
            assert!((got - want).abs() < 0.03, "{thickness} thick: {got} and not {want}");
        }
    }
}

#[test]
fn a_film_that_is_none_or_has_no_thickness_leaves_the_surface_as_it_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    world.set_texture("black", 1, 1, vec![255, 0, 0, 255], Texel::Data).unwrap();
    let steel = Material { color: Color::rgb(0.8, 0.75, 0.7), metallic: 1.0, roughness: 0.2, ..Material::default() };
    let lacquer = Material { color: Color::rgb(0.08, 0.08, 0.06), roughness: 0.2, ..Material::default() };
    for (surface, aside) in [&steel, &lacquer].into_iter().flat_map(|look| [0.0, 0.5, 1.0, 1.3].map(|aside| (look, aside))) {
        let bare = mirrored(&mut world, surface.clone(), aside);
        for (film, drawn) in [
            (Iridescence { factor: 0.0, ..Iridescence::default() }, None),
            (Iridescence { thickness: 0.0, ..Iridescence::default() }, None),
            (Iridescence::default(), Some("black".to_owned())),
        ] {
            let look = Material { iridescence: Some(film), iridescence_texture: drawn, ..surface.clone() };
            let got = mirrored(&mut world, look, aside);
            assert!(got.iter().zip(bare).all(|(got, bare)| (got - bare).abs() < 0.005), "seen {aside} aside: {got:?} and not {bare:?}");
        }
    }
}

#[test]
fn a_film_that_thickens_from_nothing_comes_in_without_a_step() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut before: Option<[f64; 3]> = None;
    for thickness in 0..40 {
        let film = Iridescence { thickness: thickness as f32, ior: 1.33, ..Iridescence::default() };
        let look = Material { color: Color::rgb(0.8, 0.8, 0.8), metallic: 1.0, iridescence: Some(film), ..Material::default() };
        let got = mirrored(&mut world, look, 1.3);
        if let Some(before) = before {
            assert!(got.iter().zip(before).all(|(got, before)| (got - before).abs() < 0.03), "at {thickness}: {before:?}, then {got:?}");
        }
        before = Some(got);
    }
}

#[test]
fn a_film_is_as_much_and_as_thick_at_each_point_as_it_is_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let look = |film: Option<(f32, f32)>, drawn: Option<&str>| Material {
        metallic: 1.0,
        roughness: 0.0,
        color: Color::rgb(0.8, 0.8, 0.8),
        iridescence: film.map(|(factor, thickness)| Iridescence { factor, thickness, ..Iridescence::default() }),
        iridescence_texture: drawn.map(str::to_owned),
        ..Material::default()
    };
    for (name, texel, factor, thickness) in [
        ("whole", [255, 255], 1.0, 500.0),
        ("thin", [255, 102], 1.0, 200.0),
        ("half", [128, 255], 128.0 / 255.0, 500.0),
        ("none", [0, 255], 0.0, 500.0),
    ] {
        world.set_texture(name, 1, 1, vec![texel[0], texel[1], 0, 255], Texel::Data).unwrap();
        let got = mirrored(&mut world, look(Some((1.0, 500.0)), Some(name)), 0.3);
        let want = mirrored(&mut world, look(Some((factor, thickness)), None), 0.3);
        assert!(got.iter().zip(want).all(|(got, want)| (got - want).abs() < 0.02), "{name}: {got:?} and not {want:?}");
    }
}

/// The column at which each colour of the frame passes the middle of its way
/// from black, at the left, to white.
fn edges(frame: &[u8]) -> [f64; 3] {
    let row: Vec<[f32; 3]> = (0..SIZE).map(|x| light(pixel(frame, x, 32))).collect();
    std::array::from_fn(|part| {
        let half = row[SIZE as usize - 1][part] / 2.0;
        assert!(half > 0.4 && row[0][part] < 0.02, "the edge is in the frame: {row:?}");
        let after = row.iter().position(|seen| seen[part] > half).unwrap();
        let (low, high) = (row[after - 1][part], row[after][part]);
        after as f64 - 1.0 + f64::from((half - low) / (high - low))
    })
}

#[test]
fn glass_that_splits_colours_bends_each_by_the_index_the_measure_gives() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let (thickness, aside, ior) = (1.0, 0.7_f64, 1.5);
    let mut shown = |dispersion: f32, thickness: f32| {
        let transmission = Transmission { thickness, dispersion, ..Transmission::default() };
        let glass = Material { ior, roughness: 0.0, transmission: Some(transmission), ..Material::default() };
        let half = Object {
            translation: [4.5, 0.0, -9.0],
            ..object("half", Mesh::Rectangle { width: 9.0, height: 9.0 }, unlit(Color::WHITE))
        };
        let scene = Scene { objects: vec![half, sheet(glass, aside)], ..flat() };
        edges(&world.render(&scene).unwrap())
    };
    // How far aside a ray that goes straight into the frame has come after a body so thick.
    let moved = |ior: f64| {
        let bent = aside - (aside.sin() / ior).asin();
        thickness * bent.sin() * f64::from(SIZE) / 2.0
    };
    for dispersion in [0.0, 6.0, 14.0] {
        let half = f64::from(ior - 1.0) * 0.025 * dispersion;
        let got = shown(dispersion as f32, thickness as f32);
        let want = [-half, 0.0, half].map(|more| moved(f64::from(ior) + more));
        for (at, want) in got.iter().zip(want) {
            let from = (at - (f64::from(SIZE) / 2.0 - 0.5)).abs();
            assert!((from - want).abs() < 0.7, "{dispersion}: the edge is {from} columns aside, not {want}");
        }
        let split = (got[2] - got[0]).abs();
        assert!(if dispersion > 0.0 { split > 1.5 } else { split < 0.1 }, "{dispersion} splits by {split}");
    }
    // A sheet bends nothing, so it splits nothing.
    let [red, _, blue] = shown(14.0, 0.0);
    assert!((red - blue).abs() < 0.1, "{red} {blue}");
}

#[test]
fn a_film_and_a_dispersion_that_cannot_be_are_refused_by_what_they_say() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let film = Iridescence::default();
    let with = |iridescence| Material { iridescence: Some(iridescence), ..Material::default() };
    let glass = |dispersion| Material {
        transmission: Some(Transmission { dispersion, ..Transmission::default() }),
        ..Material::default()
    };
    for (material, says) in [
        (with(Iridescence { factor: 1.5, ..film }), "an iridescence's factor of 1.5: it is a number from 0 to 1"),
        (with(Iridescence { ior: 0.5, ..film }), "an iridescence's ior of 0.5: it is a finite number of at least 1"),
        (with(Iridescence { thickness: -1.0, ..film }), "an iridescence's thickness of -1: it is a finite number of nanometres"),
        (glass(-2.0), "a transmission's dispersion of -2: it is a finite number of 0 or more"),
    ] {
        let refused = world.render(&Scene { objects: vec![sheet(material, 0.0)], ..flat() }).unwrap_err().to_string();
        assert!(refused.contains(says), "{refused}");
    }
}
