//! A picture as text a person can read: one line an operation, numbers
//! rounded, layers indented.

use std::fmt::{self, Write as _};

use kurbo::{Affine, BezPath, PathEl, Rect, Shape};
use peniko::{BlendMode, Extend, Fill, ImageQuality};

use crate::instances::Repainted;
use crate::{Filter, Instances, Op, Paint, Picture};

impl Picture {
    /// The picture as text: one line per operation, numbers rounded to two
    /// decimals, layers indented.
    ///
    /// A transcript says what was drawn without rasterising it, so a test
    /// can assert on it on any machine, and two transcripts differ on the
    /// line that changed.
    pub fn transcript(&self) -> String {
        let mut text = String::new();
        let mut depth = 0usize;
        for (op, at) in self.read() {
            if matches!(op, Op::Pop) {
                depth = depth.saturating_sub(1);
            }
            line(&mut text, op, at, depth);
            if matches!(op, Op::Push(_)) {
                depth += 1;
            }
        }
        text
    }
}

/// The line of one operation drawn under `at`, and under a mark drawn at many places the lines of
/// the mark.
fn line(text: &mut String, op: &Op, at: Affine, depth: usize) {
    let _ = writeln!(text, "{:indent$}{}", "", Transcribed(op, at), indent = depth * 2);
    if let Op::Instances(instances) = op {
        for mark in instances.marks() {
            line(text, mark, mark.transform(), depth + 1);
        }
    }
}

/// An operation, and the transform it is drawn under in place of the one it
/// carries.
struct Transcribed<'a>(&'a Op, Affine);

impl fmt::Display for Transcribed<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let Self(op, transform) = self;
        match op {
            Op::Fill {
                shape,
                rule,
                paint,
                ..
            } => {
                write!(f, "fill {} {}", Path(shape), Painted(paint))?;
                if *rule == Fill::EvenOdd {
                    f.write_str(" even-odd")?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Stroke {
                shape,
                stroke,
                paint,
                ..
            } => write!(
                f,
                "stroke {} {} width {}{}",
                Path(shape),
                Painted(paint),
                Number(stroke.width),
                Placed(transform)
            ),
            Op::Glyphs(run) => {
                let first = run.glyphs.first().map_or((0.0, 0.0), |glyph| (glyph.x, glyph.y));
                write!(
                    f,
                    "glyphs {} size {} from ({}, {}) {}",
                    run.glyphs.len(),
                    Number(f64::from(run.size)),
                    Number(f64::from(first.0)),
                    Number(f64::from(first.1)),
                    Painted(&run.paint)
                )?;
                // Where a variable face stands on its axes, each from -1 to 1, unless it is the drawing it starts from.
                if run.coords.iter().any(|coord| *coord != 0) {
                    f.write_str(" coords")?;
                    for coord in &run.coords {
                        write!(f, " {}", Number(f64::from(*coord) / 16384.0))?;
                    }
                }
                if run.embolden != 0.0 {
                    write!(f, " emboldened {}", Number(f64::from(run.embolden)))?;
                }
                if run.stroke.is_some() {
                    f.write_str(" stroked")?;
                }
                if !run.antialias {
                    f.write_str(" not antialiased")?;
                }
                write!(f, "{}", Placed(transform))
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
                write!(
                    f,
                    "blurred rect ({}, {}, {}, {}) radius {} blur {} {}",
                    Number(rect.x0),
                    Number(rect.y0),
                    Number(rect.x1),
                    Number(rect.y1),
                    Number(*radius),
                    Number(*sigma),
                    color.to_hex()
                )?;
                if *inverted {
                    f.write_str(" inverted")?;
                }
                if let Some(within) = within {
                    write!(f, " within {}", Path(within))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Image {
                image,
                source,
                quality,
                opacity,
                transform: _,
            } => {
                write!(f, "image {}x{}", image.width(), image.height())?;
                if let Some(source) = source {
                    let [left, top, right, bottom] = [source.x0, source.y0, source.x1, source.y1].map(Number);
                    write!(f, " from ({left}, {top}, {right}, {bottom})")?;
                }
                f.write_str(sampled(*quality))?;
                if *opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(*opacity)))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Surface {
                name,
                width,
                height,
                opacity,
                transform: _,
            } => {
                write!(f, "surface {name} {} by {}", Number(*width), Number(*height))?;
                if *opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(*opacity)))?;
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Instances(instances) => {
                let instances = &instances.at(*transform);
                write!(f, "instances {}", instances.len())?;
                if let Some(reach) = instances.reach() {
                    let [left, top, right, bottom] = [reach.x0, reach.y0, reach.x1, reach.y1].map(Number);
                    write!(f, " in ({left}, {top}, {right}, {bottom})")?;
                }
                if instances.repaints() {
                    f.write_str(" each in its colour")?;
                }
                if instances.fades() {
                    f.write_str(" each at its opacity")?;
                }
                if instances.has_even_strokes() {
                    f.write_str(" in even strokes")?;
                }
                if let Some(blend) = instances.blend() {
                    write!(f, " blend {:?}/{:?}", blend.mix, blend.compose)?;
                }
                write!(f, " {:08x}", checksum(instances))
            }
            Op::Push(layer) => {
                f.write_str("layer")?;
                if let Some(clip) = &layer.clip {
                    write!(f, " clip {}", Path(clip))?;
                    if layer.clip_rule == Fill::EvenOdd {
                        f.write_str(" even-odd")?;
                    }
                }
                if layer.opacity != 1.0 {
                    write!(f, " opacity {}", Number(f64::from(layer.opacity)))?;
                }
                if layer.blend != BlendMode::default() {
                    write!(f, " blend {:?}/{:?}", layer.blend.mix, layer.blend.compose)?;
                }
                match layer.filter {
                    Some(Filter::Blur { sigma }) => write!(f, " blur {}", Number(f64::from(sigma)))?,
                    Some(Filter::DropShadow {
                        dx,
                        dy,
                        sigma,
                        color,
                    }) => write!(
                        f,
                        " shadow ({}, {}) blur {} {}",
                        Number(f64::from(dx)),
                        Number(f64::from(dy)),
                        Number(f64::from(sigma)),
                        color.to_hex()
                    )?,
                    None => {}
                }
                write!(f, "{}", Placed(transform))
            }
            Op::Pop => f.write_str("end"),
        }
    }
}

/// A number that is another when a place, a colour or an opacity is, each
/// told to as many decimals as a transcript writes.
fn checksum(instances: &Instances) -> u32 {
    let mut text = String::new();
    let mut sum = 0x811c_9dc5_u32;
    for place in instances.places() {
        text.clear();
        for coefficient in place.placed.as_coeffs() {
            let _ = write!(text, "{} ", Number(coefficient));
        }
        let Repainted { fill, stroke, opacity, tint } = place.repainted;
        for color in [fill, stroke, tint] {
            text.push_str(&color.map_or_else(String::new, |color| color.to_hex()));
            text.push(' ');
        }
        if let Some(opacity) = opacity {
            let _ = write!(text, "{}", Number(f64::from(opacity)));
        }
        for byte in text.bytes() {
            sum = (sum ^ u32::from(byte)).wrapping_mul(0x0100_0193);
        }
    }
    sum
}

/// A number to two decimals with trailing zeros dropped, and never `-0`.
struct Number(f64);

impl fmt::Display for Number {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let rounded = (self.0 * 100.0).round() / 100.0;
        let rounded = if rounded == 0.0 { 0.0 } else { rounded };
        let text = format!("{rounded:.2}");
        f.write_str(text.trim_end_matches('0').trim_end_matches('.'))
    }
}

/// A path as the simplest thing it is: a rectangle by its corners, anything
/// else by its bounds and how many segments it has.
struct Path<'a>(&'a BezPath);

impl fmt::Display for Path<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let bounds = self.0.bounding_box();
        let extent = |f: &mut fmt::Formatter<'_>, bounds: Rect| {
            write!(
                f,
                "({}, {}, {}, {})",
                Number(bounds.x0),
                Number(bounds.y0),
                Number(bounds.x1),
                Number(bounds.y1)
            )
        };
        if is_axis_aligned_rect(self.0, bounds) {
            f.write_str("rect ")?;
            extent(f, bounds)
        } else {
            write!(f, "path of {} in ", self.0.elements().len())?;
            extent(f, bounds)
        }
    }
}

fn is_axis_aligned_rect(path: &BezPath, bounds: Rect) -> bool {
    let elements = path.elements();
    let corners_only = elements.iter().all(|element| match element {
        PathEl::MoveTo(point) | PathEl::LineTo(point) => {
            (point.x == bounds.x0 || point.x == bounds.x1)
                && (point.y == bounds.y0 || point.y == bounds.y1)
        }
        PathEl::ClosePath => true,
        _ => false,
    });
    corners_only
        && elements
            .iter()
            .filter(|element| matches!(element, PathEl::MoveTo(_) | PathEl::LineTo(_)))
            .count()
            >= 4
        && elements.iter().filter(|element| matches!(element, PathEl::MoveTo(_))).count() == 1
}

/// What a paint does past its edge, said only where that is not to carry
/// its edge on.
fn extended(extend: Extend) -> &'static str {
    match extend {
        Extend::Pad => "",
        Extend::Repeat => " repeat",
        Extend::Reflect => " reflect",
    }
}

/// How an image is sampled, said only where it is by its nearest pixel.
fn sampled(quality: ImageQuality) -> &'static str {
    if quality == ImageQuality::Low { " pixelated" } else { "" }
}

struct Painted<'a>(&'a Paint);

impl fmt::Display for Painted<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.0 {
            Paint::Solid(color) => f.write_str(&color.to_hex()),
            Paint::Gradient(gradient) => {
                write!(f, "gradient of {}{}", gradient.stops.len(), extended(gradient.extend))
            }
            Paint::Image { image, extend, quality } => write!(
                f,
                "image {}x{}{}{}",
                image.width(),
                image.height(),
                extended(*extend),
                sampled(*quality)
            ),
            Paint::Surface { name, width, height } => write!(f, "surface {name} {width} by {height}"),
        }
    }
}

/// The transform, said only when it is not the identity: a translation as
/// `at (x, y)`, anything else as its six coefficients.
struct Placed<'a>(&'a Affine);

impl fmt::Display for Placed<'_> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let [a, b, c, d, e, g] = self.0.as_coeffs();
        if [a, b, c, d] == [1.0, 0.0, 0.0, 1.0] {
            if e == 0.0 && g == 0.0 {
                Ok(())
            } else {
                write!(f, " at ({}, {})", Number(e), Number(g))
            }
        } else {
            write!(
                f,
                " under [{} {} {} {} {} {}]",
                Number(a),
                Number(b),
                Number(c),
                Number(d),
                Number(e),
                Number(g)
            )
        }
    }
}

#[cfg(test)]
mod tests {
    use kurbo::Stroke;
    use sigil_core::Color;

    use super::*;
    use crate::Layer;

    fn ink() -> Color {
        Color::parse("#f5d66e").unwrap()
    }

    #[test]
    fn a_run_says_where_a_variable_face_stands_on_its_axes() {
        let font = crate::test_fonts::fonts().remove(0).1;
        let said = |coords: &[i16]| {
            let mut picture = Picture::new();
            picture.glyphs(crate::GlyphRun {
                coords: coords.to_vec(),
                ..crate::test_fonts::run(&font, 20.0, Affine::IDENTITY, None)
            });
            picture.transcript()
        };
        assert_eq!(said(&[0, 0]), said(&[]));
        assert_eq!(said(&[8192, -16384]), said(&[]).replace("#8bd0bd", "#8bd0bd coords 0.5 -1"));
    }

    #[test]
    fn a_transcript_says_what_was_drawn_one_line_an_operation() {
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 640.0, 360.0), Color::BLACK, Affine::IDENTITY);
        picture.push(Layer {
            clip: Some(Rect::new(10.0, 10.0, 110.0, 60.0).to_path(0.1)),
            opacity: 0.5,
            filter: Some(Filter::Blur { sigma: 4.0 }),
            ..Layer::default()
        });
        picture.stroke(
            &kurbo::Line::new((0.0, 0.0), (84.0, 0.0)),
            &Stroke::new(2.0),
            ink(),
            Affine::translate((320.0, 180.0)),
        );
        picture.pop();

        assert_eq!(
            picture.transcript(),
            "fill rect (0, 0, 640, 360) #000000\n\
             layer clip rect (10, 10, 110, 60) opacity 0.5 blur 4\n\
             \x20 stroke path of 2 in (0, 0, 84, 0) #f5d66e width 2 at (320, 180)\n\
             end\n"
        );
    }
}
