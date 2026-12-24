//! What a frame costs of a kept scene of a thousand bodies: with nothing
//! written, with one of them moved and with all of them moved, with and
//! without the shadows of a sun.
//!
//! `cargo bench -p sigil-world` prints the middle of many frames, a row for
//! each. A number tells something only on a machine that does nothing else.

use std::time::Instant;

use sigil_core::Color;
use sigil_world::{
    Ambient, Body, Camera, KeptScene, Light, Material, Mesh, NodeId, Placing, Setting, Thing, World,
};

const BODIES: usize = 1000;
const FRAMES: usize = 200;
/// Frames left out of the count, in which the renderer readies itself.
const FIRST: usize = 20;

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
    println!("{:<34}{:>14}{:>14}", "one frame of 1000 bodies", "handed over", "drawn");
    for shadows in [false, true] {
        for moved in [0, 1, BODIES] {
            let world = World::on(instance.clone(), adapter.clone(), device.clone(), queue.clone(), 256, 256);
            let mut world = world.expect("a world on the device");
            let (mut scene, nodes) = scene(shadows);
            let texture = device.create_texture(&wgpu::TextureDescriptor {
                label: Some("frame"),
                size: wgpu::Extent3d { width: 256, height: 256, depth_or_array_layers: 1 },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: wgpu::TextureFormat::Rgba8Unorm,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
                view_formats: &[wgpu::TextureFormat::Rgba8UnormSrgb],
            });
            let target = texture.create_view(&wgpu::TextureViewDescriptor::default());
            let (mut handed, mut drawn) = (Vec::new(), Vec::new());
            for frame in 0..FRAMES + FIRST {
                let start = Instant::now();
                let places: Vec<_> =
                    nodes[..moved].iter().enumerate().map(|(index, node)| (*node, stands(index, frame))).collect();
                let _ = scene.place(&places).expect("every body stands");
                world.render_kept_into(&mut scene, &target).expect("a frame");
                handed.push(start.elapsed());
                let _ = device.poll(wgpu::PollType::Wait { submission_index: None, timeout: None });
                drawn.push(start.elapsed());
            }
            let middle = [handed, drawn].map(|mut taken| {
                let _ = taken.drain(..FIRST);
                taken.sort();
                taken[FRAMES / 2]
            });
            let row = format!("{moved} moved, {}", if shadows { "a sun's shadows" } else { "no shadows" });
            let [handed, drawn] = middle.map(|taken: std::time::Duration| format!("{:.3} ms", taken.as_secs_f64() * 1e3));
            println!("{row:<34}{handed:>14}{drawn:>14}");
        }
    }
}

/// Balls in a square, each of a material of its own.
fn scene(shadows: bool) -> (KeptScene, Vec<NodeId>) {
    let mut scene = KeptScene::new();
    scene
        .set_setting(Setting {
            camera: Camera { position: [0.0, 0.0, 60.0], ..Camera::default() },
            ambient: Ambient { brightness: 300.0, ..Ambient::default() },
            lights: vec![Light::Directional {
                direction: [-1.0, -2.0, -1.5],
                color: Color::WHITE,
                illuminance: 5_000.0,
                shadows,
            }],
            ..Setting::default()
        })
        .expect("a setting that can be shown");
    let bodies = (0..BODIES).map(|index| {
        let color = Color::rgb(index as f32 / BODIES as f32, 0.5, 0.5);
        let material = Material { color, ..Material::default() };
        Thing::Body(Box::new(Body { mesh: Mesh::Sphere { radius: 0.4 }, material, instances: None }))
    });
    let nodes = scene.mount(None, bodies.collect()).expect("bodies that can be shown");
    let places: Vec<_> = nodes.iter().enumerate().map(|(index, node)| (*node, stands(index, 0))).collect();
    let _ = scene.place(&places).expect("every body stands");
    (scene, nodes)
}

/// Where a body is in a frame.
fn stands(index: usize, frame: usize) -> Placing {
    let (column, row) = ((index % 40) as f32, (index / 40) as f32);
    let sway = (frame as f32 * 0.1 + index as f32).sin() * 0.3;
    Placing { position: [column - 19.5, row - 12.0, sway], ..Placing::default() }
}
