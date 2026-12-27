//! What the benches of many scenes measure with: a device, and small scenes of
//! a few unlit sheets, each of which wears a drawing and is laid over what is
//! behind it, turning about a middle of their own.

// Each bench is a program of its own and uses a part of this.
#![allow(dead_code)]

use std::time::{Duration, Instant};

use sigil_core::Color;
use sigil_world::{Alpha, Ambient, Body, Camera, KeptScene, Material, Mesh, NodeId, Placing, Rotation, Setting, Texel, Thing, World};

/// How large the frame of one scene is, in pixels.
pub const WIDE: u32 = 400;
pub const HIGH: u32 = 360;
/// How many sheets are in one.
pub const SHEETS: usize = 3;
/// How large a sheet is, in the units of a scene, and its drawing, in pixels.
pub const SHEET: [u32; 2] = [220, 320];

/// How many frames are counted, and how many before those are left out, in
/// which the renderer readies itself.
const FRAMES: usize = 200;
const FIRST: usize = 20;

pub struct Opened {
    pub instance: wgpu::Instance,
    pub adapter: wgpu::Adapter,
    pub device: wgpu::Device,
    pub queue: wgpu::Queue,
}

impl Opened {
    /// A graphics device with all its adapter offers, or none where there is no adapter.
    pub fn new() -> Option<Self> {
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions::default())).ok()?;
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            required_features: adapter.features() - wgpu::Features::all_experimental_mask(),
            required_limits: adapter.limits(),
            ..wgpu::DeviceDescriptor::default()
        }))
        .expect("a device from the adapter");
        Some(Self { instance, adapter, device, queue })
    }

    pub fn world(&self, width: u32, height: u32) -> World {
        let (instance, adapter) = (self.instance.clone(), self.adapter.clone());
        World::on(instance, adapter, self.device.clone(), self.queue.clone(), width, height).expect("a world on the device")
    }

    /// A texture that a frame is drawn into.
    pub fn frame(&self, width: u32, height: u32) -> wgpu::Texture {
        self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("frame"),
            size: wgpu::Extent3d { width, height, depth_or_array_layers: 1 },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: wgpu::TextureFormat::Rgba8Unorm,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[wgpu::TextureFormat::Rgba8UnormSrgb],
        })
    }

    /// The bytes of a frame, top row first.
    pub fn read(&self, frame: &wgpu::Texture) -> Vec<u8> {
        let row = (4 * frame.width()) as usize;
        let padded = row.next_multiple_of(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT as usize);
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("frame"),
            size: u64::from(frame.height()) * padded as u64,
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
        let layout = wgpu::TexelCopyBufferLayout { offset: 0, bytes_per_row: Some(padded as u32), rows_per_image: None };
        encoder.copy_texture_to_buffer(frame.as_image_copy(), wgpu::TexelCopyBufferInfo { buffer: &buffer, layout }, frame.size());
        let _ = self.queue.submit([encoder.finish()]);
        buffer.slice(..).map_async(wgpu::MapMode::Read, |read| read.expect("a frame that can be read"));
        self.wait();
        let bytes = buffer.slice(..).get_mapped_range().expect("a frame that was read");
        bytes.chunks(padded).flat_map(|line| &line[..row]).copied().collect()
    }

    /// Waits until the device has done all it was given.
    pub fn wait(&self) {
        let _ = self.device.poll(wgpu::PollType::Wait { submission_index: None, timeout: None });
    }

    /// How long a frame takes over many, each asked for by its number: until it is
    /// handed to the device, until it is drawn, and until the one that was quickest is.
    pub fn taken(&self, mut frame: impl FnMut(usize)) -> [Duration; 3] {
        let (mut handed, mut drawn) = (Vec::new(), Vec::new());
        for number in 0..FIRST + FRAMES {
            let start = Instant::now();
            frame(number);
            let given = start.elapsed();
            self.wait();
            if number >= FIRST {
                handed.push(given);
                drawn.push(start.elapsed());
            }
        }
        handed.sort();
        drawn.sort();
        [handed[FRAMES / 2], drawn[FRAMES / 2], drawn[0]]
    }
}

/// A length of time as a cell of a table.
pub fn told(taken: Duration) -> String {
    format!("{:>12}", format!("{:.2} ms", taken.as_secs_f64() * 1e3))
}

/// The drawing a sheet of a scene wears, which no other does: bars in two
/// colours, with holes that what is behind is seen through.
pub fn drawing(scene: usize, sheet: usize) -> Vec<u8> {
    let [width, height] = SHEET;
    let shade = |step: usize| (40 + (scene * 37 + sheet * 71 + step * 53) % 200) as u8;
    let texel = |x: u32, y: u32| {
        let bar = (y / 12 + x / 40).is_multiple_of(2);
        let hole = (x % 44) < 14 && (y % 40) < 14;
        [shade(0), if bar { shade(1) } else { shade(2) }, shade(3), if hole { 0 } else { 255 }]
    };
    (0..height).flat_map(|y| (0..width).flat_map(move |x| texel(x, y))).collect()
}

/// The name of that drawing.
pub fn named(scene: usize, sheet: usize) -> String {
    format!("{scene}, {sheet}")
}

/// What such a sheet is made of.
pub fn worn(texture: String) -> Material {
    Material { texture: Some(texture), unlit: true, double_sided: true, alpha: Alpha::Blend, ..Material::default() }
}

/// An eye before the middle of so many scenes one above another.
pub fn eye(rows: usize) -> Camera {
    let (view, room) = (900.0, (HIGH as usize * rows) as f32);
    Camera { position: [0.0, 0.0, view], fov: 2.0 * (room / 2.0 / view).atan(), near: 1.0, far: 10.0 * view, ..Camera::default() }
}

pub fn setting() -> Setting {
    Setting { background: Color::TRANSPARENT, ambient: Ambient::default(), ..Setting::default() }
}

/// Where a sheet is in what holds those of a scene.
pub fn pushed(sheet: usize) -> [f32; 3] {
    [0.0, 0.0, 90.0 * (sheet as f32 - (SHEETS - 1) as f32 / 2.0)]
}

/// How the sheets of a scene are turned in a frame, about x and about y.
pub fn turned(scene: usize, frame: usize) -> [f32; 2] {
    [0.3, 0.05 * frame as f32 + scene as f32]
}

/// Scenes in rows of so many, all in one that is kept.
pub struct Shown {
    pub scene: KeptScene,
    groups: Vec<(usize, NodeId, [f32; 3])>,
}

impl Shown {
    pub fn new(scenes: std::ops::Range<usize>, columns: usize) -> Self {
        let mut scene = KeptScene::new();
        scene.set_setting(setting()).expect("a setting that can be shown");
        let rows = scenes.len().div_ceil(columns);
        let _ = scene.mount(None, vec![Thing::Camera(eye(rows))]).expect("a camera");
        let cell = |place: usize, of: usize| place as f32 - (of - 1) as f32 / 2.0;
        let groups = scenes.enumerate().map(|(at, number)| {
            let materials = (0..SHEETS).map(|sheet| worn(named(number, sheet))).collect();
            let materials = scene.add_materials(materials).expect("materials that can be drawn");
            let mesh = Mesh::Rectangle { width: SHEET[0] as f32, height: SHEET[1] as f32 };
            let sheets = materials.into_iter().map(|material| Thing::Body(Body { mesh: mesh.clone(), material, instances: None }));
            let nodes = scene.mount(None, vec![Thing::Group(sheets.collect())]).expect("sheets that can be shown");
            let places: Vec<_> = nodes[1..].iter().enumerate().map(|(sheet, node)| (*node, Placing { position: pushed(sheet), ..Placing::default() })).collect();
            let _ = scene.place(&places).expect("every sheet stands");
            let across = WIDE as f32 * cell(at % columns, columns);
            (number, nodes[0], [across, -(HIGH as f32) * cell(at / columns, rows), 0.0])
        });
        let groups = groups.collect();
        Self { scene, groups }
    }

    /// Gives a world the drawings its sheets wear.
    pub fn dress(&self, world: &mut World) {
        for (number, ..) in &self.groups {
            for sheet in 0..SHEETS {
                let [width, height] = SHEET;
                world.set_texture(&named(*number, sheet), width, height, drawing(*number, sheet), Texel::Color).expect("a drawing");
            }
        }
    }

    /// Turns every one of them to where it is in a frame.
    pub fn turn(&mut self, frame: usize) {
        let places = self.groups.iter().map(|(number, node, position)| {
            let [level, upright] = turned(*number, frame).map(f64::from);
            (*node, Placing { position: *position, rotation: Rotation::Turns([level, upright, 0.0]), ..Placing::default() })
        });
        let _ = self.scene.place(&places.collect::<Vec<_>>()).expect("every group stands");
    }
}
