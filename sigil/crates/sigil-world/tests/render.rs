//! What a world renders, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

mod common;

use common::{SIZE, WHITE, Opened, flat, light, near, object, pixel, unlit};
use sigil_core::Color;
use sigil_world::{Alpha, Instances, Light, Material, Mesh, Object, Place, Scene, Texel, Tonemap, World};

/// All of the cases share one world, so one that left something behind would show in the next.
#[test]
fn a_world_renders_what_a_scene_describes() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");

    // An unlit textured sheet shows its texture the right way up, in the
    // colours it was given.
    let texture = [
        [255, 0, 0, 255], [0, 255, 0, 255],
        [0, 0, 255, 255], [255, 255, 255, 255],
    ];
    world.set_texture("quarters", 2, 2, texture.concat(), Texel::Color).unwrap();
    let mut scene = flat();
    scene.background = Color::rgb(0.0, 0.0, 0.0);
    scene.objects.push(object(
        "sheet",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        Material {
            texture: Some("quarters".to_owned()),
            ..unlit(Color::WHITE)
        },
    ));
    let frame = world.render(&scene).unwrap();
    // The sheet covers the middle half of the frame; each quarter of it is
    // sampled well inside, away from where the texels blend.
    assert!(near(pixel(&frame, 19, 19), [255, 0, 0, 255]), "top left {:?}", pixel(&frame, 19, 19));
    assert!(near(pixel(&frame, 44, 19), [0, 255, 0, 255]), "top right {:?}", pixel(&frame, 44, 19));
    assert!(near(pixel(&frame, 19, 44), [0, 0, 255, 255]), "bottom left {:?}", pixel(&frame, 19, 44));
    assert!(near(pixel(&frame, 44, 44), [255, 255, 255, 255]), "bottom right {:?}", pixel(&frame, 44, 44));
    assert!(near(pixel(&frame, 4, 4), [0, 0, 0, 255]), "background {:?}", pixel(&frame, 4, 4));

    // A texture given new pixels shows them on the surface that wears it,
    // and a mesh given point by point is drawn as its triangles say.
    world.set_texture("quarters", 1, 1, vec![255, 0, 255, 255], Texel::Color).unwrap();
    let frame = world.render(&scene).unwrap();
    assert!(near(pixel(&frame, 19, 19), [255, 0, 255, 255]), "repainted {:?}", pixel(&frame, 19, 19));
    assert!(near(pixel(&frame, 44, 44), [255, 0, 255, 255]), "repainted {:?}", pixel(&frame, 44, 44));
    let mut pointed = scene.clone();
    pointed.objects[0].mesh = Mesh::Triangles {
        positions: vec![[-0.5, -0.5, 0.0], [0.5, -0.5, 0.0], [-0.5, 0.5, 0.0]].into(),
        normals: vec![[0.0, 0.0, 1.0]; 3].into(),
        uvs: vec![[0.0, 1.0], [1.0, 1.0], [0.0, 0.0]].into(),
        indices: vec![0, 1, 2].into(),
    };
    let frame = world.render(&pointed).unwrap();
    assert!(near(pixel(&frame, 19, 44), [255, 0, 255, 255]), "inside {:?}", pixel(&frame, 19, 44));
    assert!(near(pixel(&frame, 44, 19), [0, 0, 0, 255]), "outside {:?}", pixel(&frame, 44, 19));
    pointed.objects[0].mesh = Mesh::Triangles {
        positions: vec![[0.0; 3]; 3].into(),
        normals: vec![[0.0, 0.0, 1.0]; 3].into(),
        uvs: vec![[0.0; 2]; 3].into(),
        indices: vec![0, 1, 7].into(),
    };
    let refused = world.render(&pointed).unwrap_err().to_string();
    assert!(refused.contains("not whole triangles over its 3 points"), "{refused}");
    world.set_texture("quarters", 2, 2, texture.concat(), Texel::Color).unwrap();
    // A scene that was refused changed nothing of what is shown.
    let frame = world.render(&scene).unwrap();
    assert!(near(pixel(&frame, 44, 19), [0, 255, 0, 255]), "after a refusal {:?}", pixel(&frame, 44, 19));

    // A texture seen small shows the mean of its pixels, not a few of them.
    let stripes: Vec<u8> = (0..64 * 64).flat_map(|at| if at % 2 == 0 { [255, 255, 255, 255] } else { [0, 0, 0, 255] }).collect();
    world.set_texture("stripes", 64, 64, stripes, Texel::Color).unwrap();
    let mut small = flat();
    small.camera.orthographic = Some(16.0);
    small.objects.push(object(
        "sheet",
        Mesh::Rectangle { width: 2.0, height: 2.0 },
        Material {
            texture: Some("stripes".to_owned()),
            ..unlit(Color::WHITE)
        },
    ));
    let frame = world.render(&small).unwrap();
    let grey = pixel(&frame, 32, 32);
    assert!((150..=220).contains(&grey[0]) && grey[0] == grey[1], "the mean of black and white {grey:?}");

    // The same key in the next scene is the same object, moved and
    // repainted; a key that is gone is an object that is gone.
    scene.objects[0].translation = [0.5, 0.0, 0.0];
    scene.objects[0].material = unlit(Color::rgb(1.0, 1.0, 0.0));
    let frame = world.render(&scene).unwrap();
    assert!(near(pixel(&frame, 56, 32), [255, 255, 0, 255]), "moved {:?}", pixel(&frame, 56, 32));
    assert!(near(pixel(&frame, 19, 32), [0, 0, 0, 255]), "left behind {:?}", pixel(&frame, 19, 32));
    scene.objects.clear();
    let frame = world.render(&scene).unwrap();
    assert!(near(pixel(&frame, 56, 32), [0, 0, 0, 255]), "removed {:?}", pixel(&frame, 56, 32));

    // A light from the left leaves the right of a ball darker.
    let mut scene = flat();
    scene.ambient.brightness = 0.0;
    scene.lights.push(Light::Directional {
        direction: [1.0, 0.0, -0.3],
        color: Color::WHITE,
        illuminance: 8000.0,
        angular_size: 0.0,
        shadows: None,
    });
    scene.objects.push(object("ball", Mesh::Sphere { radius: 0.9 }, Material::default()));
    let frame = world.render(&scene).unwrap();
    let (lit, shaded) = (pixel(&frame, 12, 32), pixel(&frame, 52, 32));
    assert!(lit[0] > shaded[0].saturating_add(60), "lit {lit:?} against shaded {shaded:?}");

    // A map of which way a surface faces is lit as it says: a raised
    // square's left side faces left and its top faces up, so under a light
    // from the left its left side is brighter than its right side, and
    // under a light from above its top is brighter than its bottom.
    let normals: Vec<u8> = (0..64 * 64)
        .flat_map(|at| {
            let (x, y) = (at % 64, at / 64);
            let band = |along: i32, across: i32| (12..52).contains(&across).then_some(along).map_or(0.0, |along| {
                if (12..20).contains(&along) { -1.0 } else if (44..52).contains(&along) { 1.0 } else { 0.0 }
            });
            // The y of a facing runs toward the top of its drawing.
            let (across, upward): (f32, f32) = (band(x, y), -band(y, x));
            let length = (across * across + upward * upward + 1.0).sqrt();
            let byte = |part: f32| ((part / length * 0.5 + 0.5) * 255.0).round() as u8;
            [byte(across), byte(upward), byte(1.0), 255]
        })
        .collect();
    world.set_texture("raised", 64, 64, normals, Texel::Data).unwrap();
    let mut scene = flat();
    scene.ambient.brightness = 0.0;
    scene.objects.push(object(
        "slab",
        Mesh::Rectangle { width: 2.0, height: 2.0 },
        Material {
            normal_texture: Some("raised".to_owned()),
            roughness: 1.0,
            ..Material::default()
        },
    ));
    let lit_from = |world: &mut World, scene: &mut Scene, direction: [f32; 3]| {
        scene.lights = vec![Light::Directional {
            direction,
            color: Color::WHITE,
            illuminance: 1500.0,
            angular_size: 0.0,
            shadows: None,
        }];
        world.render(scene).unwrap()
    };
    let frame = lit_from(&mut world, &mut scene, [1.0, 0.0, -1.0]);
    let (left, right) = (pixel(&frame, 16, 32)[0], pixel(&frame, 47, 32)[0]);
    assert!(left > right.saturating_add(40), "a light from the left: left edge {left}, right edge {right}");
    let frame = lit_from(&mut world, &mut scene, [0.0, -1.0, -1.0]);
    let (top, bottom) = (pixel(&frame, 32, 16)[0], pixel(&frame, 32, 47)[0]);
    assert!(top > bottom.saturating_add(40), "a light from above: top edge {top}, bottom edge {bottom}");

    // A surface map, roughness in green and metal in blue, makes one half
    // of a sheet metal: with nothing around it to mirror, metal under a
    // light is darker than what is not.
    let halves: Vec<u8> = (0..4).flat_map(|at| [255, 255, if at % 2 == 0 { 255 } else { 0 }, 255]).collect();
    world.set_texture("halves", 2, 2, halves, Texel::Data).unwrap();
    scene.objects[0].material = Material {
        surface_texture: Some("halves".to_owned()),
        metallic: 1.0,
        roughness: 1.0,
        ..Material::default()
    };
    let frame = lit_from(&mut world, &mut scene, [0.0, 0.0, -1.0]);
    let (metal, plain) = (pixel(&frame, 8, 32)[0], pixel(&frame, 56, 32)[0]);
    assert!(plain > metal.saturating_add(25), "metal {metal} beside what is not {plain}");

    // A background with no alpha leaves the frame see-through around a
    // surface, and a see-through surface lets the background show.
    let mut scene = flat();
    scene.background = Color::rgba(0.0, 0.0, 0.0, 0.0);
    scene.objects.push(object("sheet", Mesh::Rectangle { width: 1.0, height: 1.0 }, unlit(Color::WHITE)));
    let frame = world.render(&scene).unwrap();
    assert_eq!(pixel(&frame, 4, 4)[3], 0, "the background's alpha");
    assert!(near(pixel(&frame, 32, 32), [255, 255, 255, 255]));
    // A veil over nothing keeps its own colour and half its coverage.
    scene.objects[0].material = Material {
        alpha: Alpha::Blend,
        ..unlit(Color::rgba(1.0, 0.0, 0.0, 0.5))
    };
    let frame = world.render(&scene).unwrap();
    let veil = pixel(&frame, 32, 32);
    assert!(veil[0] > 245 && veil[1] < 10 && (120..=135).contains(&veil[3]), "a veil over nothing {veil:?}");

    let mut scene = flat();
    scene.background = Color::rgb(0.0, 0.0, 1.0);
    scene.objects.push(object(
        "veil",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        Material {
            alpha: Alpha::Blend,
            ..unlit(Color::rgba(1.0, 0.0, 0.0, 0.5))
        },
    ));
    let frame = world.render(&scene).unwrap();
    let mixed = pixel(&frame, 32, 32);
    assert!(mixed[0] > 100 && mixed[2] > 100 && mixed[1] < 20, "a red veil over blue {mixed:?}");

    // What a scene asks for that cannot be is refused in words.
    let mut scene = flat();
    scene.objects.push(object(
        "sheet",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        Material {
            texture: Some("nowhere".to_owned()),
            ..Material::default()
        },
    ));
    let refused = world.render(&scene).unwrap_err().to_string();
    assert!(refused.contains("'nowhere', which has been given no pixels"), "{refused}");
    assert!(world.set_texture("short", 2, 2, vec![0; 3], Texel::Color).is_err());

    // A forgotten texture is one a scene can no longer wear, and a frame
    // can change its size between renders.
    world.retain_textures(|name| name != "quarters");
    assert!(!world.has_texture("quarters") && world.has_texture("stripes"));
    world.resize(32, 16).unwrap();
    let mut scene = flat();
    scene.background = Color::rgb(0.0, 1.0, 0.0);
    let frame = world.render(&scene).unwrap();
    assert_eq!(frame.len(), 32 * 16 * 4);
    assert!(near([frame[0], frame[1], frame[2], frame[3]], [0, 255, 0, 255]));
    assert!(opened.world(0, 4).is_err());

    // A frame rendered into a texture of the device stays there, and holds
    // what the frame read back holds: over a background that covers
    // everything, the same bytes.
    let handed = opened.texture(32, 16);
    let view = handed.create_view(&wgpu::TextureViewDescriptor::default());
    scene.objects.push(object(
        "sheet",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        unlit(Color::rgb(1.0, 0.5, 0.0)),
    ));
    world.render_into(&scene, &view).unwrap();
    let kept = opened.read(&handed);
    let read = world.render(&scene).unwrap();
    assert_eq!(kept.len(), read.len());
    assert!(kept.chunks(4).zip(read.chunks(4)).all(|(kept, read)| {
        near([kept[0], kept[1], kept[2], kept[3]], [read[0], read[1], read[2], read[3]])
    }));
    let middle = (8 * 32 + 16) * 4;
    assert!(near([kept[middle], kept[middle + 1], kept[middle + 2], kept[middle + 3]], [255, 128, 0, 255]));

    // Over a see-through background the texture holds colour multiplied by
    // its coverage: a half-covering white veil is half white, half there.
    scene.background = Color::rgba(0.0, 0.0, 0.0, 0.0);
    scene.objects.clear();
    scene.objects.push(object(
        "veil",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        Material {
            alpha: Alpha::Blend,
            ..unlit(Color::rgba(1.0, 1.0, 1.0, 0.5))
        },
    ));
    world.render_into(&scene, &view).unwrap();
    let kept = opened.read(&handed);
    assert!(near([kept[middle], kept[middle + 1], kept[middle + 2], kept[middle + 3]], [128, 128, 128, 128]));
    assert_eq!(&kept[..4], [0, 0, 0, 0]);

    // A texture of the device gives a name its pixels without leaving the
    // device. Colour comes multiplied by its coverage, as a composition
    // leaves it: a half-covering white shows as white seen half through, which
    // before black is the grey a composition makes of them.
    world.resize(SIZE, SIZE).unwrap();
    let composed = opened.drawn(2, 2, &[255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 128, 128, 128, 128]);
    world.set_texture_from("composed", &composed, Texel::Color);
    let mut scene = flat();
    scene.background = Color::rgb(0.0, 0.0, 0.0);
    scene.objects.push(object(
        "sheet",
        Mesh::Rectangle { width: 1.0, height: 1.0 },
        Material {
            texture: Some("composed".to_owned()),
            alpha: Alpha::Blend,
            ..unlit(Color::WHITE)
        },
    ));
    let frame = world.render(&scene).unwrap();
    assert!(near(pixel(&frame, 19, 19), [255, 0, 0, 255]), "top left {:?}", pixel(&frame, 19, 19));
    assert!(near(pixel(&frame, 44, 19), [0, 255, 0, 255]), "top right {:?}", pixel(&frame, 44, 19));
    assert!(near(pixel(&frame, 19, 44), [0, 0, 255, 255]), "bottom left {:?}", pixel(&frame, 19, 44));
    assert!(near(pixel(&frame, 44, 44), [128, 128, 128, 255]), "bottom right {:?}", pixel(&frame, 44, 44));
    // The same name given a texture again shows the new one, and one seen
    // small shows the mean of what it was given.
    let stripes: Vec<u8> = (0..64 * 64).flat_map(|at| if at % 2 == 0 { [255, 255, 255, 255] } else { [0, 0, 0, 255] }).collect();
    world.set_texture_from("composed", &opened.drawn(64, 64, &stripes), Texel::Color);
    scene.camera.orthographic = Some(16.0);
    let frame = world.render(&scene).unwrap();
    let middle = pixel(&frame, 32, 32);
    assert!(middle[0].abs_diff(188) <= 8 && middle[0] == middle[1], "stripes seen small {middle:?}");
    // Numbers come as they are.
    let numbers: Vec<u8> = (0..4).flat_map(|at| [255, 255, if at % 2 == 0 { 255 } else { 0 }, 255]).collect();
    world.set_texture_from("halves", &opened.drawn(2, 2, &numbers), Texel::Data);
    let mut slab = flat();
    slab.ambient.brightness = 0.0;
    slab.lights = vec![Light::Directional {
        direction: [0.0, 0.0, -1.0],
        color: Color::WHITE,
        illuminance: 1500.0,
        angular_size: 0.0,
        shadows: None,
    }];
    slab.objects.push(object(
        "slab",
        Mesh::Rectangle { width: 2.0, height: 2.0 },
        Material {
            surface_texture: Some("halves".to_owned()),
            metallic: 1.0,
            roughness: 1.0,
            ..Material::default()
        },
    ));
    let frame = world.render(&slab).unwrap();
    let (metal, plain) = (pixel(&frame, 8, 32)[0], pixel(&frame, 56, 32)[0]);
    assert!(plain > metal.saturating_add(25), "metal {metal} beside what is not {plain}");

    // A body at many places is the bodies stated one by one, in the
    // object's own placement, and follows its places, how many there are
    // and what colours them from one frame to the next.
    let squares = |bodies: &[(f32, f32, Color)], many: bool| {
        let mesh = Mesh::Rectangle { width: 0.4, height: 0.3 };
        let place = |x: f32, turn: f32| Place {
            translation: [x, 0.2, 0.0],
            rotation: [0.0, 0.0, (turn / 2.0).sin(), (turn / 2.0).cos()],
            scale: [1.0, 1.5, 1.0],
        };
        let mut scene = flat();
        if many {
            let places = bodies.iter().map(|(x, turn, _)| place(*x, *turn)).collect();
            let colors = bodies.iter().map(|(_, _, color)| *color).collect();
            let mut crowd = object("crowd", mesh, unlit(Color::WHITE));
            crowd.translation = [0.0, -0.3, 0.0];
            crowd.instances = Some(Instances::new(places, Some(colors)).unwrap());
            scene.objects.push(crowd);
        } else {
            for (index, (x, turn, color)) in bodies.iter().enumerate() {
                let mut single = object(&index.to_string(), mesh.clone(), unlit(*color));
                let Place { translation, rotation, scale } = place(*x, *turn);
                (single.translation, single.rotation, single.scale) = (translation, rotation, scale);
                single.translation[1] -= 0.3;
                scene.objects.push(single);
            }
        }
        scene
    };
    let (red, green, blue) = (Color::rgb(1.0, 0.0, 0.0), Color::rgb(0.0, 1.0, 0.0), Color::rgb(0.0, 0.0, 1.0));
    for bodies in [
        vec![(-0.6, 0.0, red), (0.0, 0.5, green), (0.6, 1.0, red)],
        vec![(-0.5, 0.3, blue), (0.1, 0.5, green)],
        vec![(-0.5, 0.0, blue), (0.0, 0.0, red), (0.5, 0.0, green), (0.8, 0.2, blue)],
    ] {
        let many = world.render(&squares(&bodies, true)).unwrap();
        let single = world.render(&squares(&bodies, false)).unwrap();
        assert_eq!(many, single, "{bodies:?}");
        let middle = pixel(&many, 32 + (bodies[1].0 * 32.0) as u32, 35);
        let color = bodies[1].2;
        assert!(near(middle, [color.r, color.g, color.b, 1.0].map(|part| (part * 255.0) as u8)), "{middle:?}");
    }
    let place = Place { translation: [0.0; 3], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
    let uneven = Instances::new(vec![place], Some(vec![red, blue])).unwrap_err().to_string();
    assert!(uneven.contains("2 colours for 1 places"), "{uneven}");

    // A texture of another size than the frame is not one to render into.
    world.resize(32, 16).unwrap();
    let other = opened.texture(8, 8).create_view(&wgpu::TextureViewDescriptor::default());
    let refused = world.render_into(&scene, &other).unwrap_err().to_string();
    assert!(refused.contains("32 by 16 pixels cannot render into a texture of 8 by 8"), "{refused}");
}

const TONEMAPS: [Tonemap; 7] = [
    Tonemap::None,
    Tonemap::Reinhard,
    Tonemap::ReinhardLuminance,
    Tonemap::Aces,
    Tonemap::AgX,
    Tonemap::Tony,
    Tonemap::Neutral,
];

#[test]
fn unlit_surfaces_and_the_background_keep_their_colours_under_every_tonemap() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    world.set_texture("orange", 1, 1, vec![255, 148, 51, 255], Texel::Color).unwrap();
    let (orange, green) = (Color::rgb(1.0, 148.0 / 255.0, 0.2), Color::rgb(0.2, 0.6, 0.4));
    let square = |key: &str, x: f32, look: Material| Object {
        translation: [x, 0.0, 0.0],
        ..object(key, Mesh::Rectangle { width: 0.4, height: 0.4 }, look)
    };
    let mut scene = flat();
    scene.background = green;
    scene.exposure = 2.0;
    scene.ambient.brightness = 2.0 * WHITE;
    let mut colored = square("colored", 0.0, unlit(Color::WHITE));
    let place = Place { translation: [0.0; 3], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
    colored.instances = Some(Instances::new(vec![place], Some(vec![orange])).unwrap());
    scene.objects = vec![
        square("worn", -0.6, Material { texture: Some("orange".to_owned()), ..unlit(Color::WHITE) }),
        colored,
        square("lit", 0.6, Material { roughness: 1.0, color: Color::rgb(0.5, 0.5, 0.5), ..Material::default() }),
    ];
    for tonemap in TONEMAPS {
        scene.tonemap = tonemap;
        let frame = world.render(&scene).unwrap();
        for (x, want) in [(13, [255, 148, 51, 255]), (32, [255, 148, 51, 255]), (22, [51, 153, 102, 255])] {
            let got = pixel(&frame, x, 32);
            assert!(got.iter().zip(want).all(|(got, want)| got.abs_diff(want) <= 1), "{tonemap:?} shows {got:?}");
        }
        // The grey under light, 0.86 of white after the exposure, is brought into range.
        let lit = light(pixel(&frame, 51, 32))[0];
        assert_eq!(lit > 0.84, tonemap == Tonemap::None, "{tonemap:?} shows a lit grey as {lit}");
    }

    // A bloom and its end leave nothing behind.
    let plain = world.render(&scene).unwrap();
    scene.bloom = Some(0.3);
    let bloomed = world.render(&scene).unwrap();
    assert_eq!(bloomed, opened_with_orange(&opened).render(&scene).unwrap());
    assert_ne!(bloomed, plain);
    scene.bloom = None;
    assert_eq!(world.render(&scene).unwrap(), plain);
}

/// A new world holding the texture `orange`.
fn opened_with_orange(opened: &Opened) -> World {
    let mut world = opened.world(SIZE, SIZE).unwrap();
    world.set_texture("orange", 1, 1, vec![255, 148, 51, 255], Texel::Color).unwrap();
    world
}

#[test]
fn exposure_brightens_what_is_lit_and_what_glows_and_nothing_else() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut scene = flat();
    scene.background = Color::rgb(0.5, 0.5, 0.5);
    scene.ambient.brightness = 0.1 * WHITE;
    let square = |key: &str, x: f32, look: Material| Object {
        translation: [x, 0.0, 0.0],
        ..object(key, Mesh::Rectangle { width: 0.4, height: 0.4 }, look)
    };
    let glow = Material { color: Color::BLACK, emissive: [0.1; 3], roughness: 1.0, ..Material::default() };
    scene.objects = vec![
        square("lit", -0.6, Material { roughness: 1.0, ..Material::default() }),
        square("glow", 0.0, glow),
        square("unlit", 0.6, unlit(Color::rgb(0.5, 0.5, 0.5))),
    ];
    let mut shown = |exposure: f32| {
        scene.exposure = exposure;
        let frame = world.render(&scene).unwrap();
        [13, 32, 51, 0].map(|x| light(pixel(&frame, x, 32))[0])
    };
    let plain = shown(1.0);
    for (got, want) in plain.into_iter().zip([0.1, 0.1, 0.214, 0.214]) {
        assert!((want - 0.005..want + 0.015).contains(&got), "{plain:?}");
    }
    for exposure in [4.0, 0.5] {
        let exposed = shown(exposure);
        for (got, want) in exposed.into_iter().zip([plain[0] * exposure, plain[1] * exposure, plain[2], plain[3]]) {
            assert!((got - want).abs() < 0.01, "{exposed:?} is not {plain:?} at {exposure}");
        }
    }
    scene.exposure = 0.0;
    let refused = world.render(&scene).unwrap_err().to_string();
    assert!(refused.contains("exposure is more than 0, not 0"), "{refused}");
}

#[test]
fn of_worlds_that_share_a_device_the_one_it_objects_to_is_refused() {
    let Some(opened) = Opened::new() else { return };
    let mut worlds = [0, 1].map(|_| opened.world(SIZE, SIZE).unwrap());
    // One that nothing may be drawn into.
    let sealed = worlds[0].device().0.create_texture(&wgpu::TextureDescriptor {
        label: Some("sealed"),
        usage: wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[wgpu::TextureFormat::Rgba8UnormSrgb],
        size: wgpu::Extent3d { width: SIZE, height: SIZE, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
    });
    let sealed = sealed.create_view(&wgpu::TextureViewDescriptor::default());
    let scene = flat();
    for at_fault in [0, 1, 0] {
        for world in &mut worlds {
            let _ = world.render(&scene).unwrap();
        }
        let refused = worlds[at_fault].render_into(&scene, &sealed).unwrap_err().to_string();
        assert!(refused.contains("the graphics device objected"), "{refused}");
        let _ = worlds[1 - at_fault].render(&scene).unwrap();
        let _ = worlds[at_fault].render(&scene).unwrap();
    }
}
