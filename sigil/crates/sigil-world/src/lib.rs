//! Lit 3D surfaces whose materials are textures other libraries drew.
//!
//! A [`Scene`] is a description: a camera, lights, and objects that are
//! each a mesh, a material and a place. A [`World`] renders descriptions,
//! one after another, into pixels. Between two renders it keeps whatever
//! the second scene still has in common with the first, so describing the
//! whole scene every frame costs only what changed.
//!
//! A [`KeptScene`] is one whose things exist: each is mounted once and named,
//! and moved, painted and let go of by that name, so that a frame costs
//! what changed in it. A described scene is brought into a kept one by
//! comparison, and both are drawn by the same steps.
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

mod camera;
mod error;
mod exchange;
mod instances;
mod kept;
mod mesh;
mod placing;
mod refusals;
mod scene;
mod texel;
mod world;

pub use camera::{Projected, Ray};
pub use error::Error;
pub use instances::{Instances, Place};
pub use kept::{Body, Bounds, Intersection, KeptScene, MaterialId, NodeId, Property, Thing};
pub use placing::{Placing, Rotation};
pub use texel::Texel;
pub use scene::{
    Alpha, Ambient, Anisotropy, Camera, Clearcoat, Environment, Iridescence, Light, Material, Mesh, Object, Scene, Setting,
    Shadows, Sheen, Tonemap, Transmission,
};
pub use world::{Counts, Samples, World};
