//! Boxes laid out by Taffy.
//!
//! A [`Boxes`] is a tree of boxes kept between layouts. Each box has a style
//! set one property at a time as CSS text, children in an order, and after
//! [`Boxes::compute`] a rectangle. The flex, grid and block algorithms, the
//! style a box holds and the rectangle it is given are all Taffy's; this
//! crate keeps the tree they run over, so that a layout after a change costs
//! by what moved, and is the door that names a property, refuses a value in
//! the caller's terms and asks the caller how large a leaf's own content is.
//!
//! Nothing here knows what a box is for. What a box shows, how its style was
//! arrived at and how it is painted belong to whoever built the tree.

mod boxes;
mod content;
mod laying;
mod property;
mod rounding;
mod tree;

pub use boxes::Boxes;
pub use content::Extent;
pub use property::PROPERTIES;

#[cfg(test)]
mod tests;
