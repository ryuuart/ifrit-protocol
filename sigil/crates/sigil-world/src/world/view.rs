//! From where a scene is seen, how, and by what light, told to the renderer.

use bevy::camera::{ClearColorConfig, Exposure, Hdr, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;

use super::World;
use super::lights::spawn_light;
use super::shadows::Sight;
use crate::scene::{Light, Setting, Tonemap};

impl World {
    /// Has the camera and the lights be those of a setting, changing only
    /// what differs from the one before it.
    pub(super) fn see(&mut self, setting: &Setting) {
        let before = self.setting.as_ref();
        if before == Some(setting) {
            return;
        }
        let world = self.apps.main.world_mut();

        if before.map(|before| (&before.camera, &before.background, before.exposure, &before.bloom, before.tonemap))
            != Some((&setting.camera, &setting.background, setting.exposure, &setting.bloom, setting.tonemap))
        {
            let camera = &setting.camera;
            let transform = Transform::from_translation(Vec3::from(camera.position))
                .looking_at(Vec3::from(camera.target), Vec3::from(camera.up));
            let projection = match camera.orthographic {
                Some(height) => Projection::Orthographic(OrthographicProjection {
                    near: camera.near,
                    far: camera.far,
                    scaling_mode: ScalingMode::FixedVertical { viewport_height: height },
                    ..OrthographicProjection::default_3d()
                }),
                None => Projection::Perspective(PerspectiveProjection {
                    fov: camera.fov,
                    near: camera.near,
                    far: camera.far,
                    ..default()
                }),
            };
            let tonemapping = match setting.tonemap {
                Tonemap::None => Tonemapping::None,
                Tonemap::Reinhard => Tonemapping::Reinhard,
                Tonemap::ReinhardLuminance => Tonemapping::ReinhardLuminance,
                Tonemap::Aces => Tonemapping::AcesFitted,
                Tonemap::AgX => Tonemapping::AgX,
                Tonemap::Tony => Tonemapping::TonyMcMapface,
                Tonemap::Neutral => Tonemapping::KhronosPbrNeutral,
            };
            let mut entity = world.entity_mut(self.camera);
            // The renderer counts exposure in stops, each half the light.
            let exposure = Exposure {
                ev100: Exposure::default().ev100 - setting.exposure.log2(),
            };
            entity.insert((transform, projection, tonemapping, exposure));
            entity.get_mut::<Camera>().expect("the camera entity has a camera").clear_color =
                ClearColorConfig::Custom(color(setting.background));
            // A bloom spreads light that is brighter than white, so the frame
            // keeps such light until the bloom is over, and the tone curve is
            // drawn over all of it. With no bloom each surface is brought into
            // range as it is drawn, and what is not lit keeps its colour.
            match setting.bloom {
                Some(intensity) => {
                    let bloom = Bloom {
                        intensity,
                        ..Bloom::NATURAL
                    };
                    entity.insert((bloom, Hdr));
                }
                None => {
                    entity.remove::<(Bloom, Hdr)>();
                }
            }
        }

        if before.map(|before| (&before.ambient, &before.environment)) != Some((&setting.ambient, &setting.environment)) {
            let light = self.surroundings.light(&self.queue, &setting.ambient);
            world.entity_mut(self.camera).insert(light);
        }

        if before.map(|before| &before.lights) != Some(&setting.lights) {
            for entity in self.lights.drain(..) {
                world.despawn(entity);
            }
            for light in &setting.lights {
                self.lights.push(spawn_light(world, light));
            }
        }

        // A sun that casts no shadows asks nothing of how deep the scene is.
        let deep = setting.lights.iter().any(|light| !matches!(light, Light::Directional { shadows: false, .. }));
        world.insert_resource(Sight { camera: setting.camera.clone(), deep });
        self.setting = Some(setting.clone());
    }
}

pub(super) fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}
