//! The shape of a body made into the mesh the renderer draws.

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::prelude::*;

use super::materials::{oriented, turned};
use crate::scene;

/// The mesh the renderer draws. A surface in relief, and one whose shine is
/// drawn out along it, need to know which way its texture runs across it at
/// every point, which is worked out here from the mesh's texture coordinates.
pub(super) fn build_mesh(mesh: &scene::Mesh, material: &scene::Material) -> Mesh {
    let built = unoriented(mesh);
    if !oriented(material) {
        return built;
    }
    // A mesh whose texture coordinates give no direction is drawn smooth.
    let Ok(mut oriented) = built.clone().with_generated_tangents() else { return built };
    if turned(material) {
        lay_down(&mut oriented);
    }
    oriented
}

/// Gives every point whose texture runs across the surface no way at all a
/// way along the surface: a shine is drawn out along one, whichever it is.
fn lay_down(mesh: &mut Mesh) {
    let Some(VertexAttributeValues::Float32x3(normals)) = mesh.attribute(Mesh::ATTRIBUTE_NORMAL) else { return };
    let normals = normals.clone();
    let Some(VertexAttributeValues::Float32x4(tangents)) = mesh.attribute_mut(Mesh::ATTRIBUTE_TANGENT) else { return };
    for (tangent, normal) in tangents.iter_mut().zip(normals) {
        let normal = Vec3::from(normal).normalize_or(Vec3::Z);
        let [x, y, z, side] = *tangent;
        if Vec3::new(x, y, z).cross(normal).length_squared() < 1.0e-6 {
            let [x, y, z] = normal.any_orthonormal_vector().to_array();
            *tangent = [x, y, z, if side < 0.0 { -1.0 } else { 1.0 }];
        }
    }
}

fn unoriented(mesh: &scene::Mesh) -> Mesh {
    match mesh {
        scene::Mesh::Rectangle { width, height } => Rectangle::new(*width, *height).into(),
        scene::Mesh::Box { size } => Cuboid::new(size[0], size[1], size[2]).into(),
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
