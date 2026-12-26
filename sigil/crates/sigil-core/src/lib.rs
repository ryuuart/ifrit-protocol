//! The vocabulary every Sigil library shares.
//!
//! Nothing here draws. A colour, a length of time, a part of a frame, an
//! error and the one door a library reports through are the values the other
//! crates pass to each other, so that a description built by an author
//! compares, hashes and prints the same way wherever it travels.

mod color;
mod error;
mod part;
mod report;
mod time;

pub use color::Color;
pub use error::{Error, Result};
pub use part::Part;
pub use report::{Reporter, report, report_once, set_reporter};
pub use time::parse_duration;
