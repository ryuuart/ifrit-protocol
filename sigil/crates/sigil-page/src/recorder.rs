//! The page engine's painter, recording into a [`Picture`].
//!
//! Blitz paints a document through `anyrender`'s scene trait. Implementing
//! that trait as a recorder is what makes a page a picture: nothing is
//! rasterised here, and what the engine asked for can be read back as a
//! transcript.

use std::collections::HashMap;
use std::sync::Arc;

use anyrender::filters::{Filter as SceneFilter, FilterEffect};
use anyrender::{
    AntiAliasing, BoxShadowGeometry, BoxShadowKind, MaskMode, NonUniformRoundedRect,
    NormalizedCoord, PaintRef, PaintScene, RenderContext,
};
use sigil_core::{Color, report_once};
use sigil_picture::kurbo::{Affine, Shape, Stroke, Vec2};
use sigil_picture::peniko::{
    self, BlendMode, Fill, FontData, ImageAlphaType, ImageData, ImageFormat, StyleRef,
};
use sigil_picture::{Filter, Glyph, GlyphRun, Image, Layer, Op, Paint, Picture};

/// The flattening tolerance a clip or a painted shape is turned into a path
/// with, in CSS pixels.
const TOLERANCE: f64 = 0.01;

/// How many paints an image the document stopped drawing is kept for, so an
/// image that flickers out for a frame is not converted again.
const IMAGE_RETENTION: u64 = 120;

/// The images a document paints, converted once each to the form a picture
/// holds and kept by the identity of the bytes they came from.
#[derive(Debug, Default)]
pub(crate) struct Images {
    known: HashMap<u64, (Image, u64)>,
    paint: u64,
}

impl Images {
    /// Marks the start of one paint and forgets images not drawn lately.
    pub(crate) fn begin(&mut self) {
        self.paint += 1;
        let paint = self.paint;
        self.known.retain(|_, (_, last)| paint - *last <= IMAGE_RETENTION);
    }

    fn get(&mut self, data: &ImageData) -> Option<Image> {
        let paint = self.paint;
        if let Some((image, last)) = self.known.get_mut(&data.data.id()) {
            *last = paint;
            return Some(image.clone());
        }
        let mut rgba = data.data.data().to_vec();
        match data.format {
            ImageFormat::Rgba8 => {}
            ImageFormat::Bgra8 => rgba.chunks_exact_mut(4).for_each(|pixel| pixel.swap(0, 2)),
            _ => {
                report_once("page", "an image in a pixel format a picture cannot hold is not drawn");
                return None;
            }
        }
        if data.alpha_type == ImageAlphaType::AlphaPremultiplied {
            for pixel in rgba.chunks_exact_mut(4) {
                let alpha = u32::from(pixel[3]);
                if alpha != 0 && alpha != 255 {
                    for channel in &mut pixel[..3] {
                        *channel = ((u32::from(*channel) * 255 + alpha / 2) / alpha).min(255) as u8;
                    }
                }
            }
        }
        let image = Image::from_rgba8(data.width, data.height, rgba).ok()?;
        self.known.insert(data.data.id(), (image.clone(), paint));
        Some(image)
    }
}

pub(crate) struct Recorder<'a> {
    pub(crate) picture: &'a mut Picture,
    pub(crate) images: &'a mut Images,
    /// The pictures drawn inside canvas boxes, by the identity of the
    /// marker image each canvas paints in its place.
    pub(crate) canvases: &'a HashMap<u64, Arc<Picture>>,
    /// For each layer the engine has open, how many picture layers it took.
    pub(crate) open: Vec<usize>,
}

impl Recorder<'_> {
    fn paint(&mut self, brush: PaintRef<'_>, alpha: f32) -> Option<Paint> {
        match brush {
            anyrender::Paint::Solid(color) => {
                let color = Color::from(color);
                Some(Paint::Solid(color.with_alpha(color.a * alpha)))
            }
            anyrender::Paint::Gradient(gradient) => {
                let mut gradient = gradient.clone();
                if alpha != 1.0 {
                    gradient = gradient.multiply_alpha(alpha);
                }
                Some(Paint::Gradient(gradient))
            }
            anyrender::Paint::Image(brush) => Some(Paint::Image {
                image: self.images.get(brush.image)?,
                extend: brush.sampler.x_extend,
            }),
            anyrender::Paint::Resource(_)
            | anyrender::Paint::Custom(_)
            | anyrender::Paint::Pattern(_) => {
                report_once(
                    "page",
                    "a paint that only one renderer can supply (a registered texture, a custom \
                     paint or a pattern) is not drawn",
                );
                None
            }
        }
    }

    /// The canvas picture `brush` stands for, when it is a canvas marker.
    fn canvas(&self, brush: &PaintRef<'_>) -> Option<Arc<Picture>> {
        match brush {
            anyrender::Paint::Image(brush) => self.canvases.get(&brush.image.data.id()).cloned(),
            _ => None,
        }
    }
}

impl RenderContext for Recorder<'_> {}

impl PaintScene for Recorder<'_> {
    fn reset(&mut self) {
        *self.picture = Picture::new();
        self.open.clear();
    }

    fn push_layer(
        &mut self,
        _fill: Fill,
        blend: impl Into<BlendMode>,
        alpha: f32,
        transform: Affine,
        clip: &impl Shape,
        filter: Option<Arc<SceneFilter>>,
        backdrop_filter: Option<Arc<SceneFilter>>,
    ) {
        if backdrop_filter.is_some() {
            report_once("page", "'backdrop-filter' is not drawn");
        }
        let effects = filter.as_deref().map(effects).unwrap_or_default();

        // A filter list applies first to last, so the last effect is the
        // outermost layer and takes the clip, the blend and the opacity.
        let mut outer = Layer {
            clip: Some(clip.to_path(TOLERANCE)),
            transform,
            blend: blend.into(),
            opacity: alpha,
            filter: None,
        };
        let mut pushed = 1;
        match effects.split_last() {
            None => self.picture.push(outer),
            Some((last, earlier)) => {
                outer.filter = Some(*last);
                self.picture.push(outer);
                for effect in earlier.iter().rev() {
                    self.picture.push(Layer {
                        transform,
                        filter: Some(*effect),
                        ..Layer::default()
                    });
                    pushed += 1;
                }
            }
        }
        self.open.push(pushed);
    }

    fn push_clip_layer(&mut self, _fill: Fill, transform: Affine, clip: &impl Shape) {
        self.picture.push_clip(clip, transform);
        self.open.push(1);
    }

    fn push_mask_layer(
        &mut self,
        _fill: Fill,
        _mode: MaskMode,
        transform: Affine,
        clip: &impl Shape,
    ) {
        report_once("page", "a CSS mask is not drawn; what it would mask is drawn whole");
        self.picture.push_clip(clip, transform);
        self.open.push(1);
    }

    fn pop_layer(&mut self) {
        for _ in 0..self.open.pop().unwrap_or(0) {
            self.picture.pop();
        }
    }

    fn stroke<'a>(
        &mut self,
        style: &Stroke,
        transform: Affine,
        brush: impl Into<PaintRef<'a>>,
        brush_transform: Option<Affine>,
        shape: &impl Shape,
        _anti_aliasing: AntiAliasing,
    ) {
        let Some(paint) = self.paint(brush.into(), 1.0) else {
            return;
        };
        self.picture.record(Op::Stroke {
            shape: shape.to_path(TOLERANCE),
            stroke: style.clone(),
            paint,
            paint_transform: brush_transform.unwrap_or(Affine::IDENTITY),
            transform,
        });
    }

    fn fill<'a>(
        &mut self,
        style: Fill,
        transform: Affine,
        brush: impl Into<PaintRef<'a>>,
        brush_transform: Option<Affine>,
        shape: &impl Shape,
        _anti_aliasing: AntiAliasing,
    ) {
        let brush = brush.into();
        if let Some(canvas) = self.canvas(&brush) {
            self.picture.append(&canvas, transform);
            return;
        }
        let Some(paint) = self.paint(brush, 1.0) else {
            return;
        };
        self.picture.record(Op::Fill {
            shape: shape.to_path(TOLERANCE),
            rule: style,
            paint,
            paint_transform: brush_transform.unwrap_or(Affine::IDENTITY),
            transform,
        });
    }

    fn draw_glyphs<'a, 's: 'a>(
        &'s mut self,
        font: &'a FontData,
        font_size: f32,
        _hint: bool,
        normalized_coords: &'a [NormalizedCoord],
        _embolden: Vec2,
        style: impl Into<StyleRef<'a>>,
        brush: impl Into<PaintRef<'a>>,
        brush_alpha: f32,
        transform: Affine,
        glyph_transform: Option<Affine>,
        glyphs: impl Iterator<Item = anyrender::Glyph> + Clone,
        _anti_aliasing: AntiAliasing,
    ) {
        let Some(paint) = self.paint(brush.into(), brush_alpha) else {
            return;
        };
        let stroke = match style.into() {
            StyleRef::Fill(_) => None,
            StyleRef::Stroke(stroke) => Some(stroke.clone()),
        };
        self.picture.glyphs(GlyphRun {
            font: font.clone(),
            size: font_size,
            coords: normalized_coords.to_vec(),
            glyphs: glyphs
                .map(|glyph| Glyph {
                    id: glyph.id,
                    x: glyph.x,
                    y: glyph.y,
                })
                .collect(),
            paint,
            transform,
            glyph_transform,
            stroke,
        });
    }

    fn draw_box_shadow(
        &mut self,
        transform: Affine,
        box_shape: &NonUniformRoundedRect,
        offset: Vec2,
        spread: f64,
        std_dev: f64,
        color: peniko::Color,
        kind: BoxShadowKind,
    ) {
        let geometry = BoxShadowGeometry::new(box_shape, offset, spread, std_dev, kind);
        if geometry.std_dev < 0.01 {
            geometry.draw_unblurred(self, transform, color);
            return;
        }
        self.picture.record(Op::BlurredRect {
            rect: geometry.shadow.rect,
            radius: geometry.shadow.average_radius(),
            sigma: geometry.std_dev,
            color: color.into(),
            within: geometry.needs_clip().then(|| geometry.area.clone()),
            inverted: geometry.is_inset(),
            transform,
        });
    }
}

/// The effects of a CSS filter list that a picture's layers can apply, in
/// the order the list applies them.
fn effects(filter: &SceneFilter) -> Vec<Filter> {
    let mut effects = Vec::new();
    for node in filter.nodes() {
        match &node.effect {
            FilterEffect::GaussianBlur(blur) => effects.push(Filter::Blur {
                sigma: blur.std_deviation_x,
            }),
            FilterEffect::DropShadow(shadow) => effects.push(Filter::DropShadow {
                dx: shadow.dx,
                dy: shadow.dy,
                sigma: shadow.std_deviation_x,
                color: shadow.color.into(),
            }),
            _ => report_once(
                "page",
                "a CSS filter other than blur() and drop-shadow() is not applied",
            ),
        }
    }
    effects
}
