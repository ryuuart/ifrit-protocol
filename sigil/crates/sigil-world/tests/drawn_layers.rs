//! The layers of a surface as drawings say them: where a clear coat is, how
//! rough it is and which way it faces, where and which way a shine is drawn
//! out, where a sheen is and of what colour, and where light goes through.

mod common;

use std::f32::consts::{FRAC_PI_2, PI};

use common::{Opened, SIZE, WHITE, flat, light, object, pixel};
use sigil_core::Color;
use sigil_world::{
    Ambient, Anisotropy, Clearcoat, Light, Material, Mesh, Object, Scene, Sheen, Texel, Transmission, World,
};

const NONE: [u8; 4] = [0, 0, 0, 255];
const ALL: [u8; 4] = [255; 4];
/// A map that says a surface faces the way it does.
const LEVEL: [u8; 4] = [128, 128, 255, 255];

fn sheet(material: Material) -> Object {
    object("sheet", Mesh::Rectangle { width: 2.0, height: 2.0 }, material)
}

/// A sheet that fills the frame under a lamp close before it, so many times as
/// bright as a dim one, and a dim light from every side.
fn under(object: Object, times: f32) -> Scene {
    let lamp = Light::Point {
        position: [0.0, 0.0, 1.5],
        color: Color::WHITE,
        intensity: times * 0.03 * WHITE * PI * 4.0 * PI * 2.25,
        range: None,
        radius: 0.0,
        shadows: None,
    };
    let ambient = Ambient { color: Color::WHITE, brightness: 0.1 * WHITE, ground: None };
    Scene { ambient, lights: vec![lamp], objects: vec![object], ..flat() }
}

fn lit(object: Object) -> Scene {
    under(object, 1.0)
}

/// Gives `world` a drawing of one colour in its left half and another in its right, and answers its name.
fn halves(world: &mut World, name: &str, left: [u8; 4], right: [u8; 4], texel: Texel) -> Option<String> {
    let rgba = (0..SIZE * SIZE).flat_map(|at| if at % SIZE < SIZE / 2 { left } else { right }).collect();
    world.set_texture(name, SIZE, SIZE, rgba, texel).unwrap();
    Some(name.to_owned())
}

/// How far two frames are apart, at most, over the columns of `across`.
fn apart(one: &[u8], other: &[u8], across: std::ops::Range<u32>) -> u8 {
    let each = (0..SIZE).flat_map(|y| across.clone().map(move |x| (x, y)));
    let most = each.map(|(x, y)| {
        let parts = pixel(one, x, y).into_iter().zip(pixel(other, x, y));
        parts.map(|(one, other)| one.abs_diff(other)).max().unwrap()
    });
    most.max().unwrap()
}

/// What `drawn` shows under a lamp so bright is what `left` does in its left half and what `right` does in its right.
fn is_each_in_its_half(world: &mut World, bright: f32, drawn: Material, left: Material, right: Material) {
    let mut shown = |material: &Material| world.render(&under(sheet(material.clone()), bright)).unwrap();
    let [whole, first, second] = [&drawn, &left, &right].map(&mut shown);
    let told = apart(&first, &second, 0..SIZE);
    assert!(told > 24, "the two are only {told} apart: {left:?}");
    // The two columns where one is turning into the other are neither.
    let (before, after) = (apart(&whole, &first, 0..31), apart(&whole, &second, 33..SIZE));
    assert!(before <= 2 && after <= 2, "{before} apart at the left and {after} at the right: {drawn:?}");
}

fn board() -> Material {
    Material { color: Color::rgb(0.3, 0.3, 0.3), roughness: 0.9, specular: 0.0, ..Material::default() }
}

#[test]
fn a_coat_drawn_on_half_a_surface_shines_on_that_half_alone() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let coated = Material { clearcoat: Some(Clearcoat { factor: 0.8, roughness: 0.3 }), ..board() };
    let layer_texture = halves(&mut world, "coat", ALL, NONE, Texel::Data);
    is_each_in_its_half(&mut world, 1.0, Material { layer_texture, ..coated.clone() }, coated, board());
}

#[test]
fn how_rough_a_coat_is_drawn_is_multiplied_with_what_is_stated() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let coated = |roughness| Material { clearcoat: Some(Clearcoat { factor: 1.0, roughness }), ..board() };
    let layer_texture = halves(&mut world, "coat", ALL, [255, 51, 255, 255], Texel::Data);
    is_each_in_its_half(&mut world, 1.0, Material { layer_texture, ..coated(0.8) }, coated(0.8), coated(0.16));
}

#[test]
fn light_goes_through_where_it_is_drawn_to() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let glass = Material { transmission: Some(Transmission::default()), ..board() };
    let layer_texture = halves(&mut world, "clear", NONE, ALL, Texel::Data);
    is_each_in_its_half(&mut world, 1.0, Material { layer_texture, ..glass.clone() }, board(), glass);
}

#[test]
fn the_normals_of_a_coat_change_its_shine_and_not_the_surface_under_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // Leaning to the right, by an angle whose sine is a fifth.
    world.set_texture("lean", 1, 1, vec![153, 128, 252, 255], Texel::Data).unwrap();
    world.set_texture("level", 1, 1, LEVEL.to_vec(), Texel::Data).unwrap();
    let coat = |factor| Some(Clearcoat { factor, roughness: 0.2 });
    let mut shown = |clearcoat, said: Option<&str>| {
        let look = Material { clearcoat, clearcoat_normal_texture: said.map(str::to_owned), ..board() };
        world.render(&lit(sheet(look))).unwrap()
    };
    let brightest = |frame: &[u8]| {
        (0..SIZE).max_by(|one, other| light(pixel(frame, *one, 32))[0].total_cmp(&light(pixel(frame, *other, 32))[0])).unwrap()
    };
    let smooth = shown(coat(1.0), None);
    let leaning = shown(coat(1.0), Some("lean"));
    assert!((30..34).contains(&brightest(&smooth)), "{}", brightest(&smooth));
    // A coat that leans to the right mirrors the lamp where it is to the left.
    assert!(brightest(&leaning) < 26, "{}", brightest(&leaning));
    // What is under the coat is lit as it was, but for the little the coat takes of it.
    let bare = shown(None, None);
    let lost = |frame: &[u8]| light(pixel(&bare, 60, 6))[0] - light(pixel(frame, 60, 6))[0];
    assert!((lost(&smooth) - lost(&leaning)).abs() < 0.01, "{} and {}", lost(&smooth), lost(&leaning));
    // One that faces as the surface does says nothing, and with no coat neither does.
    let away = apart(&shown(coat(1.0), Some("level")), &smooth, 0..SIZE);
    assert!(away <= 12, "{away} apart");
    assert_eq!(shown(None, Some("lean")), bare);
    assert_eq!(shown(coat(0.0), Some("lean")), bare);
}

#[test]
fn a_coat_that_leans_is_seen_to_lean_the_same_way_from_behind_a_double_sided_surface() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    world.set_texture("lean", 1, 1, vec![153, 128, 252, 255], Texel::Data).unwrap();
    let lean = Some("lean".to_owned());
    // A relief leans toward the same side of the room from either side of a
    // sheet, and is lit so: the coat is to be shaped as the surface would be.
    let gloss = Material { roughness: 0.2, specular: 1.0, color: Color::BLACK, double_sided: true, ..Material::default() };
    let surface = Material { normal_texture: lean.clone(), ..gloss.clone() };
    let coated = Material {
        clearcoat: Some(Clearcoat { factor: 1.0, roughness: 0.2 }),
        clearcoat_normal_texture: lean,
        specular: 0.0,
        ..gloss
    };
    for turned in [[0.0, 0.0, 0.0, 1.0], [0.0, 1.0, 0.0, 0.0]] {
        let mut shown = |look: &Material| {
            let facing = Object { rotation: turned, ..sheet(look.clone()) };
            world.render(&lit(facing)).unwrap()
        };
        let (bare, coat) = (shown(&surface), shown(&coated));
        let away = apart(&bare, &coat, 0..SIZE);
        assert!(away <= 12, "{away} apart, turned {turned:?}");
    }
}

#[test]
fn a_shine_is_drawn_out_as_far_and_the_way_it_is_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let metal = |strength, rotation| Material {
        metallic: 1.0,
        roughness: 0.2,
        anisotropy: Some(Anisotropy { strength, rotation }),
        ..Material::default()
    };
    // Along the way the texture runs at the left, and toward its top at the right.
    // Each way is at twice its angle.
    let anisotropy_texture = halves(&mut world, "ways", [255, 128, 255, 255], [0, 127, 255, 255], Texel::Data);
    // A byte has no middle, so along one is a hair toward the other.
    let hair = 0.5_f32 / 255.0;
    let drawn = Material { anisotropy_texture, ..metal(0.7, 0.0) };
    is_each_in_its_half(&mut world, 1.0, drawn.clone(), metal(0.7, hair), metal(0.7, FRAC_PI_2 + hair));
    // What is stated turns what is drawn.
    let turned = Material { anisotropy: Some(Anisotropy { strength: 0.7, rotation: FRAC_PI_2 }), ..drawn };
    is_each_in_its_half(&mut world, 1.0, turned, metal(0.7, FRAC_PI_2 + hair), metal(0.7, PI + hair));
    // How far it is drawn out is in blue.
    let anisotropy_texture = halves(&mut world, "ways", [255, 128, 255, 255], [255, 128, 0, 255], Texel::Data);
    is_each_in_its_half(&mut world, 1.0, Material { anisotropy_texture, ..metal(0.7, 0.0) }, metal(0.7, hair), metal(1.0e-5, 0.0));
}

#[test]
fn between_two_ways_that_are_nearly_one_a_shine_is_drawn_out_as_in_both() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let metal = |rotation, anisotropy_texture| Material {
        metallic: 1.0,
        roughness: 0.2,
        anisotropy: Some(Anisotropy { strength: 0.7, rotation }),
        anisotropy_texture,
        ..Material::default()
    };
    // A little to either side of straight up, which one way is and its opposite.
    let texel = |angle: f32| {
        let part = |along: f32| ((along * 0.5 + 0.5) * 255.0).round() as u8;
        [part((2.0 * angle).cos()), part((2.0 * angle).sin()), 255, 255]
    };
    let lean = 0.1;
    let ways = [texel(FRAC_PI_2 - lean), texel(FRAC_PI_2 + lean)].concat();
    world.set_texture("near", 2, 1, ways, Texel::Data).unwrap();
    let drawn = world.render(&under(sheet(metal(0.0, Some("near".to_owned()))), 1.0)).unwrap();
    let straight = world.render(&under(sheet(metal(FRAC_PI_2, None)), 1.0)).unwrap();
    let away = apart(&drawn, &straight, SIZE / 2 - 1..SIZE / 2 + 1);
    assert!(away <= 6, "{away} apart in the middle");
}

#[test]
fn a_sheen_is_of_the_colour_that_is_drawn_and_is_not_where_nothing_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let cloth = |color| Material { sheen: Some(Sheen { color, roughness: 0.6 }), color: Color::BLACK, ..board() };
    let bare = Material { sheen: None, ..cloth(Color::BLACK) };
    let sheen_texture = halves(&mut world, "pile", [255, 0, 0, 255], [255, 255, 255, 0], Texel::Color);
    let drawn = Material { sheen_texture, ..cloth(Color::rgb(0.8, 0.5, 0.2)) };
    is_each_in_its_half(&mut world, 40.0, drawn, cloth(Color::rgb(0.8, 0.0, 0.0)), bare);
}

#[test]
fn drawings_of_layers_a_surface_has_not_say_nothing() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let name = halves(&mut world, "all", [153, 90, 200, 255], [90, 153, 100, 255], Texel::Data);
    let colors = halves(&mut world, "colours", ALL, NONE, Texel::Color);
    let worn = |look: Material| Material {
        layer_texture: name.clone(),
        clearcoat_normal_texture: name.clone(),
        anisotropy_texture: name.clone(),
        sheen_texture: colors.clone(),
        ..look
    };
    let whole = Material {
        unlit: true,
        clearcoat: Some(Clearcoat::default()),
        sheen: Some(Sheen { color: Color::WHITE, roughness: 0.5 }),
        ..board()
    };
    for look in [board(), whole] {
        let plain = world.render(&lit(sheet(look.clone()))).unwrap();
        let away = apart(&world.render(&lit(sheet(worn(look.clone())))).unwrap(), &plain, 0..SIZE);
        assert!(away <= 1, "{away} apart: {look:?}");
    }
}

#[test]
fn a_surface_with_every_layer_and_every_drawing_there_is_is_drawn() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut named = |name: &str, texel| halves(&mut world, name, [200, 140, 250, 255], [150, 200, 120, 255], texel);
    let fullest = Material {
        texture: named("colour", Texel::Color),
        emissive: [0.1; 3],
        emissive_texture: named("glow", Texel::Color),
        surface_texture: named("surface", Texel::Data),
        normal_texture: named("facing", Texel::Data),
        layer_texture: named("layers", Texel::Data),
        clearcoat_normal_texture: named("coat", Texel::Data),
        anisotropy_texture: named("ways", Texel::Data),
        sheen_texture: named("pile", Texel::Color),
        clearcoat: Some(Clearcoat { factor: 0.7, roughness: 0.3 }),
        transmission: Some(Transmission { factor: 0.4, diffuse: 0.2, thickness: 0.1, ..Transmission::default() }),
        anisotropy: Some(Anisotropy { strength: 0.6, rotation: 0.2 }),
        sheen: Some(Sheen { color: Color::rgb(0.6, 0.6, 0.6), roughness: 0.4 }),
        metallic: 0.5,
        ..Material::default()
    };
    assert_eq!(fullest.textures().count(), 8);
    let whole = world.render(&lit(sheet(fullest.clone()))).unwrap();
    // Each of its drawings tells in the picture.
    let without: [fn(&mut Material); 8] = [
        |look| look.texture = None,
        |look| look.emissive_texture = None,
        |look| look.surface_texture = None,
        |look| look.normal_texture = None,
        |look| look.layer_texture = None,
        |look| look.clearcoat_normal_texture = None,
        |look| look.anisotropy_texture = None,
        |look| look.sheen_texture = None,
    ];
    for (which, without) in without.into_iter().enumerate() {
        let mut look = fullest.clone();
        without(&mut look);
        let left = world.render(&lit(sheet(look))).unwrap();
        assert!(apart(&whole, &left, 0..SIZE) > 1, "nothing tells the {which}th from none");
    }
}
