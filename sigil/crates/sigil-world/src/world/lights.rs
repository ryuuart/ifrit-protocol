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

pub(super) fn spawn_light(world: &mut bevy::ecs::world::World, light: &Light) -> Entity {
    match light {
        Light::Directional {
            direction,
            color: tint,
            illuminance,
            shadows: casts,
        } => world
            .spawn((
                DirectionalLight {
                    color: color(*tint),
                    illuminance: *illuminance,
                    shadow_maps_enabled: *casts,
                    shadow_normal_bias: shadows::LIFT,
                    shadow_depth_bias: shadows::NUDGE,
                    ..default()
                },
                Transform::IDENTITY.looking_to(Vec3::from(*direction), up_for(Vec3::from(*direction))),
            ))
            .id(),
        Light::Point {
            position,
            color: tint,
            intensity,
            range,
            radius,
            shadows: casts,
        } => world
            .spawn((
                PointLight {
                    color: color(*tint),
                    intensity: *intensity,
                    range: range.unwrap_or(ENDLESS),
                    radius: *radius,
                    shadow_maps_enabled: *casts,
                    shadow_normal_bias: shadows::LIFT,
                    shadow_depth_bias: shadows::NUDGE,
                    shadow_map_near_z: shadows::NEAREST,
                    ..default()
                },
                Transform::from_translation(Vec3::from(*position)),
            ))
            .id(),
        Light::Spot {
            position,
            target,
            color: tint,
            intensity,
            range,
            inner_cone_angle,
            outer_cone_angle,
            radius,
            shadows: casts,
        } => {
            let toward = Vec3::from(*target) - Vec3::from(*position);
            world
                .spawn((
                    SpotLight {
                        color: color(*tint),
                        intensity: *intensity,
                        range: range.unwrap_or(ENDLESS),
                        radius: *radius,
                        outer_angle: *outer_cone_angle,
                        inner_angle: *inner_cone_angle,
                        shadow_maps_enabled: *casts,
                        shadow_normal_bias: shadows::LIFT,
                        shadow_depth_bias: shadows::NUDGE,
                        shadow_map_near_z: shadows::NEAREST,
                        ..default()
                    },
                    Transform::from_translation(Vec3::from(*position)).looking_to(toward, up_for(toward)),
                ))
                .id()
        }
        Light::Rect {
            position,
            target,
            width,
            height,
            color: tint,
            intensity,
            range,
        } => {
            // The renderer's rectangle lights along its own -z, which is the
            // way a thing that looks at something is turned.
            let toward = Vec3::from(*target) - Vec3::from(*position);
            world
                .spawn((
                    RectLight {
                        color: color(*tint),
                        intensity: *intensity,
                        range: range.unwrap_or(ENDLESS),
                        width: *width,
                        height: *height,
                    },
                    Transform::from_translation(Vec3::from(*position)).looking_to(toward, up_for(toward)),
                ))
                .id()
        }
    }
}

/// An up direction that is never along `direction`, so that looking along
/// it is always defined. It is the scene's own for every direction but
/// straight up and straight down, or a light that leans past one would turn
/// about.
fn up_for(direction: Vec3) -> Vec3 {
    let way = direction.normalize_or(Vec3::NEG_Z);
    if way.xz().length() < 1.0e-6 { Vec3::Z } else { Vec3::Y }
}
