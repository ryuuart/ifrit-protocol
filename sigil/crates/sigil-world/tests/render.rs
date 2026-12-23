//! What a world renders, read back from the device.
//!
//! Every case here needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! them on a machine that has none; without it a missing device fails.

use std::f32::consts::PI;

use sigil_core::Color;
use sigil_world::{Alpha, Ambient, Camera, Instances, Light, Material, Mesh, Object, Place, Scene, Texel, Tonemap, World};

const SIZE: u32 = 64;

/// A graphics device opened here, as whoever shares one with a world
/// opens it: with all its adapter offers, short of what is experimental.
struct Opened {
    instance: wgpu::Instance,
    adapter: wgpu::Adapter,
    device: wgpu::Device,
    queue: wgpu::Queue,
}

impl Opened {
    fn new() -> Option<Self> {
        if std::env::var_os("SIGIL_NO_GPU").is_some() {
            return None;
        }
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions::default()))
            .expect("a graphics adapter, or SIGIL_NO_GPU to skip");
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("a device a world is started on"),
            required_features: adapter.features() - wgpu::Features::all_experimental_mask(),
            required_limits: adapter.limits(),
            ..wgpu::DeviceDescriptor::default()
        }))
        .expect("a device from the adapter");
        Some(Self {
            instance,
            adapter,
            device,
            queue,
        })
    }

    fn world(&self, width: u32, height: u32) -> sigil_core::Result<World> {
        World::on(
            self.instance.clone(),
            self.adapter.clone(),
            self.device.clone(),
            self.queue.clone(),
            width,
            height,
        )
    }

    /// A texture as a composition hands one over: encoded numbers, which
    /// can also be viewed as sRGB.
    fn texture(&self, width: u32, height: u32) -> wgpu::Texture {
        self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("handed"),
            size: wgpu::Extent3d {
                width,
                height,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba8Unorm,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT
                | wgpu::TextureUsages::TEXTURE_BINDING
                | wgpu::TextureUsages::COPY_SRC
                | wgpu::TextureUsages::COPY_DST,
            view_formats: &[wgpu::TextureFormat::Rgba8UnormSrgb],
        })
    }

    /// Such a texture holding `rgba`, as something else drawing on the
    /// device would have left it.
    fn drawn(&self, width: u32, height: u32, rgba: &[u8]) -> wgpu::TextureView {
        let texture = self.texture(width, height);
        self.queue.write_texture(
            texture.as_image_copy(),
            rgba,
            wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(width * 4),
                rows_per_image: Some(height),
            },
            texture.size(),
        );
        texture.create_view(&wgpu::TextureViewDescriptor::default())
    }

    /// A texture's bytes as they are held, top row first.
    fn read(&self, texture: &wgpu::Texture) -> Vec<u8> {
        let (width, height) = (texture.width() as usize, texture.height() as usize);
        let align = wgpu::COPY_BYTES_PER_ROW_ALIGNMENT as usize;
        let padded = (width * 4).div_ceil(align) * align;
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("read"),
            size: (padded * height) as u64,
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self.device.create_command_encoder(&Default::default());
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded as u32),
                    rows_per_image: Some(height as u32),
                },
            },
            texture.size(),
        );
        let _ = self.queue.submit([encoder.finish()]);
        buffer.slice(..).map_async(wgpu::MapMode::Read, |_| {});
        self.device
            .poll(wgpu::PollType::Wait {
                submission_index: None,
                timeout: None,
            })
            .expect("the device answers");
        let mapped = buffer.slice(..).get_mapped_range().expect("the buffer is mapped");
        mapped.chunks(padded).flat_map(|line| line[..width * 4].to_vec()).collect()
    }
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
        instances: None,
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
        shadows: false,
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
    // leaves it: a half-covering white shows as white seen half through.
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
    assert!(near(pixel(&frame, 44, 44), [188, 188, 188, 255]), "bottom right {:?}", pixel(&frame, 44, 44));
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
        shadows: false,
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

/// The light that brings a white matte surface to white: what the frame
/// shows of a brightness is that brightness over this.
const WHITE: f32 = 998.0;

/// A matte sheet that fills the frame, under nothing but ambient light.
fn matte(color: Color, ambient: Ambient) -> Scene {
    let mut scene = flat();
    scene.ambient = ambient;
    let look = Material {
        color,
        roughness: 1.0,
        ..Material::default()
    };
    scene.objects.push(object("sheet", Mesh::Rectangle { width: 9.0, height: 9.0 }, look));
    scene
}

/// A pixel's red, green and blue as light.
fn light([red, green, blue, _]: [u8; 4]) -> [f32; 3] {
    [red, green, blue].map(|part| {
        let part = f32::from(part) / 255.0;
        if part <= 0.04045 { part / 12.92 } else { ((part + 0.055) / 1.055).powf(2.4) }
    })
}

#[test]
fn ambient_light_shows_a_surface_in_its_own_colour() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let grey = Color::rgb(0.62, 0.68, 0.78);
    let warm = Color::rgb(1.0, 0.5, 0.25);
    let (half, full) = (0.5 * WHITE, WHITE);
    // The surface, the light, and what of the light comes back.
    for (surface, tint, brightness, shown) in [
        (Color::WHITE, Color::WHITE, half, [0.5, 0.5, 0.5]),
        // A colour of light that changes is seen in the frame it changes in.
        (Color::WHITE, warm, full, [1.0, 0.214, 0.051]),
        (grey, Color::WHITE, half, [0.171, 0.21, 0.285]),
        (grey, Color::WHITE, 0.0, [0.0, 0.0, 0.0]),
    ] {
        let scene = matte(surface, Ambient { color: tint, brightness });
        let kept = world.render(&scene).unwrap();
        let got = light(pixel(&kept, 32, 32));
        // A matte surface that is not white mirrors a few parts in a hundred too.
        assert!(
            got.iter().zip(shown).all(|(got, want)| (want - 0.01..=want + 0.04).contains(got)),
            "{surface:?} under {brightness} of {tint:?} shows {got:?}, not {shown:?}"
        );
        // What a world has rendered before leaves nothing behind.
        assert_eq!(kept, opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap());
    }
}

#[test]
fn a_light_with_no_range_falls_off_with_distance_alone() {
    let Some(opened) = Opened::new() else { return };
    // Lumens go out over a whole ball, and a matte surface sends one part
    // in pi of the light it is given each way.
    let shown = 0.5;
    let lumens = |distance: f32| shown * WHITE * PI * 4.0 * PI * distance * distance;
    let point = |distance: f32, range| Light::Point {
        position: [0.0, 0.0, distance],
        color: Color::WHITE,
        intensity: lumens(distance),
        range,
        shadows: false,
    };
    let spot = |distance: f32, shadows| Light::Spot {
        position: [0.0, 0.0, distance],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens(distance),
        range: None,
        inner_cone_angle: 0.4,
        outer_cone_angle: 0.5,
        shadows,
    };
    for (lamp, lit) in [
        (point(3.0, None), true),
        (point(2000.0, None), true),
        (point(2000.0, Some(20.0)), false),
        (spot(3.0, false), true),
        (spot(2000.0, true), true),
    ] {
        let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
        let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
        scene.lights.push(lamp.clone());
        let [got, ..] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
        let want = if lit { shown } else { 0.0 };
        assert!((want - 0.01..=want + 0.04).contains(&got), "{lamp:?} shows {got}, not {want}");
    }
}

#[test]
fn a_light_lights_the_first_frame_a_world_draws() {
    let Some(opened) = Opened::new() else { return };
    // Half of white, however far off the light stands.
    let lumens = |distance: f32| 0.5 * WHITE * PI * 4.0 * PI * distance * distance;
    let spot = Light::Spot {
        position: [0.0, 0.0, 5.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens(5.0),
        range: None,
        inner_cone_angle: 0.4,
        outer_cone_angle: 0.5,
        shadows: false,
    };
    let lamp = |z: f32, range: Option<f32>, share: f32| Light::Point {
        position: [0.0, 0.0, z],
        color: Color::WHITE,
        intensity: lumens(z) * share,
        range,
        shadows: false,
    };
    for (what, lights) in [
        ("a spot", vec![spot]),
        ("a lamp that ends", vec![lamp(1.5, Some(6.2), 1.0)]),
        ("a lamp with no end", vec![lamp(1.5, None, 1.0)]),
        // As many lamps, all over the frame, as together give that light.
        ("forty lamps", (0..40).map(|_| lamp(3.0, None, 1.0 / 40.0)).collect()),
    ] {
        let back = Camera { position: [0.0, 0.0, 6.34], fov: 0.61, ..Camera::default() };
        for camera in [Camera::default(), back, flat().camera] {
            let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
            let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
            scene.camera = camera;
            scene.lights = lights.clone();
            let [shown, ..] = light(pixel(&world.render(&scene).unwrap(), 32, 32));
            assert!((0.48..0.54).contains(&shown), "{what} shows {shown} from {:?}", scene.camera);
        }
    }
}

#[test]
fn many_lights_that_come_at_once_all_light_the_frame_they_come_in() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    scene.camera = Camera::default();
    for count in [1, 0, 40, 200, 3] {
        let lamp = |index: usize| Light::Point {
            position: [(index as f32).cos(), (index as f32).sin(), 3.0],
            color: Color::WHITE,
            intensity: 0.5 * WHITE * PI * 4.0 * PI * 9.0 / count as f32,
            range: None,
            shadows: false,
        };
        scene.lights = (0..count).map(lamp).collect();
        let kept = world.render(&scene).unwrap();
        let fresh = opened.world(SIZE, SIZE).unwrap().render(&scene).unwrap();
        let apart = kept.iter().zip(&fresh).map(|(kept, fresh)| kept.abs_diff(*fresh)).max();
        assert!(apart <= Some(1), "{count} lamps are {apart:?} from what a new world shows");
    }
}

/// A ground with bodies on it, seen from above under one light, with every
/// length `unit` times what it is.
fn stood(unit: f32, light: &Light) -> Scene {
    let long = |point: [f32; 3]| point.map(|part| part * unit);
    let matte = |tone: f32| Material { color: Color::rgb(tone, tone, tone), roughness: 1.0, ..Material::default() };
    let at = |key: &str, mesh: Mesh, tone: f32, translation: [f32; 3]| Object {
        translation: long(translation),
        ..object(key, mesh, matte(tone))
    };
    Scene {
        camera: Camera {
            position: long([1.5, 5.0, 6.0]),
            near: 0.1 * unit,
            far: 100.0 * unit,
            ..Camera::default()
        },
        ambient: Ambient { brightness: 0.0, ..Ambient::default() },
        lights: vec![match light.clone() {
            Light::Point { position, color, intensity, range, shadows } => Light::Point {
                position: long(position),
                intensity: intensity * unit * unit,
                range: range.map(|range| range * unit),
                color,
                shadows,
            },
            Light::Spot { position, target, color, intensity, range, inner_cone_angle, outer_cone_angle, shadows } => Light::Spot {
                position: long(position),
                target: long(target),
                intensity: intensity * unit * unit,
                range: range.map(|range| range * unit),
                color,
                inner_cone_angle,
                outer_cone_angle,
                shadows,
            },
            sun => sun,
        }],
        objects: vec![
            at("ground", Mesh::Box { size: long([6.0, 0.4, 6.0]) }, 0.9, [0.0, -0.2, 0.0]),
            at("ball", Mesh::Sphere { radius: 0.6 * unit }, 0.7, [-0.8, 0.6, 0.3]),
            at("block", Mesh::Box { size: long([0.7, 1.2, 0.7]) }, 0.7, [0.9, 0.6, -0.4]),
        ],
        tonemap: Tonemap::None,
        ..Scene::default()
    }
}

#[test]
fn shadows_are_the_same_whatever_unit_a_scene_is_in() {
    let Some(opened) = Opened::new() else { return };
    let (width, height) = (320, 240);
    let lumens = 0.8 * WHITE * PI * 4.0 * PI * 9.0;
    let sun = |shadows| Light::Directional {
        direction: [-0.6, -1.0, -0.4],
        color: Color::WHITE,
        illuminance: 0.8 * WHITE * PI,
        shadows,
    };
    let lamp = |shadows| Light::Point {
        position: [2.4, 0.9, 1.6],
        color: Color::WHITE,
        intensity: lumens,
        range: Some(7.0),
        shadows,
    };
    let spot = |shadows| Light::Spot {
        position: [2.0, 2.6, 2.0],
        target: [0.0; 3],
        color: Color::WHITE,
        intensity: lumens,
        range: None,
        inner_cone_angle: 0.5,
        outer_cone_angle: 0.7,
        shadows,
    };
    let lights: [&dyn Fn(bool) -> Light; 3] = [&sun, &lamp, &spot];
    for light in lights {
        let mut world = opened.world(width, height).unwrap();
        let mut shown = |unit: f32, shadows: bool| world.render(&stood(unit, &light(shadows))).unwrap();
        let apart = |one: &[u8], other: &[u8]| {
            one.chunks(4).zip(other.chunks(4)).filter(|(one, other)| one[0].abs_diff(other[0]) > 12).count()
        };
        let metre = shown(1.0, true);
        // The bodies cast shadows, and those are of the same places at any
        // size, but for a pixel here and there along their edges.
        let cast = apart(&metre, &shown(1.0, false));
        assert!((500..15000).contains(&cast), "{:?} casts on {cast} pixels", light(true));
        // A map of a sun's shadows is no less than a unit across, which is
        // coarse for a scene that is smaller.
        let small = !matches!(light(true), Light::Directional { .. });
        for unit in [0.01, 0.1, 30.0, 400.0].into_iter().filter(|unit| small || *unit > 1.0) {
            let other = apart(&metre, &shown(unit, true));
            assert!(other < 60, "{:?} at {unit} is another picture in {other} pixels", light(true));
        }
    }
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
fn a_suns_shadows_follow_the_scene_as_it_grows_and_shrinks() {
    let Some(opened) = Opened::new() else { return };
    let sun = Light::Directional {
        direction: [-0.6, -1.0, -0.4],
        color: Color::WHITE,
        illuminance: 0.8 * WHITE * PI,
        shadows: true,
    };
    let mut far = stood(1.0, &sun);
    far.objects[2].translation[2] = -60.0;
    let mut looked = stood(1.0, &sun);
    let mut shallow = stood(1.0, &sun);
    shallow.camera.far = 0.0;
    looked.camera.target = looked.camera.position;
    let mut kept = opened.world(160, 120).unwrap();
    for scene in [stood(1.0, &sun), far, stood(300.0, &sun), looked, shallow, stood(1.0, &sun)] {
        let fresh = opened.world(160, 120).unwrap().render(&scene);
        assert_eq!(kept.render(&scene).ok(), fresh.ok());
    }
}

#[test]
fn a_spots_light_is_whole_in_its_inner_cone_and_gone_outside_its_outer_one() {
    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).expect("a world on the device it is handed");
    let mut scene = matte(Color::WHITE, Ambient { brightness: 0.0, ..Ambient::default() });
    let mut shown = |inner_cone_angle: f32| {
        // The frame is two units across, so a pixel is a thirty-second of one.
        scene.lights = vec![Light::Spot {
            position: [0.0, 0.0, 4.0],
            target: [0.0; 3],
            color: Color::WHITE,
            intensity: 0.5 * WHITE * PI * 4.0 * PI * 16.0,
            range: None,
            inner_cone_angle,
            outer_cone_angle: 0.2,
            shadows: false,
        }];
        let frame = world.render(&scene).unwrap();
        [32, 43, 55, 60].map(|x| light(pixel(&frame, x, 32))[0])
    };
    let [middle, near, edge, outside] = shown(0.0);
    assert!(near < 0.8 * middle && edge < 0.1 * near && outside == 0.0, "{middle} {near} {edge} {outside}");
    for (inner, whole) in [(0.16, false), (0.2, true)] {
        let [middle, near, edge, outside] = shown(inner);
        assert!(near > 0.95 * middle && outside == 0.0, "{middle} {near} {outside}");
        assert_eq!(edge > 0.9 * middle, whole, "{edge} of {middle} at the edge of a cone whole to {inner}");
    }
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
