//! The textures a device executor samples: the images its pictures show,
//! uploaded once and let go when no longer shown, and the textures it is
//! handed for the surfaces a picture shows.

use std::collections::HashMap;

use sigil_core::{Error, Result};
use vello_common::paint::ImageSource;
use vello_gpu::{TextureBindings, TextureId, TextureRegion};

use super::FORMAT;
use crate::replay::ImageSources;
use crate::{Image, Picture, WeakImage};

/// How many draws an uploaded image is kept for after the last picture that
/// used it, so that an image shown every frame is uploaded once and one
/// that stops being shown is released. An image no copy of which is left
/// is released at the next draw, since nothing can show it again.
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
    pub(super) bindings: TextureBindings,
    pub(super) draw: u64,
}

struct Uploaded {
    image: WeakImage,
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
                image: image.downgrade(),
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
    /// The textures of this device, with no image uploaded and no surface
    /// bound yet.
    pub(super) fn new(device: &wgpu::Device, queue: &wgpu::Queue) -> Self {
        Self {
            device: device.clone(),
            queue: queue.clone(),
            uploaded: HashMap::new(),
            surfaces: HashMap::new(),
            bindings: TextureBindings::new(),
            draw: 0,
        }
    }

    /// Binds the texture each surface the picture shows was handed under.
    /// An image's identifier counts up from one, so a surface's counts down
    /// from the largest and the two never meet.
    pub(super) fn bind_surfaces(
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

    pub(super) fn unbind_surfaces(&mut self) {
        for (_, (id, _, _)) in self.surfaces.drain() {
            self.bindings.remove(id);
        }
    }

    /// How many images are uploaded.
    pub(super) fn images(&self) -> usize {
        self.uploaded.len()
    }

    pub(super) fn release_unused(&mut self) {
        let draw = self.draw;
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
