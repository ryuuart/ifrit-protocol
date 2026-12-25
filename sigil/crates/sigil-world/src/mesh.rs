//! The shapes of a scene as the points and triangles that are drawn of them.

use std::borrow::Cow;

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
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

/// The triangles of a shape: its points, the way the surface faces at each,
/// and three indices a triangle. Lists a scene was given are read where they
/// are.
pub(crate) struct Triangles<'mesh> {
    pub(crate) positions: Cow<'mesh, [[f32; 3]]>,
    pub(crate) normals: Cow<'mesh, [[f32; 3]]>,
    pub(crate) indices: Cow<'mesh, [u32]>,
}

/// The very triangles that are drawn of a shape.
pub(crate) fn triangles(mesh: &scene::Mesh) -> Triangles<'_> {
    if let scene::Mesh::Triangles { positions, normals, indices, .. } = mesh {
        return Triangles {
            positions: Cow::Borrowed(positions),
            normals: Cow::Borrowed(normals),
            indices: Cow::Borrowed(indices),
        };
    }
    let mut built = unoriented(mesh);
    let mut points = |attribute| match built.remove_attribute(attribute) {
        Some(VertexAttributeValues::Float32x3(points)) => points,
        _ => unreachable!("a shape is built with three numbers a point"),
    };
    let (positions, normals) = (points(Mesh::ATTRIBUTE_POSITION), points(Mesh::ATTRIBUTE_NORMAL));
    let indices = match built.remove_indices() {
        Some(Indices::U32(indices)) => indices,
        Some(Indices::U16(indices)) => indices.into_iter().map(u32::from).collect(),
        None => (0..positions.len() as u32).collect(),
    };
    Triangles { positions: positions.into(), normals: normals.into(), indices: indices.into() }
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
