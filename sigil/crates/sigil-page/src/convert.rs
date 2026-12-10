//! The interface's values as `kurbo`, `peniko` and picture values.
//!
//! Every enumeration crosses as one of the interface's named numbers and is
//! read here by an explicit `match` on those names. A number this side does
//! not know is a failure, named with the field it came in, and is never
//! guessed at.

use sigil_core::{Color, Error, Result};
use sigil_page_interface::{
    self as interface, alpha_space, cap, color_space, compose, extend, fill_rule, filter_kind,
    gradient_kind, hue_direction, join, missing, mix, verb,
};
use sigil_picture::kurbo::{self, Affine, BezPath, Point};
use sigil_picture::peniko::color::{ColorSpaceTag, DynamicColor, Flags, HueDirection, Missing};
use sigil_picture::peniko::{
    self, BlendMode, ColorStop, ColorStops, Compose, Extend, Fill, GradientKind,
    InterpolationAlphaSpace, LinearGradientPosition, Mix, RadialGradientPosition,
    SweepGradientPosition,
};
use sigil_picture::Filter;

pub(crate) fn unknown(what: &str, number: impl std::fmt::Display) -> Error {
    Error::new(format!(
        "the page engine sent {number} as {what}, a number this side of the interface does not know"
    ))
}

pub(crate) fn transform(coefficients: interface::Transform) -> Affine {
    Affine::new(coefficients)
}

pub(crate) fn color(color: interface::Color) -> Color {
    Color::rgba(color.red, color.green, color.blue, color.alpha)
}

/// An outline from its verbs and the numbers they take.
pub(crate) fn path(verbs: &[u8], numbers: &[f64]) -> Result<BezPath> {
    let mut path = BezPath::new();
    let mut numbers = numbers.iter().copied();
    let mut point = || -> Result<Point> {
        match (numbers.next(), numbers.next()) {
            (Some(x), Some(y)) => Ok(Point::new(x, y)),
            _ => Err(Error::new("the page engine sent a path with fewer numbers than its verbs take")),
        }
    };
    for &element in verbs {
        if element != verb::MOVE && path.elements().is_empty() {
            return Err(Error::new("the page engine sent a path that does not begin with a move"));
        }
        match element {
            verb::MOVE => path.move_to(point()?),
            verb::LINE => path.line_to(point()?),
            verb::QUADRATIC => {
                let control = point()?;
                path.quad_to(control, point()?);
            }
            verb::CUBIC => {
                let first = point()?;
                let second = point()?;
                path.curve_to(first, second, point()?);
            }
            verb::CLOSE => path.close_path(),
            other => return Err(unknown("a path verb", other)),
        }
    }
    if numbers.next().is_some() {
        return Err(Error::new("the page engine sent a path with more numbers than its verbs take"));
    }
    Ok(path)
}

pub(crate) fn fill(rule: u32) -> Result<Fill> {
    match rule {
        fill_rule::NON_ZERO => Ok(Fill::NonZero),
        fill_rule::EVEN_ODD => Ok(Fill::EvenOdd),
        other => Err(unknown("a fill rule", other)),
    }
}

/// A pen from the interface's stroke and its dash lengths.
pub(crate) fn stroke(stroke: &interface::Stroke, dashes: &[f64]) -> Result<kurbo::Stroke> {
    Ok(kurbo::Stroke {
        width: stroke.width,
        join: match stroke.join {
            join::BEVEL => kurbo::Join::Bevel,
            join::MITER => kurbo::Join::Miter,
            join::ROUND => kurbo::Join::Round,
            other => return Err(unknown("a stroke join", other)),
        },
        miter_limit: stroke.miter_limit,
        start_cap: line_cap(stroke.start_cap)?,
        end_cap: line_cap(stroke.end_cap)?,
        dash_pattern: dashes.iter().copied().collect(),
        dash_offset: stroke.dash_offset,
    })
}

fn line_cap(number: u32) -> Result<kurbo::Cap> {
    match number {
        cap::BUTT => Ok(kurbo::Cap::Butt),
        cap::SQUARE => Ok(kurbo::Cap::Square),
        cap::ROUND => Ok(kurbo::Cap::Round),
        other => Err(unknown("a stroke cap", other)),
    }
}

pub(crate) fn extension(number: u32) -> Result<Extend> {
    match number {
        extend::PAD => Ok(Extend::Pad),
        extend::REPEAT => Ok(Extend::Repeat),
        extend::REFLECT => Ok(Extend::Reflect),
        other => Err(unknown("an extend mode", other)),
    }
}

fn space(number: u32) -> Result<ColorSpaceTag> {
    Ok(match number {
        color_space::SRGB => ColorSpaceTag::Srgb,
        color_space::LINEAR_SRGB => ColorSpaceTag::LinearSrgb,
        color_space::LAB => ColorSpaceTag::Lab,
        color_space::LCH => ColorSpaceTag::Lch,
        color_space::HSL => ColorSpaceTag::Hsl,
        color_space::HWB => ColorSpaceTag::Hwb,
        color_space::OKLAB => ColorSpaceTag::Oklab,
        color_space::OKLCH => ColorSpaceTag::Oklch,
        color_space::DISPLAY_P3 => ColorSpaceTag::DisplayP3,
        color_space::A98_RGB => ColorSpaceTag::A98Rgb,
        color_space::PROPHOTO_RGB => ColorSpaceTag::ProphotoRgb,
        color_space::REC2020 => ColorSpaceTag::Rec2020,
        color_space::ACES2065_1 => ColorSpaceTag::Aces2065_1,
        color_space::ACES_CG => ColorSpaceTag::AcesCg,
        color_space::XYZ_D50 => ColorSpaceTag::XyzD50,
        color_space::XYZ_D65 => ColorSpaceTag::XyzD65,
        other => return Err(unknown("a colour space", other)),
    })
}

/// The components a stop marks missing.
fn absent(bits: u8) -> Result<Missing> {
    let mut absent = Missing::default();
    for (index, bit) in [missing::FIRST, missing::SECOND, missing::THIRD, missing::ALPHA]
        .into_iter()
        .enumerate()
    {
        if bits & bit != 0 {
            absent.insert(index);
        }
    }
    let known = missing::FIRST | missing::SECOND | missing::THIRD | missing::ALPHA;
    if bits & !known != 0 {
        return Err(unknown("the missing components of a gradient stop", bits));
    }
    Ok(absent)
}

/// A gradient from the interface's description and its stops.
pub(crate) fn gradient(gradient: &interface::Gradient, stops: &[interface::Stop]) -> Result<peniko::Gradient> {
    let [a, b, c, d, e, f] = gradient.values;
    let kind = match gradient.kind {
        gradient_kind::LINEAR => GradientKind::Linear(LinearGradientPosition::new((a, b), (c, d))),
        gradient_kind::RADIAL => GradientKind::Radial(RadialGradientPosition {
            start_center: Point::new(a, b),
            start_radius: c as f32,
            end_center: Point::new(d, e),
            end_radius: f as f32,
        }),
        gradient_kind::SWEEP => GradientKind::Sweep(SweepGradientPosition {
            center: Point::new(a, b),
            start_angle: c as f32,
            end_angle: d as f32,
        }),
        other => return Err(unknown("a gradient kind", other)),
    };
    let mut converted = ColorStops::new();
    for stop in stops {
        converted.0.push(ColorStop {
            offset: stop.offset,
            color: DynamicColor {
                cs: space(stop.color_space)?,
                flags: Flags::from_missing(absent(stop.missing)?),
                components: stop.components,
            },
        });
    }
    Ok(peniko::Gradient {
        kind,
        extend: extension(gradient.extend)?,
        interpolation_cs: space(gradient.color_space)?,
        hue_direction: match gradient.hue_direction {
            hue_direction::SHORTER => HueDirection::Shorter,
            hue_direction::LONGER => HueDirection::Longer,
            hue_direction::INCREASING => HueDirection::Increasing,
            hue_direction::DECREASING => HueDirection::Decreasing,
            other => return Err(unknown("a hue direction", other)),
        },
        interpolation_alpha_space: match gradient.alpha_space {
            alpha_space::PREMULTIPLIED => InterpolationAlphaSpace::Premultiplied,
            alpha_space::UNPREMULTIPLIED => InterpolationAlphaSpace::Unpremultiplied,
            other => return Err(unknown("an interpolation alpha space", other)),
        },
        stops: converted,
    })
}

/// How a layer blends, from its mix and compose numbers.
pub(crate) fn blend(mixing: u32, composing: u32) -> Result<BlendMode> {
    let mix = match mixing {
        mix::NORMAL => Mix::Normal,
        mix::MULTIPLY => Mix::Multiply,
        mix::SCREEN => Mix::Screen,
        mix::OVERLAY => Mix::Overlay,
        mix::DARKEN => Mix::Darken,
        mix::LIGHTEN => Mix::Lighten,
        mix::COLOR_DODGE => Mix::ColorDodge,
        mix::COLOR_BURN => Mix::ColorBurn,
        mix::HARD_LIGHT => Mix::HardLight,
        mix::SOFT_LIGHT => Mix::SoftLight,
        mix::DIFFERENCE => Mix::Difference,
        mix::EXCLUSION => Mix::Exclusion,
        mix::HUE => Mix::Hue,
        mix::SATURATION => Mix::Saturation,
        mix::COLOR => Mix::Color,
        mix::LUMINOSITY => Mix::Luminosity,
        other => return Err(unknown("a mix mode", other)),
    };
    let compose = match composing {
        compose::CLEAR => Compose::Clear,
        compose::COPY => Compose::Copy,
        compose::DESTINATION => Compose::Dest,
        compose::SOURCE_OVER => Compose::SrcOver,
        compose::DESTINATION_OVER => Compose::DestOver,
        compose::SOURCE_IN => Compose::SrcIn,
        compose::DESTINATION_IN => Compose::DestIn,
        compose::SOURCE_OUT => Compose::SrcOut,
        compose::DESTINATION_OUT => Compose::DestOut,
        compose::SOURCE_ATOP => Compose::SrcAtop,
        compose::DESTINATION_ATOP => Compose::DestAtop,
        compose::XOR => Compose::Xor,
        compose::PLUS => Compose::Plus,
        compose::PLUS_LIGHTER => Compose::PlusLighter,
        other => return Err(unknown("a compose mode", other)),
    };
    Ok(BlendMode { mix, compose })
}

/// The filter a layer applies, if any.
pub(crate) fn filter(filter: &interface::Filter) -> Result<Option<Filter>> {
    match filter.kind {
        filter_kind::NONE => Ok(None),
        filter_kind::BLUR => Ok(Some(Filter::Blur { sigma: filter.sigma })),
        filter_kind::DROP_SHADOW => Ok(Some(Filter::DropShadow {
            dx: filter.dx,
            dy: filter.dy,
            sigma: filter.sigma,
            color: color(filter.color),
        })),
        other => Err(unknown("a filter kind", other)),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_number_the_interface_does_not_name_is_refused_and_a_named_one_is_read() {
        assert_eq!(fill(fill_rule::EVEN_ODD).unwrap(), Fill::EvenOdd);
        assert_eq!(
            fill(7).unwrap_err().message(),
            "the page engine sent 7 as a fill rule, a number this side of the interface does not know"
        );
        assert_eq!(blend(mix::SCREEN, compose::SOURCE_OVER).unwrap(), BlendMode::new(Mix::Screen, Compose::SrcOver));
        assert!(blend(mix::NORMAL, 99).is_err());
        assert_eq!(space(color_space::ACES2065_1).unwrap(), ColorSpaceTag::Aces2065_1);
        assert!(absent(1 << 4).is_err());

        let square = path(
            &[verb::MOVE, verb::LINE, verb::QUADRATIC, verb::CLOSE],
            &[0.0, 0.0, 4.0, 0.0, 4.0, 4.0, 0.0, 4.0],
        )
        .unwrap();
        assert_eq!(square.elements().len(), 4);
        assert!(path(&[verb::LINE], &[1.0]).is_err());
        assert!(path(&[verb::CLOSE], &[1.0, 2.0]).is_err());
        assert!(path(&[9], &[]).is_err());
    }
}
