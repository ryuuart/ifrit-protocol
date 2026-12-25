//! What a frame costs of a small scene by what lights it: nothing, each kind of
//! light with no shadow, with a sharp one and with a soft one, and four spots with soft
//! ones; looked at in four places a pixel and in sixteen.
//!
//! `cargo bench -p sigil-world --bench lights` prints the middle of many frames, a row
//! for each. A number tells something only on a machine that does nothing else.

use std::time::Instant;

use sigil_core::Color;
use sigil_world::{Ambient, Camera, Light, Material, Mesh, Object, Samples, Scene, Shadows, World};

const WIDTH: u32 = 1200;
const HEIGHT: u32 = 800;
const FRAMES: usize = 60;
/// Frames left out of the count, in which the renderer readies itself.
const FIRST: usize = 10;

fn main() {
    let instance = wgpu::Instance::default();
    let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions::default()));
    let Ok(adapter) = adapter else {
        println!("no graphics adapter, so nothing was measured");
        return;
    };
    let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
        required_features: adapter.features() - wgpu::Features::all_experimental_mask(),
        required_limits: adapter.limits(),
        ..wgpu::DeviceDescriptor::default()
    }))
    .expect("a device from the adapter");
    let world = World::on(instance, adapter, device.clone(), queue, WIDTH, HEIGHT);
    let mut world = world.expect("a world on the device");
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("frame"),
        size: wgpu::Extent3d { width: WIDTH, height: HEIGHT, depth_or_array_layers: 1 },
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
        view_formats: &[wgpu::TextureFormat::Rgba8UnormSrgb],
    });
    let target = texture.create_view(&wgpu::TextureViewDescriptor::default());
    let mut drawn = |lights: &[Light], samples| {
        world.sample(samples);
        let mut taken: Vec<_> = (0..FRAMES + FIRST)
            .map(|frame| {
                let start = Instant::now();
                world.render_into(&scene(lights, frame), &target).expect("a frame");
                let _ = device.poll(wgpu::PollType::Wait { submission_index: None, timeout: None });
                start.elapsed()
            })
            .collect();
        let _ = taken.drain(..FIRST);
        taken.sort();
        format!("{:.2} ms", taken[FRAMES / 2].as_secs_f64() * 1e3)
    };

    println!("{:<34}{:>12}{:>12}", format!("one frame of {WIDTH} by {HEIGHT}"), "four", "sixteen");
    let casting = Some(Shadows::default());
    let mut rows = vec![("no light".to_owned(), vec![])];
    for (kind, name) in ["a sun", "a lamp", "a spot", "a window"].into_iter().enumerate() {
        rows.push((format!("{name}, no shadow"), vec![light(kind, 0.0, 0.0, None)]));
        // A window always has a size.
        if name != "a window" {
            rows.push((format!("{name}, a sharp one"), vec![light(kind, 0.0, 0.0, casting)]));
        }
        rows.push((format!("{name}, a soft one"), vec![light(kind, 0.0, 0.5, casting)]));
    }
    rows.push(("four spots, soft ones".to_owned(), (0..4).map(|at| light(2, at as f32, 0.5, casting)).collect()));
    for (row, lights) in rows {
        let [four, sixteen] = [Samples::Four, Samples::Sixteen].map(|samples| drawn(&lights, samples));
        println!("{row:<34}{four:>12}{sixteen:>12}");
    }
}

/// One of the four kinds of light, a quarter of a turn `at` a time round the scene.
fn light(kind: usize, at: f32, size: f32, shadows: Option<Shadows>) -> Light {
    let (across, deep) = (at * std::f32::consts::FRAC_PI_2 + 0.8).sin_cos();
    let (position, target, color) = ([4.0 * across, 5.0, 4.0 * deep], [0.0; 3], Color::WHITE);
    let (intensity, range) = (400_000.0, None);
    match kind {
        0 => Light::Directional {
            direction: position.map(|part| -part),
            color,
            illuminance: 8_000.0,
            angular_size: 0.2 * size,
            shadows,
        },
        1 => Light::Point { position, color, intensity, range, radius: size, shadows },
        2 => Light::Spot {
            position,
            target,
            color,
            intensity,
            range,
            inner_cone_angle: 0.5,
            outer_cone_angle: 0.8,
            radius: size,
            shadows,
        },
        _ => Light::Rect { position, target, width: 2.0, height: 2.0, color, intensity, range, shadows },
    }
}

/// A box that turns over a floor.
fn scene(lights: &[Light], frame: usize) -> Scene {
    let half = frame as f32 * 0.02;
    let object = |key: &str, mesh, translation, rotation| Object {
        key: key.to_owned(),
        mesh,
        material: Material { roughness: 0.6, ..Material::default() },
        translation,
        rotation,
        scale: [1.0; 3],
        instances: None,
        cast_shadow: true,
        receive_shadow: true,
    };
    Scene {
        camera: Camera { position: [0.0, 3.0, 6.0], ..Camera::default() },
        ambient: Ambient { brightness: 50.0, ..Ambient::default() },
        objects: vec![
            object("floor", Mesh::Box { size: [30.0, 0.1, 30.0], radius: 0.0 }, [0.0, -1.0, 0.0], [0.0, 0.0, 0.0, 1.0]),
            object("box", Mesh::Box { size: [1.5; 3], radius: 0.1 }, [0.0; 3], [0.0, half.sin(), 0.0, half.cos()]),
        ],
        lights: lights.to_vec(),
        ..Scene::default()
    }
}
