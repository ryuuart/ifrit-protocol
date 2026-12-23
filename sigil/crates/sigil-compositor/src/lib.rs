//! Textures from any library composed into one frame.
//!
//! A drawing library ends at a texture: a picture is rasterised into one, a
//! 3D view is rendered into one, an image is uploaded into one. This crate
//! is what stands between those libraries. It knows none of them. It takes
//! a [`Frame`] of surfaces by name and a [`Node`], a comparable description
//! of how they combine (stacked in layers under blend modes, blurred, run
//! through a fragment shader, fed back from the frame before), and makes
//! all of it on one graphics device: each [`Surface`] the description
//! reaches after the surfaces it reads, then the description into a
//! target, with nothing read back on the way.
//!
//! A surface is a texture that exists, another composition at a size of
//! its own, or a [`Draw`]: something that records its own drawing into a
//! target when the compositor asks, which is how a library that makes
//! textures takes part in a frame. It is handed a [`Pass`]: the target,
//! its size, the pixels a unit it is drawn at, the time, and the texture
//! of every surface it reads. A surface that can tell it has not changed
//! keeps its texture from one frame to the next and is not made again.
//!
//! Every texture it touches holds premultiplied colour in sRGB encoding, and
//! every node evaluates to a texture the size of what is being composed.

mod compositor;
mod gpu;
mod node;
mod shader;
mod surface;

pub use compositor::Compositor;
pub use gpu::{FORMAT, Gpu};
pub use node::{Blend, Layer, Node, Shader, Uniform};
pub use surface::{Draw, Frame, Pass, Region, Surface, Version};
