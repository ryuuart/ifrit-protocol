//! The shapes of a scene as the points and triangles that are drawn of them.

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;

use crate::scene;

mod rounded;

use rounded::rounded;

/// What the edges of a box can be rounded to of what is asked for.
fn rounding(size: [f32; 3], radius: f32) -> f32 {
    radius.min(Vec3::from(size).min_element() / 2.0).max(0.0)
}

/// How far a shape reaches from its own origin.
pub(crate) fn radius(mesh: &scene::Mesh) -> f32 {
    match mesh {
        scene::Mesh::Rectangle { width, height } => width.hypot(*height) / 2.0,
        scene::Mesh::Box { size, radius } => {
            let radius = rounding(*size, *radius);
            (Vec3::from(*size) / 2.0 - radius).length() + radius
        }
        scene::Mesh::Sphere { radius } => *radius,
        scene::Mesh::Cylinder { radius, height } => radius.hypot(height / 2.0),
        scene::Mesh::Torus { minor, major } => minor + major,
        scene::Mesh::Triangles { positions, .. } => positions
            .iter()
            .map(|position| Vec3::from(*position).length_squared())
            .fold(0.0, f32::max)
            .sqrt(),
    }
}

/// A shape as the renderer draws it, which knows nothing of how a texture
/// runs across it.
pub(crate) fn unoriented(mesh: &scene::Mesh) -> Mesh {
    match mesh {
        scene::Mesh::Rectangle { width, height } => Rectangle::new(*width, *height).into(),
        scene::Mesh::Box { size, radius } => match rounding(*size, *radius) {
            0.0 => Cuboid::from_size(Vec3::from(*size)).into(),
            radius => rounded(Vec3::from(*size), radius),
        },
        scene::Mesh::Sphere { radius } => Sphere::new(*radius).mesh().uv(64, 32),
        scene::Mesh::Cylinder { radius, height } => Cylinder::new(*radius, *height).mesh().resolution(64).build(),
        scene::Mesh::Torus { minor, major } => Torus::new(*major - *minor, *major + *minor).into(),
        scene::Mesh::Triangles {
            positions,
            normals,
            uvs,
            indices,
        } => Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions.to_vec())
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, normals.to_vec())
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uvs.to_vec())
            .with_inserted_indices(Indices::U32(indices.to_vec())),
    }
}
