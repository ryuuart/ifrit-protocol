//! What the elements of a tree hold, measured where their boxes are laid
//! out.
//!
//! `sigil-layout` places boxes and knows nothing of what is in them, and
//! `sigil-text` sets text and knows nothing of boxes. This crate stands on
//! both:
//!
//! - [`Text`] is a paragraph with the settings lately made of it, and says
//!   how large it is in the room a layout offers it.
//! - [`Texts`] holds the text of each leaf that shows one, and lays a tree
//!   of boxes out answering for those leaves itself.

mod text;
mod texts;

pub use text::Text;
pub use texts::Texts;
