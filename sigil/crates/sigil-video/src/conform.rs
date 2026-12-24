use std::borrow::Cow;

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

/// Draws the frame corner to corner, sampling the picture between the
/// corners it was told.
const CONFORM: &str = "
    struct Difference {
        corner: vec2<f32>,
        across: vec2<f32>,
        down: vec2<f32>,
        straight: f32,
        padding: f32,
    }

    @group(0) @binding(0) var picture: texture_2d<f32>;
    @group(0) @binding(1) var between: sampler;
    @group(0) @binding(2) var<uniform> difference: Difference;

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
";

/// The pass that makes a frame of a decoded picture that is not one as it
/// is: turned, of pixels that are not square, wider than what is meant to
/// be seen of it, or with colour not yet multiplied by its alpha. Each
/// frame is a texture of its own.
#[derive(Debug)]
pub(crate) struct Conform {
    pipeline: wgpu::RenderPipeline,
    between: wgpu::Sampler,
}

impl Conform {
    pub(crate) fn new(device: &wgpu::Device) -> Self {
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
                entry_point: Some("conform"),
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
        Self { pipeline, between }
    }

    /// Draws `picture` as the frame it stands for and hands the work to
    /// the device.
    pub(crate) fn frame(
        &self,
        device: &wgpu::Device,
        queue: &wgpu::Queue,
        picture: &wgpu::Texture,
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
        let told = [
            corner[0],
            corner[1],
            right[0] - corner[0],
            right[1] - corner[1],
            below[0] - corner[0],
            below[1] - corner[1],
            f32::from(u8::from(difference.straight)),
            0.0,
        ];
        let uniform = device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("video frame"),
            size: size_of_val(&told) as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        queue.write_buffer(&uniform, 0, told.map(f32::to_ne_bytes).as_flattened());
        let bindings = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("video frame"),
            layout: &self.pipeline.get_bind_group_layout(0),
            entries: &[
                wgpu::BindGroupEntry {
                    binding: 0,
                    resource: wgpu::BindingResource::TextureView(&picture.create_view(&wgpu::TextureViewDescriptor::default())),
                },
                wgpu::BindGroupEntry {
                    binding: 1,
                    resource: wgpu::BindingResource::Sampler(&self.between),
                },
                wgpu::BindGroupEntry {
                    binding: 2,
                    resource: uniform.as_entire_binding(),
                },
            ],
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
