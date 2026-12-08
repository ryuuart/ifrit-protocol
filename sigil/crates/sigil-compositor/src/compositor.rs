use std::collections::HashMap;
use std::sync::Arc;

use kurbo::Affine;
use sigil_core::{Color, Error, Result};

use crate::shader::{assemble, pack};
use crate::{Blend, FORMAT, Gpu, Layer, Node, Shader, Uniform};

/// What one frame is rendered from, beside the composition itself.
#[derive(Debug)]
pub struct Frame<'a> {
    pub width: u32,
    pub height: u32,
    /// The caller's clock in seconds, as shader passes read it.
    pub time: f32,
    /// The textures the composition's [`Node::Source`]s name.
    pub sources: &'a HashMap<String, wgpu::TextureView>,
}

/// Draws a layer: reads `input0` through the inverse of the layer's
/// placement, fades it, and feathers the one pixel at its edge so a layer
/// that was moved or turned has no stair-stepped border. A layer laid edge
/// to edge reads every pixel at its centre and is copied exactly.
const BLIT: &str = "
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution;
    let origin = vec2<f32>(
        dot(params.across.xy, at) + params.across.z,
        dot(params.down.xy, at) + params.down.z,
    );
    let inside = min(origin, frame.resolution - origin) + vec2<f32>(0.5);
    let coverage = clamp(inside.x, 0.0, 1.0) * clamp(inside.y, 0.0, 1.0);
    return sample(input0, origin / frame.resolution) * (params.opacity * coverage);
}
";

/// One direction of a separable Gaussian. The kernel reaches three standard
/// deviations; beyond 64 taps a side the taps spread apart instead of
/// multiplying, and the sampler's filtering covers the gaps.
const BLUR: &str = "
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let sigma = max(params.sigma, 0.001);
    let reach = ceil(sigma * 3.0);
    let taps = min(reach, 64.0);
    let stride = reach / max(taps, 1.0);
    let step = params.direction / frame.resolution;
    var total = vec4<f32>(0.0);
    var weight = 0.0;
    for (var tap = -i32(taps); tap <= i32(taps); tap++) {
        let distance = f32(tap) * stride;
        let w = exp(-0.5 * distance * distance / (sigma * sigma));
        total += sample(input0, uv + step * distance) * w;
        weight += w;
    }
    return total / weight;
}
";

/// A frame-sized texture the compositor owns.
#[derive(Debug)]
struct Target {
    view: wgpu::TextureView,
}

/// What a node evaluated to: a view to read, and the pooled texture behind
/// it when the compositor made one for the purpose.
struct Value {
    view: wgpu::TextureView,
    owned: Option<Target>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
enum Mode {
    /// The pass's colour replaces what the target held.
    Replace,
    Over(Blend),
}

#[derive(Debug, PartialEq, Eq, Hash)]
struct PassKey {
    source: String,
    inputs: usize,
    mode: Mode,
    format: wgpu::TextureFormat,
}

#[derive(Debug)]
struct Pass {
    pipeline: wgpu::RenderPipeline,
    layout: wgpu::BindGroupLayout,
}

/// Renders compositions on one device.
///
/// A compositor keeps what is costly to make between frames: the pipeline
/// of every shader it has run, the frame-sized textures nodes evaluate
/// into, and the finished frame for a composition that reads the previous
/// one.
#[derive(Debug)]
pub struct Compositor {
    gpu: Gpu,
    output: wgpu::TextureFormat,
    sampler: wgpu::Sampler,
    passes: HashMap<PassKey, Arc<Pass>>,
    size: (u32, u32),
    pool: Vec<Target>,
    previous: Option<Target>,
}

impl Compositor {
    /// A compositor whose finished frames go to targets of `output` format.
    pub fn new(gpu: &Gpu, output: wgpu::TextureFormat) -> Self {
        let sampler = gpu.device.create_sampler(&wgpu::SamplerDescriptor {
            label: Some("sigil compositor"),
            mag_filter: wgpu::FilterMode::Linear,
            min_filter: wgpu::FilterMode::Linear,
            ..wgpu::SamplerDescriptor::default()
        });
        Self {
            gpu: gpu.clone(),
            output,
            sampler,
            passes: HashMap::new(),
            size: (0, 0),
            pool: Vec::new(),
            previous: None,
        }
    }

    /// Compiles a shader pass without drawing, so a pass that the device
    /// would refuse is refused where it is written.
    pub fn check(&mut self, shader: &Shader) -> Result<()> {
        self.pass(&shader.wgsl, shader.inputs.len(), &shader.uniforms, Mode::Replace, FORMAT)
            .map(|_| ())
    }

    /// Records the commands that render `node` into `target`. The caller
    /// submits the encoder; nothing is drawn until then.
    ///
    /// A composition that cannot be rendered (a source the frame does not
    /// supply, a shader the device refuses) is an error and leaves `target`
    /// as it was.
    pub fn render(
        &mut self,
        node: &Node,
        frame: &Frame<'_>,
        target: &wgpu::TextureView,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        if frame.width == 0 || frame.height == 0 {
            return Err(Error::new("a frame with no pixels cannot be composed"));
        }
        if self.size != (frame.width, frame.height) {
            self.size = (frame.width, frame.height);
            self.pool.clear();
            self.previous = None;
        }

        let value = self.evaluate(node, frame, encoder)?;
        let copy = Layer::new(Node::Previous);
        self.blit(&copy, &value.view, target, Mode::Replace, self.output, frame, encoder)?;
        if node.reads_previous() {
            let kept = match self.previous.take() {
                Some(kept) => kept,
                None => self.take()?,
            };
            self.blit(&copy, &value.view, &kept.view, Mode::Replace, FORMAT, frame, encoder)?;
            self.previous = Some(kept);
        } else {
            self.previous = None;
        }
        self.release(value);
        Ok(())
    }

    fn evaluate(
        &mut self,
        node: &Node,
        frame: &Frame<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Value> {
        match node {
            Node::Source(name) => {
                let view = frame.sources.get(name).ok_or_else(|| {
                    Error::new(format!(
                        "the composition reads a source named '{name}' and the frame supplies \
                         none by that name"
                    ))
                })?;
                Ok(Value {
                    view: view.clone(),
                    owned: None,
                })
            }
            Node::Solid(color) => {
                let target = self.take()?;
                clear(encoder, &target.view, *color);
                Ok(owned(target))
            }
            Node::Stack(layers) => {
                // Every layer is evaluated before the first is drawn, so a
                // layer that cannot be evaluated leaves nothing half drawn.
                let mut values = Vec::with_capacity(layers.len());
                for layer in layers {
                    match self.evaluate(&layer.node, frame, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take()?;
                clear(encoder, &target.view, Color::TRANSPARENT);
                for (layer, value) in layers.iter().zip(values) {
                    let drawn = self.blit(
                        layer,
                        &value.view,
                        &target.view,
                        Mode::Over(layer.blend),
                        FORMAT,
                        frame,
                        encoder,
                    );
                    self.release(value);
                    drawn?;
                }
                Ok(owned(target))
            }
            Node::Shader(shader) => {
                let pass = self.pass(
                    &shader.wgsl,
                    shader.inputs.len(),
                    &shader.uniforms,
                    Mode::Replace,
                    FORMAT,
                )?;
                let mut values = Vec::with_capacity(shader.inputs.len());
                for input in &shader.inputs {
                    match self.evaluate(input, frame, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take()?;
                let views: Vec<&wgpu::TextureView> = values.iter().map(|value| &value.view).collect();
                self.run(&pass, &target.view, frame, &pack(&shader.uniforms), &views, encoder);
                values.into_iter().for_each(|value| self.release(value));
                Ok(owned(target))
            }
            Node::Blur { input, sigma } => {
                let value = self.evaluate(input, frame, encoder)?;
                if *sigma <= 0.0 {
                    return Ok(value);
                }
                let across = self.blur(&value.view, [1.0, 0.0], *sigma, frame, encoder);
                self.release(value);
                let across = across?;
                let down = self.blur(&across.view, [0.0, 1.0], *sigma, frame, encoder);
                self.pool.push(across);
                Ok(owned(down?))
            }
            Node::Previous => match &self.previous {
                Some(previous) => Ok(Value {
                    view: previous.view.clone(),
                    owned: None,
                }),
                None => {
                    let target = self.take()?;
                    clear(encoder, &target.view, Color::TRANSPARENT);
                    Ok(owned(target))
                }
            },
        }
    }

    fn blur(
        &mut self,
        input: &wgpu::TextureView,
        direction: [f32; 2],
        sigma: f32,
        frame: &Frame<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Target> {
        let uniforms = [
            ("direction".to_owned(), Uniform::Vec2(direction)),
            ("sigma".to_owned(), Uniform::Float(sigma)),
        ];
        let pass = self.pass(BLUR, 1, &uniforms, Mode::Replace, FORMAT)?;
        let target = self.take()?;
        self.run(&pass, &target.view, frame, &pack(&uniforms), &[input], encoder);
        Ok(target)
    }

    #[allow(clippy::too_many_arguments)]
    fn blit(
        &mut self,
        layer: &Layer,
        input: &wgpu::TextureView,
        target: &wgpu::TextureView,
        mode: Mode,
        format: wgpu::TextureFormat,
        frame: &Frame<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        // The shader walks the target's pixels and asks where in the layer
        // each came from, which is the placement run backwards. A placement
        // that flattens the layer to nothing has no way back and draws
        // nothing.
        let placement = if layer.transform == Affine::IDENTITY {
            Affine::IDENTITY
        } else if layer.transform.determinant().abs() < 1e-12 {
            return Ok(());
        } else {
            layer.transform.inverse()
        };
        let [a, b, c, d, e, f] = placement.as_coeffs().map(|value| value as f32);
        let uniforms = [
            ("across".to_owned(), Uniform::Vec3([a, c, e])),
            ("down".to_owned(), Uniform::Vec3([b, d, f])),
            ("opacity".to_owned(), Uniform::Float(layer.opacity.clamp(0.0, 1.0))),
        ];
        let pass = self.pass(BLIT, 1, &uniforms, mode, format)?;
        self.run(&pass, target, frame, &pack(&uniforms), &[input], encoder);
        Ok(())
    }

    /// The pipeline for a shader body, made once and kept.
    fn pass(
        &mut self,
        body: &str,
        inputs: usize,
        uniforms: &[(String, Uniform)],
        mode: Mode,
        format: wgpu::TextureFormat,
    ) -> Result<Arc<Pass>> {
        let key = PassKey {
            source: assemble(body, inputs, uniforms)?,
            inputs,
            mode,
            format,
        };
        if let Some(pass) = self.passes.get(&key) {
            return Ok(pass.clone());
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

        let pass = Arc::new(Pass { pipeline, layout });
        self.passes.insert(key, pass.clone());
        Ok(pass)
    }

    /// Records one pass over the whole of `target`.
    fn run(
        &self,
        pass: &Pass,
        target: &wgpu::TextureView,
        frame: &Frame<'_>,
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
        for value in [frame.width as f32, frame.height as f32, frame.time, 0.0] {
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
            layout: &pass.layout,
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
        render.set_pipeline(&pass.pipeline);
        render.set_bind_group(0, &bindings, &[]);
        render.draw(0..3, 0..1);
    }

    fn take(&mut self) -> Result<Target> {
        if let Some(target) = self.pool.pop() {
            return Ok(target);
        }
        let texture = self.gpu.texture(self.size.0, self.size.1, "sigil compositor")?;
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        Ok(Target { view })
    }

    fn release(&mut self, value: Value) {
        if let Some(target) = value.owned {
            self.pool.push(target);
        }
    }
}

fn owned(target: Target) -> Value {
    Value {
        view: target.view.clone(),
        owned: Some(target),
    }
}

/// Fills `view` with one colour.
fn clear(encoder: &mut wgpu::CommandEncoder, view: &wgpu::TextureView, color: Color) {
    let alpha = f64::from(color.a);
    encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
        label: Some("sigil clear"),
        color_attachments: &[Some(wgpu::RenderPassColorAttachment {
            view,
            depth_slice: None,
            resolve_target: None,
            ops: wgpu::Operations {
                load: wgpu::LoadOp::Clear(wgpu::Color {
                    r: f64::from(color.r) * alpha,
                    g: f64::from(color.g) * alpha,
                    b: f64::from(color.b) * alpha,
                    a: alpha,
                }),
                store: wgpu::StoreOp::Store,
            },
        })],
        depth_stencil_attachment: None,
        timestamp_writes: None,
        occlusion_query_set: None,
        multiview_mask: None,
    });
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
