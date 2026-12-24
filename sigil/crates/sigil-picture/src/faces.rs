//! What the executors draw a font's glyphs from, and how far that reaches.
//!
//! A glyph is drawn from the layers its font paints it in, from a picture
//! the font keeps of it, or from its outline. Each font is read once.

use std::cell::RefCell;
use std::collections::HashMap;

use kurbo::{Affine, Rect};
use skrifa::color::ColorGlyphFormat;
use skrifa::instance::{LocationRef, Size};
use skrifa::metrics::BoundingBox;
use skrifa::raw::TableProvider;
use skrifa::raw::types::{F2Dot14, Tag};
use skrifa::{GlyphId, MetadataProvider};

use crate::GlyphRun;
use crate::op::EMBOLDENED_CORNER;
use crate::reach::{EVERYWHERE, stroke_reach, union};
use crate::strikes::Strikes;

/// What the executors read of a font to know where its glyphs can ink.
#[derive(Clone, Copy)]
enum Face {
    /// Outlines within `head`, the box the font states around every glyph
    /// of its default instance, in ems with y growing downward. `pictures`
    /// says whether the executors may draw a glyph from something else.
    Read { head: Rect, units_per_em: f64, pictures: bool },
    /// A font that cannot be read: its runs reach everywhere.
    Unread,
}

thread_local! {
    /// Each font's face, by the identity of its data and its index.
    static FACES: RefCell<HashMap<(u64, u32), Face>> = RefCell::new(HashMap::new());
}

/// The tables of glyphs the executors draw from something other than the
/// glyph's outline: painted layers, and pictures at some sizes.
const PICTURE_TABLES: [&[u8; 4]; 4] = [b"COLR", b"CBDT", b"sbix", b"EBDT"];

/// Whether the executors can draw a font's glyphs.
///
/// workaround: the glyph renderer reads how many of a font's units an em is
/// from its `head` table and panics on a font without one, as it does on
/// one it cannot read at all.
pub(crate) fn drawable(font: &crate::Font) -> bool {
    matches!(face(font), Face::Read { .. })
}

fn face(font: &crate::Font) -> Face {
    let key = (font.data.id(), font.index);
    FACES.with(|faces| {
        *faces.borrow_mut().entry(key).or_insert_with(|| {
            let Ok(face) = skrifa::FontRef::from_index(font.data.data(), font.index) else {
                return Face::Unread;
            };
            let Ok(head) = face.head() else {
                return Face::Unread;
            };
            let units_per_em = f64::from(head.units_per_em().max(1));
            Face::Read {
                head: Rect::new(
                    f64::from(head.x_min()) / units_per_em,
                    -f64::from(head.y_max()) / units_per_em,
                    f64::from(head.x_max()) / units_per_em,
                    -f64::from(head.y_min()) / units_per_em,
                ),
                units_per_em,
                pictures: PICTURE_TABLES.iter().any(|tag| face.table_data(Tag::new(tag)).is_some()),
            }
        })
    })
}

/// The box around everything but its outline that each of a run's glyphs is
/// drawn from, in ems around the glyph's origin with y growing downward:
/// every picture the font keeps of it, since which is drawn is the target's
/// to say, or the box the font confines its painted layers to. Layers with
/// no such box reach everywhere, but for those that are each a glyph in one
/// colour, which `head` holds at the font's default instance.
fn pictured(run: &GlyphRun, head: Rect, units_per_em: f64) -> Vec<Option<Rect>> {
    let Ok(face) = skrifa::FontRef::from_index(run.font.data.data(), run.font.index) else {
        return vec![Some(EVERYWHERE); run.glyphs.len()];
    };
    let location: Vec<F2Dot14> = run.coords.iter().map(|coord| F2Dot14::from_bits(*coord)).collect();
    let (painted, strikes) = (face.color_glyphs(), Strikes::of(&face));
    let default = run.coords.iter().all(|coord| *coord == 0);
    let boxed = |glyph: &crate::Glyph| match painted.get(GlyphId::new(glyph.id)) {
        Some(layers) if matches!(layers.format(), ColorGlyphFormat::ColrV0) => Some(if default { head } else { EVERYWHERE }),
        Some(layers) => Some(
            layers
                .bounding_box(LocationRef::new(&location), Size::unscaled())
                .map_or(EVERYWHERE, |bounds| in_ems(bounds, units_per_em)),
        ),
        None => strikes.as_ref()?.reach(glyph.id),
    };
    run.glyphs.iter().map(boxed).collect()
}

/// A box in a font's units, whose y grows upward, in ems with y growing
/// downward.
fn in_ems(bounds: BoundingBox, units_per_em: f64) -> Rect {
    Rect::new(
        f64::from(bounds.x_min) / units_per_em,
        -f64::from(bounds.y_max) / units_per_em,
        f64::from(bounds.x_max) / units_per_em,
        -f64::from(bounds.y_min) / units_per_em,
    )
}

/// Where a run of glyphs can ink: each glyph's outline box at the run's
/// size, emboldened, slanted by its glyph transform about its origin, placed at the
/// glyph, grown by a stroke, under the run's transform. At its default
/// instance a font's own box holds every glyph; elsewhere on its axes each
/// glyph's outline is read at the run's position on them. A glyph drawn
/// from something else reaches as far as that and its outline. The run is
/// drawn under `transform`, in place of the one it carries.
pub(crate) fn glyphs_reach(run: &GlyphRun, transform: Affine) -> Option<Rect> {
    let GlyphRun {
        font,
        size,
        coords,
        glyphs,
        paint: _,
        paint_transform: _,
        transform: _,
        glyph_transform,
        embolden,
        stroke,
        antialias: _,
    } = run;
    let Face::Read {
        head,
        units_per_em,
        pictures,
    } = face(font)
    else {
        return Some(EVERYWHERE);
    };
    let size = f64::from(*size);
    let bolder = f64::from(*embolden) * EMBOLDENED_CORNER;
    let stroked = stroke.as_ref().map_or(0.0, stroke_reach);
    // The outline at the run's size, around the glyph's origin. A stroke
    // is grown both before and after the slant, since either may come
    // first; the glyph is emboldened before both.
    let placed = |outline: Rect| {
        let outline = Rect::new(outline.x0 * size, outline.y0 * size, outline.x1 * size, outline.y1 * size)
            .inflate(bolder + stroked, bolder + stroked);
        glyph_transform
            .as_ref()
            .map_or(outline, |slant| slant.transform_rect_bbox(outline))
            .inflate(stroked, stroked)
    };
    let mut reach: Option<Rect> = None;
    if pictures {
        for (glyph, pictured) in glyphs.iter().zip(pictured(run, head, units_per_em)) {
            let (x, y) = (f64::from(glyph.x), f64::from(glyph.y));
            reach = union(reach, pictured.map(|pictured| placed(pictured) + kurbo::Vec2::new(x, y)));
        }
        if reach.is_some_and(|reach| !reach.is_finite()) {
            return Some(EVERYWHERE);
        }
    }
    if coords.iter().all(|coord| *coord == 0) {
        let outline = placed(head);
        for glyph in glyphs {
            let (x, y) = (f64::from(glyph.x), f64::from(glyph.y));
            reach = union(reach, Some(outline + kurbo::Vec2::new(x, y)));
        }
    } else {
        let Ok(face) = skrifa::FontRef::from_index(font.data.data(), font.index) else {
            return Some(EVERYWHERE);
        };
        let location: Vec<F2Dot14> = coords.iter().map(|coord| F2Dot14::from_bits(*coord)).collect();
        let metrics = face.glyph_metrics(Size::unscaled(), LocationRef::new(&location));
        for glyph in glyphs {
            let Some(bounds) = metrics.bounds(GlyphId::new(glyph.id)) else {
                return Some(EVERYWHERE);
            };
            if bounds.x_min >= bounds.x_max || bounds.y_min >= bounds.y_max {
                continue;
            }
            let outline = in_ems(bounds, units_per_em);
            let (x, y) = (f64::from(glyph.x), f64::from(glyph.y));
            reach = union(reach, Some(placed(outline) + kurbo::Vec2::new(x, y)));
        }
    }
    reach.map(|reach| transform.transform_rect_bbox(reach))
}
