//! Kurbo and peniko values turned into the interface's values.
//!
//! Every enumeration is converted with an explicit `match` to the
//! interface's named numbers; no discriminant is cast. A value that holds
//! pointers is built together with the memory they point into, so it stays
//! valid for as long as the value is borrowed.

use kurbo::{Affine, Cap, Join, PathEl, Shape};
use peniko::color::{ColorSpaceTag, DynamicColor, HueDirection, Missing};
use peniko::{
    BlendMode, Compose, Extend, Fill, GradientKind, ImageAlphaType, ImageBrushRef, ImageFormat,
    InterpolationAlphaSpace, Mix,
};
use sigil_page_interface::{
    Color, Gradient, Image, Paint, Path, Stop, Stroke, Transform, alpha_space, cap, color_space,
    compose, extend, fill_rule, gradient_kind, hue_direction, image_alpha, image_format, join,
    missing, mix, paint_kind, verb,
};

/// The flattening tolerance a clip or a painted shape is turned into a path
/// with, in CSS pixels.
const TOLERANCE: f64 = 0.01;

pub(crate) fn transform(affine: Affine) -> Transform {
    affine.as_coeffs()
}

pub(crate) fn color(color: peniko::Color) -> Color {
    // `peniko::Color` is sRGB by its type, so its components are already
    // the interface's.
    let [red, green, blue, alpha] = color.components;
    Color {
        red,
        green,
        blue,
        alpha,
    }
}

pub(crate) fn fill_rule(rule: Fill) -> u32 {
    match rule {
        Fill::NonZero => fill_rule::NON_ZERO,
        Fill::EvenOdd => fill_rule::EVEN_ODD,
    }
}

/// The interface's mix and compose numbers for a blend mode.
pub(crate) fn blend(mode: BlendMode) -> (u32, u32) {
    let mix = match mode.mix {
        Mix::Normal => mix::NORMAL,
        Mix::Multiply => mix::MULTIPLY,
        Mix::Screen => mix::SCREEN,
        Mix::Overlay => mix::OVERLAY,
        Mix::Darken => mix::DARKEN,
        Mix::Lighten => mix::LIGHTEN,
        Mix::ColorDodge => mix::COLOR_DODGE,
        Mix::ColorBurn => mix::COLOR_BURN,
        Mix::HardLight => mix::HARD_LIGHT,
        Mix::SoftLight => mix::SOFT_LIGHT,
        Mix::Difference => mix::DIFFERENCE,
        Mix::Exclusion => mix::EXCLUSION,
        Mix::Hue => mix::HUE,
        Mix::Saturation => mix::SATURATION,
        Mix::Color => mix::COLOR,
        Mix::Luminosity => mix::LUMINOSITY,
    };
    let compose = match mode.compose {
        Compose::Clear => compose::CLEAR,
        Compose::Copy => compose::COPY,
        Compose::Dest => compose::DESTINATION,
        Compose::SrcOver => compose::SOURCE_OVER,
        Compose::DestOver => compose::DESTINATION_OVER,
        Compose::SrcIn => compose::SOURCE_IN,
        Compose::DestIn => compose::DESTINATION_IN,
        Compose::SrcOut => compose::SOURCE_OUT,
        Compose::DestOut => compose::DESTINATION_OUT,
        Compose::SrcAtop => compose::SOURCE_ATOP,
        Compose::DestAtop => compose::DESTINATION_ATOP,
        Compose::Xor => compose::XOR,
        Compose::Plus => compose::PLUS,
        Compose::PlusLighter => compose::PLUS_LIGHTER,
    };
    (mix, compose)
}

fn extend(mode: Extend) -> u32 {
    match mode {
        Extend::Pad => extend::PAD,
        Extend::Repeat => extend::REPEAT,
        Extend::Reflect => extend::REFLECT,
    }
}

/// An outline's verbs and numbers, owned, from which a `Path` is described.
#[derive(Debug, Default)]
pub(crate) struct Outline {
    verbs: Vec<u8>,
    points: Vec<f64>,
}

impl Outline {
    pub(crate) fn of(shape: &impl Shape) -> Self {
        let mut outline = Self::default();
        for element in shape.path_elements(TOLERANCE) {
            match element {
                PathEl::MoveTo(point) => {
                    outline.verbs.push(verb::MOVE);
                    outline.points.extend([point.x, point.y]);
                }
                PathEl::LineTo(point) => {
                    outline.verbs.push(verb::LINE);
                    outline.points.extend([point.x, point.y]);
                }
                PathEl::QuadTo(control, point) => {
                    outline.verbs.push(verb::QUADRATIC);
                    outline
                        .points
                        .extend([control.x, control.y, point.x, point.y]);
                }
                PathEl::CurveTo(first, second, point) => {
                    outline.verbs.push(verb::CUBIC);
                    outline
                        .points
                        .extend([first.x, first.y, second.x, second.y, point.x, point.y]);
                }
                PathEl::ClosePath => outline.verbs.push(verb::CLOSE),
            }
        }
        outline
    }

    pub(crate) fn path(&self) -> Path {
        Path::new(&self.verbs, &self.points)
    }
}

/// A stroke's pen, owned, from which a `Stroke` is described.
#[derive(Debug)]
pub(crate) struct Pen {
    stroke: Stroke,
    dashes: Vec<f64>,
}

impl Pen {
    pub(crate) fn of(stroke: &kurbo::Stroke) -> Self {
        let dashes: Vec<f64> = stroke.dash_pattern.iter().copied().collect();
        Self {
            stroke: Stroke {
                width: stroke.width,
                join: match stroke.join {
                    Join::Bevel => join::BEVEL,
                    Join::Miter => join::MITER,
                    Join::Round => join::ROUND,
                },
                miter_limit: stroke.miter_limit,
                start_cap: pen_cap(stroke.start_cap),
                end_cap: pen_cap(stroke.end_cap),
                dashes: dashes.as_ptr(),
                dashes_length: dashes.len(),
                dash_offset: stroke.dash_offset,
            },
            dashes,
        }
    }

    pub(crate) fn stroke(&self) -> &Stroke {
        debug_assert_eq!(self.stroke.dashes, self.dashes.as_ptr());
        &self.stroke
    }
}

fn pen_cap(end: Cap) -> u32 {
    match end {
        Cap::Butt => cap::BUTT,
        Cap::Square => cap::SQUARE,
        Cap::Round => cap::ROUND,
    }
}

/// What a shape is painted with, owned, from which a `Paint` is described.
///
/// The gradient's stops and the image's pixels sit behind pointers the
/// `Paint` carries: the stops on the heap, where moving the brush does not
/// move them, and the pixels in the engine's own image, borrowed for `'a`.
#[derive(Debug)]
pub(crate) enum Brush<'a> {
    Solid(Color),
    Gradient {
        gradient: Box<Gradient>,
        stops: Vec<Stop>,
    },
    Image {
        image: Box<Image>,
        extend: u32,
        pixels: std::marker::PhantomData<&'a [u8]>,
    },
}

impl Brush<'_> {
    pub(crate) fn paint(&self) -> Paint {
        let none = Paint {
            kind: paint_kind::SOLID,
            color: Color {
                red: 0.0,
                green: 0.0,
                blue: 0.0,
                alpha: 0.0,
            },
            gradient: std::ptr::null(),
            image: std::ptr::null(),
            extend: extend::PAD,
        };
        match self {
            Self::Solid(color) => Paint {
                color: *color,
                ..none
            },
            Self::Gradient { gradient, stops } => {
                debug_assert_eq!(gradient.stops, stops.as_ptr());
                Paint {
                    kind: paint_kind::GRADIENT,
                    gradient: &raw const **gradient,
                    ..none
                }
            }
            Self::Image { image, extend, .. } => Paint {
                kind: paint_kind::IMAGE,
                image: &raw const **image,
                extend: *extend,
                ..none
            },
        }
    }
}

/// The brush for a solid colour, its alpha multiplied by `alpha`.
pub(crate) fn solid(paint: peniko::Color, alpha: f32) -> Brush<'static> {
    let mut converted = color(paint);
    converted.alpha *= alpha;
    Brush::Solid(converted)
}

/// The brush for a gradient, or the reason it cannot be described.
pub(crate) fn gradient(source: &peniko::Gradient) -> Result<Brush<'static>, &'static str> {
    let color_space = space(source.interpolation_cs).ok_or(
        "a gradient interpolated in a colour space the page engine cannot name is not drawn",
    )?;
    let stops: Vec<Stop> = source
        .stops
        .iter()
        .map(|stop| self::stop(stop.offset, stop.color))
        .collect();
    let values = match source.kind {
        GradientKind::Linear(line) => {
            [line.start.x, line.start.y, line.end.x, line.end.y, 0.0, 0.0]
        }
        GradientKind::Radial(circles) => [
            circles.start_center.x,
            circles.start_center.y,
            f64::from(circles.start_radius),
            circles.end_center.x,
            circles.end_center.y,
            f64::from(circles.end_radius),
        ],
        GradientKind::Sweep(sweep) => [
            sweep.center.x,
            sweep.center.y,
            f64::from(sweep.start_angle),
            f64::from(sweep.end_angle),
            0.0,
            0.0,
        ],
    };
    let kind = match source.kind {
        GradientKind::Linear(_) => gradient_kind::LINEAR,
        GradientKind::Radial(_) => gradient_kind::RADIAL,
        GradientKind::Sweep(_) => gradient_kind::SWEEP,
    };
    let gradient = Box::new(Gradient {
        kind,
        values,
        extend: extend(source.extend),
        color_space,
        hue_direction: match source.hue_direction {
            HueDirection::Shorter => hue_direction::SHORTER,
            HueDirection::Longer => hue_direction::LONGER,
            HueDirection::Increasing => hue_direction::INCREASING,
            HueDirection::Decreasing => hue_direction::DECREASING,
            // A direction this engine cannot name interpolates the way CSS
            // does when none is written.
            _ => hue_direction::SHORTER,
        },
        alpha_space: match source.interpolation_alpha_space {
            InterpolationAlphaSpace::Premultiplied => alpha_space::PREMULTIPLIED,
            InterpolationAlphaSpace::Unpremultiplied => alpha_space::UNPREMULTIPLIED,
        },
        stops: stops.as_ptr(),
        stops_length: stops.len(),
    });
    Ok(Brush::Gradient { gradient, stops })
}

fn stop(offset: f32, color: DynamicColor) -> Stop {
    // A stop written in a space this engine cannot name crosses converted
    // to sRGB, which every taker reads.
    let (color_space, color) = match space(color.cs) {
        Some(named) => (named, color),
        None => (color_space::SRGB, color.convert(ColorSpaceTag::Srgb)),
    };
    let absent = color.flags.missing();
    Stop {
        offset,
        color_space,
        missing: bits(absent),
        components: color.components,
    }
}

fn bits(absent: Missing) -> u8 {
    let mut bits = 0;
    if absent.contains(0) {
        bits |= missing::FIRST;
    }
    if absent.contains(1) {
        bits |= missing::SECOND;
    }
    if absent.contains(2) {
        bits |= missing::THIRD;
    }
    if absent.contains(3) {
        bits |= missing::ALPHA;
    }
    bits
}

fn space(tag: ColorSpaceTag) -> Option<u32> {
    Some(match tag {
        ColorSpaceTag::Srgb => color_space::SRGB,
        ColorSpaceTag::LinearSrgb => color_space::LINEAR_SRGB,
        ColorSpaceTag::Lab => color_space::LAB,
        ColorSpaceTag::Lch => color_space::LCH,
        ColorSpaceTag::Hsl => color_space::HSL,
        ColorSpaceTag::Hwb => color_space::HWB,
        ColorSpaceTag::Oklab => color_space::OKLAB,
        ColorSpaceTag::Oklch => color_space::OKLCH,
        ColorSpaceTag::DisplayP3 => color_space::DISPLAY_P3,
        ColorSpaceTag::A98Rgb => color_space::A98_RGB,
        ColorSpaceTag::ProphotoRgb => color_space::PROPHOTO_RGB,
        ColorSpaceTag::Rec2020 => color_space::REC2020,
        ColorSpaceTag::Aces2065_1 => color_space::ACES2065_1,
        ColorSpaceTag::AcesCg => color_space::ACES_CG,
        ColorSpaceTag::XyzD50 => color_space::XYZ_D50,
        ColorSpaceTag::XyzD65 => color_space::XYZ_D65,
        _ => return None,
    })
}

/// The brush for an image, its pixels as the engine holds them, or the
/// reason it cannot be described.
///
/// The image continues past its edges as its horizontal extend says, along
/// both axes; its sampling quality and its sampler's alpha are not carried.
pub(crate) fn image<'a>(brush: &ImageBrushRef<'a>) -> Result<Option<Brush<'a>>, &'static str> {
    let data = brush.image;
    let format = match data.format {
        ImageFormat::Rgba8 => image_format::RGBA8,
        ImageFormat::Bgra8 => image_format::BGRA8,
        _ => return Err("an image in a pixel format a picture cannot hold is not drawn"),
    };
    let alpha = match data.alpha_type {
        ImageAlphaType::Alpha => image_alpha::STRAIGHT,
        ImageAlphaType::AlphaPremultiplied => image_alpha::PREMULTIPLIED,
    };
    let pixels = data.data.data();
    let expected = (data.width as usize)
        .checked_mul(data.height as usize)
        .and_then(|count| count.checked_mul(4));
    if data.width == 0 || data.height == 0 || expected != Some(pixels.len()) {
        // Pixels that do not fill the image's size are no image a taker
        // can hold, and are dropped without a word.
        return Ok(None);
    }
    Ok(Some(Brush::Image {
        image: Box::new(Image {
            identity: data.data.id(),
            width: data.width,
            height: data.height,
            format,
            alpha,
            pixels: sigil_page_interface::Bytes::from_slice(pixels),
        }),
        extend: extend(brush.sampler.x_extend),
        pixels: std::marker::PhantomData,
    }))
}
