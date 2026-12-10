//! Outlines: a list of drawing verbs and the numbers they take.

use core::ptr::NonNull;

/// An outline: verbs, and the numbers they consume in order.
///
/// Each verb takes its numbers from `points`, x then y for each point, in
/// the order the verbs come; the numbers are used up exactly when the verbs
/// are. Both arrays are borrowed for the length of the call and are never
/// null, even when empty.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Path {
    /// One [`verb`] per element.
    pub verbs: *const u8,
    /// How many verbs.
    pub verbs_length: usize,
    /// The numbers the verbs take, x then y for each point.
    pub points: *const f64,
    /// How many numbers (not how many points).
    pub points_length: usize,
}

impl Path {
    /// Describes `verbs` and `points`. The result points into both and is
    /// valid only while they are, so it is made for the one call it is
    /// handed to.
    pub const fn new(verbs: &[u8], points: &[f64]) -> Self {
        Self {
            verbs: verbs.as_ptr(),
            verbs_length: verbs.len(),
            points: points.as_ptr(),
            points_length: points.len(),
        }
    }

    /// An outline with nothing in it.
    pub const EMPTY: Self = Self {
        verbs: NonNull::<u8>::dangling().as_ptr().cast_const(),
        verbs_length: 0,
        points: NonNull::<f64>::dangling().as_ptr().cast_const(),
        points_length: 0,
    };
}

/// The elements of a [`Path`], one byte each.
pub mod verb {
    /// Starts a new subpath at one point (2 numbers).
    pub const MOVE: u8 = 0;
    /// A straight line to one point (2 numbers).
    pub const LINE: u8 = 1;
    /// A quadratic Bézier: control point, end point (4 numbers).
    pub const QUADRATIC: u8 = 2;
    /// A cubic Bézier: two control points, end point (6 numbers).
    pub const CUBIC: u8 = 3;
    /// Closes the subpath back to its start (no numbers).
    pub const CLOSE: u8 = 4;
}

/// Which points a filled outline covers.
pub mod fill_rule {
    /// Covered where the winding number is not zero.
    pub const NON_ZERO: u32 = 0;
    /// Covered where the winding number is odd.
    pub const EVEN_ODD: u32 = 1;
}
