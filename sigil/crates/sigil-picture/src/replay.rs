//! The one walk both executors draw a picture through.
//!
//! The CPU and wgpu renderers take the same verbs but are separate types
//! with no trait between them, so [`Target`] is that trait and [`replay`]
//! is the only place a picture's operations are given meaning. An operation
//! that drew differently on the two executors would have to be written
//! twice to do so; here it cannot be.
//!
//! What was found before writing this: the `anyrender` crate offers one
//! painting trait over the Vello renderers, but its backends pin an earlier
//! release of them than the one a wgpu host needs, and it has no layer
//! filters, which a picture's blur and shadow rely on.

use kurbo::{Affine, BezPath, Rect, Stroke};
use peniko::{BlendMode, Fill};
use vello_common::filter_effects::{EdgeMode, Filter as RendererFilter, FilterPrimitive};
use vello_common::paint::{ImageSource, PaintType};

use crate::{Filter, GlyphRun, Op, Paint, Picture};

pub(crate) trait Target {
    fn set_transform(&mut self, transform: Affine);
    fn set_paint(&mut self, paint: PaintType);
    fn set_paint_transform(&mut self, transform: Affine);
    fn set_fill_rule(&mut self, rule: Fill);
    fn set_stroke(&mut self, stroke: Stroke);
    fn fill_path(&mut self, path: &BezPath);
    fn stroke_path(&mut self, path: &BezPath);
    fn fill_rect(&mut self, rect: &Rect);
    fn fill_blurred_rect(
        &mut self,
        within: Option<&BezPath>,
        rect: &Rect,
        radius: f32,
        sigma: f32,
        inverted: bool,
    );
    fn push_layer(
        &mut self,
        clip: Option<&BezPath>,
        blend: Option<BlendMode>,
        opacity: Option<f32>,
        filter: Option<RendererFilter>,
    );
    fn pop_layer(&mut self);
    fn glyphs(&mut self, run: &GlyphRun);
    /// The image in the form this executor samples.
    fn image_source(&mut self, image: &crate::Image) -> ImageSource;
    /// The surface handed over under `name` in the form this executor
    /// samples, when it was handed one.
    fn surface_source(&mut self, name: &str) -> Option<SurfaceSource>;
}

/// A surface as an executor samples it. Its pixels are those of a texture
/// from `left` and `top` on, which are all of the texture unless the
/// surface is kept there beside others.
#[derive(Clone)]
pub(crate) struct SurfaceSource {
    /// The surface and nothing around it, carried on past its edge by the
    /// edge, sampled from its own top left corner.
    pub(crate) own: ImageSource,
    /// The texture it is in, sampled from the texture's top left corner.
    /// Every surface in one texture shown this way is drawn together. The
    /// same as `own` for a surface that is a whole texture.
    pub(crate) texture: ImageSource,
    pub(crate) left: u32,
    pub(crate) top: u32,
    pub(crate) width: u32,
    pub(crate) height: u32,
}

/// Whether a surface's own pixels, placed so on a target, land one for one
/// on the target's: moved by whole pixels, with no turn, scale or skew. Each
/// pixel of the target then shows one of the surface's and nothing beside
/// it.
pub(crate) fn on_whole_pixels(placed: Affine) -> bool {
    let [across, skew, lean, down, right, below] = placed.as_coeffs();
    let close = |value: f64, to: f64, by: f64| (value - to).abs() <= by;
    close(across, 1.0, 1e-9)
        && close(down, 1.0, 1e-9)
        && close(skew, 0.0, 1e-9)
        && close(lean, 0.0, 1e-9)
        && close(right, right.round(), 1e-6)
        && close(below, below.round(), 1e-6)
}

/// How an executor turns an [`Image`](crate::Image) into something it can
/// sample: the CPU executor reads the pixels where they are, a device
/// executor uploads them once and binds the texture.
pub(crate) trait ImageSources {
    fn source(&mut self, image: &crate::Image) -> ImageSource;
    /// A surface that is already on the device, by the name it was handed
    /// over under. An executor with no device has none.
    fn surface(&mut self, name: &str) -> Option<SurfaceSource>;
}

/// Draws `picture` onto `target` with every coordinate scaled by `scale`,
/// and answers how many operations it drew.
///
/// With `within`, a rectangle in the picture's units, an operation that
/// can leave no ink inside it is left out, and a layer that can leave none
/// is left out with everything in it. Nothing left out could have changed
/// a pixel inside the rectangle.
///
/// A layer's clip is filled by the non-zero rule, whatever rule the
/// operation drawn before it filled by, and a layer left open is closed
/// at the end of the picture.
pub(crate) fn replay(picture: &Picture, target: &mut impl Target, scale: f64, within: Option<Rect>) -> usize {
    let surface = Affine::scale(scale);
    let ops = picture.ops();
    let mut walk = within.map(|within| picture.walk(within));
    let mut drawn = 0;
    let mut open = 0_usize;
    let mut index = 0;
    while index < ops.len() {
        let op = &ops[index];
        // A pop is reached only when its push was drawn.
        if let Some(walk) = &mut walk
            && !matches!(op, Op::Pop)
            && let Some(last) = walk.left_out(index)
        {
            index = last + 1;
            continue;
        }
        index += 1;
        drawn += 1;
        match op {
            Op::Fill {
                shape,
                rule,
                paint,
                paint_transform,
                transform,
            } => {
                let Some((paint, laid)) = paint_type(paint, target) else {
                    continue;
                };
                target.set_transform(surface * *transform);
                target.set_fill_rule(*rule);
                target.set_paint(paint);
                target.set_paint_transform(*paint_transform * laid);
                target.fill_path(shape);
            }
            Op::Stroke {
                shape,
                stroke,
                paint,
                paint_transform,
                transform,
            } => {
                let Some((paint, laid)) = paint_type(paint, target) else {
                    continue;
                };
                target.set_transform(surface * *transform);
                target.set_stroke(stroke.clone());
                target.set_paint(paint);
                target.set_paint_transform(*paint_transform * laid);
                target.stroke_path(shape);
            }
            Op::BlurredRect {
                rect,
                radius,
                sigma,
                color,
                within,
                inverted,
                transform,
            } => {
                target.set_transform(surface * *transform);
                target.set_fill_rule(Fill::NonZero);
                target.set_paint(PaintType::Solid((*color).into()));
                target.set_paint_transform(Affine::IDENTITY);
                // workaround: the Vello renderers' blurred rounded rectangle
                // fades its edge as erf(d / s) for the deviation s it is
                // given, which is a Gaussian of deviation s / √2, where a
                // layer's blur fades as erf(d / (σ√2)). It is handed σ√2 so
                // that the two edges are one Gaussian of deviation σ.
                target.fill_blurred_rect(
                    within.as_ref(),
                    rect,
                    *radius as f32,
                    (*sigma * std::f64::consts::SQRT_2) as f32,
                    *inverted && within.is_some(),
                );
            }
            Op::Glyphs(run) => {
                let Some((paint, laid)) = paint_type(&run.paint, target) else {
                    continue;
                };
                target.set_paint_transform(laid);
                target.set_transform(surface * run.transform);
                target.set_fill_rule(Fill::NonZero);
                target.set_paint(paint);
                if let Some(stroke) = &run.stroke {
                    target.set_stroke(stroke.clone());
                }
                target.glyphs(run);
            }
            Op::Image {
                image,
                transform,
                opacity,
            } => {
                target.set_transform(surface * *transform);
                target.set_fill_rule(Fill::NonZero);
                target.set_paint_transform(Affine::IDENTITY);
                let source = target.image_source(image);
                target.set_paint(PaintType::Image(image_brush(source, peniko::Extend::Pad, *opacity)));
                target.fill_rect(&Rect::new(
                    0.0,
                    0.0,
                    f64::from(image.width()),
                    f64::from(image.height()),
                ));
            }
            Op::Surface {
                name,
                width,
                height,
                transform,
                opacity,
            } => {
                // An executor that was handed no texture by this name draws
                // nothing here; each refuses such a picture before replaying
                // it, so that is never a frame anyone sees.
                let Some(shown) = target.surface_source(name) else {
                    continue;
                };
                let (pixel_width, pixel_height) = (f64::from(shown.width), f64::from(shown.height));
                let fitted = Affine::scale_non_uniform(width / pixel_width, height / pixel_height);
                let placed = surface * *transform * fitted;
                let (source, laid) = if on_whole_pixels(placed) {
                    let corner = (-f64::from(shown.left), -f64::from(shown.top));
                    (shown.texture, Affine::translate(corner))
                } else {
                    (shown.own, Affine::IDENTITY)
                };
                target.set_transform(placed);
                target.set_fill_rule(Fill::NonZero);
                target.set_paint_transform(laid);
                target.set_paint(PaintType::Image(image_brush(source, peniko::Extend::Pad, *opacity)));
                target.fill_rect(&Rect::new(0.0, 0.0, pixel_width, pixel_height));
            }
            Op::Push(layer) => {
                target.set_transform(surface * layer.transform);
                target.set_fill_rule(Fill::NonZero);
                let blend = (layer.blend != BlendMode::default()).then_some(layer.blend);
                let opacity = (layer.opacity != 1.0).then_some(layer.opacity);
                target.push_layer(
                    layer.clip.as_ref(),
                    blend,
                    opacity,
                    layer.filter.map(renderer_filter),
                );
                open += 1;
            }
            Op::Pop => {
                target.pop_layer();
                open = open.saturating_sub(1);
            }
        }
    }
    for _ in 0..open {
        target.pop_layer();
    }
    drawn
}

/// A paint as the rasteriser takes it, with how its own coordinates are
/// laid in the coordinates of what it paints. `None` for a surface the
/// executor was handed no texture for: each executor refuses such a
/// picture before replaying it, so that is never a frame anyone sees.
fn paint_type(paint: &Paint, target: &mut impl Target) -> Option<(PaintType, Affine)> {
    Some(match paint {
        Paint::Solid(color) => (PaintType::Solid((*color).into()), Affine::IDENTITY),
        Paint::Gradient(gradient) => (PaintType::Gradient(gradient.clone()), Affine::IDENTITY),
        Paint::Image { image, extend } => (
            PaintType::Image(image_brush(target.image_source(image), *extend, 1.0)),
            Affine::IDENTITY,
        ),
        Paint::Surface { name, width, height } => {
            // The texture's pixels are stretched to the size the paint
            // states, whatever fineness it was made at.
            let shown = target.surface_source(name)?;
            let laid = Affine::scale_non_uniform(width / f64::from(shown.width), height / f64::from(shown.height));
            (PaintType::Image(image_brush(shown.own, peniko::Extend::Pad, 1.0)), laid)
        }
    })
}

fn image_brush(
    source: ImageSource,
    extend: peniko::Extend,
    alpha: f32,
) -> peniko::ImageBrush<ImageSource> {
    peniko::ImageBrush {
        image: source,
        sampler: peniko::ImageSampler {
            x_extend: extend,
            y_extend: extend,
            quality: peniko::ImageQuality::Medium,
            alpha,
        },
    }
}

fn renderer_filter(filter: Filter) -> RendererFilter {
    RendererFilter::from_primitive(match filter {
        Filter::Blur { sigma } => FilterPrimitive::GaussianBlur {
            std_deviation_x: sigma,
            std_deviation_y: sigma,
            edge_mode: EdgeMode::default(),
        },
        Filter::DropShadow {
            dx,
            dy,
            sigma,
            color,
        } => FilterPrimitive::DropShadow {
            dx,
            dy,
            std_deviation: sigma,
            color: color.into(),
            edge_mode: EdgeMode::default(),
        },
    })
}

/// Implements [`Target`] for a renderer context paired with its resources.
/// The two renderers spell every verb the same way, so one body serves both.
macro_rules! impl_target {
    ($target:ident, $context:ty, $resources:ty, $images:ty) => {
        pub(crate) struct $target<'a> {
            pub(crate) context: &'a mut $context,
            pub(crate) resources: &'a mut $resources,
            pub(crate) images: &'a mut $images,
        }

        impl $crate::replay::Target for $target<'_> {
            fn set_transform(&mut self, transform: kurbo::Affine) {
                self.context.set_transform(transform);
            }
            fn set_paint(&mut self, paint: vello_common::paint::PaintType) {
                self.context.set_paint(paint);
            }
            fn set_paint_transform(&mut self, transform: kurbo::Affine) {
                self.context.set_paint_transform(transform);
            }
            fn fill_blurred_rect(
                &mut self,
                within: Option<&kurbo::BezPath>,
                rect: &kurbo::Rect,
                radius: f32,
                sigma: f32,
                inverted: bool,
            ) {
                match within {
                    Some(within) => self
                        .context
                        .fill_blurred_rounded_rect_in(within, rect, radius, sigma, inverted),
                    None => self.context.fill_blurred_rounded_rect(rect, radius, sigma),
                }
            }
            fn set_fill_rule(&mut self, rule: peniko::Fill) {
                self.context.set_fill_rule(rule);
            }
            fn set_stroke(&mut self, stroke: kurbo::Stroke) {
                self.context.set_stroke(stroke);
            }
            fn fill_path(&mut self, path: &kurbo::BezPath) {
                self.context.fill_path(path);
            }
            fn stroke_path(&mut self, path: &kurbo::BezPath) {
                self.context.stroke_path(path);
            }
            fn fill_rect(&mut self, rect: &kurbo::Rect) {
                self.context.fill_rect(rect);
            }
            fn push_layer(
                &mut self,
                clip: Option<&kurbo::BezPath>,
                blend: Option<peniko::BlendMode>,
                opacity: Option<f32>,
                filter: Option<vello_common::filter_effects::Filter>,
            ) {
                self.context.push_layer(clip, blend, opacity, None, filter);
            }
            fn pop_layer(&mut self) {
                self.context.pop_layer();
            }
            fn image_source(
                &mut self,
                image: &$crate::Image,
            ) -> vello_common::paint::ImageSource {
                $crate::replay::ImageSources::source(self.images, image)
            }
            fn surface_source(&mut self, name: &str) -> Option<$crate::replay::SurfaceSource> {
                $crate::replay::ImageSources::surface(self.images, name)
            }
            fn glyphs(&mut self, run: &$crate::GlyphRun) {
                let glyphs = run.glyphs.iter().map(|glyph| $crate::replay::RendererGlyph {
                    id: glyph.id,
                    x: glyph.x,
                    y: glyph.y,
                });
                let mut builder = self
                    .context
                    .glyph_run(self.resources, &run.font)
                    .font_size(run.size)
                    .hint(false)
                    .normalized_coords(&run.coords);
                if let Some(transform) = run.glyph_transform {
                    builder = builder.glyph_transform(transform);
                }
                let drawn = match run.stroke {
                    Some(_) => builder.stroke_glyphs(glyphs),
                    None => builder.fill_glyphs(glyphs),
                };
                if let Err(problem) = drawn {
                    sigil_core::report_once(
                        "picture",
                        &format!("a glyph run could not be drawn: {problem:?}"),
                    );
                }
            }
        }
    };
}

pub(crate) use impl_target;
pub(crate) use vello_cpu::Glyph as RendererGlyph;
