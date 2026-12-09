//! What a face measures at a size: how far it reaches above and below the
//! baseline, the heights of its letters, and where its lines run.

use harfrust::{GlyphId, ShaperFont};

use crate::fonts::Face;

/// A face's measurements at one size, in the same units as the size, with
/// y pointing down the page.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct FaceMetrics {
    /// The em size the face is measured at.
    pub size: f32,
    /// How far the face reaches above the baseline, positive.
    pub ascent: f32,
    /// How far the face reaches below the baseline, positive.
    pub descent: f32,
    /// The gap the face asks for between one line's descent and the next
    /// line's ascent.
    pub leading: f32,
    /// The height of the lowercase letters above the baseline: the face's
    /// own figure, else the top of its `x`, else zero.
    pub x_height: f32,
    /// The height of the capitals above the baseline: the face's own
    /// figure, else the top of its `H`, else zero.
    pub cap_height: f32,
    /// Where the face draws an underline, if it says: a face that gives
    /// the line no thickness has said nothing.
    pub underline: Option<DecorationLine>,
    /// Where the face draws a line through its text, if it says, as for
    /// the underline.
    pub strike_through: Option<DecorationLine>,
}

/// A line drawn along text, as a face places it.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct DecorationLine {
    /// From the baseline to the top edge of the line, down the page: an
    /// underline's is positive, a strike-through's negative.
    pub offset: f32,
    /// How thick the line is drawn.
    pub thickness: f32,
}

impl FaceMetrics {
    /// `face`'s measurements at `size`, at the face's instance, so they are
    /// the numbers the glyphs shaped in it were measured with.
    ///
    /// The ascent, descent and leading are of the first line the face
    /// states that applies: the typographic line when the face says to use
    /// it, else the line the horizontal header states, else the
    /// typographic line, else the clipping line with no leading.
    pub fn of(face: &Face, size: f32) -> Self {
        let font = face.instance();
        let metrics = font.metrics();
        let scale = size / f32::from(face.units_per_em());
        let line = metrics.h_line().unwrap_or_default();
        let glyph_top = |character| {
            let glyph = face.glyph(character)?;
            font.glyph_metrics()
                .extents(GlyphId::new(glyph))
                .map(|extents| extents.y_bearing)
        };
        let height = |stated: Option<f32>, letter| {
            let units = stated.filter(|value| *value > 0.0).or_else(|| glyph_top(letter));
            units.unwrap_or(0.0) * scale
        };
        let style = font.style_metrics();
        let decoration = |stated: Option<harfrust::font::metrics::Decoration>| {
            stated
                .filter(|line| line.thickness.to_f32() > 0.0)
                .map(|line| DecorationLine {
                    offset: -line.position.to_f32() * scale,
                    thickness: line.thickness.to_f32() * scale,
                })
        };
        Self {
            size,
            ascent: line.ascender.to_f32() * scale,
            descent: -line.descender.to_f32() * scale,
            leading: line.line_gap.to_f32() * scale,
            x_height: height(metrics.x_height.map(|value| value.to_f32()), 'x'),
            cap_height: height(metrics.cap_height.map(|value| value.to_f32()), 'H'),
            underline: decoration(style.underline),
            strike_through: decoration(style.strike_through),
        }
    }

    /// The face's own single-spaced line: ascent to descent, plus the
    /// leading the face asks for between its lines.
    pub fn line_height(&self) -> f32 {
        self.ascent + self.descent + self.leading
    }
}

impl Face {
    /// How far `glyph` moves the pen, in ems of the face, at the face's
    /// instance: across a line, or, when `vertical`, down a column.
    ///
    /// A face with no vertical advances of its own advances every glyph in
    /// a column by its line's height, ascent to descent.
    pub fn advance_em(&self, glyph: u32, vertical: bool) -> f32 {
        let font = ShaperFont::new(self.instance());
        let glyph = GlyphId::new(glyph);
        // The shaper points y up, so a column's advance comes back negative
        // for a pen that runs down the page.
        let units = if vertical {
            font.glyph_v_advance(glyph).saturating_neg()
        } else {
            font.glyph_h_advance(glyph)
        };
        units as f32 / f32::from(self.units_per_em())
    }
}
