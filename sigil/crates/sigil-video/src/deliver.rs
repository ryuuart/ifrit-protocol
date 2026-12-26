//! What a coding is given of a frame that can be seen through: one rule,
//! kept by a pass on the device for textures and by the processor for
//! bytes.

use std::borrow::Cow;

/// The format frames are handed to an encoder in.
pub(crate) const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Bgra8Unorm;

/// What becomes of a frame's alpha.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Alpha {
    /// Kept, beside colour that is not multiplied by it.
    Straight,
    /// Kept, beside colour that is multiplied by it.
    Multiplied,
    /// Let go: the frame is seen over black.
    Flattened,
}

const DELIVER: &str = "
    override straight: bool;
    override flattened: bool;
    // How many pixels of the frame one of what is drawn covers, each way.
    override scale: f32;

    @group(0) @binding(0) var frame: texture_2d<f32>;

    @vertex
    fn corner(@builtin(vertex_index) index: u32) -> @builtin(position) vec4<f32> {
        // One triangle that covers the frame.
        let on = vec2<f32>(f32((index << 1u) & 2u), f32(index & 2u));
        return vec4<f32>(on.x * 2.0 - 1.0, 1.0 - on.y * 2.0, 0.0, 1.0);
    }

    // The mean of what a pixel covers of the frame, whose colour is
    // multiplied by its alpha, so that what cannot be seen adds none.
    fn mean(at: vec2<f32>) -> vec4<f32> {
        let start = (at - 0.5) * scale;
        let end = min(start + scale, vec2<f32>(textureDimensions(frame)));
        var sum = vec4<f32>();
        var whole = 0.0;
        for (var y = floor(start.y); y < end.y; y += 1.0) {
            for (var x = floor(start.x); x < end.x; x += 1.0) {
                let pixel = vec2<f32>(x, y);
                let part = min(pixel + 1.0, end) - max(pixel, start);
                sum += part.x * part.y * textureLoad(frame, vec2<i32>(pixel), 0);
                whole += part.x * part.y;
            }
        }
        return sum / whole;
    }

    @fragment
    fn deliver(@builtin(position) at: vec4<f32>) -> @location(0) vec4<f32> {
        var color: vec4<f32>;
        if scale == 1.0 {
            color = textureLoad(frame, vec2<i32>(at.xy), 0);
        } else {
            color = mean(at.xy);
        }
        if flattened {
            return vec4<f32>(color.rgb, 1.0);
        }
        if straight && color.a > 0.0 {
            return vec4<f32>(min(color.rgb / color.a, vec3<f32>(1.0)), color.a);
        }
        return color;
    }
";

/// The pass that draws a caller's frame, of colour multiplied by its alpha,
/// as an encoder takes it.
#[derive(Debug)]
pub(crate) struct Deliver {
    pub(crate) device: wgpu::Device,
    pipeline: wgpu::RenderPipeline,
}

impl Deliver {
    /// The pass for frames of which a pixel handed over covers `scale` each
    /// way.
    pub(crate) fn new(device: &wgpu::Device, alpha: Alpha, scale: f64) -> Self {
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("video written"),
            source: wgpu::ShaderSource::Wgsl(Cow::Borrowed(DELIVER)),
        });
        let flag = |said: bool| f64::from(u8::from(said));
        let constants = [
            ("straight", flag(alpha == Alpha::Straight)),
            ("flattened", flag(alpha == Alpha::Flattened)),
            ("scale", scale),
        ];
        let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("video written"),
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
                entry_point: Some("deliver"),
                compilation_options: wgpu::PipelineCompilationOptions {
                    constants: &constants,
                    ..wgpu::PipelineCompilationOptions::default()
                },
                targets: &[Some(FORMAT.into())],
            }),
            multiview_mask: None,
            cache: None,
        });
        Self {
            device: device.clone(),
            pipeline,
        }
    }

    /// Says how `frame` is drawn over the whole of `target`, from its top
    /// left corner on.
    pub(crate) fn draw(&self, frame: &wgpu::Texture, target: &wgpu::Texture, encoder: &mut wgpu::CommandEncoder) {
        let view = frame.create_view(&wgpu::TextureViewDescriptor::default());
        let bindings = self.device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("video written"),
            layout: &self.pipeline.get_bind_group_layout(0),
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: wgpu::BindingResource::TextureView(&view),
            }],
        });
        let target = target.create_view(&wgpu::TextureViewDescriptor::default());
        let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("video written"),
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
}

/// Lays pixels of red, green, blue and alpha, the colour not multiplied by
/// it, into rows of [`FORMAT`] that are `row` bytes from one to the next.
pub(crate) fn lay(rgba: &[u8], width: u32, alpha: Alpha, rows: &mut [u8], row: usize) {
    let wide = width as usize * 4;
    for (from, to) in rgba.chunks_exact(wide).zip(rows.chunks_mut(row)) {
        for (from, to) in from.as_chunks::<4>().0.iter().zip(to[..wide].as_chunks_mut::<4>().0) {
            let [red, green, blue, through] = *from;
            let part = |color: u8| match alpha {
                Alpha::Straight => color,
                _ => ((u32::from(color) * u32::from(through) + 127) / 255) as u8,
            };
            *to = [part(blue), part(green), part(red), if alpha == Alpha::Flattened { 255 } else { through }];
        }
    }
}
