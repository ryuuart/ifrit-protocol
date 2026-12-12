//! Frames shared between programs on a Mac while they are still textures,
//! through Syphon.
//!
//! A [`Server`] publishes a texture under a name. A [`Client`] is open
//! onto one publication and gives its frame as the publication holds it;
//! a [`Reader`] keeps that frame as a texture of the program's own, the
//! way up the program keeps its textures. Each works on a wgpu device
//! driven through Metal, and no pixel crosses a CPU on the way. The
//! Syphon framework is loaded when the first of them is made, so a
//! program that never makes one needs no Syphon.
//!
//! On any system but macOS the crate is empty.

#[cfg(target_os = "macos")]
mod client;
#[cfg(target_os = "macos")]
mod directory;
#[cfg(target_os = "macos")]
mod framework;
#[cfg(target_os = "macos")]
mod reader;
#[cfg(target_os = "macos")]
mod server;

#[cfg(target_os = "macos")]
pub use client::Client;
#[cfg(target_os = "macos")]
pub use directory::{Description, Publication, publications};
#[cfg(target_os = "macos")]
pub use framework::{FRAMEWORK, available, turn};
#[cfg(target_os = "macos")]
pub use reader::Reader;
#[cfg(target_os = "macos")]
pub use server::Server;
