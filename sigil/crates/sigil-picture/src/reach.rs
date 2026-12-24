//! How far one operation, stroke or filter carries ink.
//!
//! Every match here names each kind of operation, filter and composition
//! and every field of what it reads, so a kind or a field added later does
//! not compile until it is given an answer.

use std::f64::consts::SQRT_2;

use kurbo::{Affine, BezPath, Join, PathEl, Rect, Stroke};
use peniko::Compose;

use crate::faces;
use crate::{Filter, Op};

/// How far a layer's blur, or its shadow's, carries ink, in deviations.
/// The executors blur by halving the layer several times and blurring the
/// smallest; the halvings and the last kernel together carry ink at most
/// this far from where it was.
const BLUR_REACH: f64 = 8.0;

/// How far a blurred rectangle with no outline to confine it is painted
/// past its edge, in its deviations: the rasteriser paints out to two and
/// a half of the deviation it is handed, which is the rectangle's times √2.
const BLURRED_RECT_REACH: f64 = 3.6;

/// How far a stroke's outline can stand past the true one, in the units of
/// the shape it strokes: the rasteriser turns a stroke into an outline
/// within a quarter of a unit of the exact one.
const STROKE_TOLERANCE: f64 = 0.25;

/// A rectangle holding every point of the plane, for what can change
/// pixels anywhere.
pub(crate) const EVERYWHERE: Rect = Rect::new(
    f64::NEG_INFINITY,
    f64::NEG_INFINITY,
    f64::INFINITY,
    f64::INFINITY,
);

/// Whether a layer composed this way changes what lies beneath it where
/// it holds nothing: whether its result is not the destination wherever
/// the source is transparent.
pub(crate) fn replaces_beneath(compose: Compose) -> bool {
    match compose {
        Compose::Clear | Compose::Copy | Compose::SrcIn | Compose::DestIn | Compose::SrcOut | Compose::DestAtop => {
            true
        }
        Compose::Dest
        | Compose::SrcOver
        | Compose::DestOver
        | Compose::DestOut
        | Compose::SrcAtop
        | Compose::Xor
        | Compose::Plus
        | Compose::PlusLighter => false,
    }
}

/// How far a layer's filter carries ink, in the picture's axes, as a
/// rectangle around the origin. The executors blur along the surface's
/// axes, by the deviation the layer's transform gives each.
pub(crate) fn spread(filter: Option<&Filter>, transform: Affine) -> Rect {
    let [a, b, c, d, _, _] = transform.as_coeffs();
    let blurred = |sigma: f32| {
        let sigma = f64::from(sigma.max(0.0));
        (
            BLUR_REACH * sigma * (a * a + c * c).sqrt(),
            BLUR_REACH * sigma * (b * b + d * d).sqrt(),
        )
    };
    match filter {
        None => Rect::ZERO,
        Some(Filter::Blur { sigma }) => {
            let (across, down) = blurred(*sigma);
            Rect::new(-across, -down, across, down)
        }
        Some(Filter::DropShadow { dx, dy, sigma, color: _ }) => {
            let (across, down) = blurred(*sigma);
            let (dx, dy) = (f64::from(*dx), f64::from(*dy));
            let (x, y) = (a * dx + c * dy, b * dx + d * dy);
            Rect::new(
                (x - across).min(0.0),
                (y - down).min(0.0),
                (x + across).max(0.0),
                (y + down).max(0.0),
            )
        }
    }
}

pub(crate) fn grow(rect: Rect, by: Rect) -> Rect {
    Rect::new(rect.x0 + by.x0, rect.y0 + by.y0, rect.x1 + by.x1, rect.y1 + by.y1)
}

pub(crate) fn union(one: Option<Rect>, other: Option<Rect>) -> Option<Rect> {
    match (one, other) {
        (Some(one), Some(other)) => Some(one.union(other)),
        (one, None) => one,
        (None, other) => other,
    }
}

/// The rectangle around every point of a path, its control points
/// included, which holds the path and anything a rasteriser flattens it
/// into. `None` for a path with no points.
pub(crate) fn control_box(path: &BezPath) -> Option<Rect> {
    let mut points = path.elements().iter().flat_map(|element| match *element {
        PathEl::MoveTo(point) | PathEl::LineTo(point) => [Some(point), None, None],
        PathEl::QuadTo(control, point) => [Some(control), Some(point), None],
        PathEl::CurveTo(first, second, point) => [Some(first), Some(second), Some(point)],
        PathEl::ClosePath => [None, None, None],
    });
    let first = points.find_map(|point| point)?;
    Some(points.flatten().fold(Rect::from_points(first, first), |rect, point| {
        rect.union_pt(point)
    }))
}

/// How far a stroke stands past the path it strokes: half its width, as far
/// as a miter join or a square cap carries that, and what the outline it
/// becomes may stand past the exact one.
pub(crate) fn stroke_reach(stroke: &Stroke) -> f64 {
    let Stroke {
        width,
        join,
        miter_limit,
        start_cap: _,
        end_cap: _,
        dash_pattern: _,
        dash_offset: _,
    } = stroke;
    let corner = match join {
        Join::Miter => miter_limit.max(SQRT_2),
        Join::Bevel | Join::Round => SQRT_2,
    };
    width.abs() / 2.0 * corner + STROKE_TOLERANCE
}

/// Where one operation can leave ink drawn on its own under `transform`, in
/// place of the one it carries, outside any layer. A push and a pop leave
/// none of their own.
pub(crate) fn own_reach(op: &Op, transform: Affine) -> Option<Rect> {
    match op {
        Op::Fill {
            shape,
            rule: _,
            paint: _,
            paint_transform: _,
            transform: _,
        } => control_box(shape).map(|shape| transform.transform_rect_bbox(shape)),
        Op::Stroke {
            shape,
            stroke,
            paint: _,
            paint_transform: _,
            transform: _,
        } => {
            let grown = stroke_reach(stroke);
            control_box(shape).map(|shape| transform.transform_rect_bbox(shape.inflate(grown, grown)))
        }
        Op::Glyphs(run) => faces::glyphs_reach(run, transform),
        Op::BlurredRect {
            rect,
            radius: _,
            sigma,
            color: _,
            within,
            inverted,
            transform: _,
        } => {
            let rect = rect.abs();
            let local = match (within.as_ref().and_then(control_box), inverted) {
                (Some(within), true) => within,
                (Some(within), false) => {
                    let grown = BLUR_REACH * sigma.max(0.0);
                    rect.inflate(grown, grown).intersect(within)
                }
                (None, _) => {
                    let grown = BLURRED_RECT_REACH * sigma.max(0.0);
                    rect.inflate(grown, grown)
                }
            };
            (local.x0 < local.x1 && local.y0 < local.y1).then(|| transform.transform_rect_bbox(local))
        }
        Op::Image {
            image,
            source,
            quality: _,
            transform: _,
            opacity: _,
        } => image.shown(*source).map(|(shown, corner)| {
            transform.transform_rect_bbox(shown - corner)
        }),
        Op::Surface {
            name: _,
            width,
            height,
            transform: _,
            opacity: _,
        } => Some(transform.transform_rect_bbox(Rect::new(0.0, 0.0, *width, *height).abs())),
        Op::Instances(instances) => instances.at(transform).reach(),
        Op::Push(_) | Op::Pop => None,
    }
}
