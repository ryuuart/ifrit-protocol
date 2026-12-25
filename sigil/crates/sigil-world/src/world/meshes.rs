//! The meshes the renderer draws, each shared by every body of its shape.

use std::collections::HashMap;
use std::hash::{Hash, Hasher};
use std::sync::{Arc, Weak};

use bevy::asset::StrongHandle;
use bevy::mesh::VertexAttributeValues;
use bevy::prelude::*;

use crate::mesh::{radius, unoriented};
use crate::scene;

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
/// The renderer counts who holds a mesh by its handle, and lets go of it once
/// nobody does. What is kept here holds none and turns back into a handle while
/// some body has one. `Assets::get_strong_handle` does that from the id of a
/// mesh, but counts what it answered in sixteen bits, and a crowd can be larger.
#[derive(Default)]
pub(super) struct Meshes {
    shared: HashMap<Shape, (Weak<StrongHandle>, f32)>,
    /// How many meshes were made or written.
    pub(super) built: u64,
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
        worn.shape = shape;
        let running = worn.changed_in.replace(frame).is_some_and(|last| last + 1 == frame);
        if !(worn.own || running) {
            (worn.handle, worn.radius) = self.share(assets, &worn.shape);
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
        }
    }

    /// Forgets the shapes that no body has any more, and with them the lists
    /// of points they were given.
    pub(super) fn forget(&mut self) {
        self.shared.retain(|_, (mesh, _)| mesh.strong_count() > 0);
    }

    fn share(&mut self, assets: &mut Assets<Mesh>, shape: &Shape) -> (Handle<Mesh>, f32) {
        if let Some((mesh, radius)) = self.shared.get(shape)
            && let Some(mesh) = mesh.upgrade()
        {
            return (Handle::Strong(mesh), *radius);
        }
        self.built += 1;
        let (handle, radius) = (assets.add(build_mesh(shape)), radius(&shape.mesh));
        if let Handle::Strong(mesh) = &handle {
            let _ = self.shared.insert(shape.clone(), (Arc::downgrade(mesh), radius));
        }
        (handle, radius)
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

#[cfg(test)]
mod tests {
    use bevy::prelude::{Assets, Mesh};

    use crate::world::{World, on_a_device};
    use crate::{Material, Mesh as Shape, Object, Scene};

    fn body(key: &str, mesh: &Shape) -> Object {
        Object {
            key: key.to_owned(),
            mesh: mesh.clone(),
            material: Material::default(),
            translation: [0.0; 3],
            rotation: [0.0, 0.0, 0.0, 1.0],
            scale: [1.0; 3],
            instances: None,
            cast_shadow: true,
            receive_shadow: true,
        }
    }

    /// Renders bodies, and tells how many meshes were made for it, how many the
    /// renderer has and how many shapes are remembered.
    fn shown(world: &mut World, objects: Vec<Object>) -> (u64, usize, usize) {
        let before = world.meshes.built;
        world.render(&Scene { objects, ..Scene::default() }).unwrap();
        (world.meshes.built - before, world.apps.main.world().resource::<Assets<Mesh>>().len(), world.meshes.shared.len())
    }

    #[test]
    fn a_mesh_is_made_for_the_first_body_of_its_shape_and_let_go_with_the_last() {
        let Some(mut world) = on_a_device() else { return };
        let points = vec![[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]];
        let given = Shape::triangles(points, None, vec![[0.0; 2]; 3], vec![0, 1, 2]).unwrap();
        let (_, none, _) = shown(&mut world, Vec::new());
        assert_eq!(shown(&mut world, vec![body("one", &given), body("other", &given)]), (1, none + 1, 1));
        // Another of the shape takes the place of the last, and one of two goes.
        assert_eq!(shown(&mut world, vec![body("third", &given)]), (0, none + 1, 1));
        let ball = Shape::Sphere { radius: 1.0 };
        assert_eq!(shown(&mut world, vec![body("third", &ball)]).0, 1);
        assert_eq!(shown(&mut world, vec![body("third", &ball)]), (0, none + 1, 1));
        assert_eq!(shown(&mut world, vec![body("fourth", &given)]).0, 1, "it was let go and is made again");
        assert_eq!(shown(&mut world, Vec::new()).2, 0);
        // The lists it was given are nobody's but the caller's.
        let Shape::Triangles { positions, .. } = &given else { panic!("triangles are triangles") };
        assert_eq!(std::sync::Arc::strong_count(positions), 1);
    }
}
