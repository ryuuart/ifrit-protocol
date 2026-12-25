//! The lights of a scene made into the renderer's.

use std::collections::HashSet;
use std::f32::consts::FRAC_PI_4;

use bevy::light::SunDisk;
use bevy::pbr::{BinUnpackingBindGroups, UniformAllocationBindGroups};
use bevy::prelude::*;
use bevy::render::view::ExtractedView;
use bevy::render::{Render, RenderApp, RenderSystems};

use super::view::color;
use super::shadows;
use crate::scene::{Light, Shadows};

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

/// Has an entity give the light of a scene's, in a frame that may be `finer`
/// than what it is shown as. One that gives a light of
/// another kind is to be exchanged first.
///
/// The renderer's own soft shadows stay off: a light with a size has those of
/// this crate's shader, which is told of it by [`shadows::nudge`].
pub(super) fn light_up(entity: &mut EntityWorldMut<'_>, light: &Light, finer: bool) {
    let casts = light.shadows();
    let shadows = casts.unwrap_or_default();
    let casts = casts.is_some();
    match *light {
        Light::Directional { color: tint, illuminance, angular_size, .. } => {
            let sun = DirectionalLight {
                color: color(tint),
                illuminance,
                shadow_maps_enabled: casts,
                shadow_normal_bias: shadows::lift(shadows, angular_size > 0.0),
                shadow_depth_bias: shadows::nudge(shadows, angular_size > 0.0, finer),
                ..default()
            };
            entity.insert((sun, SunDisk { angular_size, ..default() }));
        }
        Light::Point { color: tint, intensity, range, radius, .. } => {
            entity.insert(PointLight {
                color: color(tint),
                intensity,
                range: range.unwrap_or(ENDLESS),
                radius,
                shadow_maps_enabled: casts,
                shadow_normal_bias: shadows::lift(shadows, radius > 0.0),
                shadow_depth_bias: shadows::nudge(shadows, radius > 0.0, finer),
                shadow_map_near_z: shadows::nearest(radius, FRAC_PI_4),
                ..default()
            });
        }
        Light::Spot { color: tint, intensity, range, inner_cone_angle, outer_cone_angle, radius, .. } => {
            entity.insert(SpotLight {
                color: color(tint),
                intensity,
                range: range.unwrap_or(ENDLESS),
                radius,
                outer_angle: outer_cone_angle,
                inner_angle: inner_cone_angle,
                shadow_maps_enabled: casts,
                shadow_normal_bias: shadows::lift(shadows, radius > 0.0),
                shadow_depth_bias: shadows::nudge(shadows, radius > 0.0, finer),
                shadow_map_near_z: shadows::nearest(radius, outer_cone_angle),
                ..default()
            });
        }
        Light::Rect { width, height, color: tint, intensity, range, .. } => {
            let range = marked(range.unwrap_or(ENDLESS), casts.then_some(shadows));
            entity.insert(RectLight { color: color(tint), intensity, range, width, height });
            shade_rectangle(entity, casts.then_some(shadows), range, finer);
        }
        // workaround: the renderer has no disc of light. Its rectangle's height
        // goes to the shader as it is, so one less than nothing says there that
        // it is a disc in a square so high. The renderer spreads the lumens
        // over the square, by its height as it is.
        Light::Disk { radius, color: tint, intensity, range, .. } => {
            let range = marked(range.unwrap_or(ENDLESS), casts.then_some(shadows));
            let (width, height) = (2.0 * radius, -2.0 * radius);
            entity.insert(RectLight { color: color(tint), intensity: -intensity / FRAC_PI_4, range, width, height });
            shade_rectangle(entity, casts.then_some(shadows), range, finer);
        }
    }
}

/// How far a rectangle of light reaches, off by less than could be seen, which
/// tells it apart from another in the same place whose shadows are other ones or
/// none.
///
/// workaround: the renderer keeps nothing of a rectangle beside what it is lit
/// by that its shader could find the lamp that has its shadows with. Where it is is
/// not enough: two that shine from both faces of one panel share that.
fn marked(range: f32, shadows: Option<Shadows>) -> f32 {
    let mark = shadows.map_or(0, |Shadows { samples, normal_bias }| {
        let lifted = normal_bias.unwrap_or(-1.0);
        1 + samples.wrapping_mul(31).wrapping_add(lifted.to_bits().wrapping_mul(0x9e37_79b1) >> 16) % 255
    });
    f32::from_bits(range.min(f32::MAX / 2.0).to_bits() + mark)
}

/// Has a rectangle of light cast shadows, or none.
///
/// workaround: the renderer has no shadow map for a rectangle, and has one for
/// a lamp. So a rectangle that casts shadows holds a black lamp in its middle,
/// by whose map the shader finds what stands in its way, and whose range is the
/// rectangle's own. The lamp is an entity
/// of its own, since the renderer finds a light by its entity.
fn shade_rectangle(entity: &mut EntityWorldMut<'_>, shadows: Option<Shadows>, range: f32, finer: bool) {
    let held = entity.get::<Children>().and_then(|children| children.first().copied());
    let Some(shadows) = shadows else {
        entity.despawn_related::<Children>();
        return;
    };
    let lamp = PointLight {
        color: Color::BLACK,
        range,
        shadow_maps_enabled: true,
        shadow_normal_bias: shadows::lift(shadows, true),
        shadow_depth_bias: shadows::nudge(shadows, true, finer),
        shadow_map_near_z: shadows::nearest(0.0, FRAC_PI_4),
        ..default()
    };
    match held {
        Some(held) => entity.world_scope(|world| {
            world.entity_mut(held).insert(lamp);
        }),
        None => {
            entity.with_child((lamp, Transform::IDENTITY));
        }
    }
}

/// Whether an entity gives a light of the kind of one of a scene's.
pub(super) fn of_kind(entity: &EntityWorldMut<'_>, light: &Light) -> bool {
    match light {
        Light::Directional { .. } => entity.contains::<DirectionalLight>(),
        Light::Point { .. } => entity.contains::<PointLight>(),
        Light::Spot { .. } => entity.contains::<SpotLight>(),
        Light::Rect { .. } | Light::Disk { .. } => entity.contains::<RectLight>(),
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
        Light::Spot { position, target, .. }
        | Light::Rect { position, target, .. }
        | Light::Disk { position, target, .. } => {
            let position = Vec3::from(*position);
            (Some(position), Vec3::from(*target) - position)
        }
    };
    let turned = |way: Vec3| space.affine().transform_vector3(way);
    let position = position.map_or(Vec3::ZERO, |position| space.transform_point(position));
    Transform::from_translation(position).looking_to(turned(toward), turned(up_for(toward)))
}

/// An up direction that is never along `direction`. It is the scene's own for
/// every direction but straight up and straight down, or a light that leans
/// past one would turn about. `Transform::looking_to` has an answer where the
/// two are along each other, by which the width of a rectangle that shines
/// straight down would lie along z and not along x.
fn up_for(direction: Vec3) -> Vec3 {
    let way = direction.normalize_or(Vec3::NEG_Z);
    if way.xz().length() < 1.0e-6 { Vec3::Z } else { Vec3::Y }
}
