//! What the layers of a surface show, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use std::f32::consts::{FRAC_PI_2, FRAC_PI_4, PI};

use common::{Opened, SIZE, WHITE, flat, light, near, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{
    Ambient, Anisotropy, Camera, Clearcoat, Environment, Instances, Light, Material, Mesh, Object, Place, Samples, Scene, Shadows, Sheen,
    Texel, Tonemap, Transmission, World,
};

const BLACK: Color = Color::BLACK;

/// A sun behind the camera that a matte white surface facing it shows
/// `shown` of.
fn sun(shown: f32) -> Light {
    Light::Directional {
        direction: [0.0, 0.0, -1.0],
        color: Color::WHITE,
        illuminance: shown * WHITE * PI,
        angular_size: 0.0,
        shadows: None,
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
    let times = |got: f32, times: f32| (got / glass / times - 1.0).abs() < 0.12;
    let [half, ..] = shown(Material { specular: 0.5, ..plain.clone() });
    assert!(times(half, 0.5), "{half} is not half of {glass}");
    // The share of an ior is ((ior - 1) / (ior + 1)) squared.
    let [diamond, ..] = shown(Material { ior: 2.42, ..plain.clone() });
    assert!(times(diamond, 4.31), "{diamond} is not 4.3 times {glass}");
    let [air, ..] = shown(Material { ior: 1.0, ..plain.clone() });
    assert_eq!(air, 0.0);
    let warm = Color::rgb(1.0, 0.735_36, 0.0);
    let [red, green, blue] = shown(Material { specular_color: warm, ..plain });
    assert!(times(red, 1.0) && times(green, 0.5) && blue == 0.0, "{red} {green} {blue} of {glass}");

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
        shadows: None,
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
        shadows: None,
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
    let behind = |shadows: bool| Light::Directional {
        direction: [0.0, 0.0, 1.0],
        color: Color::WHITE,
        illuminance: 0.5 * WHITE * PI,
        angular_size: 0.0,
        shadows: shadows.then(Shadows::default),
    };
    let leaf = |diffuse: f32| {
        let through = Transmission { factor: 0.0, diffuse, ..Transmission::default() };
        sheet(Material { transmission: Some(through), roughness: 1.0, ..Material::default() })
    };
    let blocking = || Object {
        translation: [0.5, 0.0, -1.0],
        ..object("block", Mesh::Box { size: [0.4, 0.4, 0.1], radius: 0.0 }, Material::default())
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
fn a_surface_measured_in_what_measures_nothing_is_refused() {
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
        (Material { roughness: 1.5, ..Material::default() }, "roughness of 1.5: it is a number from 0 to 1"),
        (Material { metallic: f32::NAN, ..Material::default() }, "metallic of NaN"),
        (Material { color: Color::rgb(f32::NAN, 0.0, 0.0), ..Material::default() }, "colour with a part of NaN"),
        (Material { specular_color: Color::rgb(0.0, 2.0, 0.0), ..Material::default() }, "specular colour with a part of 2"),
        (
            Material { sheen: Some(Sheen { color: Color::rgb(-1.0, 0.0, 0.0), roughness: 0.5 }), ..Material::default() },
            "sheen's colour with a part of -1",
        ),
        (Material { emissive: [0.0, f32::INFINITY, 0.0], ..Material::default() }, "gives off light with a part of inf"),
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
        (through(|it| it.attenuation_color.b = 3.0), "transmission's attenuation colour with a part of 3"),
        (through(|it| it.thickness = -1.0), "transmission's thickness of -1"),
        (through(|it| it.attenuation_distance = 0.0), "transmission's attenuation distance of 0"),
    ] {
        let refused = world.render(&under(sun(0.5), vec![ball(look)])).unwrap_err().to_string();
        assert!(refused.contains("the object 'ball'") && refused.contains(says), "{refused}");
    }
    assert_eq!(world.render(&good).unwrap(), before);
}

/// Clear glass: it mirrors nothing, bends nothing and has no colour.
fn clear() -> Material {
    let transmission = Some(Transmission::default());
    Material { transmission, ior: 1.0, roughness: 0.0, ..Material::default() }
}

/// What stands behind glass in these cases: a lit ball, a sheet that is not
/// lit, one that is black, and the background round them.
fn behind(background: Color, tonemap: Tonemap, bloom: Option<f32>) -> Scene {
    let at = |[x, y]: [f32; 2], object: Object| Object { translation: [x, y, -1.0], ..object };
    let patch = Mesh::Rectangle { width: 0.7, height: 0.7 };
    let objects = vec![
        at([-0.45, 0.45], object("lit", Mesh::Sphere { radius: 0.35 }, Material::default())),
        at([0.45, 0.45], object("not lit", patch.clone(), unlit(Color::rgb(0.9, 0.35, 0.1)))),
        at([-0.45, -0.45], object("black", patch, unlit(BLACK))),
    ];
    Scene { background, tonemap, bloom, ..under(sun(0.6), objects) }
}

fn pane(material: Material) -> Object {
    object("pane", Mesh::Rectangle { width: 9.0, height: 9.0 }, material)
}

fn most_apart(one: &[u8], other: &[u8]) -> u8 {
    one.iter().zip(other).map(|(one, other)| one.abs_diff(*other)).max().unwrap()
}

#[test]
fn a_scene_seen_through_clear_glass_is_the_scene() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let grey = Color::rgb(0.3, 0.4, 0.5);
    for tonemap in [Tonemap::None, Tonemap::Tony, Tonemap::Aces, Tonemap::AgX] {
        for bloom in [None, Some(0.2)] {
            let mut scene = behind(grey, tonemap, bloom);
            let bare = world.render(&scene).unwrap();
            // The black sheet is black, and no light is lost round it.
            scene.objects.push(pane(clear()));
            let through = world.render(&scene).unwrap();
            let apart = most_apart(&bare, &through);
            assert!(apart <= 2, "{apart} apart with {tonemap:?} and a bloom of {bloom:?}");
        }
    }
}

#[test]
fn a_see_through_background_is_as_see_through_behind_glass() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    for background in [Color::rgba(0.3, 0.4, 0.5, 0.5), Color::rgba(0.0, 0.0, 0.0, 0.0)] {
        for bloom in [None, Some(0.2)] {
            let mut scene = behind(background, Tonemap::Tony, bloom);
            let into = |world: &mut World, scene: &Scene| {
                let texture = opened.texture(SIZE, SIZE);
                world.render_into(scene, &texture.create_view(&wgpu::TextureViewDescriptor::default())).unwrap();
                opened.read(&texture)
            };
            let bare = into(&mut world, &scene);
            scene.objects.push(pane(clear()));
            let apart = most_apart(&bare, &into(&mut world, &scene));
            assert!(apart <= 3, "{apart} apart over {background:?} with a bloom of {bloom:?}");
        }
    }
    // Glass that lets half of it through covers half of what is open.
    let mut scene = behind(Color::rgba(0.0, 0.0, 0.0, 0.0), Tonemap::None, None);
    let mut half = clear();
    half.transmission = Some(Transmission { factor: 0.5, ..Transmission::default() });
    scene.objects = vec![pane(half)];
    let [.., alpha] = pixel(&world.render(&scene).unwrap(), 32, 32);
    assert!((126..=129).contains(&alpha), "{alpha}");
}

#[test]
fn glass_colours_what_is_seen_through_it_by_its_own_colour_and_its_depth() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |look: Material, scale: f32| {
        let scene = Scene {
            background: Color::WHITE,
            ..under(sun(0.0), vec![Object { scale: [scale; 3], ..pane(look) }])
        };
        light(pixel(&world.render(&scene).unwrap(), 32, 32))
    };
    let close = |got: [f32; 3], want: [f32; 3]| got.iter().zip(want).all(|(got, want)| (got - want).abs() < 0.015);
    let blue = Color::rgb(0.2, 0.5, 1.0);
    let [red, green, _] = light([51, 128, 255, 255]);
    let own = shown(Material { color: blue, ..clear() }, 1.0);
    assert!(close(own, [red, green, 1.0]), "{own:?}");
    let deep = |thickness: f32, distance: f32| {
        let transmission = Transmission {
            thickness,
            attenuation_distance: distance,
            attenuation_color: blue,
            ..Transmission::default()
        };
        Material { transmission: Some(transmission), ..clear() }
    };
    // A thickness of the distance takes on the colour, twice that twice over,
    // and a thickness grows with the object.
    let once = shown(deep(0.5, 0.5), 1.0);
    assert!(close(once, [red, green, 1.0]), "{once:?}");
    for twice in [shown(deep(1.0, 0.5), 1.0), shown(deep(0.5, 0.5), 2.0)] {
        assert!(close(twice, [red * red, green * green, 1.0]), "{twice:?}");
    }
    for none in [shown(deep(0.0, 0.5), 1.0), shown(deep(0.5, f32::INFINITY), 1.0)] {
        assert!(close(none, [1.0; 3]), "{none:?}");
    }
    // What glass mirrors does not come through it, and nothing comes through
    // a metal.
    let mirrored = shown(Material { ior: 1.5, ..clear() }, 1.0);
    assert!(close(mirrored, [0.96; 3]), "{mirrored:?}");
    let metal = shown(Material { metallic: 1.0, ..clear() }, 1.0);
    assert!(close(metal, [0.0; 3]), "{metal:?}");
    // A coat over it mirrors its own part.
    let coated = shown(Material { clearcoat: Some(Clearcoat::default()), ..clear() }, 1.0);
    assert!(close(coated, [0.96; 3]), "{coated:?}");
}

/// A white half on the right of a black frame, some way behind.
fn halves(object: Object) -> Scene {
    let half = Object {
        translation: [2.0, 0.0, -2.0],
        ..self::object("half", Mesh::Rectangle { width: 4.0, height: 9.0 }, unlit(Color::WHITE))
    };
    Scene { background: BLACK, ..under(sun(0.0), vec![half, object]) }
}

#[test]
fn a_thick_body_of_glass_bends_what_is_behind_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |ior: f32, thickness: f32| {
        let transmission = Some(Transmission { thickness, ..Transmission::default() });
        world.render(&halves(ball(Material { transmission, ior, ..clear() }))).unwrap()
    };
    // 0.6 of the way out the ball's face leans that far aside. Light bends
    // toward the middle in glass, so there the other half is seen.
    let through = |frame: &[u8]| [bright(frame, 32 - 19, 32), bright(frame, 32 + 19, 32)];
    let [left, right] = through(&shown(1.5, 0.0));
    assert!(left < 0.01 && right > 0.8, "a thin one shows {left} and {right}");
    let [left, right] = through(&shown(1.0, 3.0));
    assert!(left < 0.01 && right > 0.95, "one of air shows {left} and {right}");
    let [left, right] = through(&shown(1.5, 3.0));
    assert!(left > 0.8 && right < 0.01, "one of glass shows {left} and {right}");
}

#[test]
fn what_stands_before_glass_is_not_seen_in_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let transmission = Some(Transmission { thickness: 3.0, ..Transmission::default() });
    for (roughness, samples, bloom) in [
        (0.0, Samples::Four, None),
        (0.0, Samples::One, None),
        (0.0, Samples::Sixteen, None),
        (0.0, Samples::Four, Some(0.05)),
        (0.4, Samples::Four, None),
        (0.4, Samples::Sixteen, None),
    ] {
        world.sample(samples);
        // The left of the ball sees the right of the scene, which a red sheet
        // before the ball hides.
        let glass = ball(Material { transmission: transmission.clone(), ior: 1.5, roughness, ..clear() });
        let mut scene = Scene { bloom, ..halves(glass) };
        let whole = bright(&world.render(&scene).unwrap(), 32 - 19, 32);
        assert!(whole > 0.5, "{whole} with nothing before it");
        scene.objects.push(Object {
            translation: [2.1, 0.0, 2.0],
            ..object("sheet", Mesh::Rectangle { width: 4.0, height: 9.0 }, unlit(Color::rgb(1.0, 0.0, 0.0)))
        });
        let frame = world.render(&scene).unwrap();
        assert!(pixel(&frame, 60, 32)[0] > 200 && pixel(&frame, 60, 32)[1] < 60);
        // A blur takes up a little of the sheet at its edge, and at the edge of
        // the frame, and a bloom spreads the red of the sheet itself.
        let (most, mean) = if roughness > 0.0 { (64, 6) } else if bloom.is_some() { (8, 4) } else { (2, 1) };
        let left: Vec<[u8; 4]> = (0..SIZE).flat_map(|y| (0..24).map(move |x| (x, y))).map(|(x, y)| pixel(&frame, x, y)).collect();
        let red: Vec<u32> = left.iter().map(|[red, green, ..]| u32::from(red.saturating_sub(*green))).collect();
        let shown = (red.iter().max().unwrap(), red.iter().sum::<u32>() / red.len() as u32);
        assert!(*shown.0 <= most && shown.1 <= mean, "{shown:?} at {roughness} {samples:?} {bloom:?}");
        assert!(left.iter().all(|[.., alpha]| *alpha == 255));
        // What is straight behind it is seen there, which is black.
        assert!(bright(&frame, 32 - 19, 32) < 0.15);
    }
}

#[test]
fn the_edge_of_what_stands_before_glass_is_the_edge_it_is_without_the_glass_and_leaves_no_hole_in_the_frame() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // A red sheet whose edges lean, before a white ground: it hides the middle
    // of the frame, and what is seen beside it is white however it is bent.
    let turn = 0.35_f32;
    let red = Object {
        translation: [0.0, 0.0, 1.0],
        rotation: [0.0, 0.0, turn.sin(), turn.cos()],
        ..object("sheet", Mesh::Rectangle { width: 0.7, height: 0.9 }, unlit(Color::rgb(1.0, 0.0, 0.0)))
    };
    for (roughness, thickness, samples) in [
        (0.0, 0.0, Samples::One),
        (0.0, 0.0, Samples::Four),
        (0.0, 0.0, Samples::Sixteen),
        (0.0, 3.0, Samples::Four),
        (0.0, 3.0, Samples::Sixteen),
        (0.4, 0.0, Samples::Four),
        (0.4, 3.0, Samples::Sixteen),
    ] {
        world.sample(samples);
        let mut scene = Scene { background: Color::WHITE, ..under(sun(0.0), vec![red.clone()]) };
        let bare = world.render(&scene).unwrap();
        assert!(pixel(&bare, 32, 32) == [255, 0, 0, 255] && pixel(&bare, 2, 32) == [255; 4]);
        let transmission = Some(Transmission { thickness, ..Transmission::default() });
        scene.objects.push(pane(Material { transmission, ior: 1.5, specular: 0.0, roughness, ..clear() }));
        let through = world.render(&scene).unwrap();
        let shown = format!("at {roughness} {thickness} {samples:?}");
        let covered = through.as_chunks::<4>().0.iter().map(|[.., alpha]| *alpha).min();
        assert_eq!(covered, Some(255), "{shown}");
        // A blur takes up a little of the sheet at its edge.
        let apart = most_apart(&bare, &through);
        assert!(apart <= if roughness > 0.0 { 64 } else { 2 }, "{apart} apart {shown}");
    }
}

#[test]
fn a_scene_with_glass_before_a_shown_panorama_is_the_same_over_any_background() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let place = (0..32 * 16).flat_map(|at| if at % 32 < 16 { [40, 90, 200, 255] } else { [220, 200, 90, 255] }).collect();
    world.set_texture("place", 32, 16, place, Texel::Color).unwrap();
    let environment = Environment { texture: "place".to_owned(), brightness: WHITE, diffuse: 1.0, specular: 1.0, rotation: 0.0, shown: true };
    for roughness in [0.0, 0.4] {
        let transmission = Some(Transmission { thickness: 3.0, ..Transmission::default() });
        let glass = ball(Material { transmission, ior: 1.5, roughness, ..clear() });
        // What stands before the ball is in the way of what is bent through it.
        let red = Object {
            translation: [2.1, 0.0, 2.0],
            ..object("sheet", Mesh::Rectangle { width: 4.0, height: 9.0 }, unlit(Color::rgb(1.0, 0.0, 0.0)))
        };
        let mut scene = under(sun(0.0), vec![glass, red]);
        scene.environment = Some(environment.clone());
        scene.background = BLACK;
        let covering = world.render(&scene).unwrap();
        scene.background = Color::TRANSPARENT;
        assert!(world.render(&scene).unwrap() == covering, "at a roughness of {roughness}");
    }
}

#[test]
fn rough_glass_blurs_what_is_behind_it_alike_in_any_unit() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |roughness: f32, unit: f32| {
        let mut scene = halves(pane(Material { roughness, ior: 1.5, ..clear() }));
        scene.camera = Camera::default();
        for part in scene.camera.position.iter_mut().chain([&mut scene.camera.near, &mut scene.camera.far]) {
            *part *= unit;
        }
        for object in &mut scene.objects {
            object.translation = object.translation.map(|part| part * unit);
            object.scale = [unit; 3];
        }
        let frame = world.render(&scene).unwrap();
        // How wide the edge between black and white is, in the frame's middle.
        let row: Vec<f32> = (0..SIZE).map(|x| (28..36).map(|y| bright(&frame, x, y)).sum::<f32>() / 8.0).collect();
        assert!(row[0] < 0.05 && row[63] > 0.6, "{row:?}");
        row.iter().filter(|shown| (0.1..0.8).contains(*shown)).count()
    };
    let (sharp, rough) = (shown(0.0, 1.0), shown(0.7, 1.0));
    assert!(sharp <= 2 && rough >= sharp + 5, "{sharp} and {rough}");
    for unit in [0.01, 100.0] {
        assert!(shown(0.7, unit).abs_diff(rough) <= 1, "in a unit of {unit}");
    }
}

#[test]
fn rough_glass_mixes_light_and_not_encoded_colour_and_is_no_brighter_where_there_is_nothing_behind_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // It mirrors nothing, and blurs over many pixels.
    let rough = pane(Material { roughness: 0.8, ior: 1.5, specular: 0.0, ..clear() });
    let white = |key: &str, width: f32, x: f32| Object {
        translation: [x, 0.0, -1.0],
        ..object(key, Mesh::Rectangle { width, height: 4.0 }, unlit(Color::WHITE))
    };
    let mut scene = Scene { background: BLACK, ..under(sun(0.0), vec![]) };
    // White on half of every pair of pixels.
    scene.objects = (0..32).map(|at| white(&format!("{at}"), 1.0 / 32.0, (at as f32 + 0.25) / 16.0 - 1.0)).collect();
    scene.objects.push(rough.clone());
    let frame = world.render(&scene).unwrap();
    let across = || (16..48).flat_map(|y| (16..48).map(move |x| (x, y)));
    let mean = across().map(|(x, y)| bright(&frame, x, y)).sum::<f32>() / 1024.0;
    assert!((mean - 0.5).abs() < 0.06, "{mean}");

    // White on the left, and nothing on the right.
    let scene = Scene { background: Color::TRANSPARENT, objects: vec![white("half", 2.0, -1.0), rough], ..scene };
    let texture = opened.texture(SIZE, SIZE);
    world.render_into(&scene, &texture.create_view(&wgpu::TextureViewDescriptor::default())).unwrap();
    let frame = opened.read(&texture);
    let mut parted = 0;
    for [red, green, blue, alpha] in frame.as_chunks::<4>().0.iter().copied() {
        assert!([red, green, blue].iter().all(|part| part.abs_diff(alpha) <= 3), "{red} {green} {blue} of {alpha}");
        parted += u32::from((40..215).contains(&alpha));
    }
    assert!(parted > 4 * SIZE, "{parted}");
}

#[test]
fn glass_is_seen_through_glass_and_leaves_nothing_behind() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let bare = Scene { background: Color::WHITE, ..under(sun(0.0), Vec::new()) };
    let before = world.render(&bare).unwrap();
    let grey = |count: usize| {
        let half = Material { color: Color::rgb(0.735_36, 0.735_36, 0.735_36), ..clear() };
        let panes = (0..count).map(|index| Object {
            key: format!("pane {index}"),
            translation: [0.0, 0.0, index as f32 * -0.2],
            ..pane(half.clone())
        });
        Scene { objects: panes.collect(), ..bare.clone() }
    };
    for count in [1, 4, 2, 0, 3] {
        let scene = grey(count);
        let kept = world.render(&scene).unwrap();
        assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap(), "{count} panes");
        let (shown, want) = (bright(&kept, 32, 32), 0.5_f32.powi(count as i32));
        assert!((shown - want).abs() < 0.02, "{count} panes show {shown}, not {want}");
    }
    // The bodies of one object are each seen through the ones before them.
    let mut many = grey(1);
    let places = [0.0, -0.3, -0.6];
    let places = places.map(|z| Place { translation: [0.0, 0.0, z], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] });
    many.objects[0].instances = Some(Instances::new(places.to_vec(), None).unwrap());
    let shown = bright(&world.render(&many).unwrap(), 32, 32);
    assert!((shown - 0.125).abs() < 0.02, "{shown}");
    // Glass that is not lit is a colour, and lets nothing through.
    let mut painted = grey(1);
    painted.objects[0].material = Material { unlit: true, color: Color::rgb(0.2, 0.4, 0.6), ..clear() };
    assert!(near(pixel(&world.render(&painted).unwrap(), 32, 32), [51, 102, 153, 255]));
    assert_eq!(world.render(&bare).unwrap(), before);
}

#[test]
fn a_rectangle_of_light_that_comes_and_goes_lights_every_kind_of_surface() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let rectangle = Light::Rect {
        position: [0.0, 0.0, 3.0],
        target: [0.0; 3],
        width: 2.0,
        height: 2.0,
        color: Color::WHITE,
        intensity: 0.8 * WHITE * PI * 4.0,
        range: None,
        shadows: None,
    };
    // Blue is the least of every one of these colours, and none is all light.
    let bright = |frame: &[u8], x, y| light(pixel(frame, x, y))[2];
    for look in kinds() {
        // Seen straight on, which is where a surface has no side to it.
        let without = under(sun(0.0), vec![sheet(look.clone())]);
        let mut with = without.clone();
        with.lights.push(rectangle.clone());
        for bloom in [None, Some(0.2)] {
            let [without, with] = [&without, &with].map(|scene| Scene { bloom, ..scene.clone() });
            let before = world.render(&without).unwrap();
            let kept = world.render(&with).unwrap();
            assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&with).unwrap(), "{look:?}");
            let (dark, lit) = (bright(&before, 32, 32), bright(&kept, 32, 32));
            assert!(if look.unlit { lit == dark } else { lit > dark + 0.005 }, "{dark} and {lit}: {look:?}");
            assert_eq!(world.render(&without).unwrap(), before);
        }
    }
}

/// A rectangle straight before the middle of a scene, as bright all over as a
/// white sheet that shows `shown`.
fn soft_box(shown: f32) -> Light {
    Light::Rect {
        position: [0.0, 0.0, 3.0],
        target: [0.0; 3],
        width: 2.0,
        height: 2.0,
        color: Color::WHITE,
        intensity: shown * WHITE * PI * 4.0,
        range: None,
        shadows: None,
    }
}

#[test]
fn the_back_of_a_double_sided_surface_is_lit_as_its_front_is() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // A normal map that says the surface faces the way it does.
    world.set_texture("level", 1, 1, vec![128, 128, 255, 255], Texel::Data).unwrap();
    for look in kinds() {
        for normal_texture in [None, Some("level".to_owned())] {
            let look = Material { double_sided: true, normal_texture, ..look.clone() };
            if look.transmission.is_some() {
                continue; // What comes through it is not on the side it came from.
            }
            for light in [sun(0.3), soft_box(0.3)] {
                let front = sheet(look.clone());
                let back = Object { rotation: [0.0, 1.0, 0.0, 0.0], ..front.clone() };
                let front = world.render(&under(light.clone(), vec![front])).unwrap();
                let back = world.render(&under(light.clone(), vec![back])).unwrap();
                let (front, back) = (pixel(&front, 32, 32), pixel(&back, 32, 32));
                assert!(near(front, back), "{front:?} before and {back:?} behind: {look:?}");
            }
        }
    }
}

/// A scene under a panorama of upright stripes, black and white.
fn striped(world: &mut World, object: Object) -> Scene {
    let stripes: Vec<u8> = (0..256 * 128).flat_map(|at| [[0, 0, 0, 255], [255; 4]][at / 16 % 2]).collect();
    world.set_texture("stripes", 256, 128, stripes, Texel::Color).unwrap();
    let around = Environment { texture: "stripes".to_owned(), brightness: 0.8 * WHITE, diffuse: 1.0, specular: 1.0, rotation: 0.0, shown: false };
    Scene { environment: Some(around), objects: vec![object], ..flat() }
}

fn brushed_metal(roughness: f32, strength: f32) -> Material {
    let anisotropy = Some(Anisotropy { strength, rotation: 0.0 });
    Material { metallic: 1.0, roughness, anisotropy, ..Material::default() }
}

#[test]
fn a_shine_hardly_drawn_out_mirrors_the_surroundings_and_a_rectangle_as_none_does() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // A rough one whose shine is drawn out mirrors a little nearer to the way
    // it faces, however little it is drawn out.
    for (roughness, most) in [(0.1, 2), (0.4, 6)] {
        let mut shown = |strength: f32, clearcoat| {
            let look = Material { clearcoat, ..brushed_metal(roughness, strength) };
            let mut scene = striped(&mut world, ball(look));
            scene.lights.push(soft_box(0.3));
            world.render(&scene).unwrap()
        };
        for clearcoat in [None, Some(Clearcoat { factor: 0.5, roughness: 0.2 })] {
            // What is mirrored is bent aside as far as the shine is drawn out.
            let apart = most_apart(&shown(0.0, clearcoat), &shown(1.0e-5, clearcoat));
            assert!(apart <= most, "{apart} apart at a roughness of {roughness} under {clearcoat:?}");
        }
    }
}

#[test]
fn a_roughness_that_is_drawn_is_multiplied_with_the_one_that_is_stated() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    // Green is how rough it is and blue how metallic.
    world.set_texture("half as rough", 1, 1, vec![255, 128, 255, 255], Texel::Data).unwrap();
    let half = 128.0 / 255.0;
    for strength in [0.0, 0.6] {
        let stated = brushed(0.8 * half, strength, 0.0);
        let mut drawn = brushed(0.8, strength, 0.0);
        drawn.objects[0].material.surface_texture = Some("half as rough".to_owned());
        let apart = most_apart(&world.render(&stated).unwrap(), &world.render(&drawn).unwrap());
        assert!(apart <= 2, "{apart} apart at a strength of {strength}");
    }
}

#[test]
fn a_surface_that_mirrors_nothing_is_black_under_a_rectangle_seen_along_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut shown = |specular: f32, clearcoat| {
        let look = Material { color: BLACK, specular, roughness: 0.3, clearcoat, ..Material::default() };
        let mut scene = under(soft_box(0.0), vec![Object { rotation: [-0.5_f32.sqrt(), 0.0, 0.0, 0.5_f32.sqrt()], ..sheet(look) }]);
        scene.camera = Camera { position: [0.0, 0.4, 4.0], target: [0.0; 3], ..Camera::default() };
        scene.lights = vec![Light::Rect {
            position: [0.0, 1.0, -4.0],
            target: [0.0, 1.0, 0.0],
            width: 2.0,
            height: 2.0,
            color: Color::WHITE,
            intensity: WHITE * PI * 4.0,
            range: None,
            shadows: None,
        }];
        world.render(&scene).unwrap().as_chunks::<4>().0.iter().map(|pixel| light(*pixel)[0]).fold(0.0, f32::max)
    };
    let (whole, none) = (shown(1.0, None), shown(0.0, None));
    assert!(whole > 0.2 && none < 0.002, "{whole} of a whole one and {none} of none");
    // A coat over it shines as a coat over any black surface does.
    let coat = Some(Clearcoat { factor: 1.0, roughness: 0.3 });
    let coated = shown(0.0, coat);
    assert!(coated > 0.2, "a coat over one that mirrors nothing shows {coated}");
}

#[test]
fn glass_under_a_sheen_sends_on_no_more_than_comes_to_it() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let shine = 0.5;
    let wall = Object { translation: [0.0, 0.0, -2.0], ..object("wall", Mesh::Rectangle { width: 9.0, height: 9.0 }, unlit(Color::rgb(0.735, 0.735, 0.735))) };
    for roughness in [0.3, 0.6, 1.0] {
        let look = Material { sheen: Some(Sheen { color: Color::WHITE, roughness }), ..clear() };
        let mut scene = under(sun(0.0), vec![wall.clone(), ball(look)]);
        scene.ambient.brightness = shine * WHITE;
        let frame = world.render(&scene).unwrap();
        let bare = bright(&frame, 1, 1);
        assert!((bare - shine).abs() < 0.01, "{bare}");
        for x in 32..60 {
            let through = bright(&frame, x, 32);
            assert!((through - bare).abs() < 0.03, "{through} at {x} before {bare}, roughness {roughness}");
        }
    }
}

#[test]
fn a_surface_said_to_face_away_is_lit_from_the_side_it_is_said_to_face() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mesh = Mesh::Triangles {
        positions: vec![[-9.0, -9.0, 0.0], [9.0, -9.0, 0.0], [0.0, 18.0, 0.0]].into(),
        normals: vec![[0.0, 0.0, -1.0]; 3].into(),
        uvs: vec![[0.5; 2]; 3].into(),
        indices: vec![0, 1, 2].into(),
    };
    let behind = Light::Directional { direction: [0.0, 0.0, 1.0], color: Color::WHITE, illuminance: 0.5 * WHITE * PI, angular_size: 0.0, shadows: None };
    let look = Material { roughness: 1.0, specular: 0.0, ..Material::default() };
    let frame = world.render(&under(behind, vec![object("reversed", mesh, look)])).unwrap();
    for (x, y) in [(32, 32), (12, 40), (50, 20)] {
        let shown = bright(&frame, x, y);
        // It is seen from behind, where a rough one shows half of what it
        // does to a viewer it faces.
        assert!((shown - 0.25).abs() < 0.02, "{shown} at {x},{y}");
    }
}
