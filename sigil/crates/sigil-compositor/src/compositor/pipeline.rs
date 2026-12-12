//! The device programs a compositor draws with: one pipeline for each
//! shader body, blend and format it has run, made once and kept, and the
//! recording of one pass of it over a target.

use std::sync::Arc;

use sigil_core::{Error, Result};

use super::{Compositor, Scope};
use crate::shader::assemble;
use crate::{Blend, Uniform};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub(super) enum Mode {
    /// The pass's colour replaces what the target held.
    Replace,
    Over(Blend),
}

#[derive(Debug, PartialEq, Eq, Hash)]
pub(super) struct PipelineKey {
    source: String,
    inputs: usize,
    mode: Mode,
    format: wgpu::TextureFormat,
}

#[derive(Debug)]
pub(super) struct Pipeline {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
}

impl Compositor {
    /// The pipeline for a shader body, made once and kept.
    pub(super) fn pipeline(
        &mut self,
        body: &str,
        inputs: usize,
        uniforms: &[(String, Uniform)],
        mode: Mode,
        format: wgpu::TextureFormat,
    ) -> Result<Arc<Pipeline>> {
        let key = PipelineKey {
            source: assemble(body, inputs, uniforms)?,
            inputs,
            mode,
            format,
        };
        if let Some(pipeline) = self.pipelines.get(&key) {
            return Ok(pipeline.clone());
        }

        let device = &self.gpu.device;
        let scope = device.push_error_scope(wgpu::ErrorFilter::Validation);
        let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("sigil pass"),
            source: wgpu::ShaderSource::Wgsl(key.source.as_str().into()),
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
            return Err(Error::new(format!("the device refused a shader pass: {problem}")));
        }

        let pipeline = Arc::new(Pipeline { pipeline, layout });
        self.pipelines.insert(key, pipeline.clone());
        Ok(pipeline)
    }

    /// Records one pass over the whole of `target`.
    pub(super) fn run(
        &self,
        pipeline: &Pipeline,
        target: &wgpu::TextureView,
        scope: &Scope<'_>,
        params: &[u8],
        inputs: &[&wgpu::TextureView],
        encoder: &mut wgpu::CommandEncoder,
    ) {
        let device = &self.gpu.device;
        let buffer = |label, bytes: &[u8]| {
            let buffer = device.create_buffer(&wgpu::BufferDescriptor {
                label: Some(label),
                size: bytes.len() as u64,
                usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
                mapped_at_creation: false,
            });
            self.gpu.queue.write_buffer(&buffer, 0, bytes);
            buffer
        };
        let mut frame_bytes = Vec::with_capacity(16);
        for value in [scope.size.0 as f32, scope.size.1 as f32, scope.time, scope.scale as f32] {
            frame_bytes.extend_from_slice(&value.to_le_bytes());
        }
        let frame_buffer = buffer("sigil frame", &frame_bytes);
        let params_buffer = buffer("sigil params", params);

        let mut entries = vec![
            wgpu::BindGroupEntry {
                binding: 0,
                resource: frame_buffer.as_entire_binding(),
            },
            wgpu::BindGroupEntry {
                binding: 1,
                resource: wgpu::BindingResource::Sampler(&self.sampler),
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
        let bindings = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("sigil pass"),
            layout: &pipeline.layout,
            entries: &entries,
        });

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
        render.set_bind_group(0, &bindings, &[]);
        render.draw(0..3, 0..1);
    }
}

/// The fixed-function blend for a mode, over premultiplied colour.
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
        Mode::Over(Blend::Normal) => wgpu::BlendState {
            color: over,
            alpha: over,
        },
        Mode::Over(Blend::Add) => wgpu::BlendState {
            color: component(BlendFactor::One, BlendFactor::One),
            alpha: over,
        },
        Mode::Over(Blend::Multiply) => wgpu::BlendState {
            color: component(BlendFactor::Dst, BlendFactor::OneMinusSrcAlpha),
            alpha: over,
        },
        Mode::Over(Blend::Screen) => wgpu::BlendState {
            color: component(BlendFactor::One, BlendFactor::OneMinusSrc),
            alpha: over,
        },
    }
}
