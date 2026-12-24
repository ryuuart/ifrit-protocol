//! How much of the device's memory drawing a picture fills.
//!
//! The renderer works out on the CPU how far every pixel along an edge is
//! covered, a byte for each pixel of the tiles the edge crosses, and hands
//! that to the device with every draw. It is most of what a draw hands
//! over, and grows with the length of the edges drawn and not with the
//! pixels they enclose.

use kurbo::{Affine, BezPath, Rect};

use crate::{Op, Picture};

/// The bytes each pixel along an edge takes: a tile is four pixels across
/// and an edge crosses it at any slant.
const ALONG: f64 = 6.0;

/// How long the edges of a glyph are, in ems: those of a dense one.
const GLYPH: f64 = 8.0;

/// Whether drawing `picture` under `surface`, its units onto the pixels of
/// a target of `size`, hands the device at most about `most` bytes.
pub(super) fn at_most(picture: &Picture, surface: Affine, size: (f64, f64), most: f64) -> bool {
    let target = Rect::new(0.0, 0.0, size.0, size.1);
    let mut left = most;
    picture.read().all(|(op, at)| {
        left -= handed(op, at, surface, target);
        left >= 0.0
    })
}

/// What drawing `op` under `at`, in place of the transform it carries, hands
/// over.
fn handed(op: &Op, at: Affine, surface: Affine, target: Rect) -> f64 {
    // An outline crosses the box around it about as often as it has pairs
    // of points, each time over no more than the box's two sides, and
    // covers no pixel twice.
    let outlined = |shape: &BezPath, grown: f64| {
        let shown = (surface * at).transform_rect_bbox(shape.control_box().inflate(grown, grown));
        let shown = shown.intersect(target);
        let turns = shape.elements().len().div_ceil(2) as f64;
        (ALONG * turns * (shown.width() + shown.height())).min(shown.area())
    };
    match op {
        Op::Fill { shape, .. } => outlined(shape, 0.0),
        // A stroke has an edge on either side.
        Op::Stroke { shape, stroke, .. } => 2.0 * outlined(shape, stroke.width),
        Op::Glyphs(run) => {
            let em = f64::from(run.size) * (surface * at).determinant().abs().sqrt();
            run.glyphs.len() as f64 * (ALONG * GLYPH * em).min(em * em)
        }
        Op::Push(layer) => layer.clip.as_ref().map_or(0.0, |clip| outlined(clip, 0.0)),
        Op::BlurredRect { within, .. } => within.as_ref().map_or(0.0, |within| outlined(within, 0.0)),
        Op::Instances(instances) => {
            let instances = instances.at(at);
            let at_place = |place| {
                let marks = instances.marks().iter().map(|mark| instances.mark_at(mark, &place));
                marks.map(|(mark, placed)| handed(&mark, mark.transform(), surface * placed, target)).sum::<f64>()
            };
            instances.places().map(at_place).sum()
        }
        Op::Image { .. } | Op::Surface { .. } | Op::Pop => 0.0,
    }
}
