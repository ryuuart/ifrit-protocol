//! What a picture records: its operations, and the paints, glyph runs and
//! layers they carry.

use kurbo::{Affine, BezPath, Rect, Stroke};
use peniko::{BlendMode, Fill, Gradient, ImageQuality};
use sigil_core::Color;

use crate::{Image, Instances};

/// A font file and the face within it, as the executors read glyph outlines
/// from. Two fonts are equal when they are the same bytes and index.
pub type Font = peniko::FontData;

/// What a shape is filled or stroked with.
#[derive(Clone, Debug, PartialEq)]
pub enum Paint {
    Solid(Color),
    /// A gradient whose points are in the coordinates of the shape it
    /// paints, so it moves and scales with the shape.
    Gradient(Gradient),
    /// An image laid with its top-left corner on the shape's origin, one
    /// image pixel to one unit, repeated or clamped per `extend` and sampled
    /// between its pixels per `quality`.
    Image {
        image: Image,
        extend: peniko::Extend,
        /// `Low` shows the nearest pixel, anything better a mix of the
        /// pixels beside it.
        quality: ImageQuality,
    },
    /// A texture the executor is handed under `name` when the picture is
    /// drawn, laid over the rectangle from the shape's origin to
    /// `(width, height)` whatever its own size in pixels, and carried on
    /// past that rectangle by its edge.
    ///
    /// The pixels are someone else's to make and stay on the device they
    /// were made on, so only a device executor draws with this paint.
    Surface { name: String, width: f64, height: f64 },
}

impl Paint {
    /// The name of the surface this paint is, when it is one.
    fn surface(&self) -> Option<&String> {
        match self {
            Paint::Surface { name, .. } => Some(name),
            _ => None,
        }
    }

    fn surface_mut(&mut self) -> Option<&mut String> {
        match self {
            Paint::Surface { name, .. } => Some(name),
            _ => None,
        }
    }
}

impl From<Color> for Paint {
    fn from(color: Color) -> Self {
        Self::Solid(color)
    }
}

impl From<Gradient> for Paint {
    fn from(gradient: Gradient) -> Self {
        Self::Gradient(gradient)
    }
}

/// An effect applied to everything drawn inside a layer, once, when the
/// layer closes.
///
/// These are the effects both executors implement, so a picture that uses
/// one looks the same on either.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Filter {
    /// A Gaussian blur; `sigma` is the standard deviation in the layer's
    /// units.
    Blur { sigma: f32 },
    /// The layer's content with a blurred, tinted copy of its silhouette
    /// beneath it, offset by `(dx, dy)`.
    DropShadow {
        dx: f32,
        dy: f32,
        sigma: f32,
        color: Color,
    },
}

/// A group drawn apart and then composited as one: clipped, faded, blended
/// or filtered together.
#[derive(Clone, Debug, PartialEq)]
pub struct Layer {
    /// The region the layer's content is confined to, in the coordinates
    /// `transform` maps to the surface. `None` leaves it unconfined.
    pub clip: Option<BezPath>,
    /// Which parts of a clip that crosses itself are inside it.
    pub clip_rule: Fill,
    pub transform: Affine,
    pub blend: BlendMode,
    /// Multiplies the finished group's alpha; 1 leaves it as drawn.
    pub opacity: f32,
    pub filter: Option<Filter>,
}

impl Default for Layer {
    fn default() -> Self {
        Self {
            clip: None,
            clip_rule: Fill::NonZero,
            transform: Affine::IDENTITY,
            blend: BlendMode::default(),
            opacity: 1.0,
            filter: None,
        }
    }
}

/// One glyph of a run: which outline, and where its origin sits on the
/// baseline in the run's coordinates.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Glyph {
    pub id: u32,
    pub x: f32,
    pub y: f32,
}

/// Glyphs of one face at one size in one paint.
#[derive(Clone, Debug, PartialEq)]
pub struct GlyphRun {
    pub font: Font,
    /// The em size in the run's units.
    pub size: f32,
    /// The position on each variation axis, normalised, in the face's axis
    /// order. Empty for the default instance.
    pub coords: Vec<i16>,
    pub glyphs: Vec<Glyph>,
    pub paint: Paint,
    /// Maps the paint's own coordinates to the run's, one gradient or image
    /// for all its glyphs. `None` lays it from the run's origin. It is boxed
    /// because few runs have one, and every operation of a picture takes
    /// the room of the largest.
    pub paint_transform: Option<Box<Affine>>,
    pub transform: Affine,
    /// Applied to each glyph's outline about its own origin before it is
    /// placed, which is how a face with no italic is slanted. Boxed as
    /// `paint_transform` is.
    pub glyph_transform: Option<Box<Affine>>,
    /// How far outside its outline each glyph is filled on every side, in
    /// the run's units and not less than 0, which is how a face with no bold
    /// is emboldened. It is done before `glyph_transform`. A glyph that is a
    /// picture or painted in layers is drawn as it is.
    pub embolden: f32,
    /// With a stroke the outlines are stroked; without one they are filled.
    pub stroke: Option<Stroke>,
    /// Whether a pixel an outline covers in part is painted in part. When
    /// it is not, one at least half covered is painted whole and any other
    /// not at all, so every edge is made of whole pixels of the target. A
    /// glyph that is a picture is drawn as it is.
    pub antialias: bool,
}

impl GlyphRun {
    /// `outline`, one of the run's glyphs at the run's size, as far outside
    /// itself as the run's `embolden` says: the outline the executors draw.
    pub fn emboldened(&self, outline: BezPath) -> BezPath {
        if self.embolden == 0.0 {
            return outline;
        }
        let grown = self.expansion();
        kurbo::expand_path(&outline, grown.amount, grown.join, grown.miter_limit, grown.tolerance)
    }

    /// How the glyph renderer is told to embolden the run. Corners stay
    /// corners, and what the renderer may round off is a thousandth of the
    /// run's size, so a run is the same shape at every scale.
    pub(crate) fn expansion(&self) -> glifo::FontEmbolden {
        let amount = f64::from(self.embolden);
        glifo::FontEmbolden::new(kurbo::Diagonal2::new(amount, amount))
            .with_miter_limit(EMBOLDENED_CORNER)
            .with_tolerance(f64::from(self.size) / 1000.0)
    }
}

/// How many times as far as a side the corner of an emboldened outline may
/// stand from where it was. A sharper one is cut off.
pub(crate) const EMBOLDENED_CORNER: f64 = 4.0;

/// One drawing operation. Every operation carries the transform from its own
/// coordinates to the surface, so an operation means the same thing wherever
/// it sits in a picture.
#[derive(Clone, Debug, PartialEq)]
pub enum Op {
    Fill {
        shape: BezPath,
        rule: Fill,
        paint: Paint,
        /// Maps the paint's own coordinates to the shape's. The identity
        /// lays a gradient or an image in the shape's coordinates.
        paint_transform: Affine,
        transform: Affine,
    },
    Stroke {
        shape: BezPath,
        stroke: Stroke,
        paint: Paint,
        paint_transform: Affine,
        transform: Affine,
    },
    Glyphs(GlyphRun),
    /// A rounded rectangle blurred by a Gaussian of standard deviation
    /// `sigma`, computed in closed form with no offscreen pass: the shape of
    /// a box shadow.
    ///
    /// `within` confines the paint to a region and is filled by the non-zero
    /// rule. With `inverted` the coverage is the complement, full outside
    /// the rectangle and falling off inwards, which needs `within` to bound
    /// it and is ignored without one.
    BlurredRect {
        rect: Rect,
        radius: f64,
        sigma: f64,
        color: Color,
        within: Option<BezPath>,
        inverted: bool,
        transform: Affine,
    },
    /// An image, or the part of it inside `source`, with the top-left corner
    /// of what is shown on the origin, one pixel to one unit, under
    /// `transform`.
    Image {
        image: Image,
        /// A rectangle in the image's pixels. Its edges are the edges of
        /// what is shown: no pixel outside it is mixed into them, but for
        /// those its own edges cut. What of it lies outside the image shows
        /// nothing.
        source: Option<Rect>,
        quality: ImageQuality,
        transform: Affine,
        opacity: f32,
    },
    /// A texture the executor is handed under `name` when the picture is
    /// drawn, laid over the rectangle from the origin to `(width, height)`
    /// under `transform`, whatever the texture's own size in pixels.
    ///
    /// The pixels are someone else's to make and stay on the device they
    /// were made on, so only a device executor draws this operation.
    Surface {
        name: String,
        width: f64,
        height: f64,
        transform: Affine,
        opacity: f32,
    },
    /// One mark drawn at many places.
    Instances(Instances),
    Push(Layer),
    Pop,
}

impl Op {
    /// The name of the surface this operation shows or paints with, when
    /// it does either.
    pub(crate) fn surface(&self) -> Option<&String> {
        match self {
            Op::Surface { name, .. } => Some(name),
            Op::Fill { paint, .. } | Op::Stroke { paint, .. } => paint.surface(),
            Op::Glyphs(run) => run.paint.surface(),
            _ => None,
        }
    }

    fn surface_mut(&mut self) -> Option<&mut String> {
        match self {
            Op::Surface { name, .. } => Some(name),
            Op::Fill { paint, .. } | Op::Stroke { paint, .. } => paint.surface_mut(),
            Op::Glyphs(run) => run.paint.surface_mut(),
            _ => None,
        }
    }

    /// The names of the surfaces this operation shows or paints with: its
    /// own, or those of a mark drawn at many places.
    pub(crate) fn surfaces(&self) -> impl Iterator<Item = &String> {
        let ops = match self {
            Op::Instances(instances) => instances.marks(),
            op => std::slice::from_ref(op),
        };
        ops.iter().filter_map(Op::surface)
    }

    pub(crate) fn surfaces_mut(&mut self) -> impl Iterator<Item = &mut String> {
        let ops = match self {
            Op::Instances(instances) => instances.windows_mut(),
            op => std::slice::from_mut(op),
        };
        ops.iter_mut().filter_map(Op::surface_mut)
    }

    /// How many operations drawing this one comes to: one, but for a mark
    /// drawn at many places.
    pub(crate) fn operations(&self) -> usize {
        match self {
            Op::Instances(instances) => instances.operations(),
            _ => 1,
        }
    }

    /// The transform this operation carries; a pop has none.
    pub(crate) fn transform(&self) -> Affine {
        match self {
            Op::Fill { transform, .. }
            | Op::Stroke { transform, .. }
            | Op::Image { transform, .. }
            | Op::Surface { transform, .. }
            | Op::BlurredRect { transform, .. } => *transform,
            Op::Glyphs(run) => run.transform,
            Op::Instances(instances) => instances.transform,
            Op::Push(layer) => layer.transform,
            Op::Pop => Affine::IDENTITY,
        }
    }

    /// This operation drawn under `outer` as well, as one in a picture
    /// appended under it is.
    pub fn under(&self, outer: Affine) -> Op {
        self.at(outer * self.transform())
    }

    /// This operation carrying the transform `at` in place of its own.
    pub(crate) fn at(&self, at: Affine) -> Op {
        let mut op = self.clone();
        match &mut op {
            Op::Fill { transform, .. }
            | Op::Stroke { transform, .. }
            | Op::Image { transform, .. }
            | Op::Surface { transform, .. }
            | Op::BlurredRect { transform, .. } => *transform = at,
            Op::Glyphs(run) => run.transform = at,
            Op::Instances(instances) => instances.transform = at,
            Op::Push(layer) => layer.transform = at,
            Op::Pop => {}
        }
        op
    }

    /// Whether this operation drawn under `at` is `other` drawn under
    /// `other_at`: whether they are equal but for the transforms they carry,
    /// and those they are drawn under are. Every field is named, so that one
    /// added later does not compile until it is compared.
    pub(crate) fn drawn_as(&self, at: Affine, other: &Op, other_at: Affine) -> bool {
        if at != other_at {
            return false;
        }
        match (self, other) {
            (
                Op::Fill { shape, rule, paint, paint_transform, transform: _ },
                Op::Fill { shape: other_shape, rule: other_rule, paint: other_paint, paint_transform: other_laid, transform: _ },
            ) => (shape, rule, paint, paint_transform) == (other_shape, other_rule, other_paint, other_laid),
            (
                Op::Stroke { shape, stroke, paint, paint_transform, transform: _ },
                Op::Stroke { shape: other_shape, stroke: other_stroke, paint: other_paint, paint_transform: other_laid, transform: _ },
            ) => (shape, stroke, paint, paint_transform) == (other_shape, other_stroke, other_paint, other_laid),
            (Op::Glyphs(run), Op::Glyphs(other)) => {
                let GlyphRun { font, size, coords, glyphs, paint, paint_transform, transform: _, glyph_transform, embolden, stroke, antialias } = run;
                (font, size, coords, glyphs) == (&other.font, &other.size, &other.coords, &other.glyphs)
                    && (paint, paint_transform, glyph_transform) == (&other.paint, &other.paint_transform, &other.glyph_transform)
                    && (embolden, stroke, antialias) == (&other.embolden, &other.stroke, &other.antialias)
            }
            (
                Op::BlurredRect { rect, radius, sigma, color, within, inverted, transform: _ },
                Op::BlurredRect {
                    rect: other_rect,
                    radius: other_radius,
                    sigma: other_sigma,
                    color: other_color,
                    within: other_within,
                    inverted: other_inverted,
                    transform: _,
                },
            ) => {
                (rect, radius, sigma) == (other_rect, other_radius, other_sigma)
                    && (color, within, inverted) == (other_color, other_within, other_inverted)
            }
            (
                Op::Image { image, source, quality, transform: _, opacity },
                Op::Image { image: other_image, source: other_source, quality: other_quality, transform: _, opacity: other_opacity },
            ) => (image, source, quality, opacity) == (other_image, other_source, other_quality, other_opacity),
            (
                Op::Surface { name, width, height, transform: _, opacity },
                Op::Surface { name: other_name, width: other_width, height: other_height, transform: _, opacity: other_opacity },
            ) => (name, width, height, opacity) == (other_name, other_width, other_height, other_opacity),
            (Op::Instances(instances), Op::Instances(other)) => instances.at(at) == other.at(at),
            (Op::Push(layer), Op::Push(other)) => {
                let Layer { clip, clip_rule, transform: _, blend, opacity, filter } = layer;
                (clip, clip_rule, blend) == (&other.clip, &other.clip_rule, &other.blend)
                    && (opacity, filter) == (&other.opacity, &other.filter)
            }
            (Op::Pop, Op::Pop) => true,
            (
                Op::Fill { .. }
                | Op::Stroke { .. }
                | Op::Glyphs(_)
                | Op::BlurredRect { .. }
                | Op::Image { .. }
                | Op::Surface { .. }
                | Op::Instances(_)
                | Op::Push(_)
                | Op::Pop,
                _,
            ) => false,
        }
    }
}

#[cfg(all(test, target_pointer_width = "64"))]
mod tests {
    use super::{GlyphRun, Op};

    /// Every operation of every picture takes the room of the largest, so a
    /// field few operations use is boxed rather than widening them all, and
    /// a recording that is held takes no more.
    #[test]
    fn an_operation_is_no_larger_than_its_largest_was() {
        assert!(
            std::mem::size_of::<Op>() <= 392,
            "an operation takes {} bytes (a run of glyphs {}): box the field that few operations carry instead of widening every operation",
            std::mem::size_of::<Op>(),
            std::mem::size_of::<GlyphRun>(),
        );
        assert_eq!(std::mem::size_of::<crate::recording::Item>(), std::mem::size_of::<Op>());
    }
}
