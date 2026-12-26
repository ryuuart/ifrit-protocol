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

use std::ops::Range;

use kurbo::{Affine, BezPath, Rect, Stroke};
use peniko::{BlendMode, Fill, ImageQuality};
use sigil_core::Color;
use vello_common::geometry::RectU16;
use vello_common::filter_effects::Filter as RendererFilter;
use vello_common::paint::{ImageSource, PaintType, Tint, TintMode};

use crate::clip_mark::{self, Confines};
use crate::filters::{self, Surround};
use crate::ink::apart;
use crate::instances::{Instances, Place, Repainted};
use crate::recording::Item;
use crate::tiers::tiers;
use crate::{GlyphRun, Op, Paint, Picture, faces, outlines};

pub(crate) trait Target {
    fn set_transform(&mut self, transform: Affine);
    fn set_paint(&mut self, paint: PaintType);
    fn set_paint_transform(&mut self, transform: Affine);
    /// What the images drawn from here on are multiplied by.
    fn set_tint(&mut self, tint: Option<Tint>);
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
    /// The target in pixels, for an executor that needs a
    /// [`clip_mark`](clip_mark::clip_mark).
    fn marks_clips_within(&self) -> Option<Rect>;
    /// The run's glyphs at the places `shown` gives, all of one run.
    fn glyphs(&mut self, run: &GlyphRun, shown: Range<usize>);
    /// Which of a run's glyphs this executor draws as images, in their
    /// order in the run. `transform` is the run's onto the target.
    fn glyph_images(&mut self, run: &GlyphRun, transform: Affine) -> Vec<GlyphImage>;
    /// The image in the form this executor samples, or a part of it carried
    /// on past its edge by its own pixels alone.
    fn image_source(&mut self, image: &crate::Image, part: Option<RectU16>) -> Option<ImageSource>;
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

/// How far two scales or a skew may be from equal or from none for the
/// glyph renderers to take a transform as an even scale.
const EVEN: f64 = 1.0 / 4096.0;

/// How many times larger a run's glyphs are drawn than they are set, under
/// `whole`, its transforms onto the target, where the glyph renderers make
/// that part of the glyphs' size. `None` under a transform that is not an
/// even scale, which they leave the size and place the glyphs by.
pub(crate) fn enlarged(whole: Affine) -> Option<f64> {
    let [across, skew, lean, down, _, _] = whole.as_coeffs();
    let even = (across - down).abs() <= EVEN && across > 0.0 && down > 0.0 && skew.abs() <= EVEN && lean.abs() <= EVEN;
    even.then_some(down)
}

/// How an executor turns an [`Image`](crate::Image) into something it can
/// sample: the CPU executor reads the pixels where they are, a device
/// executor uploads them once and binds the texture.
pub(crate) trait ImageSources {
    /// Whether the executor needs a [`clip_mark`](clip_mark::clip_mark).
    const MARKS_CLIPS: bool;
    /// The image, or the part of it, or `None` where the executor cannot
    /// hold it, which it says for itself.
    fn source(&mut self, image: &crate::Image, part: Option<RectU16>) -> Option<ImageSource>;
    /// A surface that is already on the device, by the name it was handed
    /// over under. An executor with no device has none.
    fn surface(&mut self, name: &str) -> Option<SurfaceSource>;
    /// The glyphs of a run that are drawn as images.
    fn glyph_images(&mut self, run: &GlyphRun, transform: Affine) -> Vec<GlyphImage>;
}

/// A glyph an executor draws as an image: its place in its run, the image,
/// and where the image's pixels land on the target.
pub(crate) struct GlyphImage {
    pub(crate) index: usize,
    pub(crate) image: crate::Image,
    pub(crate) transform: Affine,
}

/// The least coverage, of 255, that paints a pixel where nothing is
/// antialiased. A little below half: an edge that halves its pixels
/// exactly, as one of a letter on a grid often does, is worked out a unit to
/// either side of half by where on the target it stands, and would come and
/// go as the letter is drawn elsewhere.
pub(crate) const HALF_COVERED: u8 = 120;

/// Says once that an operation of this kind was left out for its numbers.
fn left_out(what: &str) {
    let message = format!("{what} is not drawn: its numbers are not finite, or it is larger or finer than can be drawn");
    sigil_core::report_once("picture", &message);
}

/// About how many passes over a texture an executor on a device takes for a
/// picture or a layer that is laid over what is beneath it, and for one
/// blended with that, which is read to be blended with.
const LAID: usize = 2;
const BLENDED: usize = 4;

/// About how many passes a layer takes for itself, one with a filter by what
/// the filter does under `placed`, the layer's transform onto the target.
pub(crate) fn passes(blended: bool, filter: Option<&RendererFilter>, placed: Affine) -> usize {
    (if blended { BLENDED } else { LAID }) + filter.map_or(0, |filter| filters::passes(filter, placed))
}

/// What a replay drew.
pub(crate) struct Drawn {
    /// How many operations.
    pub(crate) operations: usize,
    /// Whether a filtered layer among them replaces what lies beneath it
    /// where it holds nothing.
    pub(crate) filtered_replacing: bool,
    /// About how many passes over a texture it takes on a device, for itself
    /// and for its layers.
    pub(crate) passes: usize,
}

/// Draws `picture` onto `target` under `surface`, the picture's units onto
/// the target's pixels, and answers what it drew. `surround` is how much
/// larger than the target its filtered layers may be.
///
/// With `within`, a rectangle in the picture's units, an operation that
/// can leave no ink inside it is left out, and a layer that can leave none
/// is left out with everything in it. Nothing left out could have changed
/// a pixel inside the rectangle.
///
/// `between` is called wherever no layer is open, with what was drawn since it
/// last answered yes, which it does having made pixels of that and laid them
/// down as the first thing on a target that is otherwise empty: what is drawn
/// from there on is drawn over them.
///
/// A layer left open is closed at the end of the picture.
pub(crate) fn replay<T: Target>(
    picture: &Picture,
    target: &mut T,
    surface: Affine,
    within: Option<Rect>,
    mut surround: Surround,
    between: &mut impl FnMut(&mut T, &Drawn) -> bool,
) -> Drawn {
    let mut reading = match within {
        Some(within) => picture.read_within(within),
        None => picture.read(),
    };
    let mut drawn = Drawn {
        operations: 0,
        filtered_replacing: false,
        passes: LAID,
    };
    let mut confines = target.marks_clips_within().map(Confines::new);
    let mut open = 0_usize;
    while let Some(item) = reading.shown() {
        let op = match item {
            Item::Op(op) => op,
            Item::Held(held) => {
                reading.enter(held);
                continue;
            }
        };
        let at = reading.placed(op);
        if open == 0 {
            drawn.pause(target, between);
        }
        drawn.operations += 1;
        match op {
            Op::Instances(instances) => {
                let instances = &instances.at(at);
                // Outside every layer a mark that cannot reach `within`
                // changes nothing there; inside one a filter could carry it in.
                let seen = within.filter(|_| open == 0);
                let mark = seen.and_then(|_| instances.mark_reach());
                let missed = |place: &Place| {
                    seen.is_some_and(|seen| instances.reach_at(mark, place).is_none_or(|reach| apart(reach, seen)))
                };
                let shown = instances.places().filter(|place| !missed(place));
                match instances.blend() {
                    Some(blend) => {
                        for tier in blended(instances, &shown.collect::<Vec<_>>(), surface) {
                            if open == 0 {
                                drawn.pause(target, between);
                            }
                            drawn.passes += passes(true, None, surface);
                            target.push_layer(None, Some(blend), None, None);
                            tier.iter().for_each(|place| marks_at(instances, place, surface, Repainted::default(), target));
                            target.pop_layer();
                        }
                    }
                    None => shown.for_each(|place| marks_at(instances, &place, surface, Repainted::default(), target)),
                }
            }
            Op::Push(layer) => {
                let placed = surface * at;
                let clip = layer.clip.as_ref().map(|clip| outlines::confining(clip, placed));
                let blend = (layer.blend != BlendMode::default()).then_some(layer.blend);
                let mut mark = None;
                if let (Some(_), Some(clip), Some(confines)) = (blend, &clip, &confines) {
                    mark = clip_mark::clip_mark(clip, layer.clip_rule, placed, reading.clone(), surface, confines);
                    if mark.is_none() {
                        reading.leave_layer();
                        continue;
                    }
                }
                target.set_transform(placed);
                target.set_fill_rule(layer.clip_rule);
                drawn.filtered_replacing |= layer.filter.is_some() && layer.blend.is_destructive();
                let opacity = (layer.opacity != 1.0).then_some(layer.opacity);
                let filter = surround.enter(layer.filter, placed);
                drawn.passes += passes(blend.is_some(), filter.as_ref(), placed);
                let read = confines.as_ref().and(filter.clone());
                target.push_layer(clip.as_deref(), blend, opacity, filter);
                if let Some(mark) = mark {
                    target.set_transform(Affine::IDENTITY);
                    target.set_fill_rule(Fill::NonZero);
                    target.set_paint(PaintType::Solid(peniko::Color::TRANSPARENT));
                    target.fill_rect(&mark);
                }
                if let Some(confines) = &mut confines {
                    confines.enter(clip.map(|clip| (clip, layer.clip_rule)), placed, read);
                }
                open += 1;
            }
            Op::Pop => {
                target.pop_layer();
                surround.leave();
                if let Some(confines) = &mut confines {
                    confines.leave();
                }
                open = open.saturating_sub(1);
            }
            op => draw(op, at, surface, Repainted::default(), target),
        }
    }
    for _ in 0..open {
        target.pop_layer();
    }
    drawn
}

impl Drawn {
    /// Asks `between` whether what was drawn so far is made pixels of here,
    /// where no layer is open, and counts anew if it is.
    fn pause<T>(&mut self, target: &mut T, between: &mut impl FnMut(&mut T, &Self) -> bool) {
        if between(target, self) {
            self.filtered_replacing = false;
            self.passes = LAID;
        }
    }
}

/// The places of a mark that is blended with what is beneath it, those drawn
/// before it among that, in as few lots as may each be drawn in a layer of
/// that blend, one lot after another.
pub(crate) fn blended<'a>(instances: &Instances, places: &'a [Place], surface: Affine) -> impl Iterator<Item = Vec<&'a Place>> {
    let mark = instances.mark_reach();
    let inked = |place| Some((place, surface.transform_rect_bbox(instances.reach_at(mark, place)?)));
    let (places, boxes): (Vec<&Place>, Vec<Rect>) = places.iter().filter_map(inked).unzip();
    tiers(&boxes).into_iter().map(move |tier| tier.into_iter().map(|index| places[index]).collect())
}

/// Draws a mark of many places at one of them, `repainted` standing in
/// place of what the place itself paints it with.
fn marks_at(instances: &Instances, place: &Place, surface: Affine, repainted: Repainted, target: &mut impl Target) {
    for mark in instances.marks() {
        let (mark, placed) = instances.mark_at(mark, place);
        draw(&mark, mark.transform(), surface * placed, repainted.or(place.repainted), target);
    }
}

/// Draws one operation under `at`, in place of the transform it carries, and
/// then `surface`, `repainted` standing in place of its paint and its tint
/// multiplying whichever paints it. A layer's push and pop are the walk's to
/// draw, and draw nothing here.
fn draw(op: &Op, at: Affine, surface: Affine, repainted: Repainted, target: &mut impl Target) {
    let Some(tint) = repainted.tint else {
        return untinted(op, at, surface, repainted, target);
    };
    // The executor multiplies images; a colour and a gradient are
    // multiplied as they are made into its paint.
    target.set_tint(Some(Tint { color: tint.into(), mode: TintMode::Multiply }));
    untinted(op, at, surface, repainted, target);
    target.set_tint(None);
}

/// [`draw`], with what the executor multiplies images by already set.
fn untinted(op: &Op, at: Affine, surface: Affine, repainted: Repainted, target: &mut impl Target) {
    match op {
        Op::Fill {
            shape,
            rule,
            paint,
            paint_transform,
            transform: _,
        } => {
            let placed = surface * at;
            let Some(shape) = outlines::filled(shape, placed) else {
                left_out("an outline");
                return;
            };
            let Some((paint, laid)) = paint_type(repainted.fill, repainted.tint, paint, target) else {
                return;
            };
            target.set_transform(placed);
            target.set_fill_rule(*rule);
            target.set_paint(paint);
            target.set_paint_transform(*paint_transform * laid);
            target.fill_path(&shape);
        }
        Op::Stroke {
            shape,
            stroke,
            paint,
            paint_transform,
            transform: _,
        } => {
            let Some(stroked) = outlines::stroked(shape, stroke, surface * at) else {
                left_out("a stroke");
                return;
            };
            let Some((paint, laid)) = paint_type(repainted.stroke, repainted.tint, paint, target) else {
                return;
            };
            target.set_transform(stroked.placed);
            target.set_stroke(stroked.stroke.into_owned());
            target.set_paint(paint);
            target.set_paint_transform(Affine::scale(stroked.enlarged) * *paint_transform * laid);
            target.stroke_path(&stroked.shape);
        }
        Op::BlurredRect {
            rect,
            radius,
            sigma,
            color,
            within,
            inverted,
            transform: _,
        } => {
            let placed = surface * at;
            target.set_transform(placed);
            target.set_fill_rule(Fill::NonZero);
            target.set_paint(PaintType::Solid(tinted(*color, repainted.tint)));
            target.set_paint_transform(Affine::IDENTITY);
            // workaround: the Vello renderers' blurred rounded rectangle
            // fades its edge as erf(d / s) for the deviation s it is
            // given, which is a Gaussian of deviation s / √2, where a
            // layer's blur fades as erf(d / (σ√2)). It is handed σ√2 so
            // that the two edges are one Gaussian of deviation σ.
            target.fill_blurred_rect(
                within.as_ref().map(|within| outlines::confining(within, placed)).as_deref(),
                rect,
                *radius as f32,
                (*sigma * std::f64::consts::SQRT_2) as f32,
                *inverted && within.is_some(),
            );
        }
        Op::Glyphs(run) => {
            // Glyphs drawn as images are drawn among the others where
            // the run has them.
            let placed = surface * at;
            if !faces::drawable(&run.font) {
                sigil_core::report_once("picture", "a glyph run is not drawn: its font cannot be read");
                return;
            }
            if !outlines::glyphs_drawable(run, placed) {
                left_out("a glyph run");
                return;
            }
            let mut from = 0;
            for glyph in target.glyph_images(run, placed) {
                glyphs(run, from..glyph.index, placed, repainted, target);
                image(&glyph.image, None, ImageQuality::Medium, glyph.transform, 1.0, target);
                from = glyph.index + 1;
            }
            glyphs(run, from..run.glyphs.len(), placed, repainted, target);
        }
        Op::Image {
            image: shown,
            source,
            quality,
            opacity,
            transform: _,
        } => {
            let opacity = *opacity * repainted.opacity.unwrap_or(1.0);
            image(shown, *source, *quality, surface * at, opacity, target);
        },
        Op::Surface {
            name,
            width,
            height,
            opacity,
            transform: _,
        } => {
            // An executor that was handed no texture by this name draws
            // nothing here; each refuses such a picture before replaying
            // it, so that is never a frame anyone sees.
            let Some(shown) = target.surface_source(name) else {
                return;
            };
            let (pixel_width, pixel_height) = (f64::from(shown.width), f64::from(shown.height));
            let fitted = Affine::scale_non_uniform(width / pixel_width, height / pixel_height);
            let placed = surface * at * fitted;
            let (source, laid) = if on_whole_pixels(placed) {
                let corner = (-f64::from(shown.left), -f64::from(shown.top));
                (shown.texture, Affine::translate(corner))
            } else {
                (shown.own, Affine::IDENTITY)
            };
            target.set_transform(placed);
            target.set_fill_rule(Fill::NonZero);
            target.set_paint_transform(laid);
            target.set_paint(PaintType::Image(image_brush(source, peniko::Extend::Pad, ImageQuality::Medium, *opacity)));
            target.fill_rect(&Rect::new(0.0, 0.0, pixel_width, pixel_height));
        }
        Op::Instances(instances) => {
            let instances = &instances.at(at);
            for place in instances.places() {
                marks_at(instances, &place, surface, repainted, target);
            }
        }
        Op::Push(_) | Op::Pop => {}
    }
}

/// Draws the glyphs of `run` at the places `shown` gives, under `placed`.
fn glyphs(run: &GlyphRun, shown: Range<usize>, placed: Affine, repainted: Repainted, target: &mut impl Target) {
    if shown.is_empty() {
        return;
    }
    let Some((paint, laid)) = paint_type(
        if run.stroke.is_some() { repainted.stroke } else { repainted.fill },
        repainted.tint,
        &run.paint,
        target,
    ) else {
        return;
    };
    target.set_paint_transform(run.paint_transform.as_deref().map_or(laid, |placing| *placing * laid));
    target.set_transform(placed);
    target.set_fill_rule(Fill::NonZero);
    target.set_paint(paint);
    if let Some(stroke) = &run.stroke {
        let mut stroke = stroke.clone();
        // workaround: where the glyph renderers make a scale part of the
        // glyphs' size they enlarge a stroke's width by it and leave its
        // dashes as they were.
        if !stroke.dash_pattern.is_empty()
            && let Some(scale) = enlarged(placed * run.glyph_transform.as_deref().copied().unwrap_or(Affine::IDENTITY))
        {
            stroke.dash_offset *= scale;
            stroke.dash_pattern.iter_mut().for_each(|length| *length *= scale);
        }
        target.set_stroke(stroke);
    }
    target.glyphs(run, shown);
}

/// Draws `image`, or the part of it inside `source`, with the top left
/// corner of what it shows on the origin of `placed`, a unit of it a pixel.
fn image(
    image: &crate::Image,
    source: Option<Rect>,
    quality: ImageQuality,
    placed: Affine,
    opacity: f32,
    target: &mut impl Target,
) {
    let Some((shown, corner)) = image.shown(source) else {
        return;
    };
    // The whole pixels the part touches, and none beside them, are what is
    // sampled, so an edge of the part on an edge between pixels is sharp.
    let touched = shown.expand();
    let part = source.map(|_| {
        let [left, top, right, bottom] = [touched.x0, touched.y0, touched.x1, touched.y1].map(|side| side as u16);
        RectU16::new(left, top, right, bottom)
    });
    let Some(pixels) = target.image_source(image, part) else {
        return;
    };
    target.set_transform(placed * Affine::translate(-corner));
    target.set_fill_rule(Fill::NonZero);
    target.set_paint_transform(Affine::translate(touched.origin().to_vec2()));
    target.set_paint(PaintType::Image(image_brush(pixels, peniko::Extend::Pad, quality, opacity)));
    target.fill_rect(&shown);
}

/// `color` multiplied by `tint`, as the rasteriser takes one.
fn tinted(color: Color, tint: Option<Color>) -> peniko::Color {
    tint.map_or(color, |tint| color.multiplied(tint)).into()
}

/// A paint, or the colour that stands in its place, as the rasteriser takes
/// it, with how its own coordinates are
/// laid in the coordinates of what it paints. `None` for an image the
/// executor cannot hold, and for a surface it was handed no texture for:
/// each executor refuses such a picture before replaying it, so that is
/// never a frame anyone sees.
fn paint_type(
    repainted: Option<Color>,
    tint: Option<Color>,
    paint: &Paint,
    target: &mut impl Target,
) -> Option<(PaintType, Affine)> {
    if let Some(color) = repainted {
        return Some((PaintType::Solid(tinted(color, tint)), Affine::IDENTITY));
    }
    Some(match paint {
        Paint::Solid(color) => (PaintType::Solid(tinted(*color, tint)), Affine::IDENTITY),
        Paint::Gradient(gradient) => {
            let mut gradient = gradient.clone();
            if let Some(tint) = tint {
                for stop in gradient.stops.iter_mut() {
                    let by = [tint.r, tint.g, tint.b, tint.a];
                    let color = stop.color.to_alpha_color::<peniko::color::Srgb>();
                    let product = std::array::from_fn(|index| color.components[index] * by[index]);
                    stop.color = peniko::color::DynamicColor::from_alpha_color(
                        peniko::color::AlphaColor::<peniko::color::Srgb>::new(product),
                    );
                }
            }
            (PaintType::Gradient(gradient), Affine::IDENTITY)
        }
        Paint::Image { image, extend, quality } => (
            PaintType::Image(image_brush(target.image_source(image, None)?, *extend, *quality, 1.0)),
            Affine::IDENTITY,
        ),
        Paint::Surface { name, width, height } => {
            // The texture's pixels are stretched to the size the paint
            // states, whatever fineness it was made at.
            let shown = target.surface_source(name)?;
            let laid = Affine::scale_non_uniform(width / f64::from(shown.width), height / f64::from(shown.height));
            (PaintType::Image(image_brush(shown.own, peniko::Extend::Pad, ImageQuality::Medium, 1.0)), laid)
        }
    })
}

pub(crate) fn image_brush(
    source: ImageSource,
    extend: peniko::Extend,
    quality: ImageQuality,
    alpha: f32,
) -> peniko::ImageBrush<ImageSource> {
    peniko::ImageBrush {
        image: source,
        sampler: peniko::ImageSampler {
            x_extend: extend,
            y_extend: extend,
            quality,
            alpha,
        },
    }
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
            fn set_tint(&mut self, tint: Option<vello_common::paint::Tint>) {
                self.context.set_tint(tint);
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
            fn marks_clips_within(&self) -> Option<kurbo::Rect> {
                <$images as $crate::replay::ImageSources>::MARKS_CLIPS.then(|| {
                    kurbo::Rect::new(0.0, 0.0, f64::from(self.context.width()), f64::from(self.context.height()))
                })
            }
            fn image_source(
                &mut self,
                image: &$crate::Image,
                part: Option<vello_common::geometry::RectU16>,
            ) -> Option<vello_common::paint::ImageSource> {
                $crate::replay::ImageSources::source(self.images, image, part)
            }
            fn surface_source(&mut self, name: &str) -> Option<$crate::replay::SurfaceSource> {
                $crate::replay::ImageSources::surface(self.images, name)
            }
            fn glyph_images(
                &mut self,
                run: &$crate::GlyphRun,
                transform: kurbo::Affine,
            ) -> Vec<$crate::replay::GlyphImage> {
                $crate::replay::ImageSources::glyph_images(self.images, run, transform)
            }
            fn glyphs(&mut self, run: &$crate::GlyphRun, shown: std::ops::Range<usize>) {
                let glyphs = run.glyphs[shown].iter().map(|glyph| $crate::replay::RendererGlyph {
                    id: glyph.id,
                    x: glyph.x,
                    y: glyph.y,
                });
                // Every glyph is drawn from its outline, and none kept as
                // pixels, so what is set here holds for this run alone.
                self.context.set_aliasing_threshold((!run.antialias).then_some($crate::replay::HALF_COVERED));
                let mut builder = self
                    .context
                    .glyph_run(self.resources, &run.font)
                    .font_size(run.size)
                    .hint(false)
                    .normalized_coords(&run.coords);
                if run.embolden != 0.0 {
                    builder = builder.font_embolden(run.expansion());
                }
                if let Some(transform) = &run.glyph_transform {
                    builder = builder.glyph_transform(**transform);
                }
                let drawn = match run.stroke {
                    Some(_) => builder.stroke_glyphs(glyphs),
                    None => builder.fill_glyphs(glyphs),
                };
                self.context.set_aliasing_threshold(None);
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
