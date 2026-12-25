//! From where a scene is seen, how, and what surrounds it, told to the
//! renderer.

use bevy::camera::{ClearColorConfig, Exposure, Hdr, ScalingMode};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::ShadowFilteringMethod;
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;

use super::World;
use super::shadows::Sight;
use crate::scene::{self, Setting, Tonemap};

impl World {
    /// Has the scene be seen through a camera that is where it says in the
    /// scene itself, changing only what differs from the one before it.
    /// `deep` tells whether there is a light that asks how deep the scene is.
    pub(super) fn look(&mut self, camera: scene::Camera, deep: bool) {
        let world = self.apps.main.world_mut();
        let sight = world.resource::<Sight>();
        let before = sight.camera.as_ref();
        if (before, sight.deep) == (Some(&camera), deep) {
            return;
        }
        let lens = |camera: &scene::Camera| (camera.fov, camera.near, camera.far, camera.orthographic);
        let place = |camera: &scene::Camera| (camera.position, camera.target, camera.up);
        let refocused = before.map(lens) != Some(lens(&camera));
        let moved = before.map(place) != Some(place(&camera));

        let mut entity = world.entity_mut(self.camera);
        if moved {
            let transform = Transform::from_translation(Vec3::from(camera.position));
            entity.insert(transform.looking_at(Vec3::from(camera.target), Vec3::from(camera.up)));
        }
        if refocused {
            entity.insert(match camera.orthographic {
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
            });
        }
        world.insert_resource(Sight { camera: Some(camera), deep });
    }

    /// Says whether a light casts soft shadows, which the shader of every
    /// surface has a part for that costs one without them something as well.
    ///
    /// workaround: the renderer tells the pipelines of a view apart by what it
    /// knows of a view and has no room for more. How shadows are filtered is
    /// one of those, and of its ways the one that goes by the frames before is
    /// of no use here, so it stands for that part (`finish.rs`).
    pub(super) fn soften(&mut self, soft: bool) {
        let filter = if soft { ShadowFilteringMethod::Temporal } else { ShadowFilteringMethod::Gaussian };
        let mut entity = self.apps.main.world_mut().entity_mut(self.camera);
        if entity.get::<ShadowFilteringMethod>() != Some(&filter) {
            entity.insert(filter);
        }
    }

    /// Has the frame be shown as a setting says, changing only what differs
    /// from the one before it.
    pub(super) fn see(&mut self, setting: &Setting) {
        let before = self.setting.as_ref();
        if before == Some(setting) {
            return;
        }
        let world = self.apps.main.world_mut();

        if before.map(|before| (&before.background, before.exposure, &before.bloom, before.tonemap))
            != Some((&setting.background, setting.exposure, &setting.bloom, setting.tonemap))
        {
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
            entity.insert((tonemapping, exposure));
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

        self.setting = Some(setting.clone());
    }
}

pub(super) fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}
