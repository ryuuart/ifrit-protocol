//! Floats compared and hashed by their bit pattern, for values that key a
//! cache.
//!
//! A float is not `Eq` and not `Hash`, because `NaN` is not equal to itself
//! and `0.0` equals `-0.0`. A cache key needs both, and needs them to agree:
//! two keys are one entry exactly when every float in them has the same
//! bits. That makes `0.0` and `-0.0` two entries, which a cache can afford,
//! and makes a `NaN` find itself, which it must.

use std::hash::{Hash, Hasher};

use fontique::{FontStyle, FontWeight, FontWidth};
use harfrust::Tag;
use harfrust::font::Variation;

/// A value with floats in it, seen as something that is `Eq` and `Hash`.
pub(crate) trait Bitwise {
    /// The value with each float replaced by its bits.
    type Bits: Eq + Hash;

    fn bits(&self) -> Self::Bits;
}

impl Bitwise for f32 {
    type Bits = u32;

    fn bits(&self) -> u32 {
        self.to_bits()
    }
}

impl Bitwise for FontWeight {
    type Bits = u32;

    fn bits(&self) -> u32 {
        self.value().to_bits()
    }
}

impl Bitwise for FontWidth {
    type Bits = u32;

    fn bits(&self) -> u32 {
        self.ratio().to_bits()
    }
}

impl Bitwise for FontStyle {
    /// Which style it is, and the angle an oblique names.
    type Bits = (u8, Option<u32>);

    fn bits(&self) -> Self::Bits {
        match self {
            FontStyle::Normal => (0, None),
            FontStyle::Italic => (1, None),
            FontStyle::Oblique(angle) => (2, angle.map(f32::to_bits)),
        }
    }
}

impl Bitwise for Variation {
    type Bits = (Tag, u32);

    fn bits(&self) -> Self::Bits {
        (self.tag, self.value.to_bits())
    }
}

/// A slice compared and hashed element by element through [`Bitwise`].
#[derive(Clone, Copy, Debug)]
pub(crate) struct BitwiseSlice<'a, T>(pub &'a [T]);

impl<T: Bitwise> PartialEq for BitwiseSlice<'_, T> {
    fn eq(&self, other: &Self) -> bool {
        self.0.len() == other.0.len() && self.0.iter().zip(other.0).all(|(a, b)| a.bits() == b.bits())
    }
}

impl<T: Bitwise> Eq for BitwiseSlice<'_, T> {}

impl<T: Bitwise> Hash for BitwiseSlice<'_, T> {
    fn hash<H: Hasher>(&self, state: &mut H) {
        state.write_usize(self.0.len());
        for item in self.0 {
            item.bits().hash(state);
        }
    }
}

#[cfg(test)]
mod tests {
    use std::hash::BuildHasher;

    use super::*;

    #[test]
    fn equal_bits_are_one_key_and_a_signed_zero_is_another() {
        let a = [Variation::new(Tag::new(b"wght"), 650.0)];
        let b = [Variation::new(Tag::new(b"wght"), 650.0)];
        assert_eq!(BitwiseSlice(&a), BitwiseSlice(&b));
        let state = hashbrown::DefaultHashBuilder::default();
        assert_eq!(state.hash_one(BitwiseSlice(&a)), state.hash_one(BitwiseSlice(&b)));
        assert_ne!(0.0_f32.bits(), (-0.0_f32).bits());
        assert_eq!(f32::NAN.bits(), f32::NAN.bits());
        assert_ne!(BitwiseSlice(&a), BitwiseSlice(&[]));
    }
}
