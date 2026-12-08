use std::collections::{HashMap, HashSet};

use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;
use sigil_compositor::{Blend, Compositor, FORMAT, Frame, Gpu, Layer, Shader, Uniform};
use sigil_picture::gpu::Rasteriser;

use crate::convert::{affine, color, failed, refused};
use crate::picture::{Image, Picture};

/// How many frames an uploaded image is kept for after a frame last used
/// it.
const IMAGE_RETENTION: u64 = 120;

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
    /// transform)` with the blend one of normal, add, multiply or screen
    /// and the transform six coefficients or `None`.
    #[staticmethod]
    fn stack(layers: Vec<(Node, f32, String, Option<[f64; 6]>)>) -> PyResult<Self> {
        let mut read = Vec::with_capacity(layers.len());
        for (node, opacity, blend, transform) in layers {
            let blend = match blend.as_str() {
                "normal" => Blend::Normal,
                "add" => Blend::Add,
                "multiply" => Blend::Multiply,
                "screen" => Blend::Screen,
                other => {
                    return Err(PyValueError::new_err(format!(
                        "'{other}' is not a layer blend: use normal, add, multiply or screen"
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
    /// with the value a number or two, three or four numbers.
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
            } else {
                return Err(PyTypeError::new_err(format!(
                    "the uniform '{name}' is neither a number nor two, three or four numbers"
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

    /// This node under a Gaussian blur of `sigma` pixels.
    fn blurred(&self, sigma: f32) -> Self {
        Self::of(self.inner.clone().blurred(sigma))
    }

    /// The finished frame before this one.
    #[staticmethod]
    fn previous() -> Self {
        Self::of(sigil_compositor::Node::Previous)
    }

    /// The names of the sources this node reads.
    fn sources(&self) -> Vec<String> {
        let mut names = HashSet::new();
        collect_sources(&self.inner, &mut names);
        let mut names: Vec<String> = names.into_iter().collect();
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

fn collect_sources(node: &sigil_compositor::Node, names: &mut HashSet<String>) {
    use sigil_compositor::Node as N;
    match node {
        N::Source(name) => {
            names.insert(name.clone());
        }
        N::Solid(_) | N::Previous => {}
        N::Stack(layers) => layers.iter().for_each(|layer| collect_sources(&layer.node, names)),
        N::Shader(shader) => shader.inputs.iter().for_each(|input| collect_sources(input, names)),
        N::Blur { input, .. } => collect_sources(input, names),
    }
}

/// A texture kept from frame to frame for one named source.
struct Slot {
    texture: wgpu::Texture,
    view: wgpu::TextureView,
}

/// The graphics device, with what draws on it: the rasteriser that turns
/// pictures into textures and the compositor that combines textures into a
/// frame.
#[pyclass(module = "sigil._native", unsendable)]
pub(crate) struct Device {
    gpu: Gpu,
    rasteriser: Rasteriser,
    /// One compositor a stream of frames, since a composition that reads
    /// the frame before it must find its own and not another stream's.
    compositors: HashMap<u64, Compositor>,
    /// The texture each picture source is rasterised into, by source name.
    slots: HashMap<String, Slot>,
    /// Uploaded images by identity, with the frame that last used each.
    uploads: HashMap<u64, (wgpu::TextureView, u64)>,
    output: Option<Slot>,
    frame: u64,
}

#[pymethods]
impl Device {
    /// Opens the machine's graphics device with no window.
    #[new]
    fn new() -> PyResult<Self> {
        let gpu = Gpu::headless().map_err(failed)?;
        Ok(Self {
            rasteriser: Rasteriser::new(&gpu.device, &gpu.queue, FORMAT),
            compositors: HashMap::new(),
            gpu,
            slots: HashMap::new(),
            uploads: HashMap::new(),
            output: None,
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
            sigil_compositor::Node::Shader(shader) => self
                .compositors
                .entry(0)
                .or_insert_with(|| Compositor::new(&self.gpu, FORMAT))
                .check(shader)
                .map_err(refused),
            _ => Ok(()),
        }
    }

    /// Forgets a stream of frames: its previous frame and its compiled passes.
    fn forget(&mut self, stream: u64) {
        self.compositors.remove(&stream);
    }

    /// Renders one frame and reads it back.
    ///
    /// `sources` maps each name the composition reads to a `Picture`, which
    /// is rasterised at `scale` pixels a unit, or an `Image`. The frame is
    /// `width` by `height` units, so `width * scale` pixels across.
    ///
    /// `stream` says which run of frames this one belongs to: a composition
    /// that reads the previous frame reads the last one rendered on the
    /// same stream. Without `read` the frame is drawn and kept as that
    /// previous frame but not read back, and nothing is returned.
    #[pyo3(signature = (node, sources, width, height, scale=1.0, time=0.0, stream=0, read=true))]
    #[allow(clippy::too_many_arguments)]
    fn render(
        &mut self,
        node: &Node,
        sources: &Bound<'_, PyDict>,
        width: f64,
        height: f64,
        scale: f64,
        time: f32,
        stream: u64,
        read: bool,
    ) -> PyResult<Option<Image>> {
        let pixels = |units: f64| (units * scale).ceil();
        let (pixel_width, pixel_height) = (pixels(width), pixels(height));
        if !(pixel_width >= 1.0 && pixel_height >= 1.0 && scale > 0.0) {
            return Err(PyValueError::new_err(format!(
                "a frame of {width} by {height} at scale {scale} has no pixels"
            )));
        }
        let (pixel_width, pixel_height) = (pixel_width as u32, pixel_height as u32);
        self.frame += 1;

        let mut encoder = self
            .gpu
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil frame") });
        let mut views = HashMap::new();
        let mut wanted = HashSet::new();
        collect_sources(&node.inner, &mut wanted);
        for name in &wanted {
            let Some(value) = sources.get_item(name)? else {
                continue;
            };
            if let Ok(picture) = value.cast::<Picture>() {
                let fits = self.slots.get(name).is_some_and(|slot| {
                    (slot.texture.width(), slot.texture.height()) == (pixel_width, pixel_height)
                });
                if !fits {
                    let texture = self.gpu.texture(pixel_width, pixel_height, name).map_err(failed)?;
                    let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
                    self.slots.insert(name.clone(), Slot { texture, view });
                }
                let slot = &self.slots[name];
                self.rasteriser
                    .draw(&picture.borrow().inner, &slot.view, scale, None, &mut encoder)
                    .map_err(failed)?;
                views.insert(name.clone(), slot.view.clone());
            } else if let Ok(image) = value.cast::<Image>() {
                let image = &image.get().inner;
                let frame = self.frame;
                let view = match self.uploads.get_mut(&image.id()) {
                    Some((view, last)) => {
                        *last = frame;
                        view.clone()
                    }
                    None => {
                        let texture = self
                            .gpu
                            .upload(image.width(), image.height(), image.rgba8())
                            .map_err(failed)?;
                        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
                        self.uploads.insert(image.id(), (view.clone(), frame));
                        view
                    }
                };
                views.insert(name.clone(), view);
            } else {
                return Err(PyTypeError::new_err(format!(
                    "the source '{name}' is neither a Picture nor an Image"
                )));
            }
        }
        let frame = self.frame;
        self.uploads.retain(|_, (_, last)| frame - *last <= IMAGE_RETENTION);

        let fits = self.output.as_ref().is_some_and(|slot| {
            (slot.texture.width(), slot.texture.height()) == (pixel_width, pixel_height)
        });
        if !fits {
            let texture = self.gpu.texture(pixel_width, pixel_height, "sigil frame").map_err(failed)?;
            let view = texture.create_view(&wgpu::TextureViewDescriptor::default());
            self.output = Some(Slot { texture, view });
        }
        let output = self.output.as_ref().expect("the output was made above");
        self.compositors
            .entry(stream)
            .or_insert_with(|| Compositor::new(&self.gpu, FORMAT))
            .render(
                &node.inner,
                &Frame {
                    width: pixel_width,
                    height: pixel_height,
                    time,
                    sources: &views,
                },
                &output.view,
                &mut encoder,
            )
            .map_err(refused)?;
        self.gpu.queue.submit([encoder.finish()]);
        if !read {
            return Ok(None);
        }
        let rgba = self.gpu.read(&output.texture).map_err(failed)?;
        sigil_picture::Image::from_rgba8(pixel_width, pixel_height, rgba)
            .map(|inner| Some(Image { inner }))
            .map_err(failed)
    }
}
