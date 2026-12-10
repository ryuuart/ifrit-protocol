//! The plain values every other crossing value is built from.

use core::ptr::NonNull;

/// A run of bytes the receiver reads but does not own.
///
/// The bytes are borrowed for the length of the call they are handed to;
/// a receiver that keeps them copies them. Where the bytes are text they
/// are UTF-8. The pointer is never null: an empty run points at a dangling,
/// aligned address and has length zero.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Bytes {
    /// The first byte.
    pub pointer: *const u8,
    /// How many bytes follow `pointer`.
    pub length: usize,
}

impl Bytes {
    /// No bytes.
    pub const EMPTY: Self = Self {
        pointer: NonNull::<u8>::dangling().as_ptr().cast_const(),
        length: 0,
    };

    /// Describes `bytes`. The result points into `bytes` and is valid only
    /// while `bytes` is, so it is made for the one call it is handed to.
    pub const fn from_slice(bytes: &[u8]) -> Self {
        Self {
            pointer: bytes.as_ptr(),
            length: bytes.len(),
        }
    }

    /// Describes the UTF-8 of `text`, under the same terms as
    /// [`Bytes::from_slice`].
    pub const fn from_text(text: &str) -> Self {
        Self::from_slice(text.as_bytes())
    }
}

impl From<&[u8]> for Bytes {
    fn from(bytes: &[u8]) -> Self {
        Self::from_slice(bytes)
    }
}

impl From<&str> for Bytes {
    fn from(text: &str) -> Self {
        Self::from_text(text)
    }
}

/// An affine map as six coefficients `[a, b, c, d, e, f]`, mapping a point
/// `(x, y)` to `(a·x + c·y + e, b·x + d·y + f)`: the order
/// `kurbo::Affine::as_coeffs` gives and `kurbo::Affine::new` takes.
pub type Transform = [f64; 6];

/// A colour in sRGB with straight alpha, each channel from 0 to 1.
#[repr(C)]
#[derive(Clone, Copy, Debug)]
pub struct Color {
    /// Red.
    pub red: f32,
    /// Green.
    pub green: f32,
    /// Blue.
    pub blue: f32,
    /// Opacity, not multiplied into the other channels.
    pub alpha: f32,
}

#[cfg(test)]
mod tests {
    use super::Bytes;

    #[test]
    fn bytes_describe_their_source_and_empty_has_no_length() {
        let text = "π page";
        let from_text = Bytes::from_text(text);
        assert_eq!(from_text.length, text.len());
        assert_eq!(from_text.pointer, text.as_ptr());
        let raw: &[u8] = &[1, 2, 3];
        assert_eq!(Bytes::from(raw).length, 3);
        assert_eq!(Bytes::EMPTY.length, 0);
        assert!(!Bytes::EMPTY.pointer.is_null());
    }
}
