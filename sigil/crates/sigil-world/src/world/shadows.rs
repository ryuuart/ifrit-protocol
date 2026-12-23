//! How the shadows of a scene's lights are set, so that they come out the
//! same whatever unit the scene's lengths are in.
//!
//! The renderer's own settings are lengths that suit a scene in metres.
//! Those here are counted in what grows with the scene: the texels of a
//! shadow map where it falls, how far the camera is from what it looks at
//! and how far back the scene goes.

use bevy::light::{CascadeShadowConfig, CascadeShadowConfigBuilder};
use bevy::math::Vec3;

use super::describe::Placed;
use crate::scene::{Camera, Mesh, Object};

/// How far a surface is lifted off itself, along the way it faces, before
/// it is looked for in a shadow map. The renderer counts it in diagonals of
/// a texel of the map, and it is as many as the map is blurred over, so
/// that no texel of a surface shades its neighbour.
pub(super) const LIFT: f32 = 1.8;

/// How far a surface is brought toward the light as well: a length, which
/// the lift leaves nothing for.
pub(super) const NUDGE: f32 = 0.0;

/// How close to a lamp or a spot a body still casts its shadow: closer than
/// anything in a scene. A shadow map holds how near a body is as a fraction
/// of this, in numbers as fine for a small one as for a large.
pub(super) const NEAREST: f32 = 1.0e-6;

/// How the shadows of a sun are shared out over the depth of a view: the
/// first of its maps as deep as what the camera looks at, or half as deep as
/// the scene where that is less, and the last as deep as the scene.
pub(super) fn cascades<'a>(camera: &Camera, placed: impl Iterator<Item = &'a Placed>) -> CascadeShadowConfig {
    let position = Vec3::from(camera.position);
    let sight = Vec3::from(camera.target) - position;
    let (ahead, looked_at) = (sight.normalize_or_zero(), sight.length());
    let deepest = placed
        .map(|placed| {
            let object = &placed.described;
            let across = placed.radius * object.scale.into_iter().fold(0.0, |most: f32, scale| most.max(scale.abs()));
            (Vec3::from(object.translation) - position).dot(ahead) + across
        })
        .fold(0.0, f32::max);
    let looked_at = if looked_at > 0.0 { looked_at } else { deepest.max(1.0) };
    // The scene's depth is counted in doublings, so that the maps hold still
    // while something in it moves.
    let doublings = (deepest / looked_at).max(f32::MIN_POSITIVE).log2().ceil();
    let deepest = (looked_at * doublings.exp2()).min(camera.far);
    CascadeShadowConfigBuilder {
        minimum_distance: 0.0,
        first_cascade_far_bound: looked_at.min(deepest / 2.0),
        maximum_distance: deepest,
        ..CascadeShadowConfigBuilder::default()
    }
    .build()
}

/// How far an object reaches from its own origin, before it is scaled.
pub(super) fn radius(object: &Object) -> f32 {
    let body = match &object.mesh {
        Mesh::Rectangle { width, height } => width.hypot(*height) / 2.0,
        Mesh::Box { size } => Vec3::from(*size).length() / 2.0,
        Mesh::Sphere { radius } => *radius,
        Mesh::Cylinder { radius, height } => radius.hypot(height / 2.0),
        Mesh::Torus { minor, major } => minor + major,
        Mesh::Triangles { positions, .. } => positions
            .iter()
            .map(|position| Vec3::from(*position).length_squared())
            .fold(0.0, f32::max)
            .sqrt(),
    };
    let Some(instances) = &object.instances else { return body };
    let reach = instances.places().iter().map(|place| {
        Vec3::from(place.translation).length() + body * Vec3::from(place.scale).abs().max_element()
    });
    reach.fold(0.0, f32::max)
}
