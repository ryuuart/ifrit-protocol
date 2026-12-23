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
    /// placed, which is how a face with no italic is slanted.
    pub glyph_transform: Option<Affine>,
    /// With a stroke the outlines are stroked; without one they are filled.
    pub stroke: Option<Stroke>,
    /// Whether a pixel an outline covers in part is painted in part. When
    /// it is not, one at least half covered is painted whole and any other
    /// not at all, so every edge is made of whole pixels of the target. A
    /// glyph that is a picture is drawn as it is.
    pub antialias: bool,
}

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

    /// This operation under `outer`, laid over the transform it carries.
    pub(crate) fn transformed(&self, outer: Affine) -> Op {
        let mut op = self.clone();
        match &mut op {
            Op::Fill { transform, .. }
            | Op::Stroke { transform, .. }
            | Op::Image { transform, .. }
            | Op::Surface { transform, .. }
            | Op::BlurredRect { transform, .. } => {
                *transform = outer * *transform;
            }
            Op::Glyphs(run) => run.transform = outer * run.transform,
            Op::Instances(instances) => instances.transform = outer * instances.transform,
            Op::Push(layer) => layer.transform = outer * layer.transform,
            Op::Pop => {}
        }
        op
    }
}

#[cfg(all(test, target_pointer_width = "64"))]
mod tests {
    use super::{GlyphRun, Op};

    /// Every operation of every picture takes the room of the largest, and
    /// appending one picture to another copies each, so a field few
    /// operations use is boxed rather than widening them all.
    #[test]
    fn an_operation_is_no_larger_than_its_largest_was() {
        assert!(
            std::mem::size_of::<Op>() <= 432,
            "an operation takes {} bytes (a run of glyphs {}): box the field that few operations carry instead of widening every operation",
            std::mem::size_of::<Op>(),
            std::mem::size_of::<GlyphRun>(),
        );
    }
}
