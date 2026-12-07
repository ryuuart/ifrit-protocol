//! Textures from any library composed into one frame.
//!
//! A drawing library ends at a texture: a picture is rasterised into one, a
//! 3D view is rendered into one, an image is uploaded into one. This crate
//! is what stands between those libraries. It knows none of them. It takes
//! textures by name and a [`Node`], a comparable description of how they
//! combine (stacked in layers under blend modes, blurred, run through a
//! fragment shader, fed back from the frame before), and renders that
//! description into a target.
//!
//! Every texture it touches holds premultiplied colour in sRGB encoding, and
//! every node evaluates to a texture the size of the frame.

mod compositor;
mod gpu;
mod node;
mod shader;

pub use compositor::{Compositor, Frame};
pub use gpu::{FORMAT, Gpu};
pub use node::{Blend, Layer, Node, Shader, Uniform};
