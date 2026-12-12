//! The compositor itself, and how it renders a frame: every surface the
//! composition reaches made first, each after what it reads, then the
//! composition drawn into the target.

use std::collections::HashMap;
use std::sync::Arc;

use sigil_core::{Error, Result};

use crate::{FORMAT, Frame, Gpu, Layer, Node, Shader, Surface};

mod evaluate;
mod pipeline;
mod pool;
mod retain;

use pipeline::{BINDING_RETENTION, Binding, Mode, Pipeline};
use pool::{Bucket, Target};
use retain::{Kept, Place, RETENTION, Retained, told};

/// A width and a height in pixels.
type Size = (u32, u32);

/// What a surface is made for: the pixels of whatever reads it, and how
/// many of them a unit is there.
#[derive(Clone, Copy, Debug, PartialEq)]
struct Room {
    size: Size,
    scale: f64,
}

/// Which readers the texture a surface was made in serves.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Fits {
    /// Every one: the surface has a size of its own in pixels.
    Any,
    /// Those that read it at this many pixels a unit: a composition, or a
    /// drawing, has a size in units, and is made as fine as its reader.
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

/// Renders frames on one device.
///
/// A compositor keeps what is costly to make between frames: the pipeline
/// of every shader it has run, the bindings of values and textures recent
/// frames ran them with, the textures surfaces are made in and nodes
/// evaluate into, the texture of every surface that can tell it has not
/// changed, and, for each composition that reads the frame before it,
/// that frame.
#[derive(Debug)]
pub struct Compositor {
    gpu: Gpu,
    output: wgpu::TextureFormat,
    sampler: wgpu::Sampler,
    /// Pipelines by a number for what each was made for.
    pipelines: HashMap<u64, Vec<Arc<Pipeline>>>,
    /// The bindings of passes, by a number for their pipeline, values and
    /// textures, each let go after the render that follows its last use.
    bindings: HashMap<u64, Vec<Binding>>,
    /// How many frames have been rendered.
    renders: u64,
    /// Textures by size. A size is let go once no render has used it for
    /// as many renders as a surface's texture is kept.
    pool: HashMap<Size, Bucket>,
    /// The finished composition before this one, by where it was made.
    previous: HashMap<Place, Kept>,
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
            pipelines: HashMap::new(),
            bindings: HashMap::new(),
            renders: 0,
            pool: HashMap::new(),
            previous: HashMap::new(),
            retained: HashMap::new(),
        }
    }

    /// Forgets a run of frames: what its compositions kept for the frame
    /// after.
    pub fn forget(&mut self, run: u64) {
        self.previous.retain(|(of, _, _), _| *of != run);
        self.retained.retain(|(of, _, _), _| *of != run);
    }

    /// How many textures of surfaces it keeps for the frames after: each
    /// is kept while what it was made from stands, and let go eight
    /// renders after the last that read it.
    pub fn retained(&self) -> usize {
        self.retained.len()
    }

    /// Compiles a shader pass without drawing, so a pass that the device
    /// would refuse is refused where it is written.
    pub fn check(&mut self, shader: &Shader) -> Result<()> {
        self.pipeline(&shader.wgsl, shader.inputs.len(), &shader.uniforms, Mode::Replace, FORMAT)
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
        self.pool.retain(|_, bucket| renders - bucket.used <= RETENTION);
        // Each size's textures are handed out in one order every frame, so
        // a frame like the one before draws into the same textures and
        // its passes find the bindings that frame made.
        for bucket in self.pool.values_mut() {
            bucket.settle();
        }
        self.bindings.retain(|_, alike| {
            alike.retain(|binding| renders - binding.used <= BINDING_RETENTION);
            !alike.is_empty()
        });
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
                let extent = if own.is_none() { drawing.extent() } else { None };
                let no_pixels = || Error::new(format!("the surface named '{name}' is a drawing with no pixels"));
                let size = match (own, extent) {
                    (Some(size), _) => size,
                    (None, Some((width, height))) => {
                        let pixels = |units: f64| (units * reader.scale).ceil();
                        let (across, down) = (pixels(width), pixels(height));
                        let possible = |pixels: f64| (1.0..=f64::from(u32::MAX)).contains(&pixels);
                        if !(possible(across) && possible(down)) {
                            return Err(no_pixels());
                        }
                        (across as u32, down as u32)
                    }
                    (None, None) => reader.size,
                };
                let room = Room {
                    size,
                    scale: reader.scale,
                };
                if room.size.0 == 0 || room.size.1 == 0 {
                    return Err(no_pixels());
                }
                // What the drawing reads is made for the room the drawing
                // itself is drawn in.
                let reads = drawing.reads();
                let (read, versions) = self.surfaces(&reads, room, frame, made, encoder)?;
                let version = drawing.version().and_then(|own| told(own, room, &reads, &versions));
                let fits = match (own, extent) {
                    (Some(_), _) => Fits::Any,
                    (None, Some(_)) => Fits::Scale(reader.scale),
                    (None, None) => Fits::Room(room),
                };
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
}

/// A compositor on the machine's own device, and frames of nothing but a
/// node rendered through it, for the tests of what a compositor keeps.
#[cfg(test)]
mod testing {
    use std::collections::HashMap;

    use super::{Compositor, Size};
    use crate::{FORMAT, Frame, Gpu, Node};

    /// A compositor, or `None` where `SIGIL_NO_GPU` says to skip.
    pub(super) fn compositor() -> Option<Compositor> {
        if std::env::var_os("SIGIL_NO_GPU").is_some() {
            eprintln!("skipped: SIGIL_NO_GPU is set");
            return None;
        }
        let gpu = Gpu::headless().expect("a graphics adapter, or SIGIL_NO_GPU set to skip");
        Some(Compositor::new(&gpu, FORMAT))
    }

    /// Renders `node` as a frame of `size` at `time`, and submits it.
    pub(super) fn render(compositor: &mut Compositor, node: &Node, size: Size, time: f32) {
        let gpu = compositor.gpu.clone();
        let target = gpu.texture(size.0, size.1, "test target").unwrap();
        let view = target.create_view(&wgpu::TextureViewDescriptor::default());
        let mut encoder = gpu.device.create_command_encoder(&wgpu::CommandEncoderDescriptor::default());
        let mut frame = Frame {
            width: size.0,
            height: size.1,
            scale: 1.0,
            time,
            run: 0,
            surfaces: HashMap::new(),
        };
        compositor.render(node, &mut frame, &view, &mut encoder).unwrap();
        gpu.queue.submit([encoder.finish()]);
    }
}
