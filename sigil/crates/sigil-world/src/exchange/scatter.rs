//! The pass that works out what a matte surface scatters of all that is
//! round it.
//!
//! The renderer's own, in `environment_filter.wesl`, looks along 1024 directions
//! for each way a surface can face. It takes them by chance, others for each,
//! and at the sharpest level of what surrounds the scene, so a small bright
//! part of that is found by a few more of them here than there, and a body has
//! blotches. Weighing everything on a small level once has none.

use super::{COLOUR, FACES, level, pass, pipeline};

/// How many texels wide a face of what surrounds a surface is where it is
/// read: everything on it is weighed for every way a surface faces.
const READ_SIDE: u32 = 16;

/// The format the light is written in, finer than colour is held in.
pub(crate) const LIGHT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba16Float;

/// For each way a surface can face, the mean of all that is round it, each
/// texel by how far the surface is turned to it and by how much of what is
/// round a point the texel fills.
const SCATTER: &str = "
@group(0) @binding(0) var around: texture_2d_array<f32>;

struct Face {
    @builtin(position) position: vec4<f32>,
    // From -1 at the left and the top of a face to 1 at its right and bottom.
    @location(0) at: vec2<f32>,
    @location(1) @interpolate(flat) face: u32,
}

@vertex
fn vertex(@builtin(vertex_index) index: u32, @builtin(instance_index) face: u32) -> Face {
    let corner = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u)) * 2.0 - 1.0;
    return Face(vec4<f32>(corner, 0.0, 1.0), vec2<f32>(corner.x, -corner.y), face);
}

fn toward(face: u32, at: vec2<f32>) -> vec3<f32> {
    switch face {
        case 0u: { return vec3<f32>(1.0, -at.y, -at.x); }
        case 1u: { return vec3<f32>(-1.0, -at.y, at.x); }
        case 2u: { return vec3<f32>(at.x, 1.0, at.y); }
        case 3u: { return vec3<f32>(at.x, -1.0, -at.y); }
        case 4u: { return vec3<f32>(at.x, -at.y, 1.0); }
        default: { return vec3<f32>(-at.x, -at.y, -1.0); }
    }
}

@fragment
fn fragment(in: Face) -> @location(0) vec4<f32> {
    let faces = normalize(toward(in.face, in.at));
    let side = textureDimensions(around).x;
    var light = vec3<f32>(0.0);
    var whole = 0.0;
    for (var face = 0u; face < 6u; face++) {
        for (var y = 0u; y < side; y++) {
            for (var x = 0u; x < side; x++) {
                let texel = vec2<u32>(x, y);
                let way = toward(face, (vec2<f32>(texel) + 0.5) / f32(side) * 2.0 - 1.0);
                let square = dot(way, way);
                // Over the length of the way once for how far the surface is
                // turned to it, and three times for how much a texel fills.
                let weight = max(dot(faces, way), 0.0) / (square * square);
                light += textureLoad(around, texel, face, 0).rgb * weight;
                whole += weight;
            }
        }
    }
    return vec4<f32>(light / whole, 1.0);
}
";

#[derive(Debug)]
pub(super) struct Scatter {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
}

impl Scatter {
    pub(super) fn new(device: &wgpu::Device) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("sigil world scattered light"),
            source: wgpu::ShaderSource::Wgsl(SCATTER.into()),
        });
        let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("sigil world scattered light"),
            entries: &[wgpu::BindGroupLayoutEntry {
                binding: 0,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Float { filterable: false },
                    view_dimension: wgpu::TextureViewDimension::D2Array,
                    multisampled: false,
                },
                count: None,
            }],
        });
        let pipeline = pipeline(device, &module, &layout, LIGHT);
        Self { pipeline, layout }
    }

    /// Records each face of `scattered`, a cube of light, from the smaller
    /// levels of `cube`, a cube of colour.
    pub(super) fn run(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        cube: &wgpu::Texture,
        scattered: &wgpu::Texture,
    ) {
        let read = cube.create_view(&wgpu::TextureViewDescriptor {
            format: Some(COLOUR),
            dimension: Some(wgpu::TextureViewDimension::D2Array),
            base_mip_level: (cube.width() / READ_SIDE).max(1).ilog2(),
            mip_level_count: Some(1),
            ..wgpu::TextureViewDescriptor::default()
        });
        let bound = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("sigil world scattered light"),
            layout: &self.layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(&read),
            }],
        });
        for face in 0..FACES {
            let mut pass = pass(encoder, &level(scattered, face, 0, LIGHT));
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &bound, &[]);
            pass.draw(0..3, face..face + 1);
        }
    }
}
