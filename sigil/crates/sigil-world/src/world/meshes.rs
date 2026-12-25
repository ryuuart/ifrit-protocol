//! The meshes the renderer draws, each shared by every body of its shape.

use std::collections::HashMap;
use std::collections::hash_map::Entry;
use std::hash::{Hash, Hasher};
use std::sync::Arc;

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::prelude::*;

use crate::scene;

mod rounded;

use rounded::rounded;

/// What tells one mesh of the renderer from another: the shape, and what
/// the material on it needs to know of the way its texture runs.
///
/// Measures are one where they are the same numbers, and lists of points
/// where they are the same lists, which is told without reading them.
#[derive(Clone, Debug)]
pub(super) struct Shape {
    mesh: scene::Mesh,
    oriented: bool,
    turned: bool,
}

impl Shape {
    pub(super) fn of(mesh: &scene::Mesh, material: &scene::Material) -> Self {
        Self {
            mesh: mesh.clone(),
            oriented: material.oriented(),
            turned: material.turned(),
        }
    }

    fn key(&self) -> (u8, [u32; 4], [usize; 4]) {
        fn list<T>(list: &Arc<[T]>) -> usize {
            Arc::as_ptr(list).cast::<T>().addr()
        }
        let none = [0; 4];
        let measured = |kind, measures: [f32; 4]| (kind, measures.map(f32::to_bits), none);
        match &self.mesh {
            scene::Mesh::Rectangle { width, height } => measured(0, [*width, *height, 0.0, 0.0]),
            scene::Mesh::Box { size: [width, height, depth], radius } => measured(1, [*width, *height, *depth, *radius]),
            scene::Mesh::Sphere { radius } => measured(2, [*radius, 0.0, 0.0, 0.0]),
            scene::Mesh::Cylinder { radius, height } => measured(3, [*radius, *height, 0.0, 0.0]),
            scene::Mesh::Torus { minor, major } => measured(4, [*minor, *major, 0.0, 0.0]),
            scene::Mesh::Triangles { positions, normals, uvs, indices } => {
                (5, [0; 4], [list(positions), list(normals), list(uvs), list(indices)])
            }
        }
    }
}

impl PartialEq for Shape {
    fn eq(&self, other: &Self) -> bool {
        (self.key(), self.oriented, self.turned) == (other.key(), other.oriented, other.turned)
    }
}

impl Eq for Shape {}

impl Hash for Shape {
    fn hash<H: Hasher>(&self, state: &mut H) {
        (self.key(), self.oriented, self.turned).hash(state);
    }
}

/// The meshes bodies share, by their shape. One is made for the first body
/// of its shape and let go with the last.
///
/// The bodies are counted here: the renderer lets go of a mesh once the last
/// handle to it is gone, but a list that finds a mesh by its shape would hold
/// one, and it tells nobody when the others are gone.
#[derive(Default)]
pub(super) struct Meshes {
    shared: HashMap<Shape, Shared>,
    /// How many meshes were made or written.
    pub(super) built: u64,
}

struct Shared {
    handle: Handle<Mesh>,
    radius: f32,
    bodies: usize,
}

/// The mesh of one body.
pub(super) struct Worn {
    pub(super) handle: Handle<Mesh>,
    /// How far the mesh reaches from its own origin.
    pub(super) radius: f32,
    shape: Shape,
    /// Whether no other body has the mesh, so that it is written in place.
    own: bool,
    /// The number of the frame in which the body last changed its shape.
    changed_in: Option<u64>,
}

impl Meshes {
    /// The mesh of a body that comes to be.
    pub(super) fn wear(&mut self, assets: &mut Assets<Mesh>, shape: Shape) -> Worn {
        let (handle, radius) = self.share(assets, &shape);
        Worn { handle, radius, shape, own: false, changed_in: None }
    }

    /// Has a body be of another shape from the frame of a number on. The mesh
    /// others share is left as it is, and one of the new shape is shared in
    /// its stead. A body that changes in two frames running is taken to go on
    /// changing, and has a mesh of its own from then on that is written anew.
    pub(super) fn reshape(&mut self, assets: &mut Assets<Mesh>, worn: &mut Worn, shape: Shape, frame: u64) {
        if worn.shape == shape {
            return;
        }
        let before = std::mem::replace(&mut worn.shape, shape);
        let running = worn.changed_in.replace(frame).is_some_and(|last| last + 1 == frame);
        if !(worn.own || running) {
            (worn.handle, worn.radius) = self.share(assets, &worn.shape);
            self.let_go(&before);
            return;
        }
        worn.radius = radius(&worn.shape.mesh);
        self.built += 1;
        let mesh = build_mesh(&worn.shape);
        if worn.own {
            let _ = assets.insert(worn.handle.id(), mesh);
        } else {
            worn.handle = assets.add(mesh);
            worn.own = true;
            self.let_go(&before);
        }
    }

    /// Lets go of the mesh of a body that is gone.
    pub(super) fn undress(&mut self, worn: &Worn) {
        if !worn.own {
            self.let_go(&worn.shape);
        }
    }

    fn share(&mut self, assets: &mut Assets<Mesh>, shape: &Shape) -> (Handle<Mesh>, f32) {
        let shared = match self.shared.entry(shape.clone()) {
            Entry::Occupied(shared) => shared.into_mut(),
            Entry::Vacant(place) => {
                self.built += 1;
                place.insert(Shared { handle: assets.add(build_mesh(shape)), radius: radius(&shape.mesh), bodies: 0 })
            }
        };
        shared.bodies += 1;
        (shared.handle.clone(), shared.radius)
    }

    fn let_go(&mut self, shape: &Shape) {
        if let Some(shared) = self.shared.get_mut(shape) {
            shared.bodies -= 1;
            if shared.bodies == 0 {
                let _ = self.shared.remove(shape);
            }
        }
    }
}

/// What the edges of a box can be rounded to of what is asked for.
fn rounding(size: [f32; 3], radius: f32) -> f32 {
    radius.min(Vec3::from(size).min_element() / 2.0).max(0.0)
}

/// How far a shape reaches from its own origin.
fn radius(mesh: &scene::Mesh) -> f32 {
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

/// The mesh the renderer draws. A surface in relief, and one whose shine is
/// drawn out along it, need to know which way its texture runs across it at
/// every point, which is worked out here from the mesh's texture coordinates.
fn build_mesh(shape: &Shape) -> Mesh {
    let built = unoriented(&shape.mesh);
    if !shape.oriented {
        return built;
    }
    // A mesh whose texture coordinates give no direction is drawn smooth.
    let Ok(mut oriented) = built.clone().with_generated_tangents() else { return built };
    if shape.turned {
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
