//! The device programs a compositor draws with: one pipeline for each
//! shader body, blend and format it has run, made once and kept; the
//! bindings of a pass, made once for each set of values and textures and
//! kept while frames use them; and the recording of one pass over a
//! target.

use std::hash::{Hash, Hasher};
use std::sync::Arc;

use sigil_core::{Error, Result};

use super::{Compositor, Scope};
use crate::shader::{Kind, assemble, meant, pack, reads_clock};
use crate::{Blend, Uniform};

/// How a pass's colour meets what its target holds. The colour of every
/// texture is premultiplied, and each mode is the one the W3C compositing
/// rules give it there.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub(super) enum Mode {
    /// The pass's colour replaces what the target held.
    Replace,
    /// Source over: the pass covers what is beneath in proportion to its
    /// alpha.
    Over,
    /// Porter-Duff lighter: colour and alpha are each summed.
    Lighter,
    /// Screen: one minus the product of what is not lit in either.
    Screen,
}

impl Mode {
    /// The mode that draws a layer of `blend` over what lies beneath by
    /// the device's own blend. `None` for a blend the device's blend
    /// cannot weigh by what lies beneath, which is drawn by a pass that
    /// reads it.
    pub(super) fn of(blend: Blend) -> Option<Mode> {
        match blend {
            Blend::Normal => Some(Mode::Over),
            Blend::Add => Some(Mode::Lighter),
            Blend::Screen => Some(Mode::Screen),
            Blend::Multiply => None,
        }
    }
}

#[derive(Debug)]
pub(super) struct Pipeline {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
    /// Whether the program reads the frame's time.
    pub(super) clocked: bool,
    /// What it was made for, which tells it from another whose signature
    /// hashes alike.
    body: String,
    inputs: usize,
    uniforms: Vec<(String, Kind)>,
    mode: Mode,
    format: wgpu::TextureFormat,
}

impl Pipeline {
    fn made_for<N: AsRef<str>>(
        &self,
        body: &str,
        inputs: usize,
        uniforms: &[(N, Uniform)],
        mode: Mode,
        format: wgpu::TextureFormat,
    ) -> bool {
        self.body == body
            && self.inputs == inputs
            && self.mode == mode
            && self.format == format
            && self.uniforms.len() == uniforms.len()
            && self
                .uniforms
                .iter()
                .zip(uniforms)
                .all(|((name, kind), (given, uniform))| name == given.as_ref() && *kind == Kind::of(uniform))
    }
}

/// How many passes are recorded before they are handed to the device.
//
// workaround: under Metal `wgpu` puts each pass, and what makes its textures
// ready, in a command buffer of its own, and takes having 4096 of them that
// were not handed over for the loss of the device. What draws the surfaces
// records passes of its own beside these.
const HANDED_OVER: usize = 200;

/// How many renders a pass's bindings are kept for after the last one
/// that used them: enough for two runs of frames drawn in turn to each
/// find their own, and no more, since a binding holds every texture it
/// reads, an image that is no longer shown among them.
pub(super) const BINDING_RETENTION: u64 = 1;

/// The bind group of a pass, with the uniform buffers it reads, kept for
/// a later pass of the same pipeline over the same values and textures.
/// What it holds is written once, when it is made.
#[derive(Debug)]
pub(super) struct Binding {
    pipeline: Arc<Pipeline>,
    /// The frame's values as the pass reads them, then its parameters.
    values: Vec<u8>,
    inputs: Vec<wgpu::TextureView>,
    group: wgpu::BindGroup,
    /// The render that last used it.
    pub(super) used: u64,
}

/// A number for a pipeline's signature, read from what it is asked with,
/// so that finding a pipeline made before assembles nothing.
fn signature<N: AsRef<str>>(
    body: &str,
    inputs: usize,
    uniforms: &[(N, Uniform)],
    mode: Mode,
    format: wgpu::TextureFormat,
) -> u64 {
    let mut hasher = std::collections::hash_map::DefaultHasher::new();
    (body, inputs, mode, format).hash(&mut hasher);
    for (name, uniform) in uniforms {
        (name.as_ref(), Kind::of(uniform)).hash(&mut hasher);
    }
    hasher.finish()
}

impl Compositor {
    /// The pipeline for a shader body, made once and kept.
    pub(super) fn pipeline<N: AsRef<str>>(
        &mut self,
        body: &str,
        inputs: usize,
        uniforms: &[(N, Uniform)],
        mode: Mode,
        format: wgpu::TextureFormat,
    ) -> Result<Arc<Pipeline>> {
        let signature = signature(body, inputs, uniforms, mode, format);
        let made = self.pipelines.get(&signature).and_then(|alike| {
            alike
                .iter()
                .find(|pipeline| pipeline.made_for(body, inputs, uniforms, mode, format))
        });
        if let Some(pipeline) = made {
            return Ok(pipeline.clone());
        }

        let source = assemble(body, inputs, uniforms)?;
        let device = &self.gpu.device;
        let (taken, room) = (pack(uniforms).len() as u64, device.limits().max_uniform_buffer_binding_size);
        if taken > room {
            return Err(Error::new(format!(
                "the uniforms of a shader come to {taken} bytes, and this device hands a program {room}: \
                 give a list as long as that as an input, an image with a pixel for each row, read by textureLoad"
            )));
        }
        let scope = device.push_error_scope(wgpu::ErrorFilter::Validation);
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("sigil pass"),
            source: wgpu::ShaderSource::Wgsl(source.as_str().into()),
        });
        let uniform = |binding| wgpu::BindGroupLayoutEntry {
            binding,
            visibility: wgpu::ShaderStages::FRAGMENT,
            ty: wgpu::BindingType::Buffer {
                ty: wgpu::BufferBindingType::Uniform,
                has_dynamic_offset: false,
                min_binding_size: None,
            },
            count: None,
        };
        let mut entries = vec![
            uniform(0),
            wgpu::BindGroupLayoutEntry {
                binding: 1,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Sampler(wgpu::SamplerBindingType::Filtering),
                count: None,
            },
            uniform(2),
        ];
        for index in 0..inputs {
            entries.push(wgpu::BindGroupLayoutEntry {
                binding: 3 + index as u32,
                visibility: wgpu::ShaderStages::FRAGMENT,
                ty: wgpu::BindingType::Texture {
                    sample_type: wgpu::TextureSampleType::Float { filterable: true },
                    view_dimension: wgpu::TextureViewDimension::D2,
                    multisampled: false,
                },
                count: None,
            });
        }
        let layout = device.create_bind_group_layout(&wgpu::BindGroupLayoutDescriptor {
            label: Some("sigil pass"),
            entries: &entries,
        });
        let pipeline_layout = device.create_pipeline_layout(&wgpu::PipelineLayoutDescriptor {
            label: Some("sigil pass"),
            bind_group_layouts: &[Some(&layout)],
            immediate_size: 0,
        });
        let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("sigil pass"),
            layout: Some(&pipeline_layout),
            vertex: wgpu::VertexState {
                module: &module,
                entry_point: Some("vertex"),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                buffers: &[],
            },
            primitive: wgpu::PrimitiveState::default(),
            depth_stencil: None,
            multisample: wgpu::MultisampleState::default(),
            fragment: Some(wgpu::FragmentState {
                module: &module,
                entry_point: Some("fragment"),
                compilation_options: wgpu::PipelineCompilationOptions::default(),
                targets: &[Some(wgpu::ColorTargetState {
                    format,
                    blend: Some(blend_state(mode)),
                    write_mask: wgpu::ColorWrites::ALL,
                })],
            }),
            multiview_mask: None,
            cache: None,
        });
        if let Some(problem) = pollster::block_on(scope.pop()) {
            let problem = problem.to_string();
            let meant = meant(body, uniforms, &problem).map_or(String::new(), |meant| format!("{meant}. "));
            return Err(Error::new(format!("{meant}the device refused a shader pass: {problem}")));
        }

        let pipeline = Arc::new(Pipeline {
            pipeline,
            layout,
            clocked: reads_clock(&source),
            body: body.to_owned(),
            inputs,
            uniforms: uniforms
                .iter()
                .map(|(name, uniform)| (name.as_ref().to_owned(), Kind::of(uniform)))
                .collect(),
            mode,
            format,
        });
        self.pipelines.entry(signature).or_default().push(pipeline.clone());
        Ok(pipeline)
    }

    /// Counts a pass that is recorded next, and hands the device what is
    /// recorded once it is many.
    pub(super) fn count_pass(&mut self, encoder: &mut wgpu::CommandEncoder) {
        self.recorded += 1;
        if self.recorded > HANDED_OVER {
            self.gpu.submit(encoder);
            self.recorded = 0;
        }
    }

    /// Records one pass over the whole of `target`.
    pub(super) fn run(
        &mut self,
        pipeline: &Arc<Pipeline>,
        target: &wgpu::TextureView,
        scope: &Scope<'_>,
        params: &[u8],
        inputs: &[&wgpu::TextureView],
        encoder: &mut wgpu::CommandEncoder,
    ) {
        self.count_pass(encoder);
        // A pass that does not read the clock is told no time, so that it
        // finds the binding of the frame before.
        let time = if pipeline.clocked { scope.time } else { 0.0 };
        let mut frame = [0_u8; 16];
        let values = [scope.size.0 as f32, scope.size.1 as f32, time, scope.scale as f32];
        for (bytes, value) in frame.as_chunks_mut::<4>().0.iter_mut().zip(values) {
            *bytes = value.to_le_bytes();
        }
        let mut hasher = std::collections::hash_map::DefaultHasher::new();
        (Arc::as_ptr(pipeline), frame, params, inputs).hash(&mut hasher);
        let alike = self.bindings.entry(hasher.finish()).or_default();
        let kept = alike.iter_mut().find(|binding| {
            Arc::ptr_eq(&binding.pipeline, pipeline)
                && binding.values[..16] == frame
                && binding.values[16..] == *params
                && binding.inputs.iter().eq(inputs.iter().copied())
        });
        let group = match kept {
            Some(binding) => {
                binding.used = self.renders;
                binding.group.clone()
            }
            None => {
                let binding = bind(&self.gpu, &self.sampler, pipeline, &frame, params, inputs, self.renders);
                let group = binding.group.clone();
                alike.push(binding);
                group
            }
        };

        let mut render = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("sigil pass"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: target,
                depth_slice: None,
                resolve_target: None,
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Load,
                    store: wgpu::StoreOp::Store,
                },
            })],
            depth_stencil_attachment: None,
            timestamp_writes: None,
            occlusion_query_set: None,
            multiview_mask: None,
        });
        render.set_pipeline(&pipeline.pipeline);
        render.set_bind_group(0, &group, &[]);
        render.draw(0..3, 0..1);
    }
}

/// Makes the bind group of a pass: a buffer of the frame's values and one
/// of its parameters, each written once, the sampler and its inputs.
fn bind(
    gpu: &crate::Gpu,
    sampler: &wgpu::Sampler,
    pipeline: &Arc<Pipeline>,
    frame: &[u8; 16],
    params: &[u8],
    inputs: &[&wgpu::TextureView],
    renders: u64,
) -> Binding {
    let buffer = |label, bytes: &[u8]| {
        let buffer = gpu.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some(label),
            size: bytes.len() as u64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        });
        gpu.queue.write_buffer(&buffer, 0, bytes);
        buffer
    };
    let frame_buffer = buffer("sigil frame", frame);
    let params_buffer = buffer("sigil params", params);
    let mut entries = vec![
        wgpu::BindGroupEntry {
            binding: 0,
            resource: frame_buffer.as_entire_binding(),
        },
        wgpu::BindGroupEntry {
            binding: 1,
            resource: wgpu::BindingResource::Sampler(sampler),
        },
        wgpu::BindGroupEntry {
            binding: 2,
            resource: params_buffer.as_entire_binding(),
        },
    ];
    for (index, view) in inputs.iter().enumerate() {
        entries.push(wgpu::BindGroupEntry {
            binding: 3 + index as u32,
            resource: wgpu::BindingResource::TextureView(view),
        });
    }
    let group = gpu.device.create_bind_group(&wgpu::BindGroupDescriptor {
        label: Some("sigil pass"),
        layout: &pipeline.layout,
        entries: &entries,
    });
    let mut values = frame.to_vec();
    values.extend_from_slice(params);
    Binding {
        pipeline: pipeline.clone(),
        values,
        inputs: inputs.iter().map(|view| (*view).clone()).collect(),
        group,
        used: renders,
    }
}

/// The device's fixed blend for a mode, over premultiplied colour.
fn blend_state(mode: Mode) -> wgpu::BlendState {
    use wgpu::{BlendComponent, BlendFactor, BlendOperation};
    let component = |src_factor, dst_factor| BlendComponent {
        src_factor,
        dst_factor,
        operation: BlendOperation::Add,
    };
    let over = component(BlendFactor::One, BlendFactor::OneMinusSrcAlpha);
    match mode {
        Mode::Replace => wgpu::BlendState::REPLACE,
        Mode::Over => wgpu::BlendState {
            color: over,
            alpha: over,
        },
        Mode::Lighter => {
            let summed = component(BlendFactor::One, BlendFactor::One);
            wgpu::BlendState {
                color: summed,
                alpha: summed,
            }
        }
        Mode::Screen => wgpu::BlendState {
            color: component(BlendFactor::One, BlendFactor::OneMinusSrc),
            alpha: over,
        },
    }
}

#[cfg(test)]
mod tests {
    use sigil_core::Color;

    use super::super::testing::{compositor, render};
    use crate::{Blend, Layer, Node, Shader, Uniform};

    #[test]
    fn a_frame_that_has_not_changed_makes_no_pipeline_and_no_binding() {
        let Some(mut compositor) = compositor() else { return };
        let tinted = Node::Shader(Shader {
            wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv) * params.gain; }".to_owned(),
            inputs: vec![Node::Solid(Color::rgb(0.2, 0.4, 0.6))],
            uniforms: vec![("gain".to_owned(), Uniform::Float(0.5))],
        });
        let node = Node::Stack(vec![
            Layer::new(Node::Solid(Color::rgb(1.0, 0.0, 0.0))),
            Layer::new(tinted.blurred(2.0)),
            Layer {
                blend: Blend::Multiply,
                opacity: 0.5,
                ..Layer::new(Node::Solid(Color::rgb(0.0, 1.0, 1.0)))
            },
        ]);
        let made = |compositor: &super::Compositor| {
            let pipelines = compositor.pipelines.values().map(Vec::len).sum::<usize>();
            let mut groups: Vec<_> = compositor
                .bindings
                .values()
                .flat_map(|alike| alike.iter().map(|binding| binding.group.clone()))
                .collect();
            groups.sort();
            (pipelines, groups)
        };
        // The first frame takes textures as they are made, and the second
        // in the order every frame after takes them; what the first made
        // is let go after the third.
        for _ in 0..3 {
            render(&mut compositor, &node, (8, 8), 0.0);
        }
        let first = made(&compositor);
        assert!(!first.1.is_empty());
        // Nothing in the node reads the clock, so a frame at another time
        // is the same frame.
        for time in 1..6 {
            render(&mut compositor, &node, (8, 8), time as f32);
        }
        assert_eq!(made(&compositor), first);
        // Frames of two sizes drawn in turn each find their own.
        for _ in 0..3 {
            render(&mut compositor, &node, (8, 8), 0.0);
            render(&mut compositor, &node, (16, 4), 0.0);
        }
        let alternating = made(&compositor);
        for _ in 0..3 {
            render(&mut compositor, &node, (8, 8), 0.0);
            render(&mut compositor, &node, (16, 4), 0.0);
        }
        assert_eq!(made(&compositor), alternating);
    }

    #[test]
    fn a_list_that_changes_its_length_every_frame_is_read_right_by_a_few_programs() {
        let Some(mut compositor) = compositor() else { return };
        let mut lengths: Vec<usize> = (0..70).collect();
        lengths.extend([255, 256, 257, 600, 700]);
        for &length in &lengths {
            // Red is how many there are, green the last of them, and blue a
            // number after them all.
            let node = Node::Shader(Shader {
                wgsl: "fn shade(uv: vec2<f32>) -> vec4<f32> {
                           let last = params.rows[max(params.rows_count, 1u) - 1u].x;
                           return vec4<f32>(f32(params.rows_count) / 1000.0, last / 1000.0, params.after, 1.0);
                       }"
                .to_owned(),
                inputs: vec![],
                uniforms: vec![
                    ("rows".to_owned(), Uniform::List((1..=length).map(|row| [row as f32, 0.0, 0.0, 0.0]).collect())),
                    ("after".to_owned(), Uniform::Float(0.2)),
                ],
            });
            let share = (length as f32 / 1000.0 * 255.0).round() as u8;
            let drawn = render(&mut compositor, &node, (1, 1), 0.0);
            assert_eq!(compositor.gpu.read(&drawn).unwrap(), [share, share, 51, 255], "{length} rows");
        }
        let programs = compositor.pipelines.values().flatten().filter(|pipeline| pipeline.body.contains("rows_count"));
        assert_eq!(programs.count(), 10, "room for 1, 3, 7, 15, 31, 63, 127, 255, 511 and 767");
    }
}
