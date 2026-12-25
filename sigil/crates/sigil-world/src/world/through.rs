//! The frame behind a body of glass, as its shader is handed it.

use bevy::pbr::ViewTransmissionTexture;
use bevy::prelude::*;
use bevy::render::render_resource::{TextureDescriptor, TextureDimension, TextureUsages};
use bevy::render::renderer::RenderDevice;
use bevy::render::texture::TextureCache;
use bevy::render::{Render, RenderApp, RenderSystems};

use crate::exchange::{COLOUR, NUMBERS};

/// Has the copy of the frame that glass is seen through be read as light.
pub(super) struct ThroughPlugin;

impl Plugin for ThroughPlugin {
    fn build(&self, app: &mut App) {
        if let Some(renderer) = app.get_sub_app_mut(RenderApp) {
            let _ = renderer.add_systems(
                Render,
                read_as_light.after(RenderSystems::PrepareResourcesFlush).before(RenderSystems::PrepareBindGroups),
            );
        }
    }
}

/// workaround: the renderer copies the frame into a texture of the frame's own
/// format, and one that holds encoded colour would be blurred by rough glass
/// as the encoded numbers. A copy in the format that encodes the same numbers
/// is decoded by the device where it is read, so what is mixed there is light.
/// The renderer has no word for the format of its copy and has made it by then:
/// it stays on the device, unused, for as long as glass is shown.
fn read_as_light(
    mut copies: Query<&mut ViewTransmissionTexture>,
    mut textures: ResMut<TextureCache>,
    device: Res<RenderDevice>,
) {
    for mut copy in &mut copies {
        if copy.texture.format() != NUMBERS {
            continue;
        }
        let decoded = textures.get(
            &device,
            TextureDescriptor {
                label: Some("the frame behind glass"),
                size: copy.texture.size(),
                mip_level_count: 1,
                sample_count: 1,
                dimension: TextureDimension::D2,
                format: COLOUR,
                usage: TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST,
                view_formats: &[],
            },
        );
        copy.texture = decoded.texture;
        copy.view = decoded.default_view;
    }
}
