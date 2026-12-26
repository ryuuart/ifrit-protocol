use std::collections::{HashMap, HashSet};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, OnceLock, PoisonError};

use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_compositor::{Blend, Compositor, Draw, FORMAT, Frame, Gpu, Layer, Pass, Shader, Surface, Uniform, Version};
use sigil_core::Part;
use sigil_picture::gpu::Rasteriser;

use crate::convert::{affine, color, failed, refused};
use crate::own_thread::free_returned;
use crate::part::part;
use crate::picture::{Image, Picture};
use crate::world::World;

/// How many frames an uploaded image is kept for after a frame last used
/// it, while some copy of the image is still held. An image no copy of
/// which is left is let go at the next frame, since nothing can show it
/// again.
const IMAGE_RETENTION: u64 = 120;

/// How many textures of each size the device keeps to draw finished frames
/// into. A frame is drawn into one nothing else holds, so this many frames
/// of a size can be held at once before a texture is made for the next.
const OUTPUTS: usize = 4;

/// How many frames a texture finished frames are drawn into is kept for
/// after a frame last used it, so that frames of two sizes rendered in
/// turn, a live frame and a still, each find theirs.
const OUTPUT_RETENTION: u64 = 8;

/// How textures combine into a frame: a comparable description.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Node {
    pub(crate) inner: sigil_compositor::Node,
}

#[pymethods]
impl Node {
    /// A texture the frame supplies under this name.
    #[staticmethod]
    fn source(name: &str) -> Self {
        Self::of(sigil_compositor::Node::source(name))
    }

    /// The whole frame in one colour.
    #[staticmethod]
    fn solid(value: &Bound<'_, PyAny>) -> PyResult<Self> {
        Ok(Self::of(sigil_compositor::Node::Solid(color(value)?)))
    }

    /// Layers drawn bottom to top; each is `(node, opacity, blend,
    /// transform)` with the blend one of normal, plus-lighter, multiply
    /// or screen and the transform six coefficients or `None`.
    #[staticmethod]
    fn stack(layers: Vec<(Node, f32, String, Option<[f64; 6]>)>) -> PyResult<Self> {
        let mut read = Vec::with_capacity(layers.len());
        for (node, opacity, blend, transform) in layers {
            let blend = match blend.as_str() {
                "normal" => Blend::Normal,
                "plus-lighter" => Blend::Add,
                "multiply" => Blend::Multiply,
                "screen" => Blend::Screen,
                other => {
                    return Err(PyValueError::new_err(format!(
                        "'{other}' is not a layer blend: use normal, plus-lighter, multiply or screen"
                    )));
                }
            };
            read.push(Layer {
                node: node.inner,
                opacity,
                blend,
                transform: affine(transform),
            });
        }
        Ok(Self::of(sigil_compositor::Node::Stack(read)))
    }

    /// A WGSL fragment pass over `inputs`. Each uniform is `(name, value)`
    /// with the value a number, two, three or four numbers, or a sequence
    /// of rows of one to four numbers.
    #[staticmethod]
    fn shader(wgsl: &str, inputs: Vec<Node>, uniforms: Vec<(String, Bound<'_, PyAny>)>) -> PyResult<Self> {
        let mut read = Vec::with_capacity(uniforms.len());
        for (name, value) in uniforms {
            let uniform = if let Ok(value) = value.extract::<f32>() {
                Uniform::Float(value)
            } else if let Ok(values) = value.extract::<[f32; 2]>() {
                Uniform::Vec2(values)
            } else if let Ok(values) = value.extract::<[f32; 3]>() {
                Uniform::Vec3(values)
            } else if let Ok(values) = value.extract::<[f32; 4]>() {
                Uniform::Vec4(values)
            } else if let Ok(rows) = value.extract::<Vec<Vec<f32>>>() {
                Uniform::list(&rows)
                    .map_err(|error| PyValueError::new_err(format!("the uniform '{name}': {}", error.message())))?
            } else {
                return Err(PyTypeError::new_err(format!(
                    "the uniform '{name}' is neither a number, nor two, three or four numbers, nor rows of them"
                )));
            };
            read.push((name, uniform));
        }
        Ok(Self::of(sigil_compositor::Node::Shader(Shader {
            wgsl: wgsl.to_owned(),
            inputs: inputs.into_iter().map(|node| node.inner).collect(),
            uniforms: read,
        })))
    }

    /// This node under a Gaussian blur of `std_deviation` units.
    fn blurred(&self, std_deviation: f32) -> Self {
        Self::of(self.inner.clone().blurred(std_deviation))
    }

    /// The finished frame before this one.
    #[staticmethod]
    fn previous() -> Self {
        Self::of(sigil_compositor::Node::Previous)
    }

    /// The names of the sources this node reads.
    fn sources(&self) -> Vec<String> {
        let mut names = self.inner.sources();
        names.sort();
        names
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        format!("{:?}", self.inner)
    }
}

impl Node {
    fn of(inner: sigil_compositor::Node) -> Self {
        Self { inner }
    }
}

/// A texture kept from frame to frame.
struct Slot {
    texture: wgpu::Texture,
    view: wgpu::TextureView,
}

/// A texture finished frames are drawn into, and the frame that last did.
struct Output {
    slot: Arc<Slot>,
    frame: u64,
}

/// An image uploaded as a frame's source.
struct Upload {
    view: wgpu::TextureView,
    /// The image, held without its pixels, to tell when it is gone.
    image: sigil_picture::WeakImage,
    /// The frame that last read it.
    frame: u64,
}

/// The numbers textures say what they hold by, each given out once.
static HOLDINGS: AtomicU64 = AtomicU64::new(1);

/// A picture that is a texture on the graphics device: a finished frame,
/// or one brought onto the device from outside.
///
/// A finished frame is what a host is handed: one that shows textures
/// takes it as it is, and one that wants pixels asks for them, which
/// reads the texture back once however many ask. The texture is that
/// frame's for as long as the frame is held; the device draws the next
/// frame into another.
///
/// A frame takes one as a source too, and reads it where it is.
#[pyclass(module = "sigil._native")]
pub(crate) struct Texture {
    gpu: Gpu,
    slot: Arc<Slot>,
    image: OnceLock<sigil_picture::Image>,
    /// A number no other texture's holding has had.
    holding: u64,
}

impl Texture {
    /// `texture` on the device `gpu` is, as it holds what it holds now.
    /// Once it is drawn on again it is another holding, wrapped again.
    pub(crate) fn holding(gpu: &Gpu, texture: wgpu::Texture) -> Self {
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
        Self::of(gpu, Arc::new(Slot { texture, view }))
    }

    fn of(gpu: &Gpu, slot: Arc<Slot>) -> Self {
        Self {
            gpu: gpu.clone(),
            slot,
            image: OnceLock::new(),
            holding: HOLDINGS.fetch_add(1, Ordering::Relaxed),
        }
    }

    /// The device the texture is on, and the texture.
    pub(crate) fn on_device(&self) -> (&Gpu, &wgpu::Texture) {
        (&self.gpu, &self.slot.texture)
    }
}

#[pymethods]
impl Texture {
    /// How many pixels across.
    #[getter]
    fn width(&self) -> u32 {
        self.slot.texture.width()
    }

    /// How many pixels down.
    #[getter]
    fn height(&self) -> u32 {
        self.slot.texture.height()
    }

    /// The texture's pixels, read back from the device the first time they
    /// are asked for.
    fn image(&self, py: Python<'_>) -> PyResult<Image> {
        if self.image.get().is_none() {
            let (gpu, texture) = (&self.gpu, &self.slot.texture);
            let rgba = py.detach(|| gpu.read(texture)).map_err(failed)?;
            let image = sigil_picture::Image::from_rgba8(self.width(), self.height(), rgba).map_err(failed)?;
            let _ = self.image.set(image);
        }
        let inner = self.image.get().expect("the pixels were read above").clone();
        Ok(Image { inner })
    }

    fn __repr__(&self) -> String {
        format!("Texture({}x{})", self.width(), self.height())
    }
}

/// A picture as the compositor asks for it: rasterised into whatever
/// texture it is given, at the pixels a unit of whatever reads it,
/// sampling the surfaces it shows.
struct Drawing<'a, 'py> {
    picture: PyRef<'py, Picture>,
    rasteriser: &'a Mutex<Rasteriser>,
    /// A number that changes when the picture under this name does.
    version: u64,
    /// Its size in units, when it has one of its own; without one it fills
    /// whatever reads it.
    extent: Option<(f64, f64)>,
}

/// The picture a frame last drew under a name, and the number it went by.
struct Seen {
    picture: Py<Picture>,
    /// How many times the picture had been changed when it was seen.
    edits: u64,
    version: u64,
    /// The frame that last drew it.
    frame: u64,
}

/// The number the picture drawn under `name`, in a run of frames, goes
/// by: the one it went by in the frame before when it is the same
/// drawing, and a new one when it is not. The picture seen before is read again only while nothing has
/// drawn on it since.
fn told(
    seen: &mut HashMap<(u64, String), Seen>,
    versions: &mut u64,
    name: (u64, String),
    picture: &Bound<'_, Picture>,
    frame: u64,
) -> u64 {
    let now = picture.borrow();
    let edits = now.inner.edits();
    if let Some(before) = seen.get_mut(&name) {
        let same = if before.picture.is(picture) {
            before.edits == edits
        } else {
            before
                .picture
                .bind(picture.py())
                .try_borrow()
                .is_ok_and(|kept| kept.inner.edits() == before.edits && kept.inner == now.inner)
        };
        if same {
            (before.picture, before.edits, before.frame) = (picture.clone().unbind(), edits, frame);
            return before.version;
        }
    }
    *versions += 1;
    let _ = seen.insert(
        name,
        Seen {
            picture: picture.clone().unbind(),
            edits,
            version: *versions,
            frame,
        },
    );
    *versions
}

/// The rasteriser, one drawing at a time. One whose drawing panicked clears
/// what it was given before the next, so it is used as it is.
fn painting(rasteriser: &Mutex<Rasteriser>) -> MutexGuard<'_, Rasteriser> {
    rasteriser.lock().unwrap_or_else(PoisonError::into_inner)
}

impl Draw for Drawing<'_, '_> {
    fn reads(&self) -> Vec<String> {
        self.picture.inner.surfaces()
    }

    fn reads_regions(&self, scale: f64) -> HashSet<String> {
        self.picture.inner.surfaces_on_whole_pixels(scale)
    }

    fn version(&self) -> Option<Version> {
        Some(Version::of("picture", self.version))
    }

    fn draws_parts(&self) -> bool {
        true
    }

    fn extent(&self) -> Option<(f64, f64)> {
        self.extent
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        let (target, scale, part, surfaces) = (pass.target, pass.scale, pass.part, pass.surfaces);
        let surface = |name: &str| {
            let region = surfaces.get(name)?;
            let corner = kurbo::Point::new(region.left.into(), region.top.into());
            let size = kurbo::Size::new(region.width.into(), region.height.into());
            Some((&region.view, kurbo::Rect::from_origin_size(corner, size)))
        };
        painting(self.rasteriser)
            .draw(&self.picture.inner, target, scale, part, None, &surface, pass.encoder())
    }
}

/// A world readied with a scene, as the compositor asks for it: rendered
/// at the world's own size, straight into the texture it is given.
struct Staging<'py> {
    world: PyRefMut<'py, World>,
    size: (u32, u32),
}

impl Draw for Staging<'_> {
    fn reads(&self) -> Vec<String> {
        self.world.reads()
    }

    fn size(&self) -> Option<(u32, u32)> {
        Some(self.size)
    }

    fn version(&self) -> Option<Version> {
        Some(Version::of("world", self.world.version()))
    }

    fn copies(&self) -> HashMap<String, u64> {
        self.world.copies()
    }

    fn draw(&mut self, pass: &mut Pass<'_>) -> sigil_core::Result<()> {
        // The world's renderer hands its own commands to the device, so
        // what the frame has recorded so far, the surfaces the world wears
        // among it, goes ahead of them.
        pass.submit();
        let versions: HashMap<String, u64> = self
            .world
            .reads()
            .into_iter()
            .filter_map(|name| pass.version(&name).map(|version| (name, version)))
            .collect();
        self.world.render_into(pass.target, pass.surfaces, &versions)
    }
}

/// The graphics device, with what draws on it: the rasteriser that turns
/// pictures into textures and the compositor that makes a frame of them.
#[pyclass(module = "sigil._native")]
pub(crate) struct Device {
    gpu: Gpu,
    rasteriser: Mutex<Rasteriser>,
    compositor: Compositor,
    /// Uploaded images by identity.
    uploads: HashMap<u64, Upload>,
    /// The picture each name was last drawn from, in each run of frames.
    seen: HashMap<(u64, String), Seen>,
    /// How many different pictures have been seen.
    versions: u64,
    /// The textures finished frames are drawn into. One a frame still
    /// holds is left alone.
    outputs: Vec<Output>,
    frame: u64,
}

impl Device {
    /// The device itself, for whatever else is started on it.
    pub(crate) fn gpu(&self) -> &Gpu {
        &self.gpu
    }
}

#[pymethods]
impl Device {
    /// Opens the machine's graphics device with no window.
    #[new]
    fn new() -> PyResult<Self> {
        let gpu = Gpu::headless().map_err(failed)?;
        Ok(Self {
            rasteriser: Mutex::new(Rasteriser::new(&gpu.device, &gpu.queue, FORMAT)),
            compositor: Compositor::new(&gpu, FORMAT),
            gpu,
            uploads: HashMap::new(),
            seen: HashMap::new(),
            versions: 0,
            outputs: Vec::new(),
            frame: 0,
        })
    }

    /// The adapter's name and the graphics API it is driven through.
    #[getter]
    fn adapter(&self) -> String {
        self.gpu.adapter().to_owned()
    }

    /// Compiles a shader pass without drawing; raises with the device's own
    /// words when it refuses the pass.
    fn check(&mut self, node: &Node) -> PyResult<()> {
        match &node.inner {
            sigil_compositor::Node::Shader(shader) => self.compositor.check(shader).map_err(refused),
            _ => Ok(()),
        }
    }

    /// Forgets a stream of frames: what its compositions kept for the
    /// frame after, and the pictures its names were last drawn from.
    fn forget(&mut self, stream: u64) {
        self.compositor.forget(stream);
        self.seen.retain(|(of, _), _| *of != stream);
    }

    /// How many textures the device keeps between frames, by what they
    /// hold: `images`, the images uploaded as a frame's sources;
    /// `images in pictures`, those the pictures it rasterised show;
    /// `frames`, the textures finished frames are drawn into; and
    /// `surfaces`, the surfaces kept for the frames after while what they
    /// were made from stands, several of them in one texture where they
    /// are small. What is kept is read here to be counted, not used.
    #[pyo3(name = "_kept")]
    fn kept(&self) -> HashMap<&'static str, usize> {
        HashMap::from([
            ("images", self.uploads.len()),
            ("images in pictures", painting(&self.rasteriser).images()),
            ("frames", self.outputs.len()),
            ("surfaces", self.compositor.retained()),
        ])
    }

    /// Renders one frame on the device and returns it as the texture it
    /// was drawn into. Nothing is read back until the frame's pixels are
    /// asked for. It returns once the device is done with the frame before,
    /// or at once where it is, so whoever renders frame after frame goes at
    /// the pace the device can keep; other threads run while it waits. A frame
    /// that is refused is waited for so too, before the refusal is raised.
    ///
    /// `sources` maps each name the frame reads to what it stands for: a
    /// `Picture`, rasterised into a texture the size of the composition
    /// that reads it, at that composition's pixels a unit; `(picture,
    /// width, height)`, a picture with a size of its own in units,
    /// rasterised at the pixels a unit of whatever reads it into a texture
    /// that size, its pixels rounded up; an `Image`,
    /// uploaded once; a `Texture` on this device, read where it is; a
    /// `World` readied with a scene, rendered at its own size into a
    /// texture of the frame's; or `(node, width, height)`, a
    /// composition made at that size in units, as fine as whatever reads
    /// it, which compositions, pictures and worlds alike read as a
    /// texture, with a fourth number where it is that many times finer
    /// than its reader. Everything is made on the device in the order it
    /// is read. The frame is `width` by `height` units, so
    /// `width * scale` pixels across, and a length in a composition is in
    /// units too.
    ///
    /// `stream` says which run of frames this one belongs to: a composition
    /// that reads the previous frame reads the last one rendered on the
    /// same stream.
    ///
    /// `region` is the left, the top, the width and the height in units of
    /// the part of the frame to render, or `None` for all of it. The texture
    /// is then as large as the part, and has the pixels the whole frame has
    /// there.
    #[pyo3(signature = (node, sources, width, height, scale=1.0, time=0.0, stream=0, region=None))]
    #[allow(clippy::too_many_arguments)]
    fn render(
        slf: &Bound<'_, Self>,
        node: &Node,
        sources: &Bound<'_, PyDict>,
        width: f64,
        height: f64,
        scale: f64,
        time: f32,
        stream: u64,
        region: Option<[f64; 4]>,
    ) -> PyResult<Texture> {
        // The device is let go of before the wait, for a thread that runs
        // meanwhile and asks it for something.
        let (gpu, drawn) = {
            let mut device = slf.try_borrow_mut()?;
            (device.gpu.clone(), device.draw(node, sources, width, height, scale, time, stream, region))
        };
        // A frame that is refused is ended too, since what was made of it before
        // the refusal was handed over and takes the device as long as in any other.
        let ended = slf.py().detach(|| gpu.end_frame());
        let frame = drawn?;
        ended.map_err(failed)?;
        Ok(frame)
    }
}

impl Device {
    /// Hands the device the commands of one frame, as `render` takes it.
    #[allow(clippy::too_many_arguments)]
    fn draw(
        &mut self,
        node: &Node,
        sources: &Bound<'_, PyDict>,
        width: f64,
        height: f64,
        scale: f64,
        time: f32,
        stream: u64,
        region: Option<[f64; 4]>,
    ) -> PyResult<Texture> {
        let pixels = |units: f64| (units * scale).ceil();
        let (pixel_width, pixel_height) = (pixels(width), pixels(height));
        if !(pixel_width >= 1.0 && pixel_height >= 1.0 && scale > 0.0) {
            return Err(PyValueError::new_err(format!(
                "a frame of {width} by {height} at scale {scale} has no pixels"
            )));
        }
        let (pixel_width, pixel_height) = (pixel_width as u32, pixel_height as u32);
        let part = part(region, width, height, scale)?;
        let rendered = part.unwrap_or(Part::all(pixel_width, pixel_height));
        free_returned();
        self.gpu.standing().map_err(failed)?;
        self.frame += 1;
        let frame = self.frame;

        let mut surfaces = HashMap::with_capacity(sources.len());
        // The world each name stands for, by the world's place in memory:
        // a world renders into one texture a frame.
        let mut worlds: HashMap<*mut pyo3::ffi::PyObject, String> = HashMap::new();
        for (name, value) in sources.iter() {
            let name: String = name.extract()?;
            let surface = if let Ok(picture) = value.cast::<Picture>() {
                Surface::Drawn(Box::new(Drawing {
                    version: told(&mut self.seen, &mut self.versions, (stream, name.clone()), picture, frame),
                    picture: picture.borrow(),
                    rasteriser: &self.rasteriser,
                    extent: None,
                }))
            } else if let Ok((picture, width, height)) = value.extract::<(Bound<'_, Picture>, f64, f64)>() {
                if !(width > 0.0 && height > 0.0 && width.is_finite() && height.is_finite()) {
                    return Err(PyValueError::new_err(format!(
                        "the surface '{name}' is a picture of {width} by {height} units, which has no pixels"
                    )));
                }
                Surface::Drawn(Box::new(Drawing {
                    version: told(&mut self.seen, &mut self.versions, (stream, name.clone()), &picture, frame),
                    picture: picture.borrow(),
                    rasteriser: &self.rasteriser,
                    extent: Some((width, height)),
                }))
            } else if let Ok(world) = value.cast::<World>() {
                if let Some(before) = worlds.insert(world.as_ptr(), name.clone()) {
                    return Err(PyValueError::new_err(format!(
                        "the sources '{before}' and '{name}' are one World: a world is rendered once a \
                         frame, under one name, and read under that name wherever the frame shows it"
                    )));
                }
                let world = world.try_borrow_mut()?;
                Surface::Drawn(Box::new(Staging { size: world.size()?, world }))
            } else if let Ok(image) = value.cast::<Image>() {
                let image = &image.get().inner;
                let view = match self.uploads.get_mut(&image.id()) {
                    Some(upload) => {
                        upload.frame = frame;
                        upload.view.clone()
                    }
                    None => {
                        let texture = self
                            .gpu
                            .upload(image.width(), image.height(), image.rgba8())
                            .map_err(failed)?;
                        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
                        let upload = Upload {
                            view: view.clone(),
                            image: image.downgrade(),
                            frame,
                        };
                        self.uploads.insert(image.id(), upload);
                        view
                    }
                };
                // An image is never drawn on, so the one it is says what
                // its texture holds.
                Surface::Texture {
                    view,
                    version: Some(Version::of("image", image.id())),
                }
            } else if let Ok(texture) = value.cast::<Texture>() {
                let texture = texture.try_borrow()?;
                if texture.gpu.device != self.gpu.device {
                    return Err(PyValueError::new_err(format!(
                        "the source '{name}' is a texture on another graphics device than the one the frame \
                         is drawn on"
                    )));
                }
                Surface::Texture {
                    view: texture.slot.view.clone(),
                    version: Some(Version::of("texture", texture.holding)),
                }
            } else if let Ok((composed, width, height, density)) = value
                .extract::<(Node, f64, f64, f64)>()
                .or_else(|_| value.extract::<(Node, f64, f64)>().map(|(node, width, height)| (node, width, height, 1.0)))
            {
                if !(width > 0.0 && height > 0.0 && density > 0.0) {
                    return Err(PyValueError::new_err(format!(
                        "the surface '{name}' is a composition with no pixels"
                    )));
                }
                Surface::Composed {
                    node: composed.inner,
                    width,
                    height,
                    density,
                }
            } else {
                return Err(PyTypeError::new_err(format!(
                    "the source '{name}' is neither a Picture, a Picture with its size, an Image, a Texture, a \
                     World readied with a scene nor a composition with its size"
                )));
            };
            surfaces.insert(name, surface);
        }
        self.uploads
            .retain(|_, upload| upload.image.is_held() && frame - upload.frame <= IMAGE_RETENTION);
        self.seen.retain(|_, seen| frame - seen.frame <= IMAGE_RETENTION);

        // A texture a recent frame was drawn into is kept, whatever its
        // size. This frame is drawn into one of its own size that no frame
        // still holds, since one a frame holds is that frame's.
        self.outputs.retain(|output| frame - output.frame <= OUTPUT_RETENTION);
        let sized = |output: &Output| {
            (output.slot.texture.width(), output.slot.texture.height()) == (rendered.width, rendered.height)
        };
        let output = match self
            .outputs
            .iter_mut()
            .find(|output| sized(output) && Arc::strong_count(&output.slot) == 1)
        {
            Some(free) => {
                free.frame = frame;
                Arc::clone(&free.slot)
            }
            None => {
                let texture = self.gpu.texture(rendered.width, rendered.height, "sigil frame").map_err(|problem| {
                    let what = if part.is_some() { "a part of a frame" } else { "a frame" };
                    PyValueError::new_err(format!("{what} at {} pixels a unit: {problem}", (scale * 1000.0).round() / 1000.0))
                })?;
                let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
                let made = Arc::new(Slot { texture, view });
                if self.outputs.iter().filter(|output| sized(output)).count() < OUTPUTS {
                    self.outputs.push(Output {
                        slot: Arc::clone(&made),
                        frame,
                    });
                }
                made
            }
        };
        let mut encoder = self
            .gpu
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil frame") });
        let gpu = self.gpu.clone();
        let make = || {
            let drawn = self.compositor.render(
                &node.inner,
                &mut Frame {
                    width: pixel_width,
                    height: pixel_height,
                    part,
                    scale,
                    time,
                    run: stream,
                    surfaces,
                },
                &output.view,
                &mut encoder,
            );
            // What was recorded before a refusal is taken as done by what
            // recorded it, so it is submitted either way.
            gpu.queue.submit([encoder.finish()]);
            drawn
        };
        // A world listens to the device for itself, and says what it hears.
        let made = if worlds.is_empty() {
            gpu.watched(|| Ok(make()))
        } else {
            let made = make();
            gpu.standing().map(|()| made)
        };
        match made {
            Ok(drawn) => drawn.map_err(refused)?,
            Err(refusal) => {
                // What is kept for the frames after may hold what the device
                // did not draw. A device that is lost has none.
                if gpu.standing().is_ok() {
                    self.uploads.clear();
                    self.outputs.clear();
                    self.rasteriser = Mutex::new(Rasteriser::new(&gpu.device, &gpu.queue, FORMAT));
                    self.compositor = Compositor::new(&gpu, FORMAT);
                }
                return Err(failed(refusal));
            }
        }
        Ok(Texture::of(&self.gpu, output))
    }
}
