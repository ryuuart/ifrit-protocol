//! Glyphs as curves.
//!
//! A layout's glyphs are drawn by a rasteriser that reads the face itself.
//! When an author wants the shape and not the mark (to stroke a letter on
//! little by little, to clip by a word, to flow other text round a
//! heading) the outline is read out of the face here, as a path with y
//! running down like everything else a picture holds.

use sigil_picture::kurbo::{Affine, BezPath};
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::outline::{DrawSettings, OutlinePen};
use skrifa::{FontRef, GlyphId, MetadataProvider};

use crate::{Layout, Run};

/// Writes a face's outline, whose y runs up, into a path whose y runs down.
struct Downward(BezPath);

impl OutlinePen for Downward {
    fn move_to(&mut self, x: f32, y: f32) {
        self.0.move_to((f64::from(x), -f64::from(y)));
    }

    fn line_to(&mut self, x: f32, y: f32) {
        self.0.line_to((f64::from(x), -f64::from(y)));
    }

    fn quad_to(&mut self, cx0: f32, cy0: f32, x: f32, y: f32) {
        self.0.quad_to((f64::from(cx0), -f64::from(cy0)), (f64::from(x), -f64::from(y)));
    }

    fn curve_to(&mut self, cx0: f32, cy0: f32, cx1: f32, cy1: f32, x: f32, y: f32) {
        self.0.curve_to(
            (f64::from(cx0), -f64::from(cy0)),
            (f64::from(cx1), -f64::from(cy1)),
            (f64::from(x), -f64::from(y)),
        );
    }

    fn close(&mut self) {
        self.0.close_path();
    }
}

/// A glyph as its face draws it at `size` and `coords`, about its origin.
pub(crate) fn drawn(font: &FontRef<'_>, glyph: u32, size: f32, coords: &[NormalizedCoord]) -> Option<BezPath> {
    let mut pen = Downward(BezPath::new());
    let settings = DrawSettings::unhinted(Size::new(size), LocationRef::new(coords));
    font.outline_glyphs().get(GlyphId::new(glyph))?.draw(settings, &mut pen).ok()?;
    Some(pen.0)
}

impl Run {
    /// The outline of this run's glyph `index` with the glyph's origin at
    /// (0, 0), or `None` when the run has no such glyph or the face holds
    /// no outline for it, as a face of colour bitmaps does not.
    pub fn outline(&self, index: usize) -> Option<BezPath> {
        let glyph = self.glyphs.glyphs.get(index)?;
        let font = FontRef::from_index(self.glyphs.font.data.as_ref(), self.glyphs.font.index).ok()?;
        let coords: Vec<NormalizedCoord> =
            self.glyphs.coords.iter().map(|bits| NormalizedCoord::from_bits(*bits)).collect();
        let mut path = drawn(&font, glyph.id, self.glyphs.size, &coords)?;
        if let Some(slant) = self.glyphs.glyph_transform {
            path.apply_affine(slant);
        }
        Some(path)
    }
}

impl Layout {
    /// The outline of one glyph with its origin at (0, 0): where the
    /// layout put that origin is the glyph's own position.
    pub fn glyph_outline(&self, run: usize, index: usize) -> Option<BezPath> {
        self.runs.get(run)?.outline(index)
    }

    /// Every glyph's outline as one path, in the layout's coordinates.
    /// Decorations are not part of it.
    pub fn outline(&self) -> BezPath {
        let mut whole = BezPath::new();
        for run in &self.runs {
            for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
                let Some(mut path) = run.outline(index) else {
                    continue;
                };
                let place = run.glyphs.transform
                    * Affine::translate((f64::from(glyph.x), f64::from(glyph.y)));
                path.apply_affine(place);
                whole.extend(path);
            }
        }
        whole
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use crate::{Fonts, Paragraph, Style};

    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn ten() -> Style {
        Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            ..Style::default()
        }
    }

    #[test]
    fn a_glyphs_outline_sits_on_its_own_origin_above_the_baseline() {
        let layout = Paragraph::new("ab", ten()).layout(&mut fonts());
        let second = layout.glyph_outline(0, 1).unwrap().bounding_box();
        // The second letter's outline starts at its own origin, not at
        // where the line put it, and rises from the baseline.
        assert!(second.x0 >= 0.0 && second.x1 <= 6.0, "{second:?}");
        assert!(second.y1 <= 0.01 && second.y0 < 0.0, "{second:?}");
        assert!(layout.glyph_outline(0, 2).is_none());
        assert!(layout.glyph_outline(1, 0).is_none());
    }

    /// The left edges of what `ink` says is inked in the topmost and the
    /// lowest of its rows, in pixels.
    fn left_edges(ink: &sigil_picture::Image) -> (u32, u32) {
        let (width, pixels) = (ink.width(), ink.rgba8());
        let rows: Vec<u32> = pixels
            .chunks_exact(width as usize * 4)
            .filter_map(|row| row.chunks_exact(4).position(|pixel| pixel[3] > 127).map(|at| at as u32))
            .collect();
        (rows[0], rows[rows.len() - 1])
    }

    #[test]
    fn a_letter_slanted_for_want_of_an_italic_leans_the_way_the_line_reads() {
        // The face is one upright drawing whose H is seven tenths of an em
        // tall, so its top is that many tangents of fourteen degrees right.
        let style = Style { italic: true, size: 100.0, ..ten() };
        let layout = Paragraph::new("H", style).layout(&mut fonts());
        let leans = 70.0 * 14.0_f64.to_radians().tan();
        let outline = layout.glyph_outline(0, 0).unwrap();
        let points: Vec<_> = outline.elements().iter().filter_map(|element| element.end_point()).collect();
        let left = |y: f64| {
            points.iter().filter(|point| (point.y - y).abs() < 0.1).map(|point| point.x).fold(f64::INFINITY, f64::min)
        };
        assert!((left(-70.0) - left(0.0) - leans).abs() < 0.1, "{points:?}");

        let mut picture = sigil_picture::Picture::new();
        layout.draw(&mut picture, sigil_picture::Affine::translate((20.0, 0.0)));
        let ink = sigil_picture::cpu::render(&picture, 140.0, 130.0, &Default::default()).unwrap();
        let (top, foot) = left_edges(&ink);
        assert!((f64::from(top) - f64::from(foot) - leans).abs() < 2.0, "{top} {foot}");
    }

    #[test]
    fn the_whole_outline_is_every_glyph_where_the_layout_put_it() {
        let layout = Paragraph::new("ab", ten()).layout(&mut fonts());
        let whole = layout.outline().bounding_box();
        let first = layout.glyph_outline(0, 0).unwrap().bounding_box();
        let baseline = f64::from(layout.lines[0].baseline);
        assert!(whole.x1 > 6.0 && whole.x1 <= 12.0, "{whole:?}");
        assert!((whole.y1 - (baseline + first.y1.max(0.0))).abs() < 0.01, "{whole:?} {first:?}");
    }
}
