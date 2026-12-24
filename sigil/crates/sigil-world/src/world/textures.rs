//! The textures a world's materials wear: each a name given pixels, as
//! bytes or as a texture of the device, and filled on the device when the
//! world next renders.

use bevy::app::AppLabel;
use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::prelude::*;
use bevy::render::RenderApp;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat, TextureUsages};
use bevy::render::texture::GpuImage;
use sigil_core::{Error, Result};

use super::World;
use super::finish::Finish;
use crate::exchange::levels;
use crate::texel::Texel;

/// A texture a material wears, under its name.
pub(super) struct Worn {
    pub(super) handle: Handle<Image>,
    pub(super) width: u32,
    pub(super) height: u32,
    pub(super) texel: Texel,
    /// The texture on the device, once the renderer has made it.
    pub(super) texture: Option<wgpu::Texture>,
}

/// Pixels a texture has been given and does not hold yet.
pub(super) enum Pixels {
    Bytes(Vec<u8>),
    Texture(wgpu::TextureView),
}

impl World {
    /// Gives a texture name its pixels: `width * height` of red, green,
    /// blue and alpha, a byte each, top row first, read as `texel` says;
    /// colour is sRGB with its coverage apart. A name set again shows its
    /// new pixels from the next render.
    pub fn set_texture(&mut self, name: &str, width: u32, height: u32, rgba: Vec<u8>, texel: Texel) -> Result<()> {
        if width == 0 || height == 0 || rgba.len() != width as usize * height as usize * 4 {
            return Err(Error::new(format!(
                "the texture '{name}' is {width} by {height}, which is not what {} bytes hold",
                rgba.len()
            )));
        }
        self.shape(name, width, height, texel);
        let _ = self.waiting.insert(name.to_owned(), Pixels::Bytes(rgba));
        Ok(())
    }

    /// Gives a texture name the pixels of a texture of the world's device,
    /// at that texture's size, with no copy off the device.
    ///
    /// `from` holds what a composition leaves: for [`Texel::Color`], sRGB
    /// colour multiplied by its coverage; for [`Texel::Data`], numbers as
    /// they are. It is read when the world next renders, so it must hold
    /// its pixels until then.
    pub fn set_texture_from(&mut self, name: &str, from: &wgpu::TextureView, texel: Texel) {
        let (width, height) = (from.texture().width(), from.texture().height());
        self.shape(name, width, height, texel);
        let _ = self.waiting.insert(name.to_owned(), Pixels::Texture(from.clone()));
    }

    /// Makes a name stand for a texture of a size and a kind, keeping the
    /// one it has when that is what it is already.
    fn shape(&mut self, name: &str, width: u32, height: u32, texel: Texel) {
        if let Some(worn) = self.textures.get(name)
            && (worn.width, worn.height, worn.texel) == (width, height, texel)
        {
            return;
        }
        // The texture has no pixels of its own: the renderer makes it
        // empty, and it is filled on the device, each smaller level from
        // the one above.
        let mut image = Image::new_uninit(
            Extent3d {
                width,
                height,
                depth_or_array_layers: 1,
            },
            TextureDimension::D2,
            match texel {
                Texel::Color => TextureFormat::Rgba8UnormSrgb,
                Texel::Data => TextureFormat::Rgba8Unorm,
            },
            RenderAssetUsages::RENDER_WORLD,
        );
        image.texture_descriptor.mip_level_count = levels(width, height);
        image.texture_descriptor.usage =
            TextureUsages::TEXTURE_BINDING | TextureUsages::RENDER_ATTACHMENT | TextureUsages::COPY_DST;
        if texel == Texel::Color {
            // Colour is given as its encoded numbers and averaged as light.
            image.texture_descriptor.view_formats = &[TextureFormat::Rgba8Unorm];
        }
        // A surface seen from the side or from far away reads from the
        // smaller levels, along the direction it is squeezed in.
        image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
            address_mode_u: ImageAddressMode::ClampToEdge,
            address_mode_v: ImageAddressMode::ClampToEdge,
            mag_filter: ImageFilterMode::Linear,
            min_filter: ImageFilterMode::Linear,
            mipmap_filter: ImageFilterMode::Linear,
            anisotropy_clamp: 16,
            ..default()
        });
        let world = self.apps.main.world_mut();
        match self.textures.get_mut(name) {
            Some(worn) => {
                let _ = world.resource_mut::<Assets<Image>>().insert(worn.handle.id(), image);
                (worn.width, worn.height, worn.texel, worn.texture) = (width, height, texel, None);
                // A material shows the texture a name now stands for once
                // the material itself is seen to have changed.
                let mut materials = world.resource_mut::<Assets<Finish>>();
                for placed in self.objects.values() {
                    let wears = placed.described.material.textures().any(|worn| worn == name);
                    if !wears {
                        continue;
                    }
                    for handle in placed.materials() {
                        if let Some(material) = materials.get_mut(handle.id()) {
                            let _ = material.into_inner();
                        }
                    }
                }
            }
            None => {
                let _ = self.anew.insert(name.to_owned());
                let handle = world.resource_mut::<Assets<Image>>().add(image);
                let _ = self.textures.insert(
                    name.to_owned(),
                    Worn {
                        handle,
                        width,
                        height,
                        texel,
                        texture: None,
                    },
                );
            }
        }
    }

    /// Fills every texture that has been given pixels since the last
    /// render, and what is made of the scene's panorama where that has
    /// changed, the renderer making first those it has not made yet.
    pub(super) fn fill(&mut self) -> Result<()> {
        if self.waiting.is_empty() && !self.surroundings.filtering() {
            return Ok(());
        }
        if self.textures.values().any(|worn| worn.texture.is_none()) || self.surroundings.unmade() {
            // The renderer makes a texture in the step after the one it
            // hears of it in; what that step draws is drawn over.
            self.apps.update();
            let made = self
                .apps
                .sub_apps
                .get(&RenderApp.intern())
                .and_then(|app| app.world().get_resource::<RenderAssets<GpuImage>>());
            for worn in self.textures.values_mut().filter(|worn| worn.texture.is_none()) {
                worn.texture = made
                    .and_then(|made| made.get(worn.handle.id()))
                    .map(|made| (*made.texture).clone());
            }
            self.surroundings.panorama_made(&self.apps);
        }
        let mut encoder = self.device.create_command_encoder(&wgpu::CommandEncoderDescriptor {
            label: Some("sigil world textures"),
        });
        for (name, pixels) in self.waiting.drain() {
            let Some(worn) = self.textures.get(&name) else {
                continue;
            };
            let Some(texture) = &worn.texture else {
                return Err(Error::new(format!("the renderer made no texture for '{name}' to be filled")));
            };
            match pixels {
                Pixels::Bytes(rgba) => self.queue.write_texture(
                    texture.as_image_copy(),
                    &rgba,
                    wgpu::TexelCopyBufferLayout {
                        offset: 0,
                        bytes_per_row: Some(worn.width * 4),
                        rows_per_image: Some(worn.height),
                    },
                    wgpu::Extent3d {
                        width: worn.width,
                        height: worn.height,
                        depth_or_array_layers: 1,
                    },
                ),
                Pixels::Texture(from) => self.exchange.fill(&self.device, &mut encoder, &from, texture, worn.texel),
            }
            self.exchange.smaller_levels(&self.device, &mut encoder, texture, worn.texel);
        }
        self.surroundings.fill(&self.device, &mut encoder, &self.exchange, &self.textures)?;
        let _ = self.queue.submit([encoder.finish()]);
        Ok(())
    }

    /// Whether a texture name has been given pixels.
    pub fn has_texture(&self, name: &str) -> bool {
        self.textures.contains_key(name)
    }

    /// Forgets every texture `keep` does not answer for, but the panorama
    /// the scene rendered last has for its environment. A scene rendered
    /// afterwards that still wears a forgotten texture is refused.
    pub fn retain_textures(&mut self, mut keep: impl FnMut(&str) -> bool) {
        let environment = self.described.as_ref().and_then(|scene| scene.environment.as_ref());
        let panorama = environment.map(|environment| environment.texture.as_str());
        self.textures.retain(|name, _| keep(name) || panorama == Some(name));
        self.waiting.retain(|name, _| self.textures.contains_key(name));
        self.surroundings.retain(self.apps.main.world_mut(), &self.textures);
    }
}
