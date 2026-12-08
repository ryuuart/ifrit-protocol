//! Lit 3D surfaces whose materials are textures other libraries drew.
//!
//! A [`Scene`] is a description: a camera, lights, and objects that are
//! each a mesh, a material and a place. A [`World`] renders descriptions,
//! one after another, into pixels. Between two renders it keeps whatever
//! the second scene still has in common with the first, so describing the
//! whole scene every frame costs only what changed.
//!
//! A material's texture is named, not held: [`World::set_texture`] gives a
//! name its pixels, and whoever drew them (a page, a pen, a decoder) is
//! unknown here. Beside its colour a material can wear a map of where it
//! gives off light, a map of how rough and how metallic it is
//! ([`surface_map`]) and a map of which way it faces ([`relief_normals`]),
//! each made from a drawing.
//!
//! The renderer is Bevy's, used with no window and stepped by the caller.

mod maps;
mod scene;
mod world;

pub use maps::{Texel, relief_normals, surface_map};
pub use scene::{Alpha, Ambient, Camera, Light, Material, Mesh, Object, Scene, Tonemap};
pub use world::World;
