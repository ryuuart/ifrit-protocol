//! Safe handles on what the taker hands across: its `Reply`, its `Sink`,
//! and the borrowed bytes and output places its calls carry.
//!
//! Every read through a taker's pointer and every call of a taker's
//! function happens here. A handle is made from a pointer once, at the
//! start of the exported call the pointer was handed to, and lives no
//! longer than that call; what it offers past that point is safe to call.

#![allow(unsafe_code)]

use std::marker::PhantomData;

use sigil_page_interface::{
    BlurredRectangle, Bytes, GlyphRun, Layer, Paint, Path, Reply, Sink, Stroke, Transform,
};

/// The taker's `Reply` for the length of one exported call.
#[derive(Debug)]
pub(crate) struct Answer<'call> {
    reply: Reply,
    call: PhantomData<&'call Reply>,
}

impl<'call> Answer<'call> {
    /// The reply behind `pointer`, or `None` when it is null.
    ///
    /// # Safety
    ///
    /// `pointer` is null or points at a `Reply` whose functions may be called
    /// until the exported call it was handed to returns, as the interface's
    /// `Reply` promises; the result is used only during that call.
    pub(crate) unsafe fn from_pointer(pointer: *const Reply) -> Option<Self> {
        // SAFETY: the caller promises a non-null `pointer` is a live `Reply`
        // borrowed for this call; it is copied, not kept past it.
        let reply = unsafe { pointer.as_ref() }?;
        Some(Self {
            reply: *reply,
            call: PhantomData,
        })
    }

    /// Hands back `text`: a value asked for, or the reason a call failed.
    pub(crate) fn text(&self, text: &str) {
        // SAFETY: the interface lets `reply.text` be called during the call
        // the reply was handed to, with the reply's own context and bytes
        // borrowed for the call; `text` outlives it.
        unsafe { (self.reply.text)(self.reply.context, Bytes::from_text(text)) }
    }

    /// Hands back a list of nodes.
    pub(crate) fn nodes(&self, nodes: &[u64]) {
        // SAFETY: as for `text`; a slice's pointer is never null, even when
        // it is empty, as the interface asks of a pointer with a length.
        unsafe { (self.reply.nodes)(self.reply.context, nodes.as_ptr(), nodes.len()) }
    }
}

/// The taker's `Sink` for the length of one paint.
#[derive(Debug)]
pub(crate) struct Surface<'call> {
    sink: Sink,
    call: PhantomData<&'call Sink>,
}

impl<'call> Surface<'call> {
    /// The sink behind `pointer`, or `None` when it is null.
    ///
    /// # Safety
    ///
    /// `pointer` is null or points at a `Sink` whose functions may be called
    /// until the exported call it was handed to returns, as the interface's
    /// `Sink` promises; the result is used only during that call.
    pub(crate) unsafe fn from_pointer(pointer: *const Sink) -> Option<Self> {
        // SAFETY: the caller promises a non-null `pointer` is a live `Sink`
        // borrowed for this call; it is copied, not kept past it.
        let sink = unsafe { pointer.as_ref() }?;
        Some(Self {
            sink: *sink,
            call: PhantomData,
        })
    }

    pub(crate) fn reset(&self) {
        // SAFETY: the interface lets every `Sink` function be called during
        // the paint it was handed to, with the sink's own context.
        unsafe { (self.sink.reset)(self.sink.context) }
    }

    pub(crate) fn fill(
        &self,
        shape: &Path,
        rule: u32,
        paint: &Paint,
        paint_transform: &Transform,
        transform: &Transform,
    ) {
        // SAFETY: as for `reset`; every pointer is to a value that outlives
        // the call, and what those values point into is borrowed by their
        // makers for at least as long.
        unsafe {
            (self.sink.fill)(
                self.sink.context,
                shape,
                rule,
                paint,
                paint_transform,
                transform,
            )
        }
    }

    pub(crate) fn stroke(
        &self,
        shape: &Path,
        stroke: &Stroke,
        paint: &Paint,
        paint_transform: &Transform,
        transform: &Transform,
    ) {
        // SAFETY: as for `fill`.
        unsafe {
            (self.sink.stroke)(
                self.sink.context,
                shape,
                stroke,
                paint,
                paint_transform,
                transform,
            )
        }
    }

    pub(crate) fn glyphs(&self, run: &GlyphRun) {
        // SAFETY: as for `fill`.
        unsafe { (self.sink.glyphs)(self.sink.context, run) }
    }

    pub(crate) fn blurred_rectangle(&self, rectangle: &BlurredRectangle) {
        // SAFETY: as for `fill`.
        unsafe { (self.sink.blurred_rectangle)(self.sink.context, rectangle) }
    }

    pub(crate) fn push_layer(&self, layer: &Layer) {
        // SAFETY: as for `fill`.
        unsafe { (self.sink.push_layer)(self.sink.context, layer) }
    }

    pub(crate) fn pop_layer(&self) {
        // SAFETY: as for `reset`.
        unsafe { (self.sink.pop_layer)(self.sink.context) }
    }

    pub(crate) fn canvas(&self, node: u64, transform: &Transform) {
        // SAFETY: as for `fill`.
        unsafe { (self.sink.canvas)(self.sink.context, node, transform) }
    }

    pub(crate) fn report(&self, message: &str) {
        // SAFETY: as for `fill`; the message is UTF-8, as `report` asks.
        unsafe { (self.sink.report)(self.sink.context, Bytes::from_text(message)) }
    }
}

/// The bytes `bytes` describes, refused when its pointer is null.
///
/// # Safety
///
/// A non-null `bytes.pointer` points at `bytes.length` bytes that stay
/// valid and unchanged until the exported call they were handed to
/// returns, as the interface's `Bytes` promises; the result is used only
/// during that call.
pub(crate) unsafe fn borrowed<'call>(bytes: Bytes, what: &str) -> Result<&'call [u8], String> {
    if bytes.pointer.is_null() {
        return Err(format!(
            "the {what} handed to the page engine is a null pointer"
        ));
    }
    // SAFETY: the pointer is not null, and the caller promises it holds
    // `length` bytes borrowed for this call.
    Ok(unsafe { std::slice::from_raw_parts(bytes.pointer, bytes.length) })
}

/// A place the taker gave for a result, refused when it is null.
///
/// # Safety
///
/// A non-null `pointer` is valid for writing one `T` until the exported
/// call it was handed to returns, as the interface promises of every output
/// pointer; the result is used only during that call.
pub(crate) unsafe fn output<'call, T>(pointer: *mut T, what: &str) -> Result<&'call mut T, String> {
    // SAFETY: the caller promises a non-null `pointer` is writable for this
    // call, and nothing else reads or writes it while the call runs.
    unsafe { pointer.as_mut() }.ok_or_else(|| format!("the place for the {what} is a null pointer"))
}
