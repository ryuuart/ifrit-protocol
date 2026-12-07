//! What a world renders, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

use sigil_core::Color;
use sigil_world::{Alpha, Camera, Light, Material, Mesh, Object, Scene, Texel, Tonemap, World, relief_normals, surface_map};

const SIZE: u32 = 64;

fn world() -> Option<World> {
    if std::env::var_os("SIGIL_NO_GPU").is_some() {
        return None;
    }
    Some(World::new(SIZE, SIZE).expect("a graphics device, or SIGIL_NO_GPU to skip"))
}

/// A camera with no perspective that shows two units from bottom to top.
fn flat() -> Scene {
    Scene {
        camera: Camera {
            orthographic: Some(2.0),
            ..Camera::default()
        },
        tonemap: Tonemap::None,
        ..Scene::default()
    }
}

fn object(key: &str, mesh: Mesh, material: Material) -> Object {
    Object {
        key: key.to_owned(),
        mesh,
        material,
        translation: [0.0; 3],
        rotation: [0.0, 0.0, 0.0, 1.0],
        scale: [1.0; 3],
    }
}

fn unlit(color: Color) -> Material {
    Material {
        color,
        unlit: true,
        ..Material::default()
    }
}

fn pixel(frame: &[u8], x: u32, y: u32) -> [u8; 4] {
    let at = ((y * SIZE + x) * 4) as usize;
    [frame[at], frame[at + 1], frame[at + 2], frame[at + 3]]
}

fn near(got: [u8; 4], want: [u8; 4]) -> bool {
    got.iter().zip(want).all(|(got, want)| got.abs_diff(want) <= 6)
}

/// All of the cases share one world, since a process opens the renderer once.
#[test]
fn a_world_renders_what_a_scene_describes() {
    let Some(mut world) = world() else { return };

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
        positions: vec![[-0.5, -0.5, 0.0], [0.5, -0.5, 0.0], [-0.5, 0.5, 0.0]],
        normals: vec![[0.0, 0.0, 1.0]; 3],
        uvs: vec![[0.0, 1.0], [1.0, 1.0], [0.0, 0.0]],
        indices: vec![0, 1, 2],
    };
    let frame = world.render(&pointed).unwrap();
    assert!(near(pixel(&frame, 19, 44), [255, 0, 255, 255]), "inside {:?}", pixel(&frame, 19, 44));
    assert!(near(pixel(&frame, 44, 19), [0, 0, 0, 255]), "outside {:?}", pixel(&frame, 44, 19));
    pointed.objects[0].mesh = Mesh::Triangles {
        positions: vec![[0.0; 3]; 3],
        normals: vec![[0.0, 0.0, 1.0]; 3],
        uvs: vec![[0.0; 2]; 3],
        indices: vec![0, 1, 7],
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
        shadows: false,
    });
    scene.objects.push(object("ball", Mesh::Sphere { radius: 0.9 }, Material::default()));
    let frame = world.render(&scene).unwrap();
    let (lit, shaded) = (pixel(&frame, 12, 32), pixel(&frame, 52, 32));
    assert!(lit[0] > shaded[0].saturating_add(60), "lit {lit:?} against shaded {shaded:?}");

    // A relief is lit as its drawing stands: under a light from the left,
    // the left side of a raised square is brighter than its right side,
    // and under a light from above its top is brighter than its bottom.
    let raised: Vec<u8> = (0..64 * 64)
        .flat_map(|at| {
            let (x, y) = (at % 64, at / 64);
            let high = (16..48).contains(&x) && (16..48).contains(&y);
            [if high { 255 } else { 0 }, 0, 0, 255]
        })
        .collect();
    let normals = relief_normals(64, 64, &raised, 6.0, 8.0).unwrap();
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
            shadows: false,
        }];
        world.render(scene).unwrap()
    };
    let frame = lit_from(&mut world, &mut scene, [1.0, 0.0, -1.0]);
    let (left, right) = (pixel(&frame, 16, 32)[0], pixel(&frame, 47, 32)[0]);
    assert!(left > right.saturating_add(40), "a light from the left: left edge {left}, right edge {right}");
    let frame = lit_from(&mut world, &mut scene, [0.0, -1.0, -1.0]);
    let (top, bottom) = (pixel(&frame, 32, 16)[0], pixel(&frame, 32, 47)[0]);
    assert!(top > bottom.saturating_add(40), "a light from above: top edge {top}, bottom edge {bottom}");

    // A surface map makes one half of a sheet metal: with nothing around
    // it to mirror, metal under a light is darker than what is not.
    let metal: Vec<u8> = (0..4).flat_map(|at| [if at % 2 == 0 { 255 } else { 0 }, 0, 0, 255]).collect();
    world.set_texture("halves", 2, 2, surface_map(2, 2, None, Some(&metal)).unwrap(), Texel::Data).unwrap();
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
    assert!(World::new(0, 4).is_err());
}
