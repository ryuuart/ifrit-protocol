//! A frame shared with other programs on a Mac while it is still a
//! texture, through Syphon.
//!
//! A [`Server`] publishes a texture under a name and a [`Client`] reads a
//! publication's frame as a texture, each on a wgpu device driven through
//! Metal; no pixel crosses a CPU on the way. The Syphon framework is
//! loaded when the first of either is made, so a program that never makes
//! one needs no Syphon.
//!
//! On any system but macOS the crate is empty.

#[cfg(target_os = "macos")]
mod syphon;

#[cfg(target_os = "macos")]
pub use syphon::{Client, Description, FRAMEWORK, Server, available, turn};
