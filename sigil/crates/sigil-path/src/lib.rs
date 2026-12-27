//! Operations that make one path out of others, and the places where paths
//! cross.
//!
//! [`combine`] unites, cuts, intersects or excludes the areas paths fill,
//! as an [`Operation`] says, each path read by its own fill rule.
//! [`offset`] moves the edge of a filled path outward or inward.
//! [`displace`] moves a line sideways, further at one place than at another.
//! [`transformed`] moves the places of a path by a rule of the caller's own,
//! once its sides are cut into pieces short enough to bend.
//! [`crossings`] finds where strands pass one another, asks a rule which
//! goes over at each [`Crossing`], and cuts the short stretch of a strand to
//! draw again on top and the area to draw it in.

mod combine;
mod crossings;
mod displace;
mod offset;
#[cfg(test)]
mod testing;
mod transformed;

pub use combine::{Operation, combine};
pub use crossings::{Crossing, Pass, crossings};
pub use displace::displace;
pub use offset::offset;
pub use transformed::transformed;

pub use kurbo;
pub use peniko;
