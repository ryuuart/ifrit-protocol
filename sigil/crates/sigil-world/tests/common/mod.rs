//! A device to render worlds on, small scenes for them, and what a frame shows.

// Each file of tests is a program of its own and uses a part of this.
#![allow(dead_code)]

use sigil_core::Color;
use sigil_world::{Camera, Material, Mesh, Object, Scene, Tonemap, World};

pub mod histories;

pub const SIZE: u32 = 64;

/// A graphics device opened here, as whoever shares one with a world
/// opens it: with all its adapter offers, short of what is experimental.
pub struct Opened {
    instance: wgpu::Instance,
    adapter: wgpu::Adapter,
    device: wgpu::Device,
    queue: wgpu::Queue,
}

impl Opened {
    pub fn new() -> Option<Self> {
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

    pub fn world(&self, width: u32, height: u32) -> sigil_core::Result<World> {
        World::on(
            self.instance.clone(),
            self.adapter.clone(),
            self.device.clone(),
            self.queue.clone(),
            width,
            height,
        )
    }

    /// How many buffers, textures and groups of them the device holds.
    pub fn holds(&self) -> [usize; 3] {
        let report = self.instance.generate_report().expect("a device of this machine tells what it holds");
        let held = report.hub_report();
        [&held.buffers, &held.textures, &held.bind_groups].map(|kind| kind.num_allocated)
    }

    /// A texture as a composition hands one over: encoded numbers, which
    /// can also be viewed as sRGB.
    pub fn texture(&self, width: u32, height: u32) -> wgpu::Texture {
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
    pub fn drawn(&self, width: u32, height: u32, rgba: &[u8]) -> wgpu::TextureView {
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
    pub fn read(&self, texture: &wgpu::Texture) -> Vec<u8> {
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
pub fn flat() -> Scene {
    Scene {
        camera: Camera {
            orthographic: Some(2.0),
            ..Camera::default()
        },
        tonemap: Tonemap::None,
        ..Scene::default()
    }
}

pub fn object(key: &str, mesh: Mesh, material: Material) -> Object {
    Object {
        key: key.to_owned(),
        mesh,
        material,
        translation: [0.0; 3],
        rotation: [0.0, 0.0, 0.0, 1.0],
        scale: [1.0; 3],
        instances: None,
        cast_shadow: true,
        receive_shadow: true,
    }
}

pub fn unlit(color: Color) -> Material {
    Material {
        color,
        unlit: true,
        ..Material::default()
    }
}

pub fn pixel(frame: &[u8], x: u32, y: u32) -> [u8; 4] {
    let at = ((y * SIZE + x) * 4) as usize;
    [frame[at], frame[at + 1], frame[at + 2], frame[at + 3]]
}

/// Where the middle of what is white in a frame is, in pixels.
pub fn middle(frame: &[u8]) -> [f32; 2] {
    let (mut sum, mut count) = ([0.0; 2], 0.0);
    for y in 0..SIZE {
        for x in 0..SIZE {
            if pixel(frame, x, y)[0] > 128 {
                sum = [sum[0] + x as f32 + 0.5, sum[1] + y as f32 + 0.5];
                count += 1.0;
            }
        }
    }
    sum.map(|part| part / count)
}

pub fn near(got: [u8; 4], want: [u8; 4]) -> bool {
    got.iter().zip(want).all(|(got, want)| got.abs_diff(want) <= 6)
}

/// The light that brings a white matte surface to white: what the frame
/// shows of a brightness is that brightness over this.
pub const WHITE: f32 = 998.0;

/// A pixel's red, green and blue as light.
pub fn light([red, green, blue, _]: [u8; 4]) -> [f32; 3] {
    [red, green, blue].map(|part| {
        let part = f32::from(part) / 255.0;
        if part <= 0.04045 { part / 12.92 } else { ((part + 0.055) / 1.055).powf(2.4) }
    })
}
