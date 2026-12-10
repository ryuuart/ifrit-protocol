//! Layers, the filters a layer carries, and blurred rectangles.

use crate::bytes::{Color, Transform};
use crate::path::Path;

/// One filter applied to what a layer drew, before it is blended down.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Filter {
    /// One of [`filter_kind`]; the fields it does not read are zero.
    pub kind: u32,
    /// The shadow's horizontal offset.
    pub dx: f32,
    /// The shadow's vertical offset.
    pub dy: f32,
    /// The Gaussian's standard deviation.
    pub sigma: f32,
    /// The shadow's colour.
    pub color: Color,
}

/// What a [`Filter`] does.
pub mod filter_kind {
    /// Nothing.
    pub const NONE: u32 = 0;
    /// A Gaussian blur of standard deviation `sigma`.
    pub const BLUR: u32 = 1;
    /// A shadow of the layer's alpha, offset by `dx` and `dy`, blurred by
    /// `sigma` and tinted `color`, drawn beneath the layer.
    pub const DROP_SHADOW: u32 = 2;
}

/// A group drawn on its own and then blended onto what is beneath it.
///
/// Everything drawn between the [`Sink`](crate::Sink) call that pushes it
/// and the call that pops it belongs to the layer. `clip` is borrowed for
/// the length of the call.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Layer {
    /// The outline the layer is confined to; null means unconfined.
    pub clip: *const Path,
    /// Maps `clip` to the page.
    pub transform: Transform,
    /// How colours combine, one of [`mix`].
    pub mix: u32,
    /// How coverage combines, one of [`compose`].
    pub compose: u32,
    /// The layer's opacity, from 0 to 1.
    pub opacity: f32,
    /// What is done to the layer before it is blended.
    pub filter: Filter,
}

/// How a layer's colours combine with those beneath it.
pub mod mix {
    /// The layer's colour replaces the colour beneath.
    pub const NORMAL: u32 = 0;
    /// The colours multiply.
    pub const MULTIPLY: u32 = 1;
    /// The complements multiply.
    pub const SCREEN: u32 = 2;
    /// Multiply or screen, chosen by the colour beneath.
    pub const OVERLAY: u32 = 3;
    /// The darker of the two.
    pub const DARKEN: u32 = 4;
    /// The lighter of the two.
    pub const LIGHTEN: u32 = 5;
    /// The colour beneath brightened by the layer.
    pub const COLOR_DODGE: u32 = 6;
    /// The colour beneath darkened by the layer.
    pub const COLOR_BURN: u32 = 7;
    /// Multiply or screen, chosen by the layer's colour.
    pub const HARD_LIGHT: u32 = 8;
    /// A softer hard light.
    pub const SOFT_LIGHT: u32 = 9;
    /// The absolute difference.
    pub const DIFFERENCE: u32 = 10;
    /// A lower-contrast difference.
    pub const EXCLUSION: u32 = 11;
    /// The layer's hue with the saturation and luminosity beneath.
    pub const HUE: u32 = 12;
    /// The layer's saturation with the hue and luminosity beneath.
    pub const SATURATION: u32 = 13;
    /// The layer's hue and saturation with the luminosity beneath.
    pub const COLOR: u32 = 14;
    /// The layer's luminosity with the hue and saturation beneath.
    pub const LUMINOSITY: u32 = 15;
}

/// How a layer's coverage combines with what is beneath it, as the
/// Porter-Duff operators name it: the layer is the source, what is beneath
/// is the destination.
pub mod compose {
    /// Neither is kept.
    pub const CLEAR: u32 = 0;
    /// Only the source.
    pub const COPY: u32 = 1;
    /// Only the destination.
    pub const DESTINATION: u32 = 2;
    /// The source over the destination.
    pub const SOURCE_OVER: u32 = 3;
    /// The destination over the source.
    pub const DESTINATION_OVER: u32 = 4;
    /// The source where the destination is.
    pub const SOURCE_IN: u32 = 5;
    /// The destination where the source is.
    pub const DESTINATION_IN: u32 = 6;
    /// The source where the destination is not.
    pub const SOURCE_OUT: u32 = 7;
    /// The destination where the source is not.
    pub const DESTINATION_OUT: u32 = 8;
    /// The source where the destination is, over the destination.
    pub const SOURCE_ATOP: u32 = 9;
    /// The destination where the source is, over the source.
    pub const DESTINATION_ATOP: u32 = 10;
    /// Each where the other is not.
    pub const XOR: u32 = 11;
    /// The sum of both.
    pub const PLUS: u32 = 12;
    /// The sum of both, each channel clamped to 1.
    pub const PLUS_LIGHTER: u32 = 13;
}

/// A rounded rectangle blurred by a Gaussian: a box shadow.
///
/// `within` is borrowed for the length of the call.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct BlurredRectangle {
    /// The rectangle before blurring: x0, y0, x1, y1.
    pub rectangle: [f64; 4],
    /// The corner radius.
    pub radius: f64,
    /// The Gaussian's standard deviation.
    pub sigma: f64,
    /// The colour.
    pub color: Color,
    /// The outline the result is confined to; null means unconfined.
    pub within: *const Path,
    /// When true, the coverage is the complement of the blurred rectangle,
    /// for a shadow cast inward.
    pub inverted: bool,
    /// Maps the rectangle and `within` to the page.
    pub transform: Transform,
}
