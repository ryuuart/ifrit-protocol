//! The sink an engine paints into: each function reads what the engine lent
//! for the call into picture values and hands them to the [`Recorder`].
//!
//! No function here unwinds into the engine. Each body runs under
//! `catch_unwind`; the first failure, a panic or a value this side cannot
//! read, is kept, the calls after it are ignored, and it is returned once
//! the engine's paint has returned.

use std::ffi::c_void;
use std::panic::{AssertUnwindSafe, catch_unwind};

use sigil_core::{Error, Result};
use sigil_page_interface::{
    BlurredRectangle, Bytes, GlyphRun, Layer, Paint, Path, Sink, Stroke, Transform, paint_kind,
};
use sigil_picture::kurbo::{self, BezPath, Rect};
use sigil_picture::{self as picture, Glyph, Op};

use crate::convert;
use crate::crossing;
use crate::images::Lent;
use crate::recorder::Recorder;

/// A recorder and the first failure met while the engine painted into it.
struct Painting<'r, 'a> {
    recorder: &'r mut Recorder<'a>,
    failure: Option<Error>,
}

/// Hands `paint` a sink that records into `recorder`, and returns the first
/// failure the sink met, or else what `paint` returned.
pub(crate) fn paint_into(recorder: &mut Recorder<'_>, paint: impl FnOnce(&Sink) -> Result<()>) -> Result<()> {
    let mut painting = Painting {
        recorder,
        failure: None,
    };
    let sink = Sink {
        context: (&raw mut painting).cast::<c_void>(),
        reset,
        fill,
        stroke,
        glyphs,
        blurred_rectangle,
        push_layer,
        pop_layer,
        canvas,
        report,
    };
    let painted = paint(&sink);
    match painting.failure {
        Some(failure) => Err(failure),
        None => painted,
    }
}

/// Runs one sink call's body on the recorder, keeping its failure.
fn guard(context: *mut c_void, work: impl FnOnce(&mut Recorder<'_>) -> Result<()>) {
    // SAFETY: the sink rule that its functions are called only during the
    // paint the sink was handed to, on that paint's thread: the context is
    // the `Painting` `paint_into` made, alive and otherwise untouched until
    // that paint returns.
    let painting = unsafe { &mut *context.cast::<Painting<'_, '_>>() };
    if painting.failure.is_some() {
        return;
    }
    let recorder = &mut *painting.recorder;
    let outcome = catch_unwind(AssertUnwindSafe(|| work(recorder)));
    if let Err(error) = outcome.unwrap_or_else(|panic| Err(crossing::from_panic(&*panic))) {
        painting.failure = Some(error);
    }
}

/// An outline lent for the call now running.
///
/// # Safety
///
/// `path` came in the sink call now running.
unsafe fn read_path(path: &Path) -> Result<BezPath> {
    // SAFETY: the path rule: both arrays are never null, hold the lengths
    // given, and are borrowed for the call.
    let (verbs, numbers) = unsafe {
        (
            crossing::slice(path.verbs, path.verbs_length),
            crossing::slice(path.points, path.points_length),
        )
    };
    convert::path(verbs, numbers)
}

/// An outline whose null means none.
///
/// # Safety
///
/// `path` came in the sink call now running.
unsafe fn read_optional_path(path: *const Path) -> Result<Option<BezPath>> {
    if path.is_null() {
        return Ok(None);
    }
    // SAFETY: a non-null standalone pointer in a sink call points at a
    // value borrowed for the call.
    unsafe { read_path(&*path) }.map(Some)
}

/// A pen lent for the call now running.
///
/// # Safety
///
/// `stroke` came in the sink call now running.
unsafe fn read_stroke(stroke: &Stroke) -> Result<kurbo::Stroke> {
    // SAFETY: the stroke rule: `dashes` is never null and borrowed for the
    // call.
    let dashes = unsafe { crossing::slice(stroke.dashes, stroke.dashes_length) };
    convert::stroke(stroke, dashes)
}

/// What a shape is painted with; `None` when it is an image a picture
/// cannot hold.
///
/// # Safety
///
/// `paint` came in the sink call now running.
unsafe fn read_paint(recorder: &mut Recorder<'_>, paint: &Paint) -> Result<Option<picture::Paint>> {
    match paint.kind {
        paint_kind::SOLID => Ok(Some(picture::Paint::Solid(convert::color(paint.color)))),
        paint_kind::GRADIENT => {
            // SAFETY: the paint rule: a gradient paint's gradient is never
            // null, and it and its stops are borrowed for the call.
            let (gradient, stops) = unsafe {
                let gradient = &*paint.gradient;
                (gradient, crossing::slice(gradient.stops, gradient.stops_length))
            };
            Ok(Some(picture::Paint::Gradient(convert::gradient(gradient, stops)?)))
        }
        paint_kind::IMAGE => {
            let extend = convert::extension(paint.extend)?;
            // SAFETY: the paint rule: an image paint's image is never null,
            // and it and its pixels are borrowed for the call.
            let (image, pixels) = unsafe {
                let image = &*paint.image;
                (image, crossing::bytes(image.pixels))
            };
            let lent = Lent {
                identity: image.identity,
                width: image.width,
                height: image.height,
                format: image.format,
                alpha: image.alpha,
                pixels,
            };
            Ok(recorder.image(lent)?.map(|image| picture::Paint::Image {
                image,
                extend,
                quality: picture::ImageQuality::Medium,
            }))
        }
        other => Err(convert::unknown("a paint kind", other)),
    }
}

unsafe extern "C" fn reset(context: *mut c_void) {
    guard(context, |recorder| {
        recorder.reset();
        Ok(())
    });
}

unsafe extern "C" fn fill(
    context: *mut c_void,
    shape: *const Path,
    rule: u32,
    paint: *const Paint,
    paint_transform: *const Transform,
    transform: *const Transform,
) {
    guard(context, |recorder| {
        // SAFETY: the sink rule: every pointer argument is non-null and
        // borrowed for the call.
        let (shape, paint, paint_transform, transform) =
            unsafe { (read_path(&*shape)?, read_paint(recorder, &*paint)?, *paint_transform, *transform) };
        let Some(paint) = paint else {
            return Ok(());
        };
        recorder.record(Op::Fill {
            shape,
            rule: convert::fill(rule)?,
            paint,
            paint_transform: convert::transform(paint_transform),
            transform: convert::transform(transform),
        });
        Ok(())
    });
}

unsafe extern "C" fn stroke(
    context: *mut c_void,
    shape: *const Path,
    stroke: *const Stroke,
    paint: *const Paint,
    paint_transform: *const Transform,
    transform: *const Transform,
) {
    guard(context, |recorder| {
        // SAFETY: the sink rule: every pointer argument is non-null and
        // borrowed for the call.
        let (shape, stroke, paint, paint_transform, transform) = unsafe {
            (
                read_path(&*shape)?,
                read_stroke(&*stroke)?,
                read_paint(recorder, &*paint)?,
                *paint_transform,
                *transform,
            )
        };
        let Some(paint) = paint else {
            return Ok(());
        };
        recorder.record(Op::Stroke {
            shape,
            stroke,
            paint,
            paint_transform: convert::transform(paint_transform),
            transform: convert::transform(transform),
        });
        Ok(())
    });
}

unsafe extern "C" fn glyphs(context: *mut c_void, run: *const GlyphRun) {
    guard(context, |recorder| {
        // SAFETY: the sink rule for `run`, and the glyph run's own: its
        // font file, coordinates and glyphs are never null and every pointer
        // in it is borrowed for the call.
        let (run, file, coordinates, glyphs) = unsafe {
            let run = &*run;
            (
                run,
                crossing::bytes(run.font.file),
                crossing::slice(run.coordinates, run.coordinates_length),
                crossing::slice(run.glyphs, run.glyphs_length),
            )
        };
        // SAFETY: as above; the paint is part of the run.
        let Some(paint) = (unsafe { read_paint(recorder, &run.paint)? }) else {
            return Ok(());
        };
        let stroke = if run.stroke.is_null() {
            None
        } else {
            // SAFETY: a non-null stroke in a run is borrowed for the call.
            Some(unsafe { read_stroke(&*run.stroke)? })
        };
        let font = recorder.font(run.font.identity, file, run.font.index);
        recorder.record(Op::Glyphs(picture::GlyphRun {
            font,
            size: run.size,
            coords: coordinates.to_vec(),
            glyphs: glyphs
                .iter()
                .map(|glyph| Glyph {
                    id: glyph.id,
                    x: glyph.x,
                    y: glyph.y,
                })
                .collect(),
            paint,
            paint_transform: None,
            transform: convert::transform(run.transform),
            glyph_transform: run.has_glyph_transform.then(|| convert::transform(run.glyph_transform).into()),
            embolden: 0.0,
            stroke,
            antialias: true,
        }));
        Ok(())
    });
}

unsafe extern "C" fn blurred_rectangle(context: *mut c_void, rectangle: *const BlurredRectangle) {
    guard(context, |recorder| {
        // SAFETY: the sink rule for `rectangle`; its `within` is null or
        // borrowed for the call.
        let (rectangle, within) = unsafe {
            let rectangle = &*rectangle;
            (rectangle, read_optional_path(rectangle.within)?)
        };
        let [x0, y0, x1, y1] = rectangle.rectangle;
        recorder.record(Op::BlurredRect {
            rect: Rect::new(x0, y0, x1, y1),
            radius: rectangle.radius,
            sigma: rectangle.sigma,
            color: convert::color(rectangle.color),
            within,
            inverted: rectangle.inverted,
            transform: convert::transform(rectangle.transform),
        });
        Ok(())
    });
}

unsafe extern "C" fn push_layer(context: *mut c_void, layer: *const Layer) {
    guard(context, |recorder| {
        // SAFETY: the sink rule for `layer`; its clip is null or borrowed
        // for the call.
        let (layer, clip) = unsafe {
            let layer = &*layer;
            (layer, read_optional_path(layer.clip)?)
        };
        recorder.push_layer(picture::Layer {
            clip,
            transform: convert::transform(layer.transform),
            blend: convert::blend(layer.mix, layer.compose)?,
            opacity: layer.opacity,
            filter: convert::filter(&layer.filter)?,
            ..picture::Layer::default()
        });
        Ok(())
    });
}

unsafe extern "C" fn pop_layer(context: *mut c_void) {
    guard(context, |recorder| {
        recorder.pop_layer();
        Ok(())
    });
}

unsafe extern "C" fn canvas(context: *mut c_void, node: u64, transform: *const Transform) {
    guard(context, |recorder| {
        // SAFETY: the sink rule: `transform` is non-null and borrowed for
        // the call.
        let transform = unsafe { *transform };
        recorder.canvas(node, convert::transform(transform));
        Ok(())
    });
}

unsafe extern "C" fn report(context: *mut c_void, message: Bytes) {
    guard(context, |recorder| {
        // SAFETY: the rule for a pointer paired with a length: never null,
        // borrowed for the call.
        let message = unsafe { crossing::bytes(message) };
        let message = std::str::from_utf8(message)
            .map_err(|_| Error::new("the page engine reported something in text that is not UTF-8"))?;
        recorder.report(message);
        Ok(())
    });
}
