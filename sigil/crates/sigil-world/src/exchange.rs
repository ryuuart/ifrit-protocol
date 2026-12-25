//! Passes that carry a texture between what the renderer makes and what
//! the libraries sharing its device read, and that give a texture a
//! surface wears each smaller level of itself.

mod scatter;
mod surround;

use crate::Texel;
use scatter::Scatter;
use surround::Surround;

pub(crate) use scatter::LIGHT;
pub(crate) use surround::FACES;

/// What every pass here is built round: one texture read texel for texel,
/// and a target covered whole.
const FRAME: &str = "
@group(0) @binding(0) var texels: texture_2d<f32>;

@vertex
fn vertex(@builtin(vertex_index) index: u32) -> @builtin(position) vec4<f32> {
    let corner = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
    return vec4<f32>(corner * 2.0 - 1.0, 0.0, 1.0);
}

@fragment
fn fragment(@builtin(position) at: vec4<f32>) -> @location(0) vec4<f32> {
    return rewrite(vec2<i32>(at.xy));
}

fn encode(light: vec3<f32>) -> vec3<f32> {
    let low = light * 12.92;
    let high = 1.055 * pow(light, vec3<f32>(1.0 / 2.4)) - 0.055;
    return select(high, low, light <= vec3<f32>(0.0031308));
}
";

/// Light multiplied by its coverage, as the renderer leaves a frame with a
/// bloom over a see-through background, into encoded colour multiplied by its
/// coverage, as a composition reads a texture. Read through a view that decodes
/// and written through one that does not.
const COVERED_LIGHT_TO_COVERED_COLOUR: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    let lit = textureLoad(texels, at, 0);
    if lit.a <= 0.0 {
        return vec4<f32>(0.0);
    }
    return vec4<f32>(encode(lit.rgb / lit.a) * lit.a, lit.a);
}
";

/// The same from a frame twice as fine each way, each pixel the mean of the
/// four that stand in its place. The mean is of the encoded numbers, as an
/// edge is drawn everywhere else in a picture: taken in light, the edge of a
/// dark body before a bright ground is nearly all ground.
const FOUR_OF_COVERED_LIGHT_TO_COVERED_COLOUR: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    var covered = vec4<f32>(0.0);
    for (var which = 0; which < 4; which++) {
        let lit = textureLoad(texels, at * 2 + vec2<i32>(which & 1, which >> 1), 0);
        if lit.a > 0.0 {
            covered += vec4<f32>(encode(lit.rgb / lit.a) * lit.a, lit.a);
        }
    }
    return covered * 0.25;
}
";

/// Encoded colour multiplied by its coverage, as a composition leaves a
/// texture, into encoded colour and its coverage apart, as a material
/// reads one. Read and written as the encoded numbers.
const COVERED_COLOUR_TO_COLOUR: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    let covered = textureLoad(texels, at, 0);
    if covered.a <= 0.0 {
        return vec4<f32>(0.0);
    }
    return vec4<f32>(covered.rgb / covered.a, covered.a);
}
";

/// A texture as it is.
const AS_IT_IS: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    return textureLoad(texels, at, 0);
}
";

/// The mean of the four texels of a frame twice as fine each way that stand in
/// a pixel's place, where they are encoded already.
const FOUR_OF_COVERED_COLOUR: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    var covered = vec4<f32>(0.0);
    for (var which = 0; which < 4; which++) {
        covered += textureLoad(texels, at * 2 + vec2<i32>(which & 1, which >> 1), 0);
    }
    return covered * 0.25;
}
";

/// The four texels a texel of the next smaller level stands for, the last
/// row or column standing in again where the level above has an odd one.
const FOUR_ABOVE: &str = "
fn above(at: vec2<i32>, which: i32) -> vec4<f32> {
    let last = vec2<i32>(textureDimensions(texels)) - vec2<i32>(1);
    return textureLoad(texels, min(at * 2 + vec2<i32>(which & 1, which >> 1), last), 0);
}
";

/// A smaller level of colour: the mean of the four above in light, each
/// weighed by its coverage, so that a see-through edge keeps its colour.
/// Read and written through views that decode and encode.
const SMALLER_COLOUR: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    var light = vec3<f32>(0.0);
    var covered = 0.0;
    for (var which = 0; which < 4; which++) {
        let texel = above(at, which);
        light += texel.rgb * texel.a;
        covered += texel.a;
    }
    if covered <= 0.0 {
        return vec4<f32>(0.0);
    }
    return vec4<f32>(light / covered, covered * 0.25);
}
";

/// A smaller level of numbers: the mean of the four above.
const SMALLER_NUMBERS: &str = "
fn rewrite(at: vec2<i32>) -> vec4<f32> {
    return (above(at, 0) + above(at, 1) + above(at, 2) + above(at, 3)) * 0.25;
}
";

/// The format colour is held in: encoded, and decoded where it is sampled.
pub(crate) const COLOUR: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8UnormSrgb;

/// The format numbers are held in, and colour where its encoded numbers
/// are what is read or written.
pub(crate) const NUMBERS: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;

/// How many levels a texture of a size has, down to one texel.
pub(crate) fn levels(width: u32, height: u32) -> u32 {
    32 - width.max(height).max(1).leading_zeros()
}

/// The passes textures cross the world's edge by.
#[derive(Debug)]
pub(crate) struct Exchange {
    /// A frame with a bloom over a see-through background, on its way out.
    pub(crate) uncover: Rewrite,
    /// A frame twice as fine each way, on its way out.
    pub(crate) gather: Rewrite,
    /// The same of one with a bloom, which holds light.
    pub(crate) gather_light: Rewrite,
    straighten: Rewrite,
    copy: Rewrite,
    smaller_colour: Rewrite,
    smaller_numbers: Rewrite,
    surround: Surround,
    scatter: Scatter,
}

impl Exchange {
    pub(crate) fn new(device: &wgpu::Device) -> Self {
        let smaller = |body: &str, format| Rewrite::new(device, &format!("{FOUR_ABOVE}{body}"), format);
        Self {
            uncover: Rewrite::new(device, COVERED_LIGHT_TO_COVERED_COLOUR, NUMBERS),
            gather: Rewrite::new(device, FOUR_OF_COVERED_COLOUR, NUMBERS),
            gather_light: Rewrite::new(device, FOUR_OF_COVERED_LIGHT_TO_COVERED_COLOUR, NUMBERS),
            straighten: Rewrite::new(device, COVERED_COLOUR_TO_COLOUR, NUMBERS),
            copy: Rewrite::new(device, AS_IT_IS, NUMBERS),
            smaller_colour: smaller(SMALLER_COLOUR, COLOUR),
            smaller_numbers: smaller(SMALLER_NUMBERS, NUMBERS),
            surround: Surround::new(device),
            scatter: Scatter::new(device),
        }
    }

    /// Records the largest level of `into` from `from`, a texture of the
    /// same size holding what a composition leaves: for colour, encoded
    /// and multiplied by its coverage.
    pub(crate) fn fill(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        from: &wgpu::TextureView,
        into: &wgpu::Texture,
        texel: Texel,
    ) {
        let pass = match texel {
            Texel::Color => &self.straighten,
            Texel::Data => &self.copy,
        };
        pass.run(device, encoder, from, &level(into, 0, 0, NUMBERS));
    }

    /// Records every smaller level of `texture`, each from the one above.
    pub(crate) fn smaller_levels(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        texture: &wgpu::Texture,
        texel: Texel,
    ) {
        let (pass, format) = match texel {
            Texel::Color => (&self.smaller_colour, COLOUR),
            Texel::Data => (&self.smaller_numbers, NUMBERS),
        };
        for layer in 0..texture.depth_or_array_layers() {
            for below in 1..texture.mip_level_count() {
                let (above, below) = (level(texture, layer, below - 1, format), level(texture, layer, below, format));
                pass.run(device, encoder, &above, &below);
            }
        }
    }

    /// Records every level of `cube`, six faces of colour, from `panorama`,
    /// a texture of colour with its smaller levels made, and `scattered`,
    /// what a matte surface sends back of that for each way it can face.
    pub(crate) fn surround(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        panorama: &wgpu::Texture,
        cube: &wgpu::Texture,
        scattered: &wgpu::Texture,
    ) {
        self.surround.run(device, encoder, panorama, cube);
        self.smaller_levels(device, encoder, cube, Texel::Color);
        self.scatter.run(device, encoder, cube, scattered);
    }
}

/// One level of one layer of a texture, read or written as `format`.
fn level(texture: &wgpu::Texture, layer: u32, level: u32, format: wgpu::TextureFormat) -> wgpu::TextureView {
    texture.create_view(&wgpu::TextureViewDescriptor {
        format: Some(format),
        dimension: Some(wgpu::TextureViewDimension::D2),
        base_array_layer: layer,
        array_layer_count: Some(1),
        base_mip_level: level,
        mip_level_count: Some(1),
        ..wgpu::TextureViewDescriptor::default()
    })
}

/// One pass that rewrites a texture into a target.
#[derive(Debug)]
pub(crate) struct Rewrite {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
}

impl Rewrite {
    /// A pass whose `body` defines `fn rewrite(at: vec2<i32>) -> vec4<f32>`,
    /// the colour written at each pixel of a target of `format`.
    fn new(device: &wgpu::Device, body: &str, format: wgpu::TextureFormat) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("sigil world exchange"),
            source: wgpu::ShaderSource::Wgsl(format!("{FRAME}{body}").into()),
        });
        let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("sigil world exchange"),
            entries: &[wgpu::BindGroupLayoutEntry {
                binding: 0,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Float { filterable: false },
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            }],
        });
        let pipeline = pipeline(device, &module, &layout, format);
        Self { pipeline, layout }
    }

    /// Records the pass: every pixel of `into` from the texels of `from`.
    pub(crate) fn run(
        &self,
        device: &wgpu::Device,
        encoder: &mut wgpu::CommandEncoder,
        from: &wgpu::TextureView,
        into: &wgpu::TextureView,
    ) {
        let bound = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("sigil world exchange"),
            layout: &self.layout,
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(from),
            }],
        });
        let mut pass = pass(encoder, into);
        pass.set_pipeline(&self.pipeline);
        pass.set_bind_group(0, &bound, &[]);
        pass.draw(0..3, 0..1);
    }
}

/// A pipeline that covers a target of `format` whole with one triangle.
fn pipeline(
    device: &wgpu::Device,
    module: &wgpu::ShaderModule,
    layout: &wgpu::BindGroupLayout,
    format: wgpu::TextureFormat,
) -> wgpu::RenderPipeline {
    let pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
        label: Some("sigil world exchange"),
        bind_group_layouts: &[Some(layout)],
        immediate_size: 0,
    });
    device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
        label: Some("sigil world exchange"),
        layout: Some(&pipeline_layout),
        vertex: wgpu::VertexState {
            module,
            entry_point: Some("vertex"),
            compilation_options: wgpu::PipelineCompilationOptions::default(),
            buffers: &[],
        },
        primitive: wgpu::PrimitiveState::default(),
        depth_stencil: None,
        multisample: wgpu::MultisampleState::default(),
        fragment: Some(wgpu::FragmentState {
            module,
            entry_point: Some("fragment"),
            compilation_options: wgpu::PipelineCompilationOptions::default(),
            targets: &[Some(wgpu::ColorTargetState {
                format,
                blend: None,
                write_mask: wgpu::ColorWrites::ALL,
            })],
        }),
        multiview_mask: None,
        cache: None,
    })
}

/// Begins a pass that writes every pixel of `into`.
fn pass<'encoder>(encoder: &'encoder mut wgpu::CommandEncoder, into: &wgpu::TextureView) -> wgpu::RenderPass<'encoder> {
    encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
        label: Some("sigil world exchange"),
        color_attachments: &[Some(wgpu::RenderPassColorAttachment {
            view: into,
            depth_slice: None,
            resolve_target: None,
            ops: wgpu::Operations {
                load: wgpu::LoadOp::Clear(wgpu::Color::TRANSPARENT),
                store: wgpu::StoreOp::Store,
            },
        })],
        depth_stencil_attachment: None,
        timestamp_writes: None,
        occlusion_query_set: None,
        multiview_mask: None,
    })
}
