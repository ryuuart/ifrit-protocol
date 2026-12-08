//! Reading what the engine lends for the length of one call, and naming a
//! panic caught before it could unwind into the engine.

use std::any::Any;

use sigil_core::Error;
use sigil_page_interface::Bytes;

/// The bytes `bytes` describes.
///
/// # Safety
///
/// `bytes` came across the boundary in the call now running, so by the
/// interface's rules its pointer is never null, points at `length` bytes,
/// and stays valid until that call returns; the slice must not outlive it.
pub(crate) unsafe fn bytes<'a>(bytes: Bytes) -> &'a [u8] {
    // SAFETY: the caller's promise, which is the interface's rule for a
    // pointer paired with a length.
    unsafe { slice(bytes.pointer, bytes.length) }
}

/// The `length` values from `pointer`.
///
/// # Safety
///
/// As for [`bytes`]: a pointer paired with a length in the call now
/// running, never null and borrowed until that call returns.
pub(crate) unsafe fn slice<'a, T>(pointer: *const T, length: usize) -> &'a [T] {
    // SAFETY: the caller's promise.
    unsafe { std::slice::from_raw_parts(pointer, length) }
}

/// The failure a caught panic stands for: its message, when it has one.
pub(crate) fn from_panic(payload: &(dyn Any + Send)) -> Error {
    let message = payload
        .downcast_ref::<&str>()
        .map(|text| (*text).to_owned())
        .or_else(|| payload.downcast_ref::<String>().cloned())
        .unwrap_or_else(|| "a panic with no message".to_owned());
    Error::new(message)
}
