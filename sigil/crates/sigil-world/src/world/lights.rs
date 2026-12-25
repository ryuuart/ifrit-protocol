//! The lights of a scene made into the renderer's.

use std::collections::HashSet;

use bevy::pbr::{BinUnpackingBindGroups, UniformAllocationBindGroups};
use bevy::prelude::*;
use bevy::render::view::ExtractedView;
use bevy::render::{Render, RenderApp, RenderSystems};

use super::view::color;
use super::shadows;
use crate::scene::Light;

/// How far a light with no range of its own is told to reach. The renderer
/// takes some light off all the way to where it ends, which this is far
/// enough away for no scene to show.
pub(super) const ENDLESS: f32 = 1.0e7;

/// Has the renderer let go of what it held for the shadows of a light that is
/// gone.
///
/// workaround: the renderer keeps groups of buffers for every view that a
/// frame was ever drawn from, and each map of a light's shadows is one. It
/// drops the buffers themselves with the view but never these, which hold
/// them, so lights that come and go would take more of the device with every
/// one.
pub(super) struct ForgetPlugin;

impl Plugin for ForgetPlugin {
    fn build(&self, app: &mut App) {
        if let Some(renderer) = app.get_sub_app_mut(RenderApp) {
            renderer.add_systems(Render, forget.in_set(RenderSystems::Prepare));
        }
    }
}

fn forget(
    views: Query<&ExtractedView>,
    unpacking: Option<ResMut<BinUnpackingBindGroups>>,
    allocating: Option<ResMut<UniformAllocationBindGroups>>,
) {
    let views: HashSet<_> = views.iter().map(|view| view.retained_view_entity).collect();
    if let Some(mut unpacking) = unpacking {
        unpacking.retain(|key, _| views.contains(&key.view));
    }
    if let Some(mut allocating) = allocating {
        allocating.retain(|key, _| views.contains(&key.view));
    }
}

/// Has an entity give the light of a scene's. One that gives a light of
/// another kind is to be exchanged first.
pub(super) fn light_up(entity: &mut EntityWorldMut<'_>, light: &Light) {
    match *light {
        Light::Directional { color: tint, illuminance, shadows: casts, .. } => entity.insert(DirectionalLight {
            color: color(tint),
            illuminance,
            shadow_maps_enabled: casts,
            shadow_normal_bias: shadows::LIFT,
            shadow_depth_bias: shadows::NUDGE,
            ..default()
        }),
        Light::Point { color: tint, intensity, range, radius, shadows: casts, .. } => entity.insert(PointLight {
            color: color(tint),
            intensity,
            range: range.unwrap_or(ENDLESS),
            radius,
            shadow_maps_enabled: casts,
            shadow_normal_bias: shadows::LIFT,
            shadow_depth_bias: shadows::NUDGE,
            shadow_map_near_z: shadows::NEAREST,
            ..default()
        }),
        Light::Spot {
            color: tint,
            intensity,
            range,
            inner_cone_angle,
            outer_cone_angle,
            radius,
            shadows: casts,
            ..
        } => entity.insert(SpotLight {
            color: color(tint),
            intensity,
            range: range.unwrap_or(ENDLESS),
            radius,
            outer_angle: outer_cone_angle,
            inner_angle: inner_cone_angle,
            shadow_maps_enabled: casts,
            shadow_normal_bias: shadows::LIFT,
            shadow_depth_bias: shadows::NUDGE,
            shadow_map_near_z: shadows::NEAREST,
            ..default()
        }),
        Light::Rect { width, height, color: tint, intensity, range, .. } => entity.insert(RectLight {
            color: color(tint),
            intensity,
            range: range.unwrap_or(ENDLESS),
            width,
            height,
        }),
    };
}

/// Whether an entity gives a light of the kind of one of a scene's.
pub(super) fn of_kind(entity: &EntityWorldMut<'_>, light: &Light) -> bool {
    match light {
        Light::Directional { .. } => entity.contains::<DirectionalLight>(),
        Light::Point { .. } => entity.contains::<PointLight>(),
        Light::Spot { .. } => entity.contains::<SpotLight>(),
        Light::Rect { .. } => entity.contains::<RectLight>(),
    }
}

/// Where a light is in the scene and which way it shines, held in some space.
///
/// It is moved and turned by what holds it, and not scaled: the renderer would
/// take the scale of a transform for the light's own.
pub(super) fn aimed(light: &Light, space: &GlobalTransform) -> Transform {
    let (position, toward) = match light {
        // Where parallel light is from is nowhere, whatever holds it.
        Light::Directional { direction, .. } => (None, Vec3::from(*direction)),
        Light::Point { position, .. } => {
            return Transform::from_translation(space.transform_point(Vec3::from(*position)));
        }
        // The renderer's rectangle lights along its own -z, which is the
        // way a thing that looks at something is turned.
        Light::Spot { position, target, .. } | Light::Rect { position, target, .. } => {
            let position = Vec3::from(*position);
            (Some(position), Vec3::from(*target) - position)
        }
    };
    let turned = |way: Vec3| space.affine().transform_vector3(way);
    let position = position.map_or(Vec3::ZERO, |position| space.transform_point(position));
    Transform::from_translation(position).looking_to(turned(toward), turned(up_for(toward)))
}

/// An up direction that is never along `direction`, so that looking along
/// it is always defined. It is the scene's own for every direction but
/// straight up and straight down, or a light that leans past one would turn
/// about.
fn up_for(direction: Vec3) -> Vec3 {
    let way = direction.normalize_or(Vec3::NEG_Z);
    if way.xz().length() < 1.0e-6 { Vec3::Z } else { Vec3::Y }
}
