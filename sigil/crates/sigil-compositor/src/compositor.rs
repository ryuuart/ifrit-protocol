use std::collections::HashMap;
use std::sync::Arc;

use kurbo::Affine;
use sigil_core::{Color, Error, Result};

use crate::shader::{assemble, pack};
use crate::{Blend, FORMAT, Frame, Gpu, Layer, Node, Shader, Surface, Uniform};

/// A width and a height in pixels.
type Size = (u32, u32);

/// What a surface is made for: the pixels of whatever reads it, and how
/// many of them a unit is there.
#[derive(Clone, Copy, Debug, PartialEq)]
struct Room {
    size: Size,
    scale: f64,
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

/// How many renders a surface's texture is kept for after the last one
/// that read it, so that frames drawn in turn do not each lose the
/// other's.
const RETENTION: u64 = 8;

/// A surface's texture kept between frames, with what it was made from.
#[derive(Debug)]
struct Retained {
    version: u64,
    target: Target,
    /// The render that last read it.
    read: u64,
}

/// Which kept texture is which: the run of frames, the surface's name
/// (the frame's own composition has none), and, for a surface made for
/// whatever reads it, the room it was made in.
type Place = (u64, String, Option<(Size, u64)>);

/// Which readers the texture a surface was made in serves.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Fits {
    /// Every one: the surface has a size of its own in pixels.
    Any,
    /// Those that read it at this many pixels a unit: a composition has a
    /// size in units, and is made as fine as its reader.
    Scale(f64),
    /// Those drawn in this room: a drawing with no size of its own fills
    /// its reader's.
    Room(Room),
}

impl Fits {
    fn serves(self, reader: Room) -> bool {
        match self {
            Fits::Any => true,
            Fits::Scale(scale) => scale == reader.scale,
            Fits::Room(room) => room == reader,
        }
    }
}

/// What one composition is evaluated in: its size, the clock, the texture
/// of every source it names, and whose history it reads.
struct Scope<'a> {
    size: Size,
    /// The pixels a unit of what is being made.
    scale: f64,
    time: f32,
    sources: &'a HashMap<String, wgpu::TextureView>,
    history: &'a Place,
}

/// One texture a surface was made in.
struct Ready {
    fits: Fits,
    view: wgpu::TextureView,
    /// A number for what it was made from, when that could be told.
    version: Option<u64>,
}

/// What a render has made of its frame's surfaces so far.
#[derive(Default)]
struct Made {
    /// The texture of each surface made, by name: one for each kind of
    /// reader it was made for.
    views: HashMap<String, Vec<Ready>>,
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
/// evaluate into, the texture of every surface that can tell it has not
/// changed, and, for each composition that reads the frame before it,
/// that frame.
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
    /// The finished composition before this one, by where it was made.
    previous: HashMap<Place, Kept>,
    /// Whether each assembled pass reads the frame's time.
    clocked: HashMap<String, bool>,
    /// The textures of surfaces that could tell what they were made from,
    /// kept so that one that has not changed is not made again.
    retained: HashMap<Place, Retained>,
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
            clocked: HashMap::new(),
            retained: HashMap::new(),
        }
    }

    /// Forgets a run of frames: what its compositions kept for the frame
    /// after.
    pub fn forget(&mut self, run: u64) {
        self.previous.retain(|(of, _, _), _| *of != run);
        self.retained.retain(|(of, _, _), _| *of != run);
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
        let room = Room {
            size: (frame.width, frame.height),
            scale: frame.scale,
        };
        let own = (frame.run, String::new(), None);
        let rendered = self.compose(node, room, own, self.output, target, frame, &mut made, encoder);
        for held in made.held {
            self.give_back(held);
        }
        // A composition of this run that the frame did not make has no
        // frame before it to offer the next time it is made.
        let (run, renders) = (frame.run, self.renders);
        self.previous
            .retain(|(of, _, _), kept| *of != run || kept.kept == renders);
        self.retained.retain(|_, kept| renders - kept.read <= RETENTION);
        self.pool.retain(|_, bucket| bucket.used == renders);
        rendered
    }

    /// Records one composition into `target`: the frame's own, or the one
    /// that makes a surface. `history` is where it keeps itself for the
    /// frame after to read.
    #[allow(clippy::too_many_arguments)]
    fn compose<'a>(
        &mut self,
        node: &Node,
        room: Room,
        history: Place,
        format: wgpu::TextureFormat,
        target: &wgpu::TextureView,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let size = room.size;
        let (sources, _) = self.surfaces(&node.sources(), room, frame, made, encoder)?;
        let scope = Scope {
            size,
            scale: room.scale,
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
        reader: Room,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<(HashMap<String, wgpu::TextureView>, HashMap<String, u64>)> {
        let mut views = HashMap::with_capacity(names.len());
        let mut versions = HashMap::with_capacity(names.len());
        for name in names {
            if !views.contains_key(name) {
                let (view, version) = self.surface(name, reader, frame, made, encoder)?;
                views.insert(name.clone(), view);
                if let Some(version) = version {
                    versions.insert(name.clone(), version);
                }
            }
        }
        Ok((views, versions))
    }

    /// The texture of one surface, for the room it is read in.
    fn surface<'a>(
        &mut self,
        name: &str,
        reader: Room,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<(wgpu::TextureView, Option<u64>)> {
        let ready = made.views.get(name).and_then(|sized| {
            sized
                .iter()
                .find(|ready| ready.fits.serves(reader))
        });
        if let Some(ready) = ready {
            return Ok((ready.view.clone(), ready.version));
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
        let (fits, view, version) = outcome?;
        made.views.entry(name.to_owned()).or_default().push(Ready {
            fits,
            view: view.clone(),
            version,
        });
        Ok((view, version))
    }

    /// Makes a surface: its texture, which readers that texture serves,
    /// and a number for what it was made from when that can be told. A surface that can
    /// tell, and whose number is the one its kept texture was made from,
    /// is not made again.
    fn make<'a>(
        &mut self,
        name: &str,
        surface: &mut Surface<'a>,
        reader: Room,
        frame: &mut Frame<'a>,
        made: &mut Made,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<(Fits, wgpu::TextureView, Option<u64>)> {
        match surface {
            Surface::Texture { view, version } => Ok((Fits::Any, view.clone(), *version)),
            Surface::Drawn(drawing) => {
                let own = drawing.size();
                let room = Room {
                    size: own.unwrap_or(reader.size),
                    scale: reader.scale,
                };
                if room.size.0 == 0 || room.size.1 == 0 {
                    return Err(Error::new(format!("the surface named '{name}' is a drawing with no pixels")));
                }
                // What the drawing reads is made for the room the drawing
                // itself is drawn in.
                let reads = drawing.reads();
                let (read, versions) = self.surfaces(&reads, room, frame, made, encoder)?;
                let version = drawing.version().and_then(|own| told(own, room, &reads, &versions));
                let fits = if own.is_some() { Fits::Any } else { Fits::Room(room) };
                let at = own.is_none().then(|| (room.size, room.scale.to_bits()));
                let place = (frame.run, name.to_owned(), at);
                if let Some(view) = self.kept(&place, version, room.size) {
                    return Ok((fits, view, version));
                }
                let target = self.take(room.size)?;
                let view = target.view.clone();
                let drawn = drawing.draw(&mut crate::Pass {
                    target: &view,
                    width: room.size.0,
                    height: room.size.1,
                    scale: room.scale,
                    time: frame.time,
                    surfaces: &read,
                    versions: &versions,
                    gpu: &self.gpu,
                    encoder,
                });
                self.keep(place, version.filter(|_| drawn.is_ok()), target, made);
                drawn?;
                Ok((fits, view, version))
            }
            Surface::Composed {
                node,
                width,
                height,
                density,
            } => {
                let fits = Fits::Scale(reader.scale);
                let scale = reader.scale * *density;
                let pixels = |units: f64| (units * scale).ceil();
                let (across, down) = (pixels(*width), pixels(*height));
                if !(across >= 1.0 && down >= 1.0 && across <= f64::from(u32::MAX) && down <= f64::from(u32::MAX)) {
                    return Err(Error::new(format!(
                        "the surface named '{name}' is a composition with no pixels"
                    )));
                }
                let room = Room {
                    size: (across as u32, down as u32),
                    scale,
                };
                let sources = node.sources();
                let (_, versions) = self.surfaces(&sources, room, frame, made, encoder)?;
                let version = node
                    .version(frame.time, &mut |shader| self.reads_clock(shader))
                    .and_then(|own| told(own, room, &sources, &versions));
                let place = (frame.run, name.to_owned(), Some((room.size, room.scale.to_bits())));
                if let Some(view) = self.kept(&place, version, room.size) {
                    return Ok((fits, view, version));
                }
                let target = self.take(room.size)?;
                let view = target.view.clone();
                let composed = self.compose(node, room, place.clone(), FORMAT, &view, frame, made, encoder);
                self.keep(place, version.filter(|_| composed.is_ok()), target, made);
                composed?;
                Ok((fits, view, version))
            }
        }
    }

    /// Whether a shader's program reads the frame's time, asked of the
    /// device's own reading of it once for each program.
    fn reads_clock(&mut self, shader: &Shader) -> bool {
        let Ok(source) = assemble(&shader.wgsl, shader.inputs.len(), &shader.uniforms) else {
            return true;
        };
        if let Some(known) = self.clocked.get(&source) {
            return *known;
        }
        let reads = crate::shader::reads_clock(&source);
        self.clocked.insert(source, reads);
        reads
    }

    /// The texture kept at a place, when it was made from `version` at
    /// `size`. One that was made from anything else goes back to be drawn
    /// into again.
    fn kept(&mut self, place: &Place, version: Option<u64>, size: Size) -> Option<wgpu::TextureView> {
        let kept = self.retained.get_mut(place)?;
        if version == Some(kept.version) && kept.target.size == size {
            kept.read = self.renders;
            return Some(kept.target.view.clone());
        }
        let stale = self.retained.remove(place)?;
        self.give_back(stale.target);
        None
    }

    /// Settles where a texture just drawn into goes: kept at its place for
    /// the frames after when what it was made from can be told, and
    /// otherwise held until this frame is recorded.
    fn keep(&mut self, place: Place, version: Option<u64>, target: Target, made: &mut Made) {
        match version {
            Some(version) => {
                let kept = Retained {
                    version,
                    target,
                    read: self.renders,
                };
                if let Some(before) = self.retained.insert(place, kept) {
                    self.give_back(before.target);
                }
            }
            None => made.held.push(target),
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
                // A blur's reach is in units, and the pass counts pixels.
                let sigma = *sigma * scope.scale as f32;
                let across = self.blur(&value.view, [1.0, 0.0], sigma, scope, encoder);
                self.release(value);
                let across = across?;
                let down = self.blur(&across.view, [0.0, 1.0], sigma, scope, encoder);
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
            // A placement is in units and the pass walks pixels, so what
            // it moves by is carried into pixels.
            let [a, b, c, d, e, f] = layer.transform.as_coeffs();
            Affine::new([a, b, c, d, e * scope.scale, f * scope.scale]).inverse()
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

/// A number for a surface made from `own`, in a room, of the surfaces it
/// reads; `None` when one of those could not tell what it was made from.
fn told(own: u64, room: Room, reads: &[String], versions: &HashMap<String, u64>) -> Option<u64> {
    use std::hash::{Hash, Hasher};

    let mut hasher = std::collections::hash_map::DefaultHasher::new();
    (own, room.size, room.scale.to_bits()).hash(&mut hasher);
    for name in reads {
        (name, versions.get(name)?).hash(&mut hasher);
    }
    Some(hasher.finish())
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
