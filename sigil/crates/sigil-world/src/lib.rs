//! Lit 3D surfaces whose materials are textures other libraries drew.
//!
//! A [`Scene`] is a description: a camera, lights, and objects that are
//! each a mesh, a material and a place. A [`World`] renders descriptions,
//! one after another, into pixels. Between two renders it keeps whatever
//! the second scene still has in common with the first, so describing the
//! whole scene every frame costs only what changed.
//!
//! A material's texture is named, not held: [`World::set_texture`] gives a
//! name its pixels as bytes and [`World::set_texture_from`] as a texture
//! of the device, and whoever drew them (a page, a pen, a decoder, a
//! composition) is unknown here. Beside its colour a material can wear a
//! map of where it gives off light, a map of how rough and how metallic
//! it is and a map of which way it faces.
//!
//! The renderer is Bevy's, used with no window and stepped by the caller.
//! It opens no graphics device: a world is started on one it is handed,
//! and renders into its own texture to be read back or into a texture of
//! that device another library reads.

mod exchange;
mod instances;
mod refusals;
mod scene;
mod texel;
mod world;

pub use instances::{Instances, Place};
pub use texel::Texel;
pub use scene::{
    Alpha, Ambient, Anisotropy, Camera, Clearcoat, Environment, Light, Material, Mesh, Object, Scene, Sheen, Tonemap,
    Transmission,
};
pub use world::World;
