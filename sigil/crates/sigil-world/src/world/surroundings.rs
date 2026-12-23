//! The ambient light of a scene: surroundings of one colour, mirrored and
//! scattered by every surface.

use bevy::app::{AppLabel, SubApps};
use bevy::asset::RenderAssetUsages;
use bevy::light::{EnvironmentMapLight, GlobalAmbientLight};
use bevy::prelude::*;
use bevy::render::RenderApp;
use bevy::render::render_asset::RenderAssets;
use bevy::render::render_resource::{
    Extent3d, TextureDimension, TextureFormat, TextureUsages, TextureViewDescriptor, TextureViewDimension,
};
use bevy::render::texture::GpuImage;
use sigil_core::{Error, Result};

use crate::scene::Ambient;

/// The sides of a cube, each one texel.
const SIDES: u32 = 6;

/// Surroundings that are the same colour whichever way they are looked at.
///
/// workaround: the renderer's own ambient light goes through a fit made for
/// what a surface mirrors, which loses more than half of what a pale one
/// scatters. Surroundings come back from a white surface whole.
pub(super) struct Surroundings {
    handle: Handle<Image>,
    /// The cube on the device, once the renderer has made it.
    texture: Option<wgpu::Texture>,
}

impl Surroundings {
    /// Names the cube to a renderer that has not taken a step yet, which
    /// then makes it in its first, so the first frame drawn has it.
    pub(super) fn new(world: &mut bevy::ecs::world::World) -> Self {
        world.insert_resource(GlobalAmbientLight::NONE);
        let mut image = Image::new(
            Extent3d {
                width: 1,
                height: 1,
                depth_or_array_layers: SIDES,
            },
            TextureDimension::D2,
            vec![255; SIDES as usize * 4],
            TextureFormat::Rgba8UnormSrgb,
            RenderAssetUsages::RENDER_WORLD,
        );
        image.texture_descriptor.usage = TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST;
        image.texture_view_descriptor = Some(TextureViewDescriptor {
            dimension: Some(TextureViewDimension::Cube),
            ..default()
        });
        Self {
            handle: world.resource_mut::<Assets<Image>>().add(image),
            texture: None,
        }
    }

    /// Takes hold of the cube once the renderer has made it.
    pub(super) fn made(&mut self, apps: &SubApps) -> Result<()> {
        self.texture = apps
            .sub_apps
            .get(&RenderApp.intern())
            .and_then(|app| app.world().get_resource::<RenderAssets<GpuImage>>())
            .and_then(|made| made.get(self.handle.id()))
            .map(|made| (*made.texture).clone());
        match self.texture {
            Some(_) => Ok(()),
            None => Err(Error::new("the renderer made no texture for a scene's ambient light")),
        }
    }

    /// The light a camera sees by under `ambient`. The cube is coloured on
    /// the device, ahead of whatever is submitted next, so a colour is seen
    /// in the frame it is given for.
    pub(super) fn light(&self, queue: &wgpu::Queue, ambient: &Ambient) -> EnvironmentMapLight {
        if let Some(texture) = &self.texture {
            let byte = |part: f32| (part.clamp(0.0, 1.0) * 255.0).round() as u8;
            let color = ambient.color;
            let texel = [byte(color.r), byte(color.g), byte(color.b), 255];
            queue.write_texture(
                texture.as_image_copy(),
                &texel.repeat(SIDES as usize),
                wgpu::TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(4),
                    rows_per_image: Some(1),
                },
                texture.size(),
            );
        }
        EnvironmentMapLight {
            diffuse_map: self.handle.clone(),
            specular_map: self.handle.clone(),
            intensity: ambient.brightness,
            ..default()
        }
    }
}
