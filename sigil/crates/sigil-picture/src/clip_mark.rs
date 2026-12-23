//! Where a layer that is clipped and blended is marked for the device.
//!
//! workaround: the device's rasteriser blends such a layer onto what lies
//! beneath it over those of the clip's tiles that lie in the box around
//! what the layer holds, and panics when there are none: something small
//! beside a round clip, in the corner of the box around it. A mark that
//! shows nothing is drawn in the layer where the clip has tiles, as near to
//! what the layer holds as it has any, so there is always one. A layer
//! whose clip has none where the layers around it show anything changes no
//! pixel, and is left out.

use std::borrow::Cow;

use kurbo::{Affine, BezPath, Line, ParamCurve, PathEl, Point, Rect, Shape};
use peniko::Fill;
use vello_common::filter::FilterData;
use vello_common::filter_effects::Filter;

use crate::Op;
use crate::ink::Ink;

/// How far a mark reaches either way from its middle, in pixels: over a
/// whole tile of four on every side of the clip's edge.
const REACH: f64 = 4.5;

/// What of the target, in pixels, a layer can change: what the clips of the
/// layers around it leave, and as far past that, on each side, as their
/// filters bring in. The rasteriser makes no tile of a layer beyond it.
pub(crate) struct Confines<'a> {
    whole: Rect,
    /// The open layers, outermost first. Their outlines are gone through
    /// only once a layer is met that asks.
    open: Vec<Open<'a>>,
}

struct Open<'a> {
    /// The outline and the rule it is filled by.
    clip: Option<(Cow<'a, BezPath>, Fill)>,
    placed: Affine,
    /// How far past each side of what the layer shows its filter reads.
    brought: Rect,
}

impl<'a> Confines<'a> {
    pub(crate) fn new(whole: Rect) -> Self {
        Self { whole, open: Vec::new() }
    }

    /// Opens a layer with this clip and this filter, under `placed`.
    pub(crate) fn enter(&mut self, clip: Option<(Cow<'a, BezPath>, Fill)>, placed: Affine, filter: Option<Filter>) {
        // A shadow cast to the right brings in what lies to the left and
        // nothing from the right, so each side is the rasteriser's own.
        let brought = filter.map_or(Rect::ZERO, |filter| {
            let padding = FilterData::new(filter, placed).source_padding;
            let [left, top, right, bottom] =
                [padding.left, padding.top, padding.right, padding.bottom].map(f64::from);
            Rect::new(-left, -top, right, bottom)
        });
        self.open.push(Open { clip, placed, brought });
    }

    pub(crate) fn leave(&mut self) {
        self.open.pop();
    }

    /// The box around what a layer opened in the innermost can change.
    fn innermost(&self) -> Option<Rect> {
        self.open.iter().try_fold(self.whole, |around, open| {
            let left = match &open.clip {
                Some((clip, rule)) => shown(&(open.placed * clip.as_ref().clone()), *rule, around)?,
                None => around,
            };
            let brought = open.brought;
            Some(Rect::new(left.x0 + brought.x0, left.y0 + brought.y0, left.x1 + brought.x1, left.y1 + brought.y1))
        })
    }
}

/// The box around what lies inside both an outline and `around`.
fn shown(clip: &BezPath, rule: Fill, around: Rect) -> Option<Rect> {
    let corners = [(around.x0, around.y0), (around.x1, around.y0), (around.x1, around.y1), (around.x0, around.y1)]
        .into_iter()
        .map(Point::from)
        .filter(|corner| holds(clip, rule, *corner));
    let crossed = edges(clip).into_iter().filter_map(|edge| inside(edge, around));
    let points = corners.chain(crossed.flat_map(|edge| [edge.p0, edge.p1]));
    points.map(|point| Rect::from_points(point, point)).reduce(|held, point| held.union(point))
}

/// Whether an outline filled by `rule` holds a point.
fn holds(clip: &BezPath, rule: Fill, point: Point) -> bool {
    let winding = clip.winding(point);
    match rule {
        Fill::NonZero => winding != 0,
        Fill::EvenOdd => winding % 2 != 0,
    }
}

fn overlap(one: Rect, other: Rect) -> Rect {
    Rect::new(
        other.x0.clamp(one.x0, one.x1),
        other.y0.clamp(one.y0, one.y1),
        other.x1.clamp(one.x0, one.x1),
        other.y1.clamp(one.y0, one.y1),
    )
}

/// The mark of a layer that `held` starts with the operations of, a
/// rectangle in pixels of the target. `clip` is filled by `rule` and stands
/// under `placed`, and what the layer holds under `surface`. `None` where the clip leaves nothing of
/// `confines`.
pub(crate) fn clip_mark(
    clip: &BezPath,
    rule: Fill,
    placed: Affine,
    held: &[Op],
    surface: Affine,
    confines: &Confines<'_>,
) -> Option<Rect> {
    let confines = confines.innermost()?;
    let ink = Ink::of(&held[..end(held)], &[]).whole();
    let near = ink
        .map(|ink| surface.transform_rect_bbox(ink))
        .filter(Rect::is_finite)
        .map_or(confines, |ink| overlap(confines, ink));
    let mark = |at: Point| Some(Rect::from_center_size(at, (2.0 * REACH, 2.0 * REACH)));

    let clip = placed * clip.clone();
    let middle = near.center();
    let mut nearest: Option<(f64, Point)> = None;
    for edge in edges(&clip) {
        if let Some(crossed) = inside(edge, near) {
            return mark(crossed.midpoint());
        }
        if let Some(shown) = inside(edge, confines) {
            let at = closest(shown, middle);
            let distance = at.distance_squared(middle);
            if nearest.is_none_or(|(least, _)| distance < least) {
                nearest = Some((distance, at));
            }
        }
    }
    if holds(&clip, rule, middle) {
        return mark(middle);
    }
    nearest.and_then(|(_, at)| mark(at))
}

/// The index of the pop that closes the layer `held` starts with the
/// operations of, or their number where it is left open.
pub(crate) fn end(held: &[Op]) -> usize {
    let mut open = 0_usize;
    for (index, op) in held.iter().enumerate() {
        match op {
            Op::Push(_) => open += 1,
            Op::Pop if open == 0 => return index,
            Op::Pop => open -= 1,
            _ => {}
        }
    }
    held.len()
}

/// The straight edges of an outline whose curves are flattened to a quarter
/// of a pixel, each subpath closed.
fn edges(clip: &BezPath) -> Vec<Line> {
    let (mut edges, mut start, mut last) = (Vec::new(), Point::ORIGIN, Point::ORIGIN);
    kurbo::flatten(clip, 0.25, |element| match element {
        PathEl::MoveTo(point) => {
            edges.push(Line::new(last, start));
            (start, last) = (point, point);
        }
        PathEl::LineTo(point) => {
            edges.push(Line::new(last, point));
            last = point;
        }
        _ => {
            edges.push(Line::new(last, start));
            last = start;
        }
    });
    edges.push(Line::new(last, start));
    edges.retain(|edge| edge.is_finite() && edge.p0 != edge.p1);
    edges
}

/// The part of `edge` inside `rect`, its sides included.
fn inside(edge: Line, rect: Rect) -> Option<Line> {
    let run = edge.p1 - edge.p0;
    let (mut from, mut to) = (0.0_f64, 1.0_f64);
    for (start, run, low, high) in [(edge.p0.x, run.x, rect.x0, rect.x1), (edge.p0.y, run.y, rect.y0, rect.y1)] {
        if run == 0.0 {
            if start < low || start > high {
                return None;
            }
            continue;
        }
        let (one, other) = ((low - start) / run, (high - start) / run);
        from = from.max(one.min(other));
        to = to.min(one.max(other));
    }
    (from <= to).then(|| edge.subsegment(from..to))
}

/// The point of `edge` closest to `point`.
fn closest(edge: Line, point: Point) -> Point {
    let run = edge.p1 - edge.p0;
    let along = (point - edge.p0).dot(run) / run.hypot2();
    if along.is_finite() { edge.eval(along.clamp(0.0, 1.0)) } else { edge.p0 }
}
