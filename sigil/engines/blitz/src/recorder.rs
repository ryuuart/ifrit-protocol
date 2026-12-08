//! The page engine's painter, handing what it is asked to draw to the
//! taker's sink.
//!
//! Blitz paints a document through `anyrender`'s scene trait. This
//! implementation rasterises nothing: each call becomes the sink call that
//! says the same thing in the interface's values, and what the sink cannot
//! be told is reported through it.

use std::collections::HashMap;
use std::sync::Arc;

use anyrender::filters::{Filter as SceneFilter, FilterEffect};
use anyrender::{
    AntiAliasing, BoxShadowGeometry, BoxShadowKind, MaskMode, NonUniformRoundedRect,
    NormalizedCoord, PaintRef, PaintScene, RenderContext,
};
use kurbo::{Affine, Shape, Stroke, Vec2};
use peniko::{BlendMode, Fill, FontData, StyleRef};
use sigil_page_interface::{
    BlurredRectangle, Bytes, Filter, Font, Glyph, GlyphRun, Layer, filter_kind,
};

use crate::boundary::Surface;
use crate::convert::{self, Brush, Outline, Pen};
use crate::fonts::Identities;

pub(crate) struct Recorder<'a, 'call> {
    pub(crate) surface: &'a Surface<'call>,
    /// The node each canvas marker stands for, by the marker's number.
    pub(crate) canvases: &'a HashMap<u64, u64>,
    pub(crate) identities: &'a Identities,
    /// For each layer the engine has open, how many sink layers it took.
    pub(crate) open: Vec<usize>,
}

impl Recorder<'_, '_> {
    fn report(&self, message: &str) {
        self.surface.report(message);
    }

    fn brush<'b>(&self, paint: PaintRef<'b>, alpha: f32) -> Option<Brush<'b>> {
        let converted = match paint {
            anyrender::Paint::Solid(color) => Ok(Some(convert::solid(color, alpha))),
            anyrender::Paint::Gradient(gradient) => {
                if alpha == 1.0 {
                    convert::gradient(gradient).map(Some)
                } else {
                    convert::gradient(&gradient.clone().multiply_alpha(alpha)).map(Some)
                }
            }
            anyrender::Paint::Image(brush) => convert::image(&brush),
            anyrender::Paint::Resource(_)
            | anyrender::Paint::Custom(_)
            | anyrender::Paint::Pattern(_) => Err(
                "a paint that only one renderer can supply (a registered texture, a custom \
                 paint or a pattern) is not drawn",
            ),
        };
        converted.unwrap_or_else(|message| {
            self.report(message);
            None
        })
    }

    /// The node of the canvas `paint` marks, when it is a canvas marker.
    fn canvas(&self, paint: &PaintRef<'_>) -> Option<u64> {
        match paint {
            anyrender::Paint::Image(brush) => self.canvases.get(&brush.image.data.id()).copied(),
            _ => None,
        }
    }

    fn push(
        &self,
        clip: Option<&Outline>,
        transform: Affine,
        blend: BlendMode,
        opacity: f32,
        filter: Filter,
    ) {
        let path = clip.map(Outline::path);
        let (mix, compose) = convert::blend(blend);
        self.surface.push_layer(&Layer {
            clip: path.as_ref().map_or(std::ptr::null(), |path| path),
            transform: convert::transform(transform),
            mix,
            compose,
            opacity,
            filter,
        });
    }
}

impl RenderContext for Recorder<'_, '_> {}

impl PaintScene for Recorder<'_, '_> {
    fn reset(&mut self) {
        self.surface.reset();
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
            self.report("'backdrop-filter' is not drawn");
        }
        let effects = filter
            .as_deref()
            .map(|filter| self.effects(filter))
            .unwrap_or_default();

        // A filter list applies first to last, so the last effect is the
        // outermost layer and takes the clip, the blend and the opacity.
        let clip = Outline::of(clip);
        let blend = blend.into();
        let mut pushed = 1;
        match effects.split_last() {
            None => self.push(Some(&clip), transform, blend, alpha, NO_FILTER),
            Some((last, earlier)) => {
                self.push(Some(&clip), transform, blend, alpha, *last);
                for effect in earlier.iter().rev() {
                    self.push(None, transform, BlendMode::default(), 1.0, *effect);
                    pushed += 1;
                }
            }
        }
        self.open.push(pushed);
    }

    fn push_clip_layer(&mut self, _fill: Fill, transform: Affine, clip: &impl Shape) {
        self.push(
            Some(&Outline::of(clip)),
            transform,
            BlendMode::default(),
            1.0,
            NO_FILTER,
        );
        self.open.push(1);
    }

    fn push_mask_layer(
        &mut self,
        _fill: Fill,
        _mode: MaskMode,
        transform: Affine,
        clip: &impl Shape,
    ) {
        self.report("a CSS mask is not drawn; what it would mask is drawn whole");
        self.push(
            Some(&Outline::of(clip)),
            transform,
            BlendMode::default(),
            1.0,
            NO_FILTER,
        );
        self.open.push(1);
    }

    fn pop_layer(&mut self) {
        for _ in 0..self.open.pop().unwrap_or(0) {
            self.surface.pop_layer();
        }
    }

    fn stroke<'b>(
        &mut self,
        style: &Stroke,
        transform: Affine,
        brush: impl Into<PaintRef<'b>>,
        brush_transform: Option<Affine>,
        shape: &impl Shape,
        _anti_aliasing: AntiAliasing,
    ) {
        let Some(brush) = self.brush(brush.into(), 1.0) else {
            return;
        };
        self.surface.stroke(
            &Outline::of(shape).path(),
            Pen::of(style).stroke(),
            &brush.paint(),
            &convert::transform(brush_transform.unwrap_or(Affine::IDENTITY)),
            &convert::transform(transform),
        );
    }

    fn fill<'b>(
        &mut self,
        style: Fill,
        transform: Affine,
        brush: impl Into<PaintRef<'b>>,
        brush_transform: Option<Affine>,
        shape: &impl Shape,
        _anti_aliasing: AntiAliasing,
    ) {
        let brush = brush.into();
        if let Some(node) = self.canvas(&brush) {
            self.surface.canvas(node, &convert::transform(transform));
            return;
        }
        let Some(brush) = self.brush(brush, 1.0) else {
            return;
        };
        self.surface.fill(
            &Outline::of(shape).path(),
            convert::fill_rule(style),
            &brush.paint(),
            &convert::transform(brush_transform.unwrap_or(Affine::IDENTITY)),
            &convert::transform(transform),
        );
    }

    fn draw_glyphs<'b, 's: 'b>(
        &'s mut self,
        font: &'b FontData,
        font_size: f32,
        _hint: bool,
        normalized_coords: &'b [NormalizedCoord],
        _embolden: Vec2,
        style: impl Into<StyleRef<'b>>,
        brush: impl Into<PaintRef<'b>>,
        brush_alpha: f32,
        transform: Affine,
        glyph_transform: Option<Affine>,
        glyphs: impl Iterator<Item = anyrender::Glyph> + Clone,
        _anti_aliasing: AntiAliasing,
    ) {
        let Some(brush) = self.brush(brush.into(), brush_alpha) else {
            return;
        };
        let pen = match style.into() {
            StyleRef::Fill(_) => None,
            StyleRef::Stroke(stroke) => Some(Pen::of(stroke)),
        };
        let glyphs: Vec<Glyph> = glyphs
            .map(|glyph| Glyph {
                id: glyph.id,
                x: glyph.x,
                y: glyph.y,
            })
            .collect();
        self.surface.glyphs(&GlyphRun {
            font: Font {
                identity: self.identities.of(font),
                file: Bytes::from_slice(font.data.data()),
                index: font.index,
            },
            size: font_size,
            coordinates: normalized_coords.as_ptr(),
            coordinates_length: normalized_coords.len(),
            glyphs: glyphs.as_ptr(),
            glyphs_length: glyphs.len(),
            paint: brush.paint(),
            transform: convert::transform(transform),
            glyph_transform: convert::transform(glyph_transform.unwrap_or(Affine::IDENTITY)),
            has_glyph_transform: glyph_transform.is_some(),
            stroke: pen.as_ref().map_or(std::ptr::null(), |pen| pen.stroke()),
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
        let within = geometry.needs_clip().then(|| Outline::of(&geometry.area));
        let within_path = within.as_ref().map(Outline::path);
        let shadow = geometry.shadow.rect;
        self.surface.blurred_rectangle(&BlurredRectangle {
            rectangle: [shadow.x0, shadow.y0, shadow.x1, shadow.y1],
            radius: geometry.shadow.average_radius(),
            sigma: geometry.std_dev,
            color: convert::color(color),
            within: within_path.as_ref().map_or(std::ptr::null(), |path| path),
            inverted: geometry.is_inset(),
            transform: convert::transform(transform),
        });
    }
}

/// A layer filter that does nothing.
const NO_FILTER: Filter = Filter {
    kind: filter_kind::NONE,
    dx: 0.0,
    dy: 0.0,
    sigma: 0.0,
    color: sigil_page_interface::Color {
        red: 0.0,
        green: 0.0,
        blue: 0.0,
        alpha: 0.0,
    },
};

impl Recorder<'_, '_> {
    /// The effects of a CSS filter list that a layer can apply, in the order
    /// the list applies them.
    fn effects(&self, filter: &SceneFilter) -> Vec<Filter> {
        let mut effects = Vec::new();
        for node in filter.nodes() {
            match &node.effect {
                FilterEffect::GaussianBlur(blur) => effects.push(Filter {
                    kind: filter_kind::BLUR,
                    sigma: blur.std_deviation_x,
                    ..NO_FILTER
                }),
                FilterEffect::DropShadow(shadow) => effects.push(Filter {
                    kind: filter_kind::DROP_SHADOW,
                    dx: shadow.dx,
                    dy: shadow.dy,
                    sigma: shadow.std_deviation_x,
                    color: convert::color(shadow.color),
                }),
                _ => self.report("a CSS filter other than blur() and drop-shadow() is not applied"),
            }
        }
        effects
    }
}
