//! What the elements of a tree hold between frames: the texts in their
//! boxes, and what is painted for each.
//!
//! `sigil-layout` places boxes and knows nothing of what is in them,
//! `sigil-text` sets text and knows nothing of boxes, and `sigil-picture`
//! records a drawing and knows nothing of who drew it. This crate stands on
//! all three:
//!
//! - [`Text`] is a paragraph with the settings lately made of it, and says
//!   how large it is in the room a layout offers it.
//! - [`Texts`] holds the text of each leaf that shows one, and lays a tree
//!   of boxes out answering for those leaves itself.
//! - [`Tree`] holds what is painted for each element, says which parts are
//!   to be drawn anew, and answers the whole as one
//!   [`Picture`](sigil_picture::Picture) with everything that did not
//!   change held in it as it was.

mod error;
mod part;
mod placing;
mod text;
mod texts;
mod tree;

pub use error::Error;
pub use part::{Part, Parts, Reads};
pub use placing::Placing;
pub use text::Text;
pub use texts::Texts;
pub use tree::{Changes, Counts, Drawing, Draws, NodeId, Redrawn, Tree};

pub use kurbo;
pub use peniko;
