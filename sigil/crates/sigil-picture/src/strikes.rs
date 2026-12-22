//! The pictures a font keeps of its glyphs, one for each size it was drawn
//! at, and where the executors lay one for a glyph of any size.
//!
//! `skrifa` reads the tables and picks the picture nearest a size. Where the
//! picture is laid is decided inside the glyph renderer both executors
//! share, which does not say it, so it is worked out here by the same
//! steps: the ink bounds and the device executor both need it.

use kurbo::{Affine, Rect};
use skrifa::bitmap::{BitmapData, BitmapFormat, BitmapGlyph, BitmapStrikes, Origin};
use skrifa::instance::Size;
use skrifa::raw::TableProvider;
use skrifa::string::StringId;
use skrifa::{FontRef, GlyphId, MetadataProvider};

/// The strikes of a font that has any: its glyphs' pictures at each size.
pub(crate) struct Strikes<'a> {
    strikes: BitmapStrikes<'a>,
    units_per_em: f32,
    /// Apple's emoji stand an eighth of the em lower than their tables say.
    lowered: bool,
}

/// One glyph's picture at one size.
pub(crate) struct Strike<'a> {
    glyph: BitmapGlyph<'a>,
    /// The picture as a PNG file, the one form the executors read.
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    pub(crate) png: &'a [u8],
    lowered: bool,
    units_per_em: f32,
}

impl<'a> Strikes<'a> {
    /// The font's strikes, or `None` for a font that has none.
    pub(crate) fn of(font: &FontRef<'a>) -> Option<Self> {
        let strikes = font.bitmap_strikes();
        if strikes.is_empty() {
            return None;
        }
        let lowered = strikes.format() == Some(BitmapFormat::Sbix)
            && font
                .localized_strings(StringId::POSTSCRIPT_NAME)
                .any(|name| name.chars().eq("AppleColorEmoji".chars()));
        Some(Self {
            strikes,
            units_per_em: f32::from(font.head().ok()?.units_per_em()),
            lowered,
        })
    }

    /// The picture drawn for a glyph that is `size` pixels to the em on the
    /// target. `None` when the font has none, or one that is not a PNG,
    /// for which the executors draw the glyph's outline.
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    pub(crate) fn nearest(&self, glyph: u32, size: f32) -> Option<Strike<'a>> {
        self.strike(self.strikes.glyph_for_size(Size::new(size), GlyphId::new(glyph))?)
    }

    /// The box around every picture of a glyph, in ems around the glyph's
    /// origin with y growing downward.
    pub(crate) fn reach(&self, glyph: u32) -> Option<Rect> {
        self.strikes
            .iter()
            .filter_map(|strike| self.strike(strike.get(GlyphId::new(glyph))?))
            .map(|strike| {
                let picture = Rect::new(0.0, 0.0, f64::from(strike.glyph.width), f64::from(strike.glyph.height));
                strike.laid(1.0).transform_rect_bbox(picture)
            })
            .reduce(|one, other| one.union(other))
    }

    fn strike(&self, glyph: BitmapGlyph<'a>) -> Option<Strike<'a>> {
        let BitmapData::Png(png) = glyph.data else {
            return None;
        };
        Some(Strike {
            glyph,
            png,
            lowered: self.lowered,
            units_per_em: self.units_per_em,
        })
    }
}

impl Strike<'_> {
    /// How many pixels to the em the picture was drawn at, across and down.
    #[cfg_attr(not(feature = "gpu"), allow(dead_code))]
    pub(crate) fn size(&self) -> (f32, f32) {
        (self.glyph.ppem_x, self.glyph.ppem_y)
    }

    /// Where the picture's pixels land around the origin of a glyph of
    /// `size`.
    pub(crate) fn laid(&self, size: f32) -> Affine {
        let glyph = &self.glyph;
        let bearing = if self.lowered {
            (0.0, f64::from(size) / 8.0)
        } else {
            let unit = size / self.units_per_em;
            (f64::from(glyph.bearing_x * unit), -f64::from(glyph.bearing_y * unit))
        };
        let raised = match glyph.placement_origin {
            Origin::TopLeft => 0.0,
            Origin::BottomLeft => f64::from(glyph.height),
        };
        Affine::translate(bearing)
            * Affine::scale_non_uniform(f64::from(size / glyph.ppem_x), f64::from(size / glyph.ppem_y))
            * Affine::translate((f64::from(glyph.inner_bearing_x), f64::from(-glyph.inner_bearing_y)))
            * Affine::translate((0.0, -raised))
    }
}
