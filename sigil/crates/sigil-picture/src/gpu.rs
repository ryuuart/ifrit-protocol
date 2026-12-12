//! The wgpu executor: a picture to a texture on a graphics device.
//!
//! A [`Rasteriser`] draws onto any texture of a device someone else owns,
//! which is how a host that already has a device — a 3D scene whose
//! surfaces wear pages — puts a picture straight into a texture it samples,
//! with no copy through memory. It reads textures of that device the same
//! way: a picture that shows a surface samples the texture it is handed
//! under the surface's name. [`Headless`] owns a device of its own and
//! reads the pixels back, for rendering to a file and for comparing against
//! the CPU executor.

use std::collections::HashMap;

use sigil_core::{Color, Error, Result};
use vello_common::paint::ImageSource;
use vello_gpu::{
    RenderOptions, RenderTarget, RenderTargetConfig, Renderer, Resources, Scene, TextureBindings,
    TextureId, TextureRegion,
};

use crate::cpu::pixel_size;
use crate::replay::{ImageSources, impl_target, replay};
use crate::{Image, Picture};

impl_target!(GpuTarget, Scene, Resources, Textures);

/// The format a picture is rasterised in: eight bits a channel holding
/// sRGB-encoded, premultiplied colour, which is the arithmetic the CPU
/// executor uses, so the two agree.
pub const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;

/// How many draws an uploaded image is kept for after the last picture that
/// used it, so that an image shown every frame is uploaded once and one
/// that stops being shown is released.
const IMAGE_RETENTION: u64 = 120;

/// The images a device executor has uploaded, each keyed by the image's
/// identity and bound for the renderer to sample.
pub(crate) struct Textures {
    device: wgpu::Device,
    queue: wgpu::Queue,
    uploaded: HashMap<u64, Uploaded>,
    /// The textures the picture being drawn was handed, by surface name,
    /// each with the identifier it is bound under and its size in pixels.
    surfaces: HashMap<String, (TextureId, u32, u32)>,
    bindings: TextureBindings,
    draw: u64,
}

struct Uploaded {
    last_used: u64,
    translucent: bool,
}

impl ImageSources for Textures {
    fn source(&mut self, image: &Image) -> ImageSource {
        let id = TextureId(image.id());
        let draw = self.draw;
        let entry = self.uploaded.entry(image.id()).or_insert_with(|| {
            let mut premultiplied = image.rgba8().to_vec();
            let translucent = vello_common::pixmap::premultiply_rgba8(&mut premultiplied);
            let size = wgpu::Extent3d {
                width: image.width(),
                height: image.height(),
                depth_or_array_layers: 1,
            };
            let texture = self.device.create_texture(&wgpu::TextureDescriptor {
                label: Some("sigil image"),
                size,
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format: FORMAT,
                usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
                view_formats: &[],
            });
            self.queue.write_texture(
                texture.as_image_copy(),
                &premultiplied,
                wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(image.width() * 4),
                    rows_per_image: Some(image.height()),
                },
                size,
            );
            self.bindings
                .insert(id, texture.create_view(&wgpu::TextureViewDescriptor::default()));
            Uploaded {
                last_used: draw,
                translucent,
            }
        });
        entry.last_used = draw;
        ImageSource::external_texture(id, TextureRegion::Full, entry.translucent)
    }

    fn surface(&mut self, name: &str) -> Option<(ImageSource, u32, u32)> {
        let &(id, width, height) = self.surfaces.get(name)?;
        Some((ImageSource::external_texture(id, TextureRegion::Full, true), width, height))
    }
}

impl Textures {
    /// Binds the texture each surface the picture shows was handed under.
    /// An image's identifier counts up from one, so a surface's counts down
    /// from the largest and the two never meet.
    fn bind_surfaces(
        &mut self,
        picture: &Picture,
        handed: &HashMap<String, wgpu::TextureView>,
    ) -> Result<()> {
        for (index, name) in picture.surfaces().into_iter().enumerate() {
            let Some(view) = handed.get(&name) else {
                self.unbind_surfaces();
                return Err(Error::new(format!(
                    "the picture shows a surface named '{name}' and was handed no texture by that name"
                )));
            };
            let id = TextureId(u64::MAX - index as u64);
            let texture = view.texture();
            self.bindings.insert(id, view.clone());
            self.surfaces.insert(name, (id, texture.width(), texture.height()));
        }
        Ok(())
    }

    fn unbind_surfaces(&mut self) {
        for (_, (id, _, _)) in self.surfaces.drain() {
            self.bindings.remove(id);
        }
    }

    fn release_unused(&mut self) {
        let draw = self.draw;
        let bindings = &mut self.bindings;
        self.uploaded.retain(|&id, uploaded| {
            let keep = draw - uploaded.last_used <= IMAGE_RETENTION;
            if !keep {
                bindings.remove(TextureId(id));
            }
            keep
        });
    }
}

/// Draws pictures onto textures of one device.
pub struct Rasteriser {
    renderer: Renderer,
    resources: Resources,
    textures: Textures,
}

impl std::fmt::Debug for Rasteriser {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.debug_struct("Rasteriser").finish_non_exhaustive()
    }
}

impl Rasteriser {
    /// Prepares to draw onto textures of `format` on this device. The
    /// format is fixed for the rasteriser's life because the device compiles
    /// its drawing programs for it.
    pub fn new(device: &wgpu::Device, queue: &wgpu::Queue, format: wgpu::TextureFormat) -> Self {
        let (renderer, resources) = Renderer::new(
            device,
            queue,
            &RenderTargetConfig {
                format,
                width: 256,
                height: 256,
            },
        );
        Self {
            renderer,
            resources,
            textures: Textures {
                device: device.clone(),
                queue: queue.clone(),
                uploaded: HashMap::new(),
                surfaces: HashMap::new(),
                bindings: TextureBindings::new(),
                draw: 0,
            },
        }
    }

    /// Records the drawing of `picture` onto `target` into `encoder`.
    ///
    /// The target is cleared to `background`, or to transparent, and every
    /// coordinate of the picture is multiplied by `scale`. Nothing reaches
    /// the texture until the caller submits the encoder to the device's
    /// queue; the caller owns that so the draw can be ordered among its own
    /// passes.
    ///
    /// `surfaces` holds a texture of this device for every surface the
    /// picture shows, by the surface's name, each holding premultiplied
    /// colour in the rasteriser's format. Whatever fills one is recorded
    /// into `encoder` before this call, since the picture samples it as it
    /// is when the draw runs. A surface the picture shows and `surfaces`
    /// lacks is an error and leaves `target` as it was, and the target
    /// cannot be one of its own surfaces.
    pub fn draw(
        &mut self,
        picture: &Picture,
        target: &wgpu::TextureView,
        scale: f64,
        background: Option<Color>,
        surfaces: &HashMap<String, wgpu::TextureView>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        let texture = target.texture();
        let width = u16::try_from(texture.width());
        let height = u16::try_from(texture.height());
        let (Ok(width), Ok(height)) = (width, height) else {
            return Err(Error::new("a target texture is larger than 65535 on a side"));
        };

        self.textures.draw += 1;
        self.textures.bind_surfaces(picture, surfaces)?;
        let mut scene = Scene::new(width, height);
        if let Some(background) = background {
            scene.set_paint(vello_gpu::peniko::Color::from(background));
            scene.fill_rect(&kurbo::Rect::new(0.0, 0.0, f64::from(width), f64::from(height)));
        }
        replay(
            picture,
            &mut GpuTarget {
                context: &mut scene,
                resources: &mut self.resources,
                images: &mut self.textures,
            },
            scale,
        );
        let drawn = self.renderer.render(
            &scene,
            &mut self.resources,
            encoder,
            RenderTarget {
                view: target,
                depth_view: None,
            },
            &self.textures.bindings,
            RenderOptions::default(),
        );
        self.textures.unbind_surfaces();
        self.textures.release_unused();
        drawn.map_err(|problem| Error::new(format!("the device could not draw the picture: {problem}")))
    }
}

/// A device of this executor's own, for rendering with no window and no
/// host: to a file, or to be compared.
pub struct Headless {
    device: wgpu::Device,
    queue: wgpu::Queue,
    rasteriser: Rasteriser,
    adapter: String,
}

impl std::fmt::Debug for Headless {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter
            .debug_struct("Headless")
            .field("adapter", &self.adapter)
            .finish_non_exhaustive()
    }
}

impl Headless {
    /// Opens the machine's graphics device. A machine with no graphics
    /// adapter at all, not even a software one, is refused with a sentence
    /// saying so; nothing falls back silently.
    pub fn new() -> Result<Self> {
        let instance = wgpu::Instance::default();
        let adapter = pollster::block_on(instance.request_adapter(&wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..wgpu::RequestAdapterOptions::default()
        }))
        .map_err(|problem| Error::new(format!("this machine offers no graphics adapter: {problem}")))?;
        let info = adapter.get_info();
        // A device is given the smallest limits every adapter meets unless
        // more is asked for: a picture may be drawn as large as this
        // adapter can make a texture and read one back.
        let offered = adapter.limits();
        let (device, queue) = pollster::block_on(adapter.request_device(&wgpu::DeviceDescriptor {
            label: Some("sigil headless"),
            required_limits: wgpu::Limits {
                max_texture_dimension_2d: offered.max_texture_dimension_2d,
                max_buffer_size: offered.max_buffer_size,
                ..wgpu::Limits::default()
            },
            ..wgpu::DeviceDescriptor::default()
        }))
        .map_err(|problem| {
            Error::new(format!("the graphics adapter '{}' refused a device: {problem}", info.name))
        })?;
        let rasteriser = Rasteriser::new(&device, &queue, FORMAT);
        Ok(Self {
            device,
            queue,
            rasteriser,
            adapter: format!("{} ({:?})", info.name, info.backend),
        })
    }

    /// The adapter's name and the graphics API it is driven through, for a
    /// plate to record what rendered it.
    pub fn adapter(&self) -> &str {
        &self.adapter
    }

    /// Rasterises `picture` onto a surface `width` by `height` picture
    /// units and reads the pixels back.
    pub fn render(
        &mut self,
        picture: &Picture,
        width: f64,
        height: f64,
        scale: f64,
        background: Option<Color>,
    ) -> Result<Image> {
        self.render_showing(picture, width, height, scale, background, &HashMap::new())
    }

    /// [`render`](Self::render), with the textures the picture's surfaces
    /// name.
    fn render_showing(
        &mut self,
        picture: &Picture,
        width: f64,
        height: f64,
        scale: f64,
        background: Option<Color>,
        surfaces: &HashMap<String, wgpu::TextureView>,
    ) -> Result<Image> {
        let (pixel_width, pixel_height) = pixel_size(width, height, scale)?;
        let size = wgpu::Extent3d {
            width: u32::from(pixel_width),
            height: u32::from(pixel_height),
            depth_or_array_layers: 1,
        };
        let texture = self.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("sigil headless target"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
            view_formats: &[],
        });
        let view = texture.create_view(&wgpu::TextureViewDescriptor::default());

        let mut encoder = self
            .device
            .create_command_encoder(&wgpu::CommandEncoderDescriptor { label: Some("sigil draw") });
        self.rasteriser
            .draw(picture, &view, scale, background, surfaces, &mut encoder)?;

        // A copy into a buffer lays each row on a 256-byte boundary.
        let row_bytes = size.width * 4;
        let padded_row_bytes = row_bytes.div_ceil(wgpu::COPY_BYTES_PER_ROW_ALIGNMENT)
            * wgpu::COPY_BYTES_PER_ROW_ALIGNMENT;
        let buffer = self.device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("sigil readback"),
            size: u64::from(padded_row_bytes) * u64::from(size.height),
            usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
            mapped_at_creation: false,
        });
        encoder.copy_texture_to_buffer(
            texture.as_image_copy(),
            wgpu::TexelCopyBufferInfo {
                buffer: &buffer,
                layout: wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded_row_bytes),
                    rows_per_image: Some(size.height),
                },
            },
            size,
        );
        self.queue.submit([encoder.finish()]);

        let slice = buffer.slice(..);
        let (sender, receiver) = std::sync::mpsc::channel();
        slice.map_async(wgpu::MapMode::Read, move |outcome| {
            let _ = sender.send(outcome);
        });
        self.device
            .poll(wgpu::PollType::wait_indefinitely())
            .map_err(|problem| Error::new(format!("the device stopped answering: {problem}")))?;
        receiver
            .recv()
            .map_err(|_| Error::new("the device dropped the read of its own pixels"))?
            .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;

        let mut rgba = Vec::with_capacity((row_bytes * size.height) as usize);
        {
            let mapped = slice
                .get_mapped_range()
                .map_err(|problem| Error::new(format!("the pixels could not be read back: {problem}")))?;
            for row in mapped.chunks_exact(padded_row_bytes as usize) {
                rgba.extend_from_slice(&row[..row_bytes as usize]);
            }
        }
        buffer.unmap();
        vello_common::pixmap::unpremultiply_rgba8(&mut rgba);
        Image::from_rgba8(size.width, size.height, rgba)
    }
}

#[cfg(test)]
mod tests {
    use kurbo::{Affine, Circle, Rect, Shape, Stroke};

    use super::*;
    use crate::{Filter, Layer, Paint, compare, cpu};

    /// A picture that exercises fills, a stroke, a clip, a faded layer, a
    /// blur and an image, so the two executors are held to agreement on
    /// each.
    fn specimen() -> Picture {
        let ink = Color::parse("#f5d66e").unwrap();
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 160.0, 120.0), Color::parse("#152334").unwrap(), Affine::IDENTITY);
        picture.fill(&Circle::new((48.0, 44.0), 26.0), ink, Affine::IDENTITY);
        picture.stroke(
            &Circle::new((48.0, 44.0), 34.0),
            &Stroke::new(3.0),
            Color::parse("#8bd0bd").unwrap(),
            Affine::IDENTITY,
        );
        picture.push(Layer {
            clip: Some(Rect::new(90.0, 16.0, 150.0, 76.0).to_path(0.1)),
            opacity: 0.6,
            ..Layer::default()
        });
        picture.fill(&Circle::new((120.0, 76.0), 40.0), Color::parse("#ff3366").unwrap(), Affine::IDENTITY);
        picture.pop();
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 3.0 }),
            ..Layer::default()
        });
        picture.fill(&Rect::new(20.0, 92.0, 80.0, 104.0), Color::WHITE, Affine::IDENTITY);
        picture.pop();

        let checker: Vec<u8> = (0..8 * 8)
            .flat_map(|index| if (index % 8 + index / 8) % 2 == 0 { [255, 255, 255, 255] } else { [20, 20, 20, 255] })
            .collect();
        let image = Image::from_rgba8(8, 8, checker).unwrap();
        picture.image(&image, Affine::translate((100.0, 84.0)) * Affine::scale(3.0), 1.0);
        picture
    }

    /// The device executor agrees with the CPU reference: interiors to
    /// within two code values, and antialiased edges to within what two
    /// rasterisers rounding partial coverage differently produce.
    #[test]
    fn the_device_draws_what_the_cpu_reference_draws() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let picture = specimen();
        let reference = cpu::render(
            &picture,
            160.0,
            120.0,
            &cpu::Options {
                precision: cpu::Precision::Reference,
                ..cpu::Options::default()
            },
        )
        .unwrap();
        let device = headless.render(&picture, 160.0, 120.0, 1.0, None).unwrap();

        let comparison = compare(&reference, &device).unwrap();
        assert!(
            comparison.within(48, 3),
            "on {}: {comparison:?}",
            headless.adapter()
        );
        assert!(comparison.content.pixels > 10_000, "the specimen has interiors to compare");
    }

    /// A texture of the headless device holding these premultiplied pixels.
    fn texture(headless: &Headless, width: u32, height: u32, rgba: &[u8]) -> wgpu::TextureView {
        let size = wgpu::Extent3d {
            width,
            height,
            depth_or_array_layers: 1,
        };
        let texture = headless.device.create_texture(&wgpu::TextureDescriptor {
            label: Some("a surface made elsewhere"),
            size,
            mip_level_count: 1,
            sample_count: 1,
            dimension: wgpu::TextureDimension::D2,
            format: FORMAT,
            usage: wgpu::TextureUsages::TEXTURE_BINDING | wgpu::TextureUsages::COPY_DST,
            view_formats: &[],
        });
        headless.queue.write_texture(
            texture.as_image_copy(),
            rgba,
            wgpu::TexelCopyBufferLayout {
                offset: 0,
                bytes_per_row: Some(width * 4),
                rows_per_image: Some(height),
            },
            size,
        );
        texture.create_view(&wgpu::TextureViewDescriptor::default())
    }

    /// A surface is the texture handed over under its name, laid over the
    /// rectangle the picture gives it whatever the texture's size, and
    /// drawn like anything else: placed, clipped, faded.
    #[test]
    fn a_surface_is_the_texture_handed_over_under_its_name() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        // Two texels: the left one red, the right one blue.
        let halves = texture(&headless, 2, 1, &[255, 0, 0, 255, 0, 0, 255, 255]);
        let surfaces = HashMap::from([("halves".to_owned(), halves)]);

        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 80.0, 40.0), Color::WHITE, Affine::IDENTITY);
        picture.push(Layer {
            clip: Some(Rect::new(0.0, 0.0, 80.0, 20.0).to_path(0.1)),
            ..Layer::default()
        });
        picture.surface("halves", 40.0, 20.0, Affine::translate((20.0, 10.0)), 1.0);
        picture.pop();

        let drawn = headless
            .render_showing(&picture, 80.0, 40.0, 1.0, None, &surfaces)
            .unwrap();
        assert_eq!(drawn.pixel(25, 15), [255, 0, 0, 255], "the left texel, stretched");
        assert_eq!(drawn.pixel(55, 15), [0, 0, 255, 255], "the right texel, stretched");
        assert_eq!(drawn.pixel(10, 15), [255, 255, 255, 255], "left of the surface");
        assert_eq!(drawn.pixel(25, 25), [255, 255, 255, 255], "cut off by the layer's clip");

        // As a paint it is laid from the origin of what it paints over the
        // size the paint states, and a shape or an outline is a window
        // onto it.
        let paint = || Paint::Surface {
            name: "halves".to_owned(),
            width: 80.0,
            height: 40.0,
        };
        let mut painted = Picture::new();
        painted.fill(&Rect::new(0.0, 0.0, 80.0, 40.0), Color::WHITE, Affine::IDENTITY);
        painted.fill(&Rect::new(5.0, 5.0, 75.0, 15.0), paint(), Affine::IDENTITY);
        let line = kurbo::Line::new((0.0, 30.0), (80.0, 30.0));
        painted.stroke(&line, &Stroke::new(6.0), paint(), Affine::IDENTITY);
        let drawn = headless
            .render_showing(&painted, 80.0, 40.0, 1.0, None, &surfaces)
            .unwrap();
        assert_eq!(drawn.pixel(10, 10), [255, 0, 0, 255], "the shape's left, in the paint's left half");
        assert_eq!(drawn.pixel(70, 10), [0, 0, 255, 255], "the shape's right, in the paint's right half");
        assert_eq!(drawn.pixel(2, 10), [255, 255, 255, 255], "outside the shape");
        assert_eq!(drawn.pixel(10, 30), [255, 0, 0, 255], "the outline's left");
        assert_eq!(drawn.pixel(70, 30), [0, 0, 255, 255], "the outline's right");

        let refusal = headless.render(&picture, 80.0, 40.0, 1.0, None).unwrap_err();
        assert!(refusal.message().contains("'halves'"), "{refusal:?}");
        let refusal = cpu::render(&picture, 80.0, 40.0, &cpu::Options::default()).unwrap_err();
        assert!(refusal.message().contains("only a device draws it"), "{refusal:?}");
    }

    #[test]
    fn the_device_draws_the_same_bytes_every_time() {
        let Ok(mut headless) = Headless::new() else {
            eprintln!("skipped: this machine offers no graphics adapter");
            return;
        };
        let picture = specimen();
        let first = headless.render(&picture, 160.0, 120.0, 2.0, Some(Color::BLACK)).unwrap();
        assert_eq!((first.width(), first.height()), (320, 240));
        for _ in 0..3 {
            let again = headless.render(&picture, 160.0, 120.0, 2.0, Some(Color::BLACK)).unwrap();
            assert_eq!(again, first);
        }
    }
}
