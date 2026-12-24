//! An outline as the rasterisers can draw it.
//!
//! workaround: a rasteriser turns a curve into as many lines as its size
//! asks for, and works a stroke's edges out by halving, so a curve that runs
//! far enough past the target takes without end or panics though next to
//! none of it is seen. Such a curve is cut here: what of it comes near the
//! target is kept, and what stays clear of it becomes straight lines, which
//! fill and stroke the same pixels there. An outline of any ordinary size is
//! handed over as it is.

use std::borrow::Cow;

use kurbo::{Affine, BezPath, ParamCurve, PathEl, PathSeg, Point, Rect, Shape, Stroke};
use sigil_core::{Error, Result};

/// How many pixels from the target's corner a curve may run and still be
/// handed over whole. The rasterisers draw curves this far exactly, and
/// lose the pixels near the target to rounding not far past it.
const FAR: f64 = 1e9;

/// How many pixels from the target's corner a curve is kept a curve in an
/// outline that is cut: past any surface a rasteriser draws on.
const NEAR: f64 = 7e4;

/// How many lines the rasterisers can number in one outline, with room for
/// how roughly they are counted here.
const LINES: f64 = 1e8;

/// Into how many pieces one curve is cut at most.
const PIECES: usize = 4096;

/// How many dashes a stroke may be cut into.
const DASHES: f64 = 1e6;

/// The largest em, in pixels of the target or in units, a glyph is drawn at.
const LARGEST_GLYPH: f64 = 1e7;

/// How far the curves a shape is made of may stray from the shape, in the
/// shape's units, given the box around it. Curves stay curves: this bounds
/// only how circles and corners become them.
///
/// It is the same for a shape of any ordinary size. A circle takes another
/// curve every few times it is larger, without end, so for one larger than
/// a million million times the distance the distance grows with it.
pub fn outline_tolerance(bounds: Rect) -> f64 {
    let largest = bounds.x0.abs().max(bounds.x1.abs()).max(bounds.y0.abs()).max(bounds.y1.abs());
    if bounds.is_finite() { (largest / 1e12).max(0.01) } else { f64::INFINITY }
}

/// The outline of `shape` as a picture keeps it.
pub(crate) fn outline(shape: &impl Shape) -> BezPath {
    match shape.as_path_slice() {
        Some(elements) => BezPath::from_vec(elements.to_vec()),
        None => shape.to_path(outline_tolerance(shape.bounding_box())),
    }
}

/// The outline of a shape filled under `placed`, its transform onto the
/// target. `None` where it comes to more lines than can be drawn.
pub(crate) fn filled(shape: &BezPath, placed: Affine) -> Option<Cow<'_, BezPath>> {
    let reach = farthest(placed, extent(shape));
    if reach <= FAR && shape.elements().len() as f64 * lines_of(reach) <= LINES {
        return Some(Cow::Borrowed(shape));
    }
    if reach <= FAR && lines(shape, placed) <= LINES {
        return Some(Cow::Borrowed(shape));
    }
    let shape = cut(shape, placed, NEAR);
    (lines(&shape, placed) <= LINES).then_some(Cow::Owned(shape))
}

/// As [`filled`], for an outline that confines: one that cannot be drawn
/// holds nothing.
pub(crate) fn confining(shape: &BezPath, placed: Affine) -> Cow<'_, BezPath> {
    filled(shape, placed).unwrap_or_default()
}

/// An outline to be stroked, with how it is stroked and its transform onto
/// the target.
pub(crate) struct Stroked<'a> {
    pub(crate) shape: Cow<'a, BezPath>,
    pub(crate) stroke: Cow<'a, Stroke>,
    pub(crate) placed: Affine,
    /// How much larger than the shape's own coordinates these are.
    pub(crate) enlarged: f64,
}

/// The outline of a shape stroked under `placed`. `None` where nothing can
/// be drawn: its dashes cannot be laid along it, a coordinate, a width or
/// the transform is not a finite number, the transform leaves the outline
/// no width, or its edges come to more lines than can be drawn.
pub(crate) fn stroked<'a>(shape: &'a BezPath, stroke: &'a Stroke, placed: Affine) -> Option<Stroked<'a>> {
    check_dashes(shape, stroke).ok()?;
    let reach = extent(shape);
    let coefficients = placed.as_coeffs();
    let scale = coefficients[..4].iter().fold(0.0_f64, |largest, each| largest.max(each.abs()));
    let far = farthest(placed, reach);
    let edges = shape.elements().len() as f64 * (2.0 * lines_of(far) + corners(stroke, scale)) + ends(shape, stroke, scale);
    let ordinary = far <= FAR && reach.max(stroke.width.abs()) * scale.max(1.0) <= FAR;
    if ordinary && (edges <= LINES || edge_lines(shape, stroke, placed, scale) <= LINES) {
        return Some(Stroked {
            shape: Cow::Borrowed(shape),
            stroke: Cow::Borrowed(stroke),
            placed,
            enlarged: 1.0,
        });
    }
    if !(placed.is_finite() && reach.is_finite() && stroke.width.is_finite() && scale > 0.0) {
        return None;
    }
    // The rasterisers stroke an outline in its own coordinates and place
    // what comes of it. In coordinates about as large as the target's
    // pixels, what is far from the target is far there too.
    let shape = Affine::scale(scale) * shape.clone();
    let placed = placed * Affine::scale(1.0 / scale);
    let mut stroke = stroke.clone();
    stroke.width = (stroke.width * scale).clamp(-FAR, FAR);
    stroke.dash_offset *= scale;
    stroke.dash_pattern.iter_mut().for_each(|length| *length *= scale);
    if !(extent(&shape).is_finite() && placed.is_finite()) {
        return None;
    }
    let near = NEAR + 2.0 * crate::reach::stroke_reach(&stroke);
    let shape = cut(&shape, placed, near);
    (edge_lines(&shape, &stroke, placed, 1.0) <= LINES).then_some(Stroked {
        shape: Cow::Owned(shape),
        stroke: Cow::Owned(stroke),
        placed,
        enlarged: scale,
    })
}

/// About how many lines a curve `size` pixels large is drawn as, at most.
fn lines_of(size: f64) -> f64 {
    2.0 + 2.0 * size.sqrt()
}

/// About how many lines an outline is drawn as under `placed`, at most.
fn lines(path: &BezPath, placed: Affine) -> f64 {
    let mut last = Point::ORIGIN;
    let mut lines = 0.0;
    for element in path.elements() {
        let points: &[Point] = match element {
            PathEl::QuadTo(control, point) => &[*control, *point],
            PathEl::CurveTo(first, second, point) => &[*first, *second, *point],
            PathEl::MoveTo(point) | PathEl::LineTo(point) => {
                last = *point;
                lines += 1.0;
                continue;
            }
            PathEl::ClosePath => {
                lines += 1.0;
                continue;
            }
        };
        let held = points.iter().fold(Rect::from_points(last, last), |held, point| held.union_pt(*point));
        let size = placed.transform_rect_bbox(held).size();
        lines += lines_of(size.width.max(size.height));
        last = points[points.len() - 1];
    }
    lines
}

/// About how many lines a stroke's edges are drawn as, at most.
fn edge_lines(shape: &BezPath, stroke: &Stroke, placed: Affine, scale: f64) -> f64 {
    2.0 * lines(shape, placed) + shape.elements().len() as f64 * corners(stroke, scale) + ends(shape, stroke, scale)
}

/// About how many lines a stroke's corner, or a dash with its two ends, is
/// drawn as at most: a round one is a circle's worth.
fn corners(stroke: &Stroke, scale: f64) -> f64 {
    8.0 + 4.0 * (stroke.width.abs() * scale).sqrt()
}

/// About how many lines the ends of a stroke's dashes are drawn as.
fn ends(shape: &BezPath, stroke: &Stroke, scale: f64) -> f64 {
    if stroke.dash_pattern.is_empty() { 0.0 } else { dashes(length(shape), stroke) * corners(stroke, scale) }
}

/// Refuses a dash pattern that cannot be laid along `shape`: one that holds
/// a length below nought, or one so much finer than the outline is long
/// that it is more than a million dashes.
pub fn check_dashes(shape: &BezPath, stroke: &Stroke) -> Result<()> {
    if stroke.dash_pattern.is_empty() { Ok(()) } else { dashes_along(length(shape), stroke) }
}

/// The length of a path's control polygon, which its curves are no longer
/// than.
fn length(shape: &BezPath) -> f64 {
    let mut length = 0.0;
    let mut last = Point::ORIGIN;
    let mut start = Point::ORIGIN;
    for element in shape.elements() {
        let points: &[Point] = match element {
            PathEl::MoveTo(point) => {
                (last, start) = (*point, *point);
                continue;
            }
            PathEl::LineTo(point) => &[*point],
            PathEl::QuadTo(control, point) => &[*control, *point],
            PathEl::CurveTo(first, second, point) => &[*first, *second, *point],
            PathEl::ClosePath => &[start],
        };
        for point in points {
            length += last.distance(*point);
            last = *point;
        }
    }
    length
}

/// How many dashes and gaps a stroke's pattern lays along `length`.
fn dashes(length: f64, stroke: &Stroke) -> f64 {
    let period: f64 = stroke.dash_pattern.iter().sum();
    if period > 0.0 { length / period * stroke.dash_pattern.len() as f64 } else { 0.0 }
}

fn dashes_along(length: f64, stroke: &Stroke) -> Result<()> {
    if let Some(below) = stroke.dash_pattern.iter().find(|length| **length < 0.0) {
        return Err(Error::new(format!("a dash pattern holds {below}: a dash or a gap is nought long or more")));
    }
    let period: f64 = stroke.dash_pattern.iter().sum();
    if dashes(length, stroke) > DASHES {
        return Err(Error::new(format!(
            "a dash pattern {period} long is laid along an outline {length} long: that is more than {DASHES} dashes and gaps"
        )));
    }
    Ok(())
}

/// Whether a run of glyphs is of a size that can be drawn under `placed`.
/// Its outlines are not handed over one by one, so none can be cut.
pub(crate) fn glyphs_drawable(run: &crate::GlyphRun, placed: Affine) -> bool {
    let whole = placed * run.glyph_transform.as_deref().copied().unwrap_or(Affine::IDENTITY);
    let scale = |transform: Affine| transform.as_coeffs()[..4].iter().fold(1.0_f64, |largest, each| largest.max(each.abs()));
    let size = f64::from(run.size).abs();
    let width = run.stroke.as_ref().map_or(0.0, |stroke| stroke.width.abs());
    let scale = scale(whole).max(scale(placed));
    // No glyph's outline is longer than some hundred times its em.
    let length = 100.0 * size;
    let bolder = f64::from(run.embolden).abs();
    whole.is_finite()
        && size.max(width) * scale <= LARGEST_GLYPH
        // Asked so that what is not a number is not drawn.
        && bolder * scale <= LARGEST_GLYPH
        && run.stroke.as_ref().is_none_or(|stroke| {
            dashes_along(length, stroke).is_ok() && dashes(length, stroke) * corners(stroke, scale) <= LINES
        })
}

/// The largest coordinate of a path's points, infinite when one is not a
/// finite number.
fn extent(path: &BezPath) -> f64 {
    let largest = |points: &[Point]| {
        points.iter().fold(0.0_f64, |largest, point| {
            if point.is_finite() { largest.max(point.x.abs()).max(point.y.abs()) } else { f64::INFINITY }
        })
    };
    path.elements().iter().fold(0.0_f64, |reach, element| {
        reach.max(match *element {
            PathEl::MoveTo(point) | PathEl::LineTo(point) => largest(&[point]),
            PathEl::QuadTo(control, point) => largest(&[control, point]),
            PathEl::CurveTo(first, second, point) => largest(&[first, second, point]),
            PathEl::ClosePath => 0.0,
        })
    })
}

/// How far from the target's corner a point no further than `reach` from
/// the origin, across and down, can land under `placed`; not a number or
/// infinite where that has no answer.
fn farthest(placed: Affine, reach: f64) -> f64 {
    let [a, b, c, d, e, f] = placed.as_coeffs();
    ((a.abs() + c.abs()) * reach + e.abs()) + ((b.abs() + d.abs()) * reach + f.abs())
}

/// `path` with every curve that runs well past `near` cut: the pieces that come
/// within `near` of the target's corner are kept as curves, and each run
/// that does not is drawn as a line between its ends. The box around a
/// curve's points holds the curve and the line both, so what misses it
/// misses both.
fn cut(path: &BezPath, placed: Affine, near: f64) -> BezPath {
    let target = Rect::new(-near, -near, near, near);
    let mut kept = BezPath::new();
    let mut last = Point::ORIGIN;
    let mut start = Point::ORIGIN;
    for element in path.elements() {
        let (curve, end) = match *element {
            PathEl::MoveTo(point) => {
                start = point;
                (None, point)
            }
            PathEl::LineTo(point) => (None, point),
            PathEl::ClosePath => (None, start),
            PathEl::QuadTo(control, point) => (Some(PathSeg::Quad(kurbo::QuadBez::new(last, control, point))), point),
            PathEl::CurveTo(first, second, point) => {
                (Some(PathSeg::Cubic(kurbo::CubicBez::new(last, first, second, point))), point)
            }
        };
        match curve {
            None => kept.push(*element),
            Some(curve) => cut_curve(curve, placed, target, &mut kept),
        }
        last = end;
    }
    kept
}

fn cut_curve(curve: PathSeg, placed: Affine, target: Rect, kept: &mut BezPath) {
    let mut waiting = vec![curve];
    let mut pieces = 1;
    while let Some(piece) = waiting.pop() {
        let own = control_box(piece);
        let reach = placed.transform_rect_bbox(own);
        let past = |rect: Rect, limit: f64| [rect.x0, rect.y0, rect.x1, rect.y1].iter().any(|side| side.abs() > limit);
        let large = past(reach, 4.0 * target.x1) || past(own, FAR);
        if !(reach.is_finite() && reach.overlaps(target)) || (large && pieces >= PIECES) {
            kept.line_to(piece.end());
        } else if large {
            let (first, second) = piece.subdivide();
            waiting.extend([second, first]);
            pieces += 1;
        } else {
            kept.push(piece.as_path_el());
        }
    }
}

/// The box around a curve's points, its control points included.
fn control_box(curve: PathSeg) -> Rect {
    let points = match curve {
        PathSeg::Line(line) => vec![line.p0, line.p1],
        PathSeg::Quad(quad) => vec![quad.p0, quad.p1, quad.p2],
        PathSeg::Cubic(cubic) => vec![cubic.p0, cubic.p1, cubic.p2, cubic.p3],
    };
    let first = Rect::from_points(points[0], points[0]);
    points[1..].iter().fold(first, |held, point| held.union_pt(*point))
}
