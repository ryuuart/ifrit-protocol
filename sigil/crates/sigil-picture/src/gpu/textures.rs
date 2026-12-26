//! The textures a device executor samples: the images its pictures show,
//! uploaded once and let go when no longer shown, and the textures it is
//! handed for the surfaces a picture shows.

use std::collections::HashMap;

use kurbo::{Affine, Rect};
use sigil_core::{Error, Result};
use vello_common::geometry::RectU16;
use vello_common::paint::ImageSource;
use vello_gpu::{TextureBindings, TextureId, TextureRegion};

use super::FORMAT;
use super::glyph_images::GlyphImages;
use crate::replay::{GlyphImage, ImageSources, SurfaceSource};
use crate::{GlyphRun, Image, Picture, WeakImage};

/// How many draws an uploaded image is kept for after the last picture that
/// used it, so that an image shown every frame is uploaded once and one
/// that stops being shown is released. An image no copy of which is left
/// is released at the next draw, since nothing can show it again.
pub(super) const IMAGE_RETENTION: u64 = 120;

/// Where the surface of a name is, when there is one: the texture it is in,
/// and which of the texture's pixels are its own.
pub(super) type Handed<'a> = dyn Fn(&str) -> Option<(&'a wgpu::TextureView, Rect)> + 'a;

/// The images a device executor has uploaded, each keyed by the image's
/// identity and bound for the renderer to sample.
pub(crate) struct Textures {
    pub(super) device: wgpu::Device,
    pub(super) queue: wgpu::Queue,
    uploaded: HashMap<u64, Uploaded>,
    glyphs: GlyphImages,
    /// The surfaces the picture being drawn was handed, by name.
    surfaces: HashMap<String, SurfaceSource>,
    /// The textures those are in, each with the identifier it is bound
    /// under, one however many surfaces are in it.
    handed: HashMap<wgpu::TextureView, TextureId>,
    pub(super) bindings: TextureBindings,
    pub(super) draw: u64,
}

struct Uploaded {
    image: WeakImage,
    last_used: u64,
    translucent: bool,
}

impl ImageSources for Textures {
    const MARKS_CLIPS: bool = true;

    /// An image larger than a texture of the device may be is uploaded as
    /// the part of it that is shown, and one shown at a part larger than
    /// that is left out.
    fn source(&mut self, image: &Image, part: Option<RectU16>) -> Option<ImageSource> {
        let largest = self.device.limits().max_texture_dimension_2d;
        if image.width().max(image.height()) > largest {
            return match part {
                Some(part) if u32::from(part.width().max(part.height())) <= largest => {
                    self.source(&image.part(part), None)
                }
                _ => {
                    let message = format!(
                        "an image {} by {} is not drawn: this device's largest texture is {largest} on a side; \
                         show a part of it, or draw it on the CPU",
                        image.width(),
                        image.height()
                    );
                    sigil_core::report_once("picture", &message);
                    None
                }
            };
        }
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
                image: image.downgrade(),
                last_used: draw,
                translucent,
            }
        });
        entry.last_used = draw;
        let region = part.map_or(TextureRegion::Full, TextureRegion::Rect);
        Some(ImageSource::external_texture(id, region, entry.translucent))
    }

    fn surface(&mut self, name: &str) -> Option<SurfaceSource> {
        self.surfaces.get(name).cloned()
    }

    fn glyph_images(&mut self, run: &GlyphRun, transform: Affine) -> Vec<GlyphImage> {
        self.glyphs.of(run, transform, self.draw)
    }
}

impl Textures {
    /// The textures of this device, with no image uploaded and no surface
    /// bound yet.
    pub(super) fn new(device: &wgpu::Device, queue: &wgpu::Queue) -> Self {
        Self {
            device: device.clone(),
            queue: queue.clone(),
            uploaded: HashMap::new(),
            glyphs: GlyphImages::default(),
            surfaces: HashMap::new(),
            handed: HashMap::new(),
            bindings: TextureBindings::new(),
            draw: 0,
        }
    }

    /// Binds the texture each surface the picture shows was handed in. An
    /// image's identifier counts up from one, so a texture's here counts
    /// down from the largest and the two never meet.
    pub(super) fn bind_surfaces(&mut self, picture: &Picture, handed: &Handed<'_>) -> Result<()> {
        // A draw that did not come to its end left its own bound.
        self.unbind_surfaces();
        for name in picture.surfaces() {
            match self.bind(&name, handed) {
                Ok(source) => self.surfaces.insert(name, source),
                Err(problem) => {
                    self.unbind_surfaces();
                    return Err(problem);
                }
            };
        }
        Ok(())
    }

    fn bind(&mut self, name: &str, handed: &Handed<'_>) -> Result<SurfaceSource> {
        let Some((view, pixels)) = handed(name) else {
            return Err(Error::new(format!(
                "the picture shows a surface named '{name}' and was handed no texture by that name"
            )));
        };
        let texture = view.texture();
        let whole = Rect::new(0.0, 0.0, f64::from(texture.width()), f64::from(texture.height()));
        let region = (pixels != whole).then(|| {
            let [left, top, right, bottom] = [pixels.x0, pixels.y0, pixels.x1, pixels.y1].map(|side| side as u16);
            RectU16::new(left, top, right, bottom)
        });
        if whole.intersect(pixels) != pixels || pixels.is_zero_area() {
            return Err(Error::new(format!(
                "the surface named '{name}' was handed as pixels its texture does not have"
            )));
        }
        let texture = self.bind_own(view);
        let own = match region {
            Some(region) => ImageSource::external_texture(self.handed[view], TextureRegion::Rect(region), true),
            None => texture.clone(),
        };
        Ok(SurfaceSource {
            own,
            texture,
            left: pixels.x0 as u32,
            top: pixels.y0 as u32,
            width: pixels.width() as u32,
            height: pixels.height() as u32,
        })
    }

    /// Binds a texture of the rasteriser's own, until the surfaces are let go.
    pub(super) fn bind_own(&mut self, view: &wgpu::TextureView) -> ImageSource {
        let unused = TextureId(u64::MAX - self.handed.len() as u64);
        let bindings = &mut self.bindings;
        let id = *self.handed.entry(view.clone()).or_insert_with(|| {
            bindings.insert(unused, view.clone());
            unused
        });
        ImageSource::external_texture(id, TextureRegion::Full, true)
    }

    pub(super) fn unbind_surfaces(&mut self) {
        self.surfaces.clear();
        for (_, id) in self.handed.drain() {
            self.bindings.remove(id);
        }
    }

    /// A texture of the rasteriser's own, for a part of a picture or all of it
    /// to be drawn into and then sampled.
    pub(super) fn part(&self, width: u32, height: u32, format: wgpu::TextureFormat) -> wgpu::TextureView {
        self.device
            .create_texture(&wgpu::TextureDescriptor {
                label: Some("sigil part of a picture"),
                size: wgpu::Extent3d {
                    width,
                    height,
                    depth_or_array_layers: 1,
                },
                mip_level_count: 1,
                sample_count: 1,
                dimension: wgpu::TextureDimension::D2,
                format,
                usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::TEXTURE_BINDING,
                view_formats: &[],
            })
            .create_view(&wgpu::TextureViewDescriptor::default())
    }

    /// How many images are uploaded.
    pub(super) fn images(&self) -> usize {
        self.uploaded.len()
    }

    pub(super) fn release_unused(&mut self) {
        let draw = self.draw;
        self.glyphs.release_unused(draw);
        let bindings = &mut self.bindings;
        self.uploaded.retain(|&id, uploaded| {
            let keep = uploaded.image.is_held() && draw - uploaded.last_used <= IMAGE_RETENTION;
            if !keep {
                bindings.remove(TextureId(id));
            }
            keep
        });
    }
}
