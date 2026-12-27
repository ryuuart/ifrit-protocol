//! From where a scene is seen, how, and what surrounds it, told to the
//! renderer.

use bevy::camera::{ClearColorConfig, Exposure, Hdr};
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::ShadowFilteringMethod;
use bevy::light::cluster::ClusterConfig;
use bevy::post_process::bloom::Bloom;
use bevy::prelude::*;

use super::World;
use super::shadows::Sight;
use super::surroundings::weighed;
use crate::scene::{self, Setting, Tonemap};

impl World {
    /// Has the scene be seen through a camera that is where it says in the
    /// scene itself, changing only what differs from the one before it.
    /// `deep` tells whether there is a light that asks how deep the scene is, and
    /// `reaching` whether there is one that reaches only a part of it, which is
    /// one of those.
    pub(super) fn look(&mut self, camera: scene::Camera, deep: bool, reaching: bool) {
        let world = self.apps.main.world_mut();
        let sight = world.resource::<Sight>();
        let before = sight.camera.as_ref();
        if (before, sight.deep, sight.reaching) == (Some(&camera), deep, reaching) {
            return;
        }
        let lens = |camera: &scene::Camera| (camera.fov, camera.near, camera.far, camera.orthographic);
        let place = |camera: &scene::Camera| (camera.position, camera.target, camera.up);
        let refocused = before.map(lens) != Some(lens(&camera));
        let moved = before.map(place) != Some(place(&camera));

        let mut entity = world.entity_mut(self.camera);
        if moved {
            entity.insert(camera.transform());
        }
        if refocused {
            entity.insert(camera.projection());
        }
        // Those of a view with such lights lie as deep as the scene does, which is
        // worked out within the step.
        if !reaching {
            entity.insert(ClusterConfig::Single);
        }
        world.insert_resource(Sight { camera: Some(camera), deep, reaching });
    }

    /// Says whether a light casts soft shadows, which the shader of every
    /// surface has a part for that costs one without them something as well.
    ///
    /// workaround: the renderer tells the pipelines of a view apart by its
    /// `MeshPipelineKey`, which has no name for anything of a caller's. The key
    /// a material adds is the material's, and every one would be written anew
    /// when a scene's first soft shadow comes. How shadows are filtered is in
    /// the view's, and of its ways the one that goes by the frames before is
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
                ClearColorConfig::Custom(cleared(setting));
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
            world.entity_mut(self.camera).insert((light, weighed(setting.environment.as_ref())));
        }

        self.setting = Some(setting.clone());
    }
}

/// What a frame is filled with before anything is drawn: the background as the
/// frame holds it, multiplied by its coverage.
fn cleared(setting: &Setting) -> Color {
    let sigil_core::Color { r, g, b, a } = setting.background;
    let held = if setting.bloom.is_some() { color(setting.background).to_linear() } else { LinearRgba::new(r, g, b, a) };
    Color::LinearRgba(LinearRgba { alpha: a, ..held * a })
}

pub(super) fn color(color: sigil_core::Color) -> Color {
    Color::srgba(color.r, color.g, color.b, color.a)
}
