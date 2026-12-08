//! How an outline is stroked.

/// The pen a stroked outline is drawn with.
///
/// `dashes` alternates on and off lengths, starting with on; it is
/// borrowed for the length of the call, never null, and empty for a solid
/// line.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Stroke {
    /// The width of the line.
    pub width: f64,
    /// How segments meet, one of [`join`].
    pub join: u32,
    /// The ratio of miter length to width past which a miter join is
    /// drawn as a bevel.
    pub miter_limit: f64,
    /// How an open subpath begins, one of [`cap`].
    pub start_cap: u32,
    /// How an open subpath ends, one of [`cap`].
    pub end_cap: u32,
    /// The first dash length.
    pub dashes: *const f64,
    /// How many dash lengths.
    pub dashes_length: usize,
    /// How far into the dash pattern the line starts.
    pub dash_offset: f64,
}

/// How two segments of a stroke meet.
pub mod join {
    /// The corner is cut off straight.
    pub const BEVEL: u32 = 0;
    /// The edges extend to a point, up to the miter limit.
    pub const MITER: u32 = 1;
    /// The corner is rounded.
    pub const ROUND: u32 = 2;
}

/// How an open subpath of a stroke ends.
pub mod cap {
    /// Flat, at the end point.
    pub const BUTT: u32 = 0;
    /// Flat, half the width past the end point.
    pub const SQUARE: u32 = 1;
    /// A half circle around the end point.
    pub const ROUND: u32 = 2;
}
