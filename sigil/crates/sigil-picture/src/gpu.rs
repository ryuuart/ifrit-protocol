//! The wgpu executor: a picture to a texture on a graphics device.
//!
//! A [`Rasteriser`] draws onto any texture of a device someone else owns,
//! which is how a host that already has a device — a 3D scene whose
//! surfaces wear pages — puts a picture straight into a texture it samples,
//! with no copy through memory. It reads textures of that device the same
//! way: a picture that shows a surface samples the texture it is handed
//! under the surface's name. [`Headless`] owns a device of its own and
//! reads the pixels back, for rendering to a file and for comparing against
//! the CPU executor.

mod glyph_images;
mod headless;
mod layers;
mod pieces;
mod rasteriser;
mod textures;
mod uploads;

pub use headless::Headless;
pub use rasteriser::Rasteriser;

/// The format a picture is rasterised in: eight bits a channel holding
/// sRGB-encoded, premultiplied colour, which is the arithmetic the CPU
/// executor uses, so the two agree.
pub const FORMAT: wgpu::TextureFormat = wgpu::TextureFormat::Rgba8Unorm;
