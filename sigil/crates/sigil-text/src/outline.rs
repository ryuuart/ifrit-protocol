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

use crate::place::varied;
use crate::{Annotation, Layout, Run};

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
        self.outline_at(index, &[])
    }

    /// The outline of glyph `index` elsewhere on the axes `variations` name.
    fn outline_at(&self, index: usize, variations: &[([u8; 4], f32)]) -> Option<BezPath> {
        let glyph = self.glyphs.glyphs.get(index)?;
        let font = FontRef::from_index(self.glyphs.font.data.as_ref(), self.glyphs.font.index).ok()?;
        let coords = varied(&font, &self.glyphs.coords, variations);
        let coords: Vec<NormalizedCoord> = coords.iter().map(|bits| NormalizedCoord::from_bits(*bits)).collect();
        let mut path = self.glyphs.emboldened(drawn(&font, glyph.id, self.glyphs.size, &coords)?);
        if let Some(slant) = &self.glyphs.glyph_transform {
            path.apply_affine(**slant);
        }
        Some(path)
    }
}

impl Layout {
    /// The outline of one glyph with its origin at (0, 0): where the
    /// layout put that origin is the glyph's own position. `variations` is
    /// where on the axes of its face it is drawn, as a [`Placed`](crate::Placed)
    /// has it, and with none it is as the layout has it.
    pub fn glyph_outline(&self, run: usize, index: usize, variations: &[([u8; 4], f32)]) -> Option<BezPath> {
        self.runs.get(run)?.outline_at(index, variations)
    }

    /// Every glyph's outline as one path, in the layout's coordinates, those set
    /// beside its lines among them. Decorations are not part of it.
    pub fn outline(&self) -> BezPath {
        outline_of(self.runs.iter().chain(self.annotations.iter().flat_map(|annotation| &annotation.runs)))
    }
}

impl Annotation {
    /// The outline of all its glyphs as one path, in the layout's coordinates.
    pub fn outline(&self) -> BezPath {
        outline_of(self.runs.iter())
    }
}

/// Every glyph of `runs` as one path, each where its layout has it.
fn outline_of<'a>(runs: impl Iterator<Item = &'a Run>) -> BezPath {
    let mut whole = BezPath::new();
    for run in runs {
        for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
            let Some(mut path) = run.outline(index) else {
                continue;
            };
            path.apply_affine(run.glyphs.transform * Affine::translate((f64::from(glyph.x), f64::from(glyph.y))));
            whole.extend(path);
        }
    }
    whole
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use crate::{Fonts, Paragraph, Partial, Ruby, Style};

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
        let second = layout.glyph_outline(0, 1, &[]).unwrap().bounding_box();
        // The second letter's outline starts at its own origin, not at
        // where the line put it, and rises from the baseline.
        assert!(second.x0 >= 0.0 && second.x1 <= 6.0, "{second:?}");
        assert!(second.y1 <= 0.01 && second.y0 < 0.0, "{second:?}");
        assert!(layout.glyph_outline(0, 2, &[]).is_none());
        assert!(layout.glyph_outline(1, 0, &[]).is_none());
    }

    #[test]
    fn the_whole_outline_is_every_glyph_where_the_layout_put_it() {
        let layout = Paragraph::new("ab", ten()).layout(&mut fonts());
        let whole = layout.outline().bounding_box();
        let first = layout.glyph_outline(0, 0, &[]).unwrap().bounding_box();
        let baseline = f64::from(layout.lines[0].baseline);
        assert!(whole.x1 > 6.0 && whole.x1 <= 12.0, "{whole:?}");
        assert!((whole.y1 - (baseline + first.y1.max(0.0))).abs() < 0.01, "{whole:?} {first:?}");
    }

    #[test]
    fn what_is_beside_a_line_has_an_outline_of_its_own_which_is_in_that_of_the_whole() {
        let ruby = vec![Ruby { range: 0..2, text: "x".into(), style: Partial::default() }];
        let layout = Paragraph { ruby, ..Paragraph::new("ab", ten()) }.layout(&mut fonts());
        let (beside, room) = (layout.annotations[0].outline().bounding_box(), layout.annotations[0].rect);
        assert!(beside.area() > 0.0 && room.contains(beside.center()), "{beside:?} {room:?}");
        assert!(beside.y1 < f64::from(layout.lines[0].baseline - layout.lines[0].ascent) + 0.01, "{beside:?}");
        assert_eq!(layout.outline().bounding_box().y0, beside.y0);
    }
}
