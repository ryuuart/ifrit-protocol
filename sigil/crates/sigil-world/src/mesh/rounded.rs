//! A box whose edges and corners are rounded.
//!
//! The renderer's own solids have sharp edges, but for a capsule's. An
//! `Extrusion`, which gives a flat shape depth, sets its walls square on its two
//! faces, so a rectangle with round corners would keep every edge round those
//! faces sharp.

use std::f32::consts::FRAC_PI_4;

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::prelude::*;

/// How many flat strips each face has of the round of an edge, half of it, so
/// that a whole turn has as many as a sphere has.
const STRIPS: usize = 8;

/// A place across a face: how far from its middle the flat of it is left, by
/// what the surface leans there for each unit it faces out, and how far along
/// the face it is, from 0 to 1.
#[derive(Clone, Copy)]
struct Station {
    flat: f32,
    lean: f32,
    along: f32,
}

/// The stations across a face of half a length, from edge to edge.
fn stations(half: f32, radius: f32) -> Vec<Station> {
    let flat = half - radius;
    // A texture runs over the round as over the flat, by how long each is.
    let whole = 2.0 * (flat + radius * FRAC_PI_4);
    let side = |sign: f32| {
        (0..=STRIPS).map(move |step| {
            let step = if sign < 0.0 { STRIPS - step } else { step };
            let turned = FRAC_PI_4 * step as f32 / STRIPS as f32;
            let along = 0.5 + sign * (flat + radius * turned) / whole;
            Station { flat: sign * flat, lean: sign * turned.tan(), along }
        })
    };
    side(-1.0).chain(side(1.0)).collect()
}

/// A box of a size with its edges rounded to a radius, over 0 and no more than
/// half of its least side. Its faces and what they wear lie as a sharp one's
/// do, and each goes on to the middle of the round it shares with the next.
pub(super) fn rounded(size: Vec3, radius: f32) -> Mesh {
    let sharp: Mesh = Cuboid::from_size(size).into();
    let numbers = |attribute| match sharp.attribute(attribute) {
        Some(VertexAttributeValues::Float32x3(each)) => each.iter().copied().map(Vec3::from).collect::<Vec<_>>(),
        _ => Vec::new(),
    };
    let (corners, facing) = (numbers(Mesh::ATTRIBUTE_POSITION), numbers(Mesh::ATTRIBUTE_NORMAL));
    let Some(VertexAttributeValues::Float32x2(worn)) = sharp.attribute(Mesh::ATTRIBUTE_UV_0) else { return sharp };

    let (mut positions, mut normals, mut uvs, mut indices) = (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    // Four corners a face, in turn round it.
    for ((corner, facing), worn) in corners.chunks(4).zip(facing.chunks(4)).zip(worn.chunks(4)) {
        let (out, across, up) = (facing[0], corner[1] - corner[0], corner[3] - corner[0]);
        let base = corner[0].dot(out) - radius;
        let worn = [worn[0], worn[1], worn[3]].map(Vec2::from);
        let (columns, rows) = (stations(across.length() / 2.0, radius), stations(up.length() / 2.0, radius));
        let (across, up) = (across.normalize(), up.normalize());
        let first = positions.len() as u32;
        for row in &rows {
            for column in &columns {
                let normal = (out + across * column.lean + up * row.lean).normalize();
                let position = out * base + across * column.flat + up * row.flat + normal * radius;
                let uv = worn[0] + (worn[1] - worn[0]) * column.along + (worn[2] - worn[0]) * row.along;
                positions.push(position.to_array());
                normals.push(normal.to_array());
                uvs.push(uv.to_array());
            }
        }
        let wide = columns.len() as u32;
        for row in 0..rows.len() as u32 - 1 {
            for column in 0..wide - 1 {
                let near = first + row * wide + column;
                let far = near + wide;
                indices.extend([near, near + 1, far + 1, far + 1, far, near]);
            }
        }
    }
    Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions)
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, normals)
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uvs)
        .with_inserted_indices(Indices::U32(indices))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn points(mesh: &Mesh, attribute: bevy::mesh::MeshVertexAttribute) -> Vec<Vec3> {
        match mesh.attribute(attribute) {
            Some(VertexAttributeValues::Float32x3(each)) => each.iter().copied().map(Vec3::from).collect(),
            _ => panic!("three numbers a point"),
        }
    }

    #[test]
    fn a_rounded_box_has_no_hard_edge() {
        for (size, radius) in [(Vec3::ONE, 0.07), (Vec3::new(3.0, 0.4, 1.0), 0.2), (Vec3::splat(2.0), 1.0)] {
            let mesh = rounded(size, radius);
            let (positions, normals) = (points(&mesh, Mesh::ATTRIBUTE_POSITION), points(&mesh, Mesh::ATTRIBUTE_NORMAL));
            let half = size / 2.0;
            for (position, normal) in positions.iter().zip(&normals) {
                assert!((normal.length() - 1.0).abs() < 1.0e-4);
                // It lies as far out as its radius from the box within.
                let within = position.clamp(radius - half, half - radius);
                assert!(((*position - within).length() - radius).abs() < 1.0e-4, "{position}");
                assert!(position.abs().cmple(half + 1.0e-4).all());
                // Where two faces meet they face one way.
                for (other, faces) in positions.iter().zip(&normals) {
                    assert!(other.distance(*position) > 1.0e-5 || faces.distance(*normal) < 1.0e-3 || radius < 1.0e-5);
                }
            }
            let Some(Indices::U32(indices)) = mesh.indices() else { panic!("triangles") };
            for triangle in indices.chunks(3) {
                let [a, b, c] = [triangle[0], triangle[1], triangle[2]].map(|index| index as usize);
                for (one, other) in [(a, b), (b, c), (c, a)] {
                    let turn = normals[one].dot(normals[other]).clamp(-1.0, 1.0).acos().to_degrees();
                    assert!(turn < 9.0, "{turn} degrees from {} to {}", positions[one], positions[other]);
                }
                let faces = (positions[b] - positions[a]).cross(positions[c] - positions[a]);
                assert!(faces.length() < 1.0e-7 || faces.dot(normals[a] + normals[b] + normals[c]) > 0.0);
            }
        }
    }

    #[test]
    fn a_texture_lies_on_a_rounded_box_as_on_a_sharp_one() {
        let size = Vec3::new(2.0, 1.0, 1.5);
        let (sharp, round): (Mesh, Mesh) = (Cuboid::from_size(size).into(), rounded(size, 0.1));
        let worn = |mesh: &Mesh| match mesh.attribute(Mesh::ATTRIBUTE_UV_0) {
            Some(VertexAttributeValues::Float32x2(uvs)) => uvs.clone(),
            _ => panic!("two numbers a point"),
        };
        let side = 2 * (STRIPS + 1);
        let (sharp, round) = (worn(&sharp), worn(&round));
        assert_eq!(round.len(), 6 * side * side);
        for (face, corners) in sharp.chunks(4).enumerate() {
            let face = &round[face * side * side..][..side * side];
            for (corner, at) in corners.iter().zip([0, side - 1, side * side - 1, side * (side - 1)]) {
                assert!(Vec2::from(*corner).distance(Vec2::from(face[at])) < 1.0e-5);
            }
        }
    }
}
