//! The glyphs a device draws from the pictures their font keeps of them.
//!
//! workaround: the device's glyph renderer hands such a glyph to the device
//! as pixels in memory, and the device takes images only as textures: it
//! panics on any other. These glyphs are therefore taken out of their run
//! and drawn as images are, from a texture each is uploaded to once, where
//! the glyph renderer would have laid them. A glyph with a picture in a form
//! the glyph renderer does not read is left in its run, where its outline
//! is drawn.

use std::collections::HashMap;

use kurbo::{Affine, Point, Vec2};
use skrifa::{FontRef, GlyphId, MetadataProvider};

use super::textures::IMAGE_RETENTION;
use crate::replay::GlyphImage;
use crate::strikes::Strikes;
use crate::{GlyphRun, Image};

/// How far two scales or a skew may be from equal or from none for the
/// glyph renderer to take a transform as an even scale, which it then makes
/// part of the glyph's size.
const EVEN: f64 = 1.0 / 4096.0;

/// Which picture: the font by the identity of its data and its index, the
/// glyph, and the bits of the size the picture was drawn at.
type Key = (u64, u32, u32, [u32; 2]);

/// The pictures of glyphs drawn lately, each decoded once.
#[derive(Default)]
pub(super) struct GlyphImages {
    decoded: HashMap<Key, Decoded>,
}

struct Decoded {
    /// `None` for a picture that is not a readable PNG.
    image: Option<Image>,
    last_used: u64,
}

impl GlyphImages {
    /// The glyphs of `run` that are drawn as images under `transform`, the
    /// run's onto the target, in their order in the run. `draw` counts the
    /// target's draws.
    pub(super) fn of(&mut self, run: &GlyphRun, transform: Affine, draw: u64) -> Vec<GlyphImage> {
        let Ok(font) = FontRef::from_index(run.font.data.data(), run.font.index) else {
            return Vec::new();
        };
        let Some(strikes) = Strikes::of(&font) else {
            return Vec::new();
        };
        let painted = font.color_glyphs();
        let (size, around_origin) = on_target(run, transform);
        let spaced = transform.with_translation(Vec2::ZERO);
        let mut images = Vec::new();
        for (index, glyph) in run.glyphs.iter().enumerate() {
            // A glyph the font paints in layers is drawn as those.
            if painted.get(GlyphId::new(glyph.id)).is_some() {
                continue;
            }
            let Some(strike) = strikes.nearest(glyph.id, size) else {
                continue;
            };
            let (across, down) = strike.size();
            let key = (run.font.data.id(), run.font.index, glyph.id, [across.to_bits(), down.to_bits()]);
            let decoded = self.decoded.entry(key).or_insert_with(|| Decoded {
                image: Image::from_png(strike.png).ok(),
                last_used: draw,
            });
            decoded.last_used = draw;
            let Some(image) = &decoded.image else {
                continue;
            };
            let origin = spaced * Point::new(f64::from(glyph.x), f64::from(glyph.y));
            images.push(GlyphImage {
                index,
                image: image.clone(),
                transform: Affine::translate(origin.to_vec2()) * around_origin * strike.laid(size),
            });
        }
        images
    }

    /// Lets go of the pictures no draw has shown for as long as an image is
    /// kept.
    pub(super) fn release_unused(&mut self, draw: u64) {
        self.decoded.retain(|_, decoded| draw - decoded.last_used <= IMAGE_RETENTION);
    }
}

/// How many pixels to the em the run's glyphs are on the target, which
/// decides the picture each is drawn from, and what is left of its
/// transforms around each glyph's origin. A transform that is an even scale
/// becomes part of the size; any other leaves the size the run's own.
fn on_target(run: &GlyphRun, transform: Affine) -> (f32, Affine) {
    let whole = transform * run.glyph_transform.unwrap_or(Affine::IDENTITY);
    let [across, skew, lean, down, right, below] = whole.as_coeffs();
    let even = (across - down).abs() <= EVEN && across > 0.0 && down > 0.0 && skew.abs() <= EVEN && lean.abs() <= EVEN;
    if even {
        (run.size * down as f32, Affine::translate((right, below)))
    } else {
        (run.size, whole)
    }
}
