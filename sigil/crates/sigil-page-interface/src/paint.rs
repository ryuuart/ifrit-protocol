//! What a shape is painted with: a colour, a gradient or an image.

use crate::bytes::{Bytes, Color};

/// Pixels in memory.
///
/// `pixels` holds `height` rows of `width` pixels, four bytes each, rows
/// packed with no padding. It is borrowed for the length of the call.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Image {
    /// The same number on every call for the same pixels, and a different
    /// number for different pixels, so a taker converts an image once and
    /// keys what it made by this number.
    pub identity: u64,
    /// Width in pixels.
    pub width: u32,
    /// Height in pixels.
    pub height: u32,
    /// The channel order, one of [`image_format`].
    pub format: u32,
    /// Whether colour is multiplied by alpha, one of [`image_alpha`].
    pub alpha: u32,
    /// The pixels.
    pub pixels: Bytes,
}

/// The channel order of an [`Image`].
pub mod image_format {
    /// Red, green, blue, alpha; one byte each.
    pub const RGBA8: u32 = 0;
    /// Blue, green, red, alpha; one byte each.
    pub const BGRA8: u32 = 1;
}

/// How an [`Image`] holds alpha.
pub mod image_alpha {
    /// Colour channels are not multiplied by alpha.
    pub const STRAIGHT: u32 = 0;
    /// Colour channels are already multiplied by alpha.
    pub const PREMULTIPLIED: u32 = 1;
}

/// One colour of a gradient at one place along it.
///
/// The colour is held as a colour space, three components read in that
/// space, alpha as the fourth, and which of the four are missing (CSS
/// `none`), so that a stop written in any CSS colour space interpolates as
/// written.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Stop {
    /// Where along the gradient, from 0 to 1.
    pub offset: f32,
    /// The space `components` are read in, one of [`color_space`].
    pub color_space: u32,
    /// Which components are missing: a set of [`missing`] bits.
    pub missing: u8,
    /// Three components in `color_space`, then straight alpha.
    pub components: [f32; 4],
}

/// The bits of [`Stop::missing`]. Bit `n` set means component `n` is
/// missing; bits above the fourth are zero.
pub mod missing {
    /// The first component.
    pub const FIRST: u8 = 1 << 0;
    /// The second component.
    pub const SECOND: u8 = 1 << 1;
    /// The third component.
    pub const THIRD: u8 = 1 << 2;
    /// Alpha, the fourth component.
    pub const ALPHA: u8 = 1 << 3;
}

/// The colour spaces a stop is written in and a gradient interpolates in.
pub mod color_space {
    /// sRGB.
    pub const SRGB: u32 = 0;
    /// sRGB with a linear transfer function.
    pub const LINEAR_SRGB: u32 = 1;
    /// CIELAB.
    pub const LAB: u32 = 2;
    /// CIELAB in cylindrical form: lightness, chroma, hue.
    pub const LCH: u32 = 3;
    /// Hue, saturation, lightness over sRGB.
    pub const HSL: u32 = 4;
    /// Hue, whiteness, blackness over sRGB.
    pub const HWB: u32 = 5;
    /// Oklab.
    pub const OKLAB: u32 = 6;
    /// Oklab in cylindrical form: lightness, chroma, hue.
    pub const OKLCH: u32 = 7;
    /// Display P3.
    pub const DISPLAY_P3: u32 = 8;
    /// Adobe RGB (1998).
    pub const A98_RGB: u32 = 9;
    /// ProPhoto RGB.
    pub const PROPHOTO_RGB: u32 = 10;
    /// ITU-R BT.2020.
    pub const REC2020: u32 = 11;
    /// ACES2065-1.
    pub const ACES2065_1: u32 = 12;
    /// ACEScg.
    pub const ACES_CG: u32 = 13;
    /// CIE XYZ relative to the D50 white point.
    pub const XYZ_D50: u32 = 14;
    /// CIE XYZ relative to the D65 white point.
    pub const XYZ_D65: u32 = 15;
}

/// Which way round the hue circle a cylindrical space interpolates.
pub mod hue_direction {
    /// The shorter arc.
    pub const SHORTER: u32 = 0;
    /// The longer arc.
    pub const LONGER: u32 = 1;
    /// Always with hue increasing.
    pub const INCREASING: u32 = 2;
    /// Always with hue decreasing.
    pub const DECREASING: u32 = 3;
}

/// Whether a gradient interpolates its colours multiplied by alpha.
pub mod alpha_space {
    /// Colours are multiplied by alpha before interpolating.
    pub const PREMULTIPLIED: u32 = 0;
    /// Colours are interpolated with straight alpha.
    pub const UNPREMULTIPLIED: u32 = 1;
}

/// How a gradient or an image continues past its own extent.
pub mod extend {
    /// The edge colour continues.
    pub const PAD: u32 = 0;
    /// The pattern repeats.
    pub const REPEAT: u32 = 1;
    /// The pattern repeats, mirrored each time.
    pub const REFLECT: u32 = 2;
}

/// A gradient: where it runs, how it continues, and its stops.
///
/// What `values` holds depends on `kind`; the numbers past those the kind
/// uses are zero. `stops` is borrowed for the length of the call, never
/// null, and ordered by offset.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Gradient {
    /// One of [`gradient_kind`].
    pub kind: u32,
    /// The geometry, laid out as [`gradient_kind`] says for `kind`.
    pub values: [f64; 6],
    /// How it continues past its ends, one of [`extend`].
    pub extend: u32,
    /// The space stops are interpolated in, one of [`color_space`].
    pub color_space: u32,
    /// For a cylindrical space, one of [`hue_direction`].
    pub hue_direction: u32,
    /// One of [`alpha_space`].
    pub alpha_space: u32,
    /// The first stop.
    pub stops: *const Stop,
    /// How many stops.
    pub stops_length: usize,
}

/// The shapes a [`Gradient`] takes, and what its `values` hold for each.
pub mod gradient_kind {
    /// Along a line: start x, start y, end x, end y.
    pub const LINEAR: u32 = 0;
    /// Between two circles: start centre x, start centre y, start radius,
    /// end centre x, end centre y, end radius.
    pub const RADIAL: u32 = 1;
    /// Around a centre: centre x, centre y, start angle, end angle, the
    /// angles in radians from the positive x axis, a positive angle
    /// turning positive x towards positive y.
    pub const SWEEP: u32 = 2;
}

/// What a shape is filled or stroked with.
///
/// Only the field `kind` names is read; the others are zero or null.
/// `gradient` and `image` are borrowed for the length of the call.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Paint {
    /// One of [`paint_kind`].
    pub kind: u32,
    /// The colour of a solid paint.
    pub color: Color,
    /// The gradient of a gradient paint, never null for one.
    pub gradient: *const Gradient,
    /// The image of an image paint, never null for one.
    pub image: *const Image,
    /// How an image paint continues past the image, one of [`extend`],
    /// the same along both axes.
    pub extend: u32,
}

/// What a [`Paint`] holds.
pub mod paint_kind {
    /// One colour, in `color`.
    pub const SOLID: u32 = 0;
    /// A gradient, in `gradient`.
    pub const GRADIENT: u32 = 1;
    /// An image, in `image`, continuing as `extend` says.
    pub const IMAGE: u32 = 2;
}
