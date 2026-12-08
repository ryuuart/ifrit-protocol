//! A document styled by CSS, laid out and set, and painted into a picture.
//!
//! The document lives in a page engine: a dynamic library built apart from
//! this workspace, which parses and cascades the CSS, lays out the boxes and
//! sets the text, and is reached only through `sigil-page-interface`. This
//! crate loads that library and makes a document one more source of a
//! [`Picture`]: a [`Page`] is built and changed node by node, resolved at a
//! time, and painted into the same recorded drawing a pen makes, so one
//! rasteriser serves both and a page is verified the way any picture is.
//!
//! A page holds no authoring model. What an element is, which properties it
//! takes and how a description of a tree is reconciled into these node
//! changes belong to the caller.
//!
//! [`Picture`]: sigil_picture::Picture

mod convert;
mod css;
mod fonts;
mod images;
mod page;
mod recorder;
#[cfg(test)]
mod testing;

// The modules below cross into the engine library: they load it, call
// through its table of C functions, and read the memory it lends for a
// call. That is what `unsafe` is denied for elsewhere; each block in them
// names the interface rule it relies on.
#[allow(unsafe_code)]
mod crossing;
#[allow(unsafe_code)]
mod engine;
#[allow(unsafe_code)]
mod loader;
#[allow(unsafe_code)]
mod reply;
#[allow(unsafe_code)]
mod sink;

/// How many paints an image or a copied font file the page stopped drawing
/// with is kept for, so one that drops out for a frame is not made again.
/// A picture already recorded holds its own share, so dropping is safe.
const RETENTION: u64 = 120;

pub use css::check_declaration;
pub use loader::{available, set_engine_directory};
pub use page::{Node, Page};
