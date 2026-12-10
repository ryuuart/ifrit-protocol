//! What an engine calls while it paints a page.

use core::ffi::c_void;

use crate::bytes::{Bytes, Transform};
use crate::layer::{BlurredRectangle, Layer};
use crate::paint::Paint;
use crate::path::Path;
use crate::stroke::Stroke;
use crate::text::GlyphRun;

/// The taker's drawing surface, handed to an engine for one paint.
///
/// Every function takes `context` first and is called on the thread that
/// asked for the paint, only during that call. Every pointer argument is
/// non-null and borrowed for the length of the call. Layers nest: each
/// `push_layer` is matched by one `pop_layer` before the paint returns.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Sink {
    /// The taker's own state, passed back unchanged; the engine never
    /// reads it.
    pub context: *mut c_void,
    /// Forgets everything drawn so far in this paint.
    pub reset: unsafe extern "C" fn(context: *mut c_void),
    /// Fills `shape` by `rule`, one of
    /// [`fill_rule`](crate::fill_rule), with `paint`. `paint_transform`
    /// maps the paint's coordinates to the shape's; `transform` maps the
    /// shape's to the page.
    pub fill: unsafe extern "C" fn(
        context: *mut c_void,
        shape: *const Path,
        rule: u32,
        paint: *const Paint,
        paint_transform: *const Transform,
        transform: *const Transform,
    ),
    /// Strokes `shape` with `stroke` and `paint`, the transforms as for
    /// `fill`.
    pub stroke: unsafe extern "C" fn(
        context: *mut c_void,
        shape: *const Path,
        stroke: *const Stroke,
        paint: *const Paint,
        paint_transform: *const Transform,
        transform: *const Transform,
    ),
    /// Draws a run of glyphs.
    pub glyphs: unsafe extern "C" fn(context: *mut c_void, run: *const GlyphRun),
    /// Draws a blurred rounded rectangle.
    pub blurred_rectangle:
        unsafe extern "C" fn(context: *mut c_void, rectangle: *const BlurredRectangle),
    /// Begins a layer; what follows is drawn into it.
    pub push_layer: unsafe extern "C" fn(context: *mut c_void, layer: *const Layer),
    /// Ends the innermost layer and blends it down.
    pub pop_layer: unsafe extern "C" fn(context: *mut c_void),
    /// The box of element `node` is a canvas: the taker draws that
    /// element's own picture here, `transform` mapping the box's
    /// coordinates, with its origin at the box's top left, to the page.
    pub canvas: unsafe extern "C" fn(context: *mut c_void, node: u64, transform: *const Transform),
    /// Something the page asked for is not drawn; `message` says what, in
    /// UTF-8. The taker passes each distinct message on once.
    pub report: unsafe extern "C" fn(context: *mut c_void, message: Bytes),
}
