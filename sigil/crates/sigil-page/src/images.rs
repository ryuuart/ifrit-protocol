//! The images a page paints, converted once each to the form a picture
//! holds.

use std::collections::HashMap;

use sigil_core::Result;
use sigil_page_interface::{image_alpha, image_format};
use sigil_picture::Image;

use crate::convert;

/// How many paints an image the document stopped drawing is kept for, so an
/// image that flickers out for a frame is not converted again.
const IMAGE_RETENTION: u64 = 120;

/// Converted images by the identity the engine gives their pixels, each
/// with the paint it was last drawn in.
#[derive(Debug, Default)]
pub(crate) struct Images {
    known: HashMap<u64, (Image, u64)>,
    paint: u64,
}

/// An image as the engine lends it for one call.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Lent<'a> {
    pub(crate) identity: u64,
    pub(crate) width: u32,
    pub(crate) height: u32,
    /// One of the interface's image formats.
    pub(crate) format: u32,
    /// One of the interface's image alphas.
    pub(crate) alpha: u32,
    pub(crate) pixels: &'a [u8],
}

impl Images {
    /// Marks the start of one paint and forgets images not drawn lately.
    pub(crate) fn begin(&mut self) {
        self.paint += 1;
        let paint = self.paint;
        self.known.retain(|_, (_, last)| paint - *last <= IMAGE_RETENTION);
    }

    /// The picture's image for what the engine lent: converted the first
    /// time its identity is seen, then kept. `None` when its pixels cannot
    /// make an image a picture holds.
    pub(crate) fn get(&mut self, lent: Lent<'_>) -> Result<Option<Image>> {
        let paint = self.paint;
        if let Some((image, last)) = self.known.get_mut(&lent.identity) {
            *last = paint;
            return Ok(Some(image.clone()));
        }
        let mut rgba = lent.pixels.to_vec();
        match lent.format {
            image_format::RGBA8 => {}
            image_format::BGRA8 => rgba.chunks_exact_mut(4).for_each(|pixel| pixel.swap(0, 2)),
            other => return Err(convert::unknown("an image format", other)),
        }
        match lent.alpha {
            image_alpha::STRAIGHT => {}
            image_alpha::PREMULTIPLIED => {
                for pixel in rgba.chunks_exact_mut(4) {
                    let alpha = u32::from(pixel[3]);
                    if alpha != 0 && alpha != 255 {
                        for channel in &mut pixel[..3] {
                            *channel = ((u32::from(*channel) * 255 + alpha / 2) / alpha).min(255) as u8;
                        }
                    }
                }
            }
            other => return Err(convert::unknown("an image alpha", other)),
        }
        let Ok(image) = Image::from_rgba8(lent.width, lent.height, rgba) else {
            return Ok(None);
        };
        self.known.insert(lent.identity, (image.clone(), paint));
        Ok(Some(image))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_image_is_converted_to_straight_rgba_once_and_forgotten_when_unused() {
        let mut images = Images::default();
        images.begin();
        let lent = Lent {
            identity: 7,
            width: 1,
            height: 1,
            format: image_format::BGRA8,
            alpha: image_alpha::PREMULTIPLIED,
            pixels: &[0, 64, 128, 128],
        };
        let image = images.get(lent).unwrap().unwrap();
        assert_eq!(image.rgba8(), [255, 128, 0, 128]);
        let again = images.get(Lent { pixels: &[9, 9, 9, 9], ..lent }).unwrap().unwrap();
        assert_eq!(again.id(), image.id(), "the same identity is not converted again");

        for _ in 0..=IMAGE_RETENTION {
            images.begin();
        }
        let fresh = images.get(Lent { pixels: &[9, 9, 9, 255], ..lent }).unwrap().unwrap();
        assert_ne!(fresh.id(), image.id());
        assert!(images.get(Lent { identity: 8, format: 5, ..lent }).is_err());
        assert!(images.get(Lent { identity: 9, width: 2, ..lent }).unwrap().is_none());
    }
}
