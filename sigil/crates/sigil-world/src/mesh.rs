//! The shapes of a scene as the points and triangles that are drawn of them.

use std::borrow::Cow;

use bevy::asset::RenderAssetUsages;
use bevy::math::Affine3A;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::prelude::*;

use crate::refusals::check_mesh;
use crate::{Error, scene};

mod rounded;

use rounded::rounded;

impl scene::Mesh {
    /// Triangles given point by point, as [`Mesh::Triangles`](scene::Mesh::Triangles)
    /// has them. Without `normals` a point faces the way the triangles round
    /// it do, each counting for as much as it is large, and one that is in no
    /// triangle, or in some that face against each other, faces +z.
    ///
    /// # Errors
    ///
    /// Where the lists are not as long as each other, or the indices are not
    /// whole triangles over them.
    pub fn triangles(
        positions: Vec<[f32; 3]>,
        normals: Option<Vec<[f32; 3]>>,
        uvs: Vec<[f32; 2]>,
        indices: Vec<u32>,
    ) -> Result<Self, Error> {
        let faces = normals.is_none();
        let normals = normals.unwrap_or_else(|| vec![[0.0; 3]; positions.len()]);
        let mut mesh = Self::Triangles {
            positions: positions.into(),
            normals: normals.into(),
            uvs: uvs.into(),
            indices: indices.into(),
        };
        check_mesh(&mesh, "a body")?;
        if let Self::Triangles { positions, normals, indices, .. } = &mut mesh
            && faces
        {
            *normals = facing(positions, indices).into();
        }
        Ok(mesh)
    }
}

/// The way each point faces by the triangles it is in, which are whole. The
/// renderer works this out of a mesh of its own, and leaves a point nothing
/// says anything of with no way at all.
fn facing(positions: &[[f32; 3]], indices: &[u32]) -> Vec<[f32; 3]> {
    let mut mesh = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions.to_vec())
        .with_inserted_indices(Indices::U32(indices.to_vec()))
        .with_computed_area_weighted_normals();
    let Some(VertexAttributeValues::Float32x3(mut normals)) = mesh.remove_attribute(Mesh::ATTRIBUTE_NORMAL) else {
        unreachable!("a mesh is given three numbers a point")
    };
    for normal in normals.iter_mut().filter(|normal| **normal == [0.0; 3]) {
        *normal = [0.0, 0.0, 1.0];
    }
    normals
}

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

/// The least and the greatest corner of the upright box round a shape that is
/// transformed so, or nothing for one with no points.
///
/// Of a shape that has measures it is worked out of those, so it is the box of
/// a true ball or ring, which the triangles drawn of one come short of by a
/// hair. The renderer has such boxes for a shape that is turned and moved, and
/// not for one that is scaled unevenly or leans.
pub(crate) fn extent(mesh: &scene::Mesh, stands: &Affine3A) -> Option<(Vec3, Vec3)> {
    // How far each axis of the scene goes along the three of the shape.
    let along = Mat3::from(stands.matrix3).transpose();
    let axes = [along.x_axis, along.y_axis, along.z_axis];
    let round = |radius: f32| Vec3::from(axes.map(|axis| radius * axis.length()));
    let boxed = |half: Vec3| Vec3::from(axes.map(|axis| axis.abs().dot(half)));
    // How far a circle that lies across y reaches.
    let level = |radius: f32| Vec3::from(axes.map(|axis| radius * axis.x.hypot(axis.z)));
    let half = match mesh {
        scene::Mesh::Rectangle { width, height } => boxed(Vec3::new(*width, *height, 0.0) / 2.0),
        scene::Mesh::Box { size, radius } => {
            let radius = rounding(*size, *radius);
            boxed(Vec3::from(*size) / 2.0 - radius) + round(radius)
        }
        scene::Mesh::Sphere { radius } => round(*radius),
        scene::Mesh::Cylinder { radius, height } => boxed(Vec3::Y * *height / 2.0) + level(*radius),
        scene::Mesh::Torus { minor, major } => level(*major) + round(*minor),
        scene::Mesh::Triangles { positions, .. } => {
            let points = positions.iter().map(|point| stands.transform_point3(Vec3::from(*point)));
            return points.map(|point| (point, point)).reduce(|(min, max), (point, _)| (min.min(point), max.max(point)));
        }
    }
    .abs();
    let middle = Vec3::from(stands.translation);
    Some((middle - half, middle + half))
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_box_round_a_shape_is_as_large_as_its_points_reach_however_it_is_placed() {
        let shapes = [
            scene::Mesh::Rectangle { width: 2.0, height: 0.7 },
            scene::Mesh::Box { size: [1.0, 2.0, 0.5], radius: 0.0 },
            scene::Mesh::Box { size: [1.0, 2.0, 0.5], radius: 0.2 },
            scene::Mesh::Sphere { radius: 0.8 },
            scene::Mesh::Cylinder { radius: 0.5, height: 1.4 },
            scene::Mesh::Torus { minor: 0.2, major: 0.9 },
        ];
        let turned = |x, y, z| Quat::from_euler(EulerRot::XYZ, x, y, z);
        // The last leans, as what is turned within what is scaled unevenly does.
        let stretched = Affine3A::from_scale(Vec3::new(0.5, 1.7, -1.2)) * Affine3A::from_quat(turned(0.4, 1.0, 0.2));
        let places = [
            Affine3A::from_translation(Vec3::new(1.0, 2.0, 3.0)),
            Affine3A::from_rotation_translation(turned(0.3, -0.8, 2.0), Vec3::X),
            Affine3A::from_quat(turned(1.0, 0.2, 0.7)) * stretched,
        ];
        for shape in &shapes {
            for place in &places {
                let (least, most) = extent(shape, place).unwrap();
                let built = triangles(shape);
                let points = built.positions.iter().map(|point| place.transform_point3(Vec3::from(*point)));
                let (min, max) = points.fold((Vec3::MAX, Vec3::MIN), |(min, max), point| (min.min(point), max.max(point)));
                assert!((min - least).cmpge(Vec3::splat(-1.0e-5)).all() && (most - max).cmpge(Vec3::splat(-1.0e-5)).all());
                assert!((min - least).max(most - max).max_element() < 0.02, "{shape:?}: {least} to {most}, drawn {min} to {max}");
                // The same points given one by one have the box they have.
                let given = scene::Mesh::Triangles {
                    positions: built.positions.into_owned().into(),
                    normals: built.normals.into_owned().into(),
                    uvs: Vec::new().into(),
                    indices: built.indices.into_owned().into(),
                };
                assert_eq!(extent(&given, place), Some((min, max)));
            }
        }
    }
}
