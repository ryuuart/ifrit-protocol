//! A document styled by CSS, laid out and set, and painted into a picture.
//!
//! The engine is Blitz: Stylo parses and cascades the CSS, Taffy lays out
//! blocks, flex and grid, and Parley sets the text. This crate is the
//! adapter that makes a document one more source of a [`Picture`]: a
//! [`Page`] is built and changed node by node, resolved at a time, and
//! painted into the same recorded drawing a pen makes, so one rasteriser
//! serves both and a page is verified the way any picture is.
//!
//! A page holds no authoring model. What an element is, which properties it
//! takes and how a description of a tree is reconciled into these node
//! changes belong to the caller.
//!
//! [`Picture`]: sigil_picture::Picture

mod css;
mod page;
mod recorder;

pub use css::check_declaration;
pub use page::{Node, Page};
