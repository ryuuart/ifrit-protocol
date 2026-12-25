//! What a texture's bytes are, and colour carried between its encoded
//! bytes and light.

use std::sync::OnceLock;

use bevy::color::Srgba;

/// What a texture's bytes are.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Texel {
    /// sRGB colour, as a picture is drawn.
    Color,
    /// Numbers from nothing to one, a byte each, read as they are: a
    /// surface map or a map of normals.
    Data,
}

/// How finely linear light is divided where it is turned back into sRGB.
const ENCODING_STEPS: usize = 4096;

/// Linear light for each sRGB byte.
pub(crate) fn decoding() -> &'static [f32; 256] {
    static TABLE: OnceLock<[f32; 256]> = OnceLock::new();
    TABLE.get_or_init(|| {
        std::array::from_fn(|byte| Srgba::gamma_function(byte as f32 / 255.0))
    })
}

/// The sRGB byte for linear light from nothing to one, in even steps.
pub(crate) fn encoding() -> &'static [u8] {
    static TABLE: OnceLock<Vec<u8>> = OnceLock::new();
    TABLE.get_or_init(|| {
        (0..=ENCODING_STEPS)
            .map(|step| {
                let light = step as f32 / ENCODING_STEPS as f32;
                (Srgba::gamma_function_inverse(light) * 255.0).round() as u8
            })
            .collect()
    })
}

pub(crate) fn encoded(table: &[u8], light: f32) -> u8 {
    table[(light.clamp(0.0, 1.0) * ENCODING_STEPS as f32).round() as usize]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_entry_of_the_two_tables_is_what_the_curve_of_srgb_gives() {
        for (byte, light) in decoding().iter().enumerate() {
            let encoded = byte as f32 / 255.0;
            let want = if encoded <= 0.04045 { encoded / 12.92 } else { ((encoded + 0.055) / 1.055).powf(2.4) };
            assert_eq!(*light, want, "byte {byte}");
        }
        assert_eq!(encoding().len(), ENCODING_STEPS + 1);
        for (step, byte) in encoding().iter().enumerate() {
            let light = step as f32 / ENCODING_STEPS as f32;
            let encoded = if light <= 0.003_130_8 { light * 12.92 } else { 1.055 * light.powf(1.0 / 2.4) - 0.055 };
            assert_eq!(*byte, (encoded * 255.0).round() as u8, "step {step}");
        }
    }
}
