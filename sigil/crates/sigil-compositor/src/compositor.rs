use std::collections::HashMap;
use std::sync::Arc;

use kurbo::Affine;
use sigil_core::{Color, Error, Result};

use crate::shader::{assemble, pack};
use crate::{Blend, FORMAT, Frame, Gpu, Layer, Node, Shader, Surface, Uniform};

/// A width and a height in pixels.
type Size = (u32, u32);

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

/// A texture the compositor owns.
#[derive(Debug)]
struct Target {
    view: wgpu::TextureView,
    size: Size,
}

/// The textures of one size that nothing holds at the moment.
#[derive(Debug, Default)]
struct Bucket {
    free: Vec<Target>,
    /// The render that last took a texture of this size or gave one back.
    used: u64,
}

/// A finished composition kept for the next frame of its run to read.
#[derive(Debug)]
struct Kept {
    target: Target,
    /// The render that kept it.
    kept: u64,
}

/// What one composition is evaluated in: its size, the clock, the texture
/// of every source it names, and whose history it reads.
struct Scope<'a> {
    size: Size,
    time: f32,
    sources: &'a HashMap<String, wgpu::TextureView>,
    history: &'a (u64, String),
}

/// What a render has made of its frame's surfaces so far.
#[derive(Default)]
struct Made {
    /// The texture of each surface made, by name. A drawing has one for
    /// each size it was read at; anything else has one, at no reader's size.
    views: HashMap<String, Vec<(Option<Size>, wgpu::TextureView)>>,
    /// The pooled textures behind them, given back once the frame is
    /// recorded, since any later reader may still name them.
    held: Vec<Target>,
    /// The surfaces being made, outermost first.
    open: Vec<String>,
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

/// Renders frames on one device.
///
/// A compositor keeps what is costly to make between frames: the pipeline
/// of every shader it has run, the textures surfaces are made in and nodes
/// evaluate into, and, for each composition that reads the frame before
/// it, that frame.
#[derive(Debug)]
pub struct Compositor {
    gpu: Gpu,
    output: wgpu::TextureFormat,
    sampler: wgpu::Sampler,
    passes: HashMap<PassKey, Arc<Pass>>,
    /// How many frames have been rendered.
    renders: u64,
    /// Textures by size. A size the last frame did not use is let go.
    pool: HashMap<Size, Bucket>,
    /// The finished composition before this one, by run and by the name of
    /// the surface the composition makes; the frame's own has no name.
    previous: HashMap<(u64, String), Kept>,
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
            renders: 0,
            pool: HashMap::new(),
            previous: HashMap::new(),
        }
    }

    /// Forgets a run of frames: what its compositions kept for the frame
    /// after.
    pub fn forget(&mut self, run: u64) {
        self.previous.retain(|(of, _), _| *of != run);
    }

    /// Compiles a shader pass without drawing, so a pass that the device
    /// would refuse is refused where it is written.
    pub fn check(&mut self, shader: &Shader) -> Result<()> {
        self.pass(&shader.wgsl, shader.inputs.len(), &shader.uniforms, Mode::Replace, FORMAT)
            .map(|_| ())
    }

    /// Records the commands that render `node` into `target`: every
    /// surface the composition reaches is made first, each after what it
    /// reads, and each once however many read it. The caller submits the
    /// encoder; nothing is drawn until then, and nothing is read back.
    ///
    /// A frame that cannot be rendered (a name it does not supply, a
    /// surface shown inside itself, a shader the device refuses) is an
    /// error and leaves `target` as it was.
    pub fn render(
        &mut self,
        node: &Node,
        frame: &mut Frame<'_>,
        target: &wgpu::TextureView,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        if frame.width == 0 || frame.height == 0 {
            return Err(Error::new("a frame with no pixels cannot be composed"));
        }
        self.renders += 1;
        let mut made = Made::default();
        let size = (frame.width, frame.height);
        let rendered = self.compose(node, size, "", self.output, target, frame, &mut made, encoder);
        for held in made.held {
            self.give_back(held);
        }
        // A composition of this run that the frame did not make has no
        // frame before it to offer the next time it is made.
        let (run, renders) = (frame.run, self.renders);
        self.previous
            .retain(|(of, _), kept| *of != run || kept.kept == renders);
        self.pool.retain(|_, bucket| bucket.used == renders);
        rendered
    }

    /// Records one composition into `target`: the frame's own, or the one
    /// that makes the surface called `name`.
    #[allow(clippy::too_many_arguments)]
    fn compose<'a>(
        &mut self,
        node: &Node,
        size: Size,
        name: &str,
        format: wgpu::TextureFormat,
        target: &wgpu::TextureView,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let sources = self.surfaces(&node.sources(), size, frame, made, encoder)?;
        let history = (frame.run, name.to_owned());
        let scope = Scope {
            size,
            time: frame.time,
            sources: &sources,
            history: &history,
        };
        let value = self.evaluate(node, &scope, encoder)?;
        let copy = Layer::new(Node::Previous);
        let mut drawn = self.blit(&copy, &value.view, target, Mode::Replace, format, &scope, encoder);
        let before = self.previous.remove(&history);
        if drawn.is_ok() && node.reads_previous() {
            let kept = match before {
                Some(before) if before.target.size == size => Ok(before.target),
                _ => self.take(size),
            };
            drawn = kept.and_then(|kept| {
                let copied =
                    self.blit(&copy, &value.view, &kept.view, Mode::Replace, FORMAT, &scope, encoder);
                let kept = Kept {
                    target: kept,
                    kept: self.renders,
                };
                self.previous.insert(history.clone(), kept);
                copied
            });
        }
        self.release(value);
        drawn
    }

    /// The texture of each surface named, every one made if this frame has
    /// not made it yet.
    fn surfaces<'a>(
        &mut self,
        names: &[String],
        reader: Size,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<HashMap<String, wgpu::TextureView>> {
        let mut views = HashMap::with_capacity(names.len());
        for name in names {
            if !views.contains_key(name) {
                let view = self.surface(name, reader, frame, made, encoder)?;
                views.insert(name.clone(), view);
            }
        }
        Ok(views)
    }

    /// The texture of one surface, for a reader of the size given.
    fn surface<'a>(
        &mut self,
        name: &str,
        reader: Size,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<wgpu::TextureView> {
        let ready = made.views.get(name).and_then(|sized| {
            sized
                .iter()
                .find(|(at, _)| at.is_none_or(|at| at == reader))
        });
        if let Some((_, view)) = ready {
            return Ok(view.clone());
        }
        // A surface is taken out of the frame while it is made, so one that
        // is read again before it is finished is found missing here.
        let Some(mut surface): Option<Surface<'a>> = frame.surfaces.remove(name) else {
            return Err(Error::new(if made.open.iter().any(|open| open == name) {
                format!(
                    "the surface named '{name}' is shown inside itself, through the surfaces it reads"
                )
            } else {
                format!(
                    "the composition reads a source named '{name}' and the frame supplies none by \
                     that name"
                )
            }));
        };
        made.open.push(name.to_owned());
        let outcome = self.make(name, &mut surface, reader, frame, made, encoder);
        made.open.pop();
        frame.surfaces.insert(name.to_owned(), surface);
        let (at, view) = outcome?;
        made.views
            .entry(name.to_owned())
            .or_default()
            .push((at, view.clone()));
        Ok(view)
    }

    /// Makes a surface: its texture, and the size it holds for when that is
    /// its reader's and another reader may differ.
    fn make<'a>(
        &mut self,
        name: &str,
        surface: &mut Surface<'a>,
        reader: Size,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<(Option<Size>, wgpu::TextureView)> {
        match surface {
            Surface::Texture(view) => Ok((None, view.clone())),
            Surface::Drawn(drawing) => {
                let read = self.surfaces(&drawing.reads(), reader, frame, made, encoder)?;
                let target = self.take(reader)?;
                let view = target.view.clone();
                made.held.push(target);
                drawing.draw(&view, &read, encoder)?;
                Ok((Some(reader), view))
            }
            Surface::Composed { node, width, height } => {
                let size = (*width, *height);
                if size.0 == 0 || size.1 == 0 {
                    return Err(Error::new(format!(
                        "the surface named '{name}' is a composition with no pixels"
                    )));
                }
                let target = self.take(size)?;
                let view = target.view.clone();
                made.held.push(target);
                self.compose(node, size, name, FORMAT, &view, frame, made, encoder)?;
                Ok((None, view))
            }
        }
    }

    fn evaluate(
        &mut self,
        node: &Node,
        scope: &Scope<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Value> {
        match node {
            Node::Source(name) => {
                let view = scope.sources.get(name).ok_or_else(|| {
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
                let target = self.take(scope.size)?;
                clear(encoder, &target.view, *color);
                Ok(owned(target))
            }
            Node::Stack(layers) => {
                // Every layer is evaluated before the first is drawn, so a
                // layer that cannot be evaluated leaves nothing half drawn.
                let mut values = Vec::with_capacity(layers.len());
                for layer in layers {
                    match self.evaluate(&layer.node, scope, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take(scope.size)?;
                clear(encoder, &target.view, Color::TRANSPARENT);
                for (layer, value) in layers.iter().zip(values) {
                    let drawn = self.blit(
                        layer,
                        &value.view,
                        &target.view,
                        Mode::Over(layer.blend),
                        FORMAT,
                        scope,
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
                    match self.evaluate(input, scope, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take(scope.size)?;
                let views: Vec<&wgpu::TextureView> = values.iter().map(|value| &value.view).collect();
                self.run(&pass, &target.view, scope, &pack(&shader.uniforms), &views, encoder);
                values.into_iter().for_each(|value| self.release(value));
                Ok(owned(target))
            }
            Node::Blur { input, sigma } => {
                let value = self.evaluate(input, scope, encoder)?;
                if *sigma <= 0.0 {
                    return Ok(value);
                }
                let across = self.blur(&value.view, [1.0, 0.0], *sigma, scope, encoder);
                self.release(value);
                let across = across?;
                let down = self.blur(&across.view, [0.0, 1.0], *sigma, scope, encoder);
                self.give_back(across);
                Ok(owned(down?))
            }
            Node::Previous => match self.previous.get(scope.history) {
                Some(before) if before.target.size == scope.size => Ok(Value {
                    view: before.target.view.clone(),
                    owned: None,
                }),
                _ => {
                    let target = self.take(scope.size)?;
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
        scope: &Scope<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Target> {
        let uniforms = [
            ("direction".to_owned(), Uniform::Vec2(direction)),
            ("sigma".to_owned(), Uniform::Float(sigma)),
        ];
        let pass = self.pass(BLUR, 1, &uniforms, Mode::Replace, FORMAT)?;
        let target = self.take(scope.size)?;
        self.run(&pass, &target.view, scope, &pack(&uniforms), &[input], encoder);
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
        scope: &Scope<'_>,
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
        self.run(&pass, target, scope, &pack(&uniforms), &[input], encoder);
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
        for value in [scope.size.0 as f32, scope.size.1 as f32, scope.time, 0.0] {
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

    /// A texture of a size, holding whatever it last held.
    fn take(&mut self, size: Size) -> Result<Target> {
        let bucket = self.pool.entry(size).or_default();
        bucket.used = self.renders;
        if let Some(target) = bucket.free.pop() {
            return Ok(target);
        }
        let texture = self.gpu.texture(size.0, size.1, "sigil compositor")?;
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        Ok(Target { view, size })
    }

    fn give_back(&mut self, target: Target) {
        let bucket = self.pool.entry(target.size).or_default();
        bucket.used = self.renders;
        bucket.free.push(target);
    }

    fn release(&mut self, value: Value) {
        if let Some(target) = value.owned {
            self.give_back(target);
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
