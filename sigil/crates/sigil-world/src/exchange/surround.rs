//! The pass that lays what is all round a point on the faces of a cube.

use super::{COLOUR, level, pass, pipeline};

/// Everything round a point on one sheet, laid on the six faces of a cube.
///
/// The faces lie as a cube map's do, whose z points the other way from a
/// scene's. The sheet's middle is what is seen looking along a scene's -z,
/// its right half what is to the right of that. What of it is see-through
/// gives as much less light.
const SURROUND: &str = "
@group(0) @binding(0) var panorama: texture_2d<f32>;
@group(0) @binding(1) var panorama_sampler: sampler;

const PI: f32 = 3.14159265358979;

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

@fragment
fn fragment(in: Face) -> @location(0) vec4<f32> {
    let at = in.at;
    // How many texels of the sheet the middle of a face passes over from
    // one of its own to the next says which level of the sheet to read.
    let texels = dpdx(at.x) / (2.0 * PI) * f32(textureDimensions(panorama).x);
    var way: vec3<f32>;
    switch in.face {
        case 0u: { way = vec3<f32>(1.0, -at.y, -at.x); }
        case 1u: { way = vec3<f32>(-1.0, -at.y, at.x); }
        case 2u: { way = vec3<f32>(at.x, 1.0, at.y); }
        case 3u: { way = vec3<f32>(at.x, -1.0, -at.y); }
        case 4u: { way = vec3<f32>(at.x, -at.y, 1.0); }
        default: { way = vec3<f32>(-at.x, -at.y, -1.0); }
    }
    way = normalize(way);
    let place = vec2<f32>(0.5 + atan2(way.x, way.z) / (2.0 * PI), acos(clamp(way.y, -1.0, 1.0)) / PI);
    let seen = textureSampleLevel(panorama, panorama_sampler, place, max(0.0, log2(texels)));
    return vec4<f32>(seen.rgb * seen.a, 1.0);
}
";

/// How many faces a cube has.
pub(crate) const FACES: u32 = 6;

/// The pass that lays a panorama on the faces of a cube.
#[derive(Debug)]
pub(super) struct Surround {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
    sampler: wgpu::Sampler,
}

impl Surround {
    pub(super) fn new(device: &wgpu::Device) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("sigil world surroundings"),
            source: wgpu::ShaderSource::Wgsl(SURROUND.into()),
        });
        let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("sigil world surroundings"),
            entries: &[
                wgpu::BindGroupLayoutEntry {
                    binding: 0,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Texture {
                        sample_type: wgpu::TextureSampleType::Float { filterable: true },
                        view_dimension: wgpu::TextureViewDimension::D2,
                        multisampled: false,
                    },
                    count: None,
                },
                wgpu::BindGroupLayoutEntry {
                    binding: 1,
                    visibility: wgpu::ShaderStages::FRAGMENT,
                    ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                    count: None,
                },
            ],
        });
        // The way round ends where it began, so a sheet is read across its
        // left and right edges as if they met.
        let sampler = device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("sigil world surroundings"),
            address_mode_u: wgpu::AddressMode::Repeat,
            address_mode_v: wgpu::AddressMode::ClampToEdge,
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            mipmap_filter: wgpu::MipmapFilterMode::Linear,
            ..wgpu::SamplerDescriptor::default()
        });
        let pipeline = pipeline(device, &module, &layout, COLOUR);
        Self {
            pipeline,
            layout,
            sampler,
        }
    }

    /// Records the largest level of each face of `cube`.
    pub(super) fn run(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        panorama: &wgpu::Texture,
        cube: &wgpu::Texture,
    ) {
        let bound = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("sigil world surroundings"),
            layout: &self.layout,
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: wgpu::BindingResource::TextureView(
                        &panorama.create_view(&wgpu::TextureViewDescriptor::default()),
                    ),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::Sampler(&self.sampler),
                },
            ],
        });
        for face in 0..FACES {
            let into = level(cube, face, 0, COLOUR);
            let mut pass = pass(encoder, &into);
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &bound, &[]);
            pass.draw(0..3, face..face + 1);
        }
    }
}
