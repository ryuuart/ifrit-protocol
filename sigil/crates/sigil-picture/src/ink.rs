//! Where a picture's operations can leave ink.
//!
//! Every operation answers a rectangle, in the picture's units, outside
//! which it changes no pixel, whatever scale the picture is drawn at: its
//! shape under its transform, grown by a stroke's width and joins, a glyph
//! run by its font's outlines, a blur by how far the executors carry it,
//! and then grown by the filters and cut by the clips of the layers it
//! stands in. A layer reaches as far as everything it holds. The rectangle
//! is never smaller than the ink and may be larger.
//!
//! Every match here names each kind of operation, filter and composition
//! and every field of what it reads, so a kind or a field added later does
//! not compile until it is given an answer.

use std::borrow::Cow;
use std::cell::RefCell;
use std::collections::HashMap;
use std::f64::consts::SQRT_2;
use std::sync::{Arc, OnceLock};

use kurbo::{Affine, BezPath, Join, PathEl, Rect, Stroke};
use peniko::Compose;
use skrifa::color::ColorGlyphFormat;
use skrifa::instance::{LocationRef, Size};
use skrifa::metrics::BoundingBox;
use skrifa::raw::TableProvider;
use skrifa::raw::types::{F2Dot14, Tag};
use skrifa::{GlyphId, MetadataProvider};

use crate::strikes::Strikes;
use crate::{Filter, GlyphRun, Layer, Op};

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
const EVERYWHERE: Rect = Rect::new(
    f64::NEG_INFINITY,
    f64::NEG_INFINITY,
    f64::INFINITY,
    f64::INFINITY,
);

/// Where each operation of a picture can leave ink, in the layers it
/// stands in, and how far each operation's drawing runs.
#[derive(Clone, Debug)]
pub(crate) struct Ink {
    /// Each operation's rectangle; `None` where it can leave none. A push
    /// and its pop answer for the whole layer.
    reaches: Vec<Option<Rect>>,
    /// For each push the index of its pop, or of the last operation when
    /// the layer is left open; for anything else its own index.
    ends: Vec<usize>,
    whole: Option<Rect>,
    /// For each appended recording that answered for its operations, the
    /// layers it stands in, outermost first.
    around: Vec<Vec<Around>>,
}

/// A recording appended to a picture with its rectangles known, which
/// answers for the operations it became there.
#[derive(Clone, Debug)]
pub(crate) struct Appended {
    /// The index of its first operation, and the one after its last.
    start: usize,
    end: usize,
    ink: Arc<Ink>,
    transform: Affine,
}

impl Appended {
    /// The recording as it answers appended under `transform`, or `None`
    /// under one that turns or skews it, where the rectangle around a
    /// rectangle is larger than the one around what it holds.
    pub(crate) fn new(start: usize, count: usize, ink: Arc<Ink>, transform: Affine) -> Option<Self> {
        let [a, b, c, d, e, f] = transform.as_coeffs();
        let upright = b == 0.0 && c == 0.0 && a != 0.0 && d != 0.0 && [a, d, e, f].iter().all(|each| each.is_finite());
        upright.then(|| Self {
            start,
            end: start + count,
            ink,
            transform,
        })
    }

    /// The same recording where what it was appended to is itself appended
    /// from `start` on, under `transform`.
    pub(crate) fn within(&self, start: usize, transform: Affine) -> Option<Self> {
        let count = self.end - self.start;
        Self::new(start + self.start, count, self.ink.clone(), transform * self.transform)
    }

    /// One of its rectangles where the recording was placed.
    fn placed(&self, reach: Rect) -> Rect {
        let [a, _, _, d, e, f] = self.transform.as_coeffs();
        let (left, right) = (reach.x0 * a + e, reach.x1 * a + e);
        let (top, bottom) = (reach.y0 * d + f, reach.y1 * d + f);
        Rect::new(left.min(right), top.min(bottom), left.max(right), top.max(bottom))
    }
}

/// What a layer does to a rectangle inside it: grows it by as far as its
/// filter carries what it holds, given as a rectangle around the origin,
/// and cuts it to its clip in the picture's units, itself grown by the
/// filter, since a clip may cut what the filter reads or what it makes.
#[derive(Clone, Copy, Debug)]
struct Around {
    spread: Rect,
    cut: Option<Rect>,
}

/// A layer the walk is inside.
struct Open {
    push: usize,
    around: Around,
    /// Everything it holds can ink, so far.
    held: Option<Rect>,
}

impl Ink {
    /// What `ops` can ink. Each of `appended` answers for its operations
    /// with one rectangle, that of the whole recording, and none of those
    /// is read; with none given every operation is, and answers for itself.
    pub(crate) fn of(ops: &[Op], appended: &[Appended]) -> Self {
        let mut reaches = vec![None; ops.len()];
        let mut ends: Vec<usize> = (0..ops.len()).collect();
        let mut open: Vec<Open> = Vec::new();
        let mut around = Vec::with_capacity(appended.len());
        let mut index = 0;
        while index < ops.len() {
            if let Some(recording) = appended.get(around.len())
                && recording.start == index
            {
                let whole = recording.ink.whole.map(|whole| recording.placed(whole));
                let reach = whole.and_then(|whole| within_layers(open.iter().map(|layer| &layer.around), whole));
                reaches[index] = reach;
                ends[index] = recording.end - 1;
                if let Some(innermost) = open.last_mut() {
                    innermost.held = union(innermost.held, reach);
                }
                around.push(open.iter().map(|layer| layer.around).collect());
                index = recording.end;
                continue;
            }
            match &ops[index] {
                Op::Push(layer) => {
                    let Layer {
                        clip,
                        transform,
                        blend,
                        opacity: _,
                        filter,
                    } = layer;
                    let spread = spread(filter.as_ref(), *transform);
                    let clipped = clip
                        .as_ref()
                        .map(|clip| transform.transform_rect_bbox(control_box(clip).unwrap_or(Rect::ZERO)));
                    // A layer that replaces what lies beneath it where it
                    // holds nothing changes every pixel its clip lets it.
                    let held = if replaces_beneath(blend.compose) {
                        within_layers(open.iter().map(|layer| &layer.around), clipped.unwrap_or(EVERYWHERE))
                    } else {
                        None
                    };
                    open.push(Open {
                        push: index,
                        around: Around {
                            spread,
                            cut: clipped.map(|clipped| grow(clipped, spread)),
                        },
                        held,
                    });
                }
                Op::Pop => {
                    if let Some(closed) = open.pop() {
                        close(&mut reaches, &mut ends, &mut open, closed, Some(index));
                    }
                }
                Op::Fill { .. }
                | Op::Stroke { .. }
                | Op::Glyphs(_)
                | Op::BlurredRect { .. }
                | Op::Image { .. }
                | Op::Surface { .. } => {
                    let reach = own_reach(&ops[index]).and_then(|reach| within_layers(open.iter().map(|layer| &layer.around), reach));
                    reaches[index] = reach;
                    if let Some(innermost) = open.last_mut() {
                        innermost.held = union(innermost.held, reach);
                    }
                }
            }
            index += 1;
        }
        // A layer left open runs to the end of the picture.
        while let Some(closed) = open.pop() {
            close(&mut reaches, &mut ends, &mut open, closed, None);
        }
        let whole = reaches.iter().fold(None, |whole, reach| union(whole, *reach));
        Self {
            reaches,
            ends,
            whole,
            around,
        }
    }

    /// Where the whole picture can leave ink.
    pub(crate) fn whole(&self) -> Option<Rect> {
        self.whole
    }

    /// Where the operation at `index` can leave ink, in the layers it
    /// stands in.
    #[cfg(test)]
    pub(crate) fn reach(&self, index: usize) -> Option<Rect> {
        self.reaches[index]
    }

    /// The index of the last operation that the one at `index` covers: a
    /// push covers its whole layer, and the first of an appended recording
    /// that answered for it the whole recording.
    pub(crate) fn end(&self, index: usize) -> usize {
        self.ends[index]
    }

    /// Whether the operation at `index`, a whole layer for a push, leaves
    /// no ink inside `within`. A rectangle that is not a number anywhere
    /// is never said to miss.
    fn misses(&self, index: usize, within: Rect) -> bool {
        self.reaches[index].is_none_or(|reach| apart(reach, within))
    }
}

fn apart(reach: Rect, within: Rect) -> bool {
    reach.x1 <= within.x0 || reach.x0 >= within.x1 || reach.y1 <= within.y0 || reach.y0 >= within.y1
}

/// A walk over a picture's operations in order that says which can leave
/// ink inside a rectangle. An appended recording that can leave none is
/// passed over by one test; the operations of one that can are each tested
/// by the rectangles it brought, which are those they would answer
/// themselves.
pub(crate) struct Walk<'a> {
    ink: Cow<'a, Ink>,
    appended: &'a [Appended],
    within: Rect,
    /// How many appended recordings the walk has passed or is in.
    met: usize,
}

impl<'a> Walk<'a> {
    pub(crate) fn new(ink: Cow<'a, Ink>, appended: &'a [Appended], within: Rect) -> Self {
        Self {
            ink,
            appended,
            within,
            met: 0,
        }
    }

    /// The index of the last operation to leave out when the one at `index`
    /// is left out: its own, its layer's pop, or the last of an appended
    /// recording. `None` when it is to be drawn. Asked of the operations in
    /// order, but of no pop and of none left out.
    pub(crate) fn left_out(&mut self, index: usize) -> Option<usize> {
        // What was left out may have held recordings.
        while self.appended.get(self.met).is_some_and(|recording| recording.end <= index) {
            self.met += 1;
        }
        let inside = self.appended.get(self.met).filter(|recording| recording.start <= index);
        if inside.is_none_or(|recording| recording.start == index) && self.ink.misses(index, self.within) {
            return Some(self.ink.end(index));
        }
        let recording = inside?;
        let own = index - recording.start;
        let missed = recording.ink.reaches[own]
            .and_then(|reach| within_layers(self.ink.around[self.met].iter(), recording.placed(reach)))
            .is_none_or(|reach| apart(reach, self.within));
        missed.then(|| recording.start + recording.ink.end(own))
    }
}

/// What a picture's operations can ink, worked out when first asked and
/// kept until the picture changes.
#[derive(Clone, Default)]
pub(crate) struct Kept {
    ink: OnceLock<Arc<Ink>>,
    /// Set once the picture was appended to another.
    appended: OnceLock<()>,
}

impl Kept {
    pub(crate) fn get(&self) -> Option<&Ink> {
        self.ink.get().map(Arc::as_ref)
    }

    pub(crate) fn get_or_work_out(&self, ops: &[Op]) -> &Arc<Ink> {
        self.ink.get_or_init(|| Arc::new(Ink::of(ops, &[])))
    }

    /// What the operations can ink, for a picture they are being appended
    /// to: when it was worked out already, and from the second time the
    /// same picture is appended on. One appended once is never worked out
    /// for it, since the picture it became part of answers for it then.
    pub(crate) fn to_append(&self, ops: &[Op]) -> Option<Arc<Ink>> {
        let again = self.appended.set(()).is_err();
        if again {
            return Some(self.get_or_work_out(ops).clone());
        }
        self.ink.get().cloned()
    }
}

impl std::fmt::Debug for Kept {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.write_str(if self.ink.get().is_some() { "worked out" } else { "not worked out" })
    }
}

/// Closes the layer `closed` at `pop`, or at the end of the picture when
/// it is left open: its push and pop answer for everything it held, and
/// that counts towards the layer around it.
fn close(reaches: &mut [Option<Rect>], ends: &mut [usize], open: &mut [Open], closed: Open, pop: Option<usize>) {
    reaches[closed.push] = closed.held;
    match pop {
        Some(pop) => {
            reaches[pop] = closed.held;
            ends[closed.push] = pop;
        }
        None => ends[closed.push] = ends.len() - 1,
    }
    if let Some(outer) = open.last_mut() {
        outer.held = union(outer.held, closed.held);
    }
}

/// `reach` as it lands through the layers it stands in, given outermost
/// first: from the innermost out each grows it by its filter and cuts it to
/// its clip.
fn within_layers<'a>(layers: impl DoubleEndedIterator<Item = &'a Around>, reach: Rect) -> Option<Rect> {
    let mut reach = reach;
    for layer in layers.rev() {
        reach = grow(reach, layer.spread);
        if let Some(cut) = layer.cut {
            reach = reach.intersect(cut);
        }
    }
    (reach.x0 < reach.x1 && reach.y0 < reach.y1 || reach.is_nan()).then_some(reach)
}

/// Whether a layer composed this way changes what lies beneath it where
/// it holds nothing: whether its result is not the destination wherever
/// the source is transparent.
fn replaces_beneath(compose: Compose) -> bool {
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
fn spread(filter: Option<&Filter>, transform: Affine) -> Rect {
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

fn grow(rect: Rect, by: Rect) -> Rect {
    Rect::new(rect.x0 + by.x0, rect.y0 + by.y0, rect.x1 + by.x1, rect.y1 + by.y1)
}

fn union(one: Option<Rect>, other: Option<Rect>) -> Option<Rect> {
    match (one, other) {
        (Some(one), Some(other)) => Some(one.union(other)),
        (one, None) => one,
        (None, other) => other,
    }
}

/// The rectangle around every point of a path, its control points
/// included, which holds the path and anything a rasteriser flattens it
/// into. `None` for a path with no points.
fn control_box(path: &BezPath) -> Option<Rect> {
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

/// Where one operation can leave ink drawn on its own, outside any layer.
/// A push and a pop leave none of their own.
fn own_reach(op: &Op) -> Option<Rect> {
    match op {
        Op::Fill {
            shape,
            rule: _,
            paint: _,
            paint_transform: _,
            transform,
        } => control_box(shape).map(|shape| transform.transform_rect_bbox(shape)),
        Op::Stroke {
            shape,
            stroke,
            paint: _,
            paint_transform: _,
            transform,
        } => {
            let grown = stroke_reach(stroke);
            control_box(shape).map(|shape| transform.transform_rect_bbox(shape.inflate(grown, grown)))
        }
        Op::Glyphs(run) => glyphs_reach(run),
        Op::BlurredRect {
            rect,
            radius: _,
            sigma,
            color: _,
            within,
            inverted,
            transform,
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
            transform,
            opacity: _,
        } => Some(transform.transform_rect_bbox(Rect::new(
            0.0,
            0.0,
            f64::from(image.width()),
            f64::from(image.height()),
        ))),
        Op::Surface {
            name: _,
            width,
            height,
            transform,
            opacity: _,
        } => Some(transform.transform_rect_bbox(Rect::new(0.0, 0.0, *width, *height).abs())),
        Op::Push(_) | Op::Pop => None,
    }
}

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
/// size, slanted by its glyph transform about its origin, placed at the
/// glyph, grown by a stroke, under the run's transform. At its default
/// instance a font's own box holds every glyph; elsewhere on its axes each
/// glyph's outline is read at the run's position on them. A glyph drawn
/// from something else reaches as far as that and its outline.
fn glyphs_reach(run: &GlyphRun) -> Option<Rect> {
    let GlyphRun {
        font,
        size,
        coords,
        glyphs,
        paint: _,
        transform,
        glyph_transform,
        stroke,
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
    let stroked = stroke.as_ref().map_or(0.0, stroke_reach);
    // The outline at the run's size, around the glyph's origin. A stroke
    // is grown both before and after the slant, since either may come
    // first.
    let placed = |outline: Rect| {
        let outline = Rect::new(outline.x0 * size, outline.y0 * size, outline.x1 * size, outline.y1 * size)
            .inflate(stroked, stroked);
        glyph_transform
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

#[cfg(test)]
pub(crate) mod tests {
    use kurbo::{BezPath, Cap, Circle, Line, Rect, Shape, Stroke};
    use sigil_core::Color;

    use super::*;
    use crate::test_fonts::{self, fonts};
    use crate::{Glyph, Image, Paint, Picture, cpu};

    const SANS: &[u8] = include_bytes!("../../../assets/fonts/Sans.ttf");
    /// `wght`, `wdth` and `GRAD` axes, each of whose far ends carries the
    /// ink past the box the font states for its default instance.
    const VARIABLE: &[u8] = include_bytes!("../../../assets/fonts/Variable.ttf");
    /// A `slnt` axis whose far end shears every letter.
    const OBLIQUE: &[u8] = include_bytes!("../../../assets/fonts/Oblique.ttf");

    /// The surface the specimens are drawn on, in units, and the scales
    /// they are drawn at: whole, finer, and one whose pixels fall between
    /// units.
    pub(crate) const WIDTH: f64 = 160.0;
    pub(crate) const HEIGHT: f64 = 120.0;
    pub(crate) const SCALES: [f64; 3] = [1.0, 2.0, 0.75];

    /// The surface the specimens that show one name.
    pub(crate) const SURFACE: &str = "glow";

    fn colour(text: &str) -> Color {
        Color::parse(text).unwrap()
    }

    fn font(data: &'static [u8]) -> crate::Font {
        peniko::FontData::new(peniko::Blob::from(data.to_vec()), 0)
    }

    /// `text` set in `font` at `size` from `(x, y)` on its baseline.
    fn run(font: &crate::Font, size: f32, coords: &[i16], text: &str, x: f32, y: f32) -> GlyphRun {
        let face = skrifa::FontRef::from_index(font.data.data(), 0).unwrap();
        let location: Vec<F2Dot14> = coords.iter().map(|coord| F2Dot14::from_bits(*coord)).collect();
        let metrics = face.glyph_metrics(Size::new(size), LocationRef::new(&location));
        let charmap = face.charmap();
        let mut pen = x;
        let glyphs = text
            .chars()
            .map(|character| {
                let id = charmap.map(character).unwrap();
                let glyph = Glyph { id: id.to_u32(), x: pen, y };
                pen += metrics.advance_width(id).unwrap();
                glyph
            })
            .collect();
        GlyphRun {
            font: font.clone(),
            size,
            coords: coords.to_vec(),
            glyphs,
            paint: Paint::Solid(colour("#f5d66e")),
            transform: Affine::IDENTITY,
            glyph_transform: None,
            stroke: None,
        }
    }

    fn zigzag() -> BezPath {
        let mut path = BezPath::new();
        path.move_to((20.0, 90.0));
        path.line_to((40.0, 30.0));
        path.line_to((60.0, 92.0));
        path.line_to((80.0, 34.0));
        path.line_to((84.0, 95.0));
        path
    }

    fn bulge() -> BezPath {
        let mut path = BezPath::new();
        path.move_to((30.0, 60.0));
        path.curve_to((10.0, -10.0), (130.0, -20.0), (110.0, 60.0));
        path.quad_to((70.0, 130.0), (30.0, 60.0));
        path.close_path();
        path
    }

    fn checker() -> Image {
        let pixels: Vec<u8> = (0..6 * 6)
            .flat_map(|index| if (index % 6 + index / 6) % 2 == 0 { [255, 255, 255, 255] } else { [30, 60, 200, 160] })
            .collect();
        Image::from_rgba8(6, 6, pixels).unwrap()
    }

    /// Pictures holding every kind of operation, each under transforms
    /// that turn, scale and skew it, inside layers that filter and clip
    /// it, and appended inside one another.
    pub(crate) fn specimens() -> Vec<(&'static str, Picture)> {
        let ink = colour("#8bd0bd");
        let turned = Affine::rotate_about(0.6, (80.0, 60.0));
        let skewed = Affine::new([1.1, 0.25, -0.45, 0.8, 40.0, 10.0]);
        let sans = font(SANS);
        let mut rows = Vec::new();
        let mut row = |name, record: &dyn Fn(&mut Picture)| {
            let mut picture = Picture::new();
            record(&mut picture);
            rows.push((name, picture));
        };

        row("a curve filled, turned, skewed and unevenly scaled", &|picture| {
            picture.fill(&bulge(), ink, turned);
            picture.fill(&bulge(), ink, skewed);
            picture.fill(&Circle::new((40.0, 40.0), 13.3), ink, Affine::scale_non_uniform(2.6, 0.7));
        });
        row("a fill painted with an image carried on past it", &|picture| {
            let paint = Paint::Image {
                image: checker(),
                extend: peniko::Extend::Repeat,
            };
            picture.fill(&Rect::new(20.5, 30.25, 70.75, 60.0), paint, turned);
        });
        row("strokes with miter joins, square caps and dashes", &|picture| {
            let mitred = Stroke::new(7.0).with_join(Join::Miter).with_miter_limit(12.0);
            picture.stroke(&zigzag(), &mitred, ink, Affine::IDENTITY);
            picture.stroke(&zigzag(), &Stroke::new(3.0).with_miter_limit(30.0), ink, skewed);
            let capped = Stroke::new(9.0).with_caps(Cap::Square);
            picture.stroke(&Line::new((100.0, 20.0), (140.0, 50.0)), &capped, ink, turned);
            let dashed = Stroke::new(4.0).with_dashes(1.0, [6.0, 3.0]).with_caps(Cap::Round);
            picture.stroke(&Circle::new((120.0, 90.0), 17.0), &dashed, ink, Affine::scale_about(1.3, (120.0, 90.0)));
            picture.stroke(&Line::new((5.0, 5.0), (150.0, 5.5)), &Stroke::new(0.3), ink, Affine::IDENTITY);
        });
        row("glyph runs at several sizes", &|picture| {
            picture.glyphs(run(&sans, 7.0, &[], "Hamburgefonts", 4.0, 12.0));
            picture.glyphs(run(&sans, 19.5, &[], "Wexy 0123", 6.0, 40.0));
            picture.glyphs(run(&sans, 61.0, &[], "Qj", 30.0, 105.0));
        });
        row("glyph runs slanted, stroked and turned", &|picture| {
            let mut slanted = run(&sans, 24.0, &[], "Slant", 10.0, 40.0);
            slanted.glyph_transform = Some(Affine::skew(-0.35, 0.0));
            picture.glyphs(slanted);
            let mut stroked = run(&sans, 30.0, &[], "Edge", 20.0, 80.0);
            stroked.stroke = Some(Stroke::new(2.5).with_miter_limit(8.0));
            stroked.transform = turned;
            picture.glyphs(stroked);
            let mut skewed_run = run(&sans, 15.0, &[], "skew", 0.0, 0.0);
            skewed_run.transform = skewed * Affine::translate((10.0, 100.0));
            picture.glyphs(skewed_run);
        });
        row("glyph runs at the far ends of a font's axes", &|picture| {
            let variable = font(VARIABLE);
            picture.glyphs(run(&variable, 18.0, &[16384, 16384, 16384], "Wide", 4.0, 30.0));
            picture.glyphs(run(&variable, 18.0, &[-16384, -16384, -16384], "Thin", 4.0, 60.0));
            picture.glyphs(run(&font(OBLIQUE), 26.0, &[-16384], "Lean", 4.0, 100.0));
        });
        row("blurred rectangles, alone, inside an outline and inverted in one", &|picture| {
            picture.record(Op::BlurredRect {
                rect: Rect::new(20.0, 20.0, 60.0, 50.0),
                radius: 6.0,
                sigma: 5.0,
                color: colour("#000000c0"),
                within: None,
                inverted: false,
                transform: turned,
            });
            picture.record(Op::BlurredRect {
                rect: Rect::new(90.0, 20.0, 130.0, 60.0),
                radius: 3.0,
                sigma: 8.0,
                color: colour("#203040"),
                within: Some(Rect::new(70.0, 10.0, 160.0, 75.0).to_path(0.1)),
                inverted: false,
                transform: Affine::IDENTITY,
            });
            picture.record(Op::BlurredRect {
                rect: Rect::new(40.0, 85.0, 70.0, 100.0),
                radius: 4.0,
                sigma: 3.0,
                color: colour("#405060"),
                within: Some(Rect::new(30.0, 78.0, 90.0, 110.0).to_path(0.1)),
                inverted: true,
                transform: skewed * Affine::translate((-30.0, -20.0)),
            });
        });
        row("images turned and scaled", &|picture| {
            picture.image(&checker(), turned * Affine::translate((40.0, 30.0)) * Affine::scale(5.5), 1.0);
            picture.image(&checker(), skewed * Affine::scale(2.0), 0.6);
        });
        row("layers blurred, shadowed and clipped", &|picture| {
            picture.push(Layer {
                filter: Some(Filter::Blur { sigma: 3.0 }),
                transform: Affine::scale_non_uniform(1.5, 0.8),
                ..Layer::default()
            });
            picture.fill(&Rect::new(10.0, 10.0, 40.0, 40.0), ink, Affine::IDENTITY);
            picture.pop();
            picture.push(Layer {
                filter: Some(Filter::DropShadow {
                    dx: 9.0,
                    dy: -6.0,
                    sigma: 2.5,
                    color: colour("#000000"),
                }),
                transform: turned,
                ..Layer::default()
            });
            picture.fill(&Circle::new((110.0, 40.0), 12.0), ink, Affine::IDENTITY);
            picture.pop();
            picture.push(Layer {
                clip: Some(Circle::new((50.0, 90.0), 20.0).to_path(0.1)),
                filter: Some(Filter::Blur { sigma: 1.5 }),
                transform: skewed * Affine::translate((-10.0, -20.0)),
                opacity: 0.7,
                ..Layer::default()
            });
            picture.fill(&Rect::new(0.0, 60.0, 160.0, 120.0), ink, Affine::IDENTITY);
            picture.fill(&Rect::new(-100.0, 0.0, 0.0, 120.0), ink, Affine::IDENTITY);
            picture.pop();
        });
        row("layers inside layers, one replacing what lies beneath it", &|picture| {
            picture.fill(&Rect::new(0.0, 0.0, 160.0, 120.0), colour("#152334"), Affine::IDENTITY);
            picture.push(Layer {
                clip: Some(Rect::new(10.0, 10.0, 120.0, 100.0).to_path(0.1)),
                ..Layer::default()
            });
            picture.push(Layer {
                filter: Some(Filter::Blur { sigma: 2.0 }),
                ..Layer::default()
            });
            picture.fill(&Rect::new(100.0, 20.0, 150.0, 60.0), ink, Affine::IDENTITY);
            picture.push(Layer {
                clip: Some(Rect::new(20.0, 50.0, 60.0, 90.0).to_path(0.1)),
                blend: peniko::BlendMode::new(peniko::Mix::Normal, Compose::Copy),
                ..Layer::default()
            });
            picture.fill(&Circle::new((40.0, 70.0), 8.0), colour("#ff3366"), Affine::IDENTITY);
            picture.pop();
            picture.pop();
            picture.pop();
            picture.push(Layer {
                blend: peniko::BlendMode::new(peniko::Mix::Multiply, Compose::SrcOver),
                opacity: 0.5,
                ..Layer::default()
            });
            picture.fill(&Circle::new((130.0, 95.0), 14.0), colour("#ffcc00"), Affine::IDENTITY);
            picture.pop();
        });
        row("pictures appended inside one another", &|picture| {
            let mut inner = Picture::new();
            inner.push(Layer {
                clip: Some(Rect::new(0.0, 0.0, 30.0, 20.0).to_path(0.1)),
                filter: Some(Filter::Blur { sigma: 1.0 }),
                ..Layer::default()
            });
            inner.fill(&Circle::new((15.0, 10.0), 14.0), ink, Affine::IDENTITY);
            inner.glyphs(run(&sans, 9.0, &[], "in", 2.0, 15.0));
            let mut middle = Picture::new();
            middle.push_clip(&Rect::new(0.0, 0.0, 60.0, 50.0), Affine::IDENTITY);
            middle.append(&inner, Affine::rotate(0.4) * Affine::translate((10.0, 5.0)));
            middle.append(&inner, Affine::translate((25.0, 25.0)));
            picture.append(&middle, Affine::translate((20.0, 20.0)) * Affine::scale(1.6));
            picture.append(&middle, skewed);
        });
        row("glyphs drawn from pictures and layers the font keeps of them", &|picture| {
            let slant = Affine::new([1.0, 0.0, -0.4, 1.0, 0.0, 0.0]);
            for (index, (_, font)) in fonts().iter().enumerate() {
                let (column, line) = (index % 2, index / 2);
                let placed = Affine::translate((10.0 + 70.0 * column as f64, 28.0 * line as f64 - 35.0));
                let turned = placed * Affine::rotate_about(0.2 * column as f64, (12.0, 60.0));
                picture.glyphs(test_fonts::run(font, 21.0, turned, (line == 1).then_some(slant)));
            }
        });
        row("surfaces shown and painted with", &|picture| {
            picture.surface(SURFACE, 40.0, 30.0, turned * Affine::translate((20.0, 20.0)), 0.8);
            let paint = Paint::Surface {
                name: SURFACE.to_owned(),
                width: 30.0,
                height: 30.0,
            };
            picture.fill(&Circle::new((110.0, 80.0), 22.0), paint, skewed * Affine::translate((-20.0, -15.0)));
        });
        rows
    }

    /// Whether a pixel at `(x, y)` of a surface drawn at `scale` covers any
    /// of `reach`.
    fn touches(reach: Option<Rect>, x: u32, y: u32, scale: f64) -> bool {
        reach.is_some_and(|reach| {
            let pixel = Rect::new(f64::from(x), f64::from(y), f64::from(x + 1), f64::from(y + 1));
            let pixel = Rect::new(pixel.x0 / scale, pixel.y0 / scale, pixel.x1 / scale, pixel.y1 / scale);
            pixel.x0 < reach.x1 && pixel.x1 > reach.x0 && pixel.y0 < reach.y1 && pixel.y1 > reach.y0
        })
    }

    /// The pixels where two drawings of one size differ.
    fn differences(one: &Image, other: &Image) -> Vec<(u32, u32)> {
        let mut differ = Vec::new();
        for y in 0..one.height() {
            for x in 0..one.width() {
                if one.pixel(x, y) != other.pixel(x, y) {
                    differ.push((x, y));
                }
            }
        }
        differ
    }

    /// Holds `picture`, drawn at `scale` by `render`, to its rectangles: the
    /// whole picture inks nowhere outside its own, and leaving out any one
    /// operation, or any one layer with what it holds, changes no pixel
    /// outside that one's. Answers what broke, one line a breach.
    pub(crate) fn breaches(picture: &Picture, scale: f64, render: &mut dyn FnMut(&Picture) -> Image) -> Vec<String> {
        let mut broken = Vec::new();
        let drawn = render(picture);
        let blank = render(&Picture::new());
        let inked = differences(&drawn, &blank);
        if inked.is_empty() {
            broken.push("it leaves no ink to hold".to_owned());
        }
        let whole = picture.ink_bounds();
        if let Some(&(x, y)) = inked.iter().find(|&&(x, y)| !touches(whole, x, y, scale)) {
            broken.push(format!("ink at pixel ({x}, {y}) lies outside the whole picture's {whole:?}"));
        }
        let ink = picture.ink();
        let ops = picture.ops();
        for (index, op) in ops.iter().enumerate() {
            if matches!(op, Op::Pop) {
                continue;
            }
            let end = ink.end(index);
            let mut without = Picture::new();
            for (kept, op) in ops.iter().enumerate() {
                if !(index..=end).contains(&kept) {
                    without.record(op.clone());
                }
            }
            let reach = ink.reach(index);
            let changed = differences(&drawn, &render(&without));
            if let Some(&(x, y)) = changed.iter().find(|&&(x, y)| !touches(reach, x, y, scale)) {
                broken.push(format!(
                    "leaving out operation {index} changes pixel ({x}, {y}), outside its {reach:?}:\n{}",
                    picture.transcript()
                ));
            }
        }
        broken
    }

    /// Every kind of operation leaves its ink inside the rectangle it
    /// answers, on the CPU executor, at every scale. What shows a surface
    /// is held on the device.
    #[test]
    fn every_operation_inks_only_inside_its_rectangle() {
        let mut broken = Vec::new();
        for (name, picture) in specimens() {
            if !picture.surfaces().is_empty() {
                continue;
            }
            for scale in SCALES {
                let options = cpu::Options {
                    scale,
                    precision: cpu::Precision::Reference,
                    ..cpu::Options::default()
                };
                let mut render = |picture: &Picture| cpu::render(picture, WIDTH, HEIGHT, &options).unwrap();
                for breach in breaches(&picture, scale, &mut render) {
                    broken.push(format!("{name} at {scale}: {breach}"));
                }
            }
        }
        assert!(broken.is_empty(), "{}", broken.join("\n"));
    }

    /// A glyph drawn from a picture or from painted layers has an extent as
    /// an outline has, about as large as its size.
    #[test]
    fn a_font_that_keeps_pictures_of_its_glyphs_says_how_far_they_reach() {
        for (name, font) in fonts() {
            let mut picture = Picture::new();
            picture.glyphs(test_fonts::run(&font, 20.0, Affine::IDENTITY, None));
            let bounds = picture.ink_bounds().unwrap();
            let near = Rect::new(-20.0, 20.0, 90.0, 90.0);
            assert_eq!(bounds.union(near), near, "{name}: {bounds:?}");
        }
    }

    /// The operations of `picture` a walk inside `within` leaves drawn.
    fn walked(picture: &Picture, within: Rect) -> Vec<usize> {
        let mut walk = picture.walk(within);
        let mut drawn = Vec::new();
        let mut index = 0;
        while index < picture.ops().len() {
            match (&picture.ops()[index], walk.left_out(index)) {
                (_, Some(last)) => index = last,
                _ => drawn.push(index),
            }
            index += 1;
        }
        drawn
    }

    /// A recording appended again brings its rectangles: missing the
    /// target it is left out whole, and reaching it each of its operations
    /// is left out or drawn by its own, moved, grown by the layers around
    /// it and cut by them, with nothing worked out from the operations it
    /// became.
    #[test]
    fn an_appended_recording_answers_with_the_rectangles_it_brings() {
        let square = |picture: &mut Picture, x: f64| {
            picture.fill(&Rect::new(x, 0.0, x + 10.0, 10.0), colour("#ffffff"), Affine::IDENTITY);
        };
        let mut recording = Picture::new();
        square(&mut recording, 0.0);
        square(&mut recording, 100.0);
        // The second time is the first it is worked out for.
        Picture::new().append(&recording, Affine::IDENTITY);

        let mut picture = Picture::new();
        square(&mut picture, 5.0);
        picture.append(&recording, Affine::translate((500.0, 0.0)));
        picture.append(&recording, Affine::translate((-100.0, 0.0)));
        picture.append(&recording, Affine::scale(0.1));
        assert!(picture.worked_out().is_none() && recording.worked_out().is_some());
        let within = Rect::new(0.0, 0.0, 50.0, 50.0);
        // The first square; none of the recording to the right; the second
        // square of the one to the left; both of the small one.
        assert_eq!(walked(&picture, within), [0, 4, 5, 6]);
        assert!(picture.worked_out().is_none());

        // Appended itself, it brings what was brought to it.
        let mut around = Picture::new();
        around.push(Layer {
            clip: Some(Rect::new(0.0, 0.0, 20.0, 50.0).to_path(0.1)),
            filter: Some(Filter::Blur { sigma: 1.0 }),
            ..Layer::default()
        });
        around.append(&picture, Affine::translate((55.0, 0.0)));
        around.append(&picture, Affine::translate((-13.0, 0.0)));
        around.pop();
        around.append(&picture, Affine::translate((-300.0, 0.0)));
        // The blur carries eight units, so the layer reaches 28 across. The
        // first lies wholly past that; of the second, the square across the
        // left edge, the one that ends three units short of it and the
        // small one that ends two short reach in, and the small one that
        // ends twelve short does not; the last lies wholly to either side.
        assert_eq!(walked(&around, within), [0, 8, 12, 14, 15]);
    }
}
