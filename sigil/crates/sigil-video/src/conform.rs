use std::borrow::Cow;

use crate::Error;

/// The format every frame is handed on in.
pub(crate) const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Bgra8Unorm;

/// How a decoded picture differs from the frame it stands for.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Difference {
    /// The size of the frame.
    pub(crate) width: u32,
    pub(crate) height: u32,
    /// Where on the picture the frame's top left, top right and bottom
    /// left corners are, in fractions of the picture's sides from its own
    /// top left.
    pub(crate) corners: [[f32; 2]; 3],
    /// Whether its colour has still to be multiplied by its alpha.
    pub(crate) straight: bool,
}

/// How the colour of a picture is worked out that lies in three planes of
/// one value a pixel each, as pictures are coded, and in a fourth of alpha
/// where it has one.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Planes {
    /// What red, green and blue take of the value in each plane, and last
    /// what is added.
    pub(crate) mixed: [[f32; 4]; 3],
    /// Where on the second and third planes a place on the first is, which
    /// may have more pixels: across and down, what it is multiplied by and
    /// then what is added.
    pub(crate) placed: [f32; 4],
    /// What sRGB's red, green and blue take of these, as light, where these
    /// are others.
    pub(crate) recolored: Option<[[f32; 3]; 3]>,
}

/// Whether textures of this size can be made, or the refusal of it.
pub(crate) fn fits(device: &wgpu::Device, (width, height): (u32, u32)) -> Result<(), Error> {
    let limit = device.limits().max_texture_dimension_2d;
    if width.max(height) <= limit {
        return Ok(());
    }
    Err(Error::Device {
        reason: format!("they are {width} by {height} pixels, and a texture is at most {limit} on a side"),
    })
}

/// Draws the frame corner to corner, sampling the picture between the
/// corners it was told. Which of the two last functions runs says whether
/// the picture is one texture or lies in planes.
const CONFORM: &str = "
    struct Difference {
        corner: vec2<f32>,
        across: vec2<f32>,
        down: vec2<f32>,
        straight: f32,
        seen_through: f32,
        red: vec4<f32>,
        green: vec4<f32>,
        blue: vec4<f32>,
        placed: vec4<f32>,
        // The last of the first says whether these are to be used.
        red_light: vec4<f32>,
        green_light: vec4<f32>,
        blue_light: vec4<f32>,
    }

    @group(0) @binding(0) var between: sampler;
    @group(0) @binding(1) var<uniform> difference: Difference;
    @group(0) @binding(2) var picture: texture_2d<f32>;
    @group(0) @binding(3) var second: texture_2d<f32>;
    @group(0) @binding(4) var third: texture_2d<f32>;
    @group(0) @binding(5) var alphas: texture_2d<f32>;

    struct Corner {
        @builtin(position) at: vec4<f32>,
        @location(0) picked: vec2<f32>,
    }

    @vertex
    fn corner(@builtin(vertex_index) index: u32) -> Corner {
        // One triangle that covers the frame.
        let on = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
        var made: Corner;
        made.at = vec4<f32>(on.x * 2.0 - 1.0, 1.0 - on.y * 2.0, 0.0, 1.0);
        made.picked = difference.corner + on.x * difference.across + on.y * difference.down;
        return made;
    }

    @fragment
    fn conform(on: Corner) -> @location(0) vec4<f32> {
        let color = textureSampleLevel(picture, between, on.picked, 0.0);
        return vec4<f32>(color.rgb * mix(1.0, color.a, difference.straight), color.a);
    }

    // Colours of other primaries: greys keep their value, and what sRGB has
    // not is brought to its edge. The power is the one the Mac takes the
    // curve of BT.709 for.
    fn recolored(mixed: vec3<f32>) -> vec3<f32> {
        let light = pow(mixed, vec3<f32>(1.961));
        return pow(saturate(vec3<f32>(
            dot(difference.red_light.rgb, light),
            dot(difference.green_light.rgb, light),
            dot(difference.blue_light.rgb, light),
        )), vec3<f32>(1.0 / 1.961));
    }

    @fragment
    fn conform_planes(on: Corner) -> @location(0) vec4<f32> {
        let placed = on.picked * difference.placed.xy + difference.placed.zw;
        let values = vec4<f32>(
            textureSampleLevel(picture, between, on.picked, 0.0).r,
            textureSampleLevel(second, between, placed, 0.0).r,
            textureSampleLevel(third, between, placed, 0.0).r,
            1.0,
        );
        var mixed = vec3<f32>(dot(difference.red, values), dot(difference.green, values), dot(difference.blue, values));
        mixed = saturate(mixed);
        if difference.red_light.a > 0.0 {
            mixed = recolored(mixed);
        }
        let alpha = mix(1.0, textureSampleLevel(alphas, between, on.picked, 0.0).r, difference.seen_through);
        return vec4<f32>(mixed * mix(1.0, alpha, difference.straight), alpha);
    }
";

/// The pass that makes a frame of a decoded picture that is not one as it
/// is: turned, of pixels that are not square, wider than what is meant to
/// be seen of it, with colour not yet multiplied by its alpha, or lying in
/// planes. Each frame is a texture of its own.
#[derive(Debug)]
pub(crate) struct Conform {
    pipeline: wgpu::RenderPipeline,
    between: wgpu::Sampler,
    planes: Option<Planes>,
}

impl Conform {
    /// The pass for pictures that lie in `planes`, or for those that are
    /// one texture.
    pub(crate) fn new(device: &wgpu::Device, planes: Option<Planes>) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("video frame"),
            source: wgpu::ShaderSource::Wgsl(Cow::Borrowed(CONFORM)),
        });
        let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("video frame"),
            layout: None,
            vertex: wgpu::VertexState {
                module: &module,
                entry_point: Some("corner"),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            primitive: wgpu::PrimitiveState::default(),
            depth_stencil: None,
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &module,
                entry_point: Some(if planes.is_some() { "conform_planes" } else { "conform" }),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(FORMAT.into())],
            }),
            multiview_mask: None,
            cache: None,
        });
        let between = device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("video frame"),
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            ..wgpu::SamplerDescriptor::default()
        });
        Self {
            pipeline,
            between,
            planes,
        }
    }

    /// Draws `picture`, one texture or its planes in their order, as the
    /// frame it stands for and hands the work to the device.
    pub(crate) fn frame(
        &self,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        picture: &[wgpu::Texture],
        difference: Difference,
    ) -> wgpu::Texture {
        let frame = device.create_texture(&wgpu::TextureDescriptor {
            label: Some("video frame"),
            size: wgpu::Extent3d {
                width: difference.width,
                height: difference.height,
                depth_or_array_layers: 1,
            },
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT
                | wgpu::TextureUsages::TEXTURE_BINDING
                | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[FORMAT.add_srgb_suffix()],
        });
        let [corner, right, below] = difference.corners;
        let Planes {
            mixed,
            placed,
            recolored,
        } = self.planes.unwrap_or(Planes {
            mixed: [[0.0; 4]; 3],
            placed: [0.0; 4],
            recolored: None,
        });
        let flag = |said: bool| f32::from(u8::from(said));
        let told = [
            corner,
            [right[0] - corner[0], right[1] - corner[1]],
            [below[0] - corner[0], below[1] - corner[1]],
            [flag(difference.straight), flag(picture.len() == 4)],
        ];
        let light = recolored.unwrap_or_default().map(|[red, green, blue]| [red, green, blue, flag(recolored.is_some())]);
        let told = [told.as_flattened(), mixed.as_flattened(), &placed, light.as_flattened()].concat();
        let told: Vec<u8> = told.into_iter().flat_map(f32::to_ne_bytes).collect();
        let uniform = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("video frame"),
            size: told.len() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        queue.write_buffer(&uniform, 0, &told);
        // A picture in planes that has none of alpha is asked for one all
        // the same, and what is found there is not looked at.
        let views: Vec<_> = match picture {
            [value, second, third] => vec![value, second, third, value],
            _ => picture.iter().collect(),
        };
        let views: Vec<_> =
            views.into_iter().map(|plane| plane.create_view(&wgpu::TextureViewDescriptor::default())).collect();
        let resources = [wgpu::BindingResource::Sampler(&self.between), uniform.as_entire_binding()]
            .into_iter()
            .chain(views.iter().map(wgpu::BindingResource::TextureView));
        let entries: Vec<_> =
            (0..).zip(resources).map(|(binding, resource)| wgpu::BindGroupEntry { binding, resource }).collect();
        let bindings = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("video frame"),
            layout: &self.pipeline.get_bind_group_layout(0),
            entries: &entries,
        });
        let target = frame.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder =
            device.create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("video frame") });
        {
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("video frame"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &target,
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
            });
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &bindings, &[]);
            pass.draw(0..3, 0..1);
        }
        queue.submit([encoder.finish()]);
        frame
    }
}
