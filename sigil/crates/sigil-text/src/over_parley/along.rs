//! A layout's lines run along a curve.

use sigil_picture::kurbo::{Affine, BezPath, ParamCurve, ParamCurveArclen, ParamCurveDeriv, PathSeg, Vec2};

use crate::over_parley::{Layout, Placed};

/// How closely a length along a curve is measured.
const ACCURACY: f64 = 1e-3;

/// A path's first contour measured by distance along it.
struct Contour {
    segments: Vec<(PathSeg, f64)>,
    length: f64,
    closed: bool,
}

impl Contour {
    fn of(path: &BezPath) -> Self {
        let mut segments = Vec::new();
        let mut length = 0.0;
        let mut first = None;
        let mut last = None;
        for segment in path.segments() {
            if last.is_some_and(|end| end != segment.start()) {
                break;
            }
            first.get_or_insert(segment.start());
            last = Some(segment.end());
            let run = segment.arclen(ACCURACY);
            if run > 0.0 {
                segments.push((segment, run));
                length += run;
            }
        }
        Self {
            segments,
            length,
            closed: first.is_some() && first == last,
        }
    }

    /// The point `distance` along the contour and the direction the
    /// contour heads in there. A closed contour goes round again; an open
    /// one has nothing beyond its ends.
    fn at(&self, mut distance: f64) -> Option<(Vec2, f64)> {
        if self.length <= 0.0 {
            return None;
        }
        if self.closed {
            distance = distance.rem_euclid(self.length);
        } else if !(0.0..=self.length).contains(&distance) {
            return None;
        }
        let mut left = distance;
        for (index, (segment, run)) in self.segments.iter().enumerate() {
            if left <= *run || index + 1 == self.segments.len() {
                let parameter = segment.inv_arclen(left.min(*run), ACCURACY);
                let point = segment.eval(parameter).to_vec2();
                let heading = match segment {
                    PathSeg::Line(line) => line.p1 - line.p0,
                    PathSeg::Quad(quad) => quad.deriv().eval(parameter).to_vec2(),
                    PathSeg::Cubic(cubic) => cubic.deriv().eval(parameter).to_vec2(),
                };
                return Some((point, heading.atan2()));
            }
            left -= run;
        }
        None
    }
}

impl Layout {
    /// Where every glyph goes when the layout's lines run along the first
    /// contour of `path`, the first line's baseline on the curve itself,
    /// starting `start` along it. Later lines run beside the curve, each
    /// as far from it as its baseline is below the first.
    ///
    /// Each glyph is turned to the curve where its middle lies. A glyph
    /// whose middle falls past the end of an open contour is left out; a
    /// closed contour is gone round again.
    pub fn along(&self, path: &BezPath, start: f64) -> Vec<Placed> {
        let contour = Contour::of(path);
        let first = self.lines.first().map_or(0.0, |line| f64::from(line.baseline));
        let mut placed = Vec::new();
        for (run_index, run) in self.runs.iter().enumerate() {
            for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
                let half = f64::from(run.advances[index]) / 2.0;
                let Some((point, angle)) = contour.at(start + f64::from(glyph.x) + half) else {
                    continue;
                };
                let below = f64::from(glyph.y) - first;
                placed.push(Placed {
                    run: run_index,
                    index,
                    transform: Affine::translate(point)
                        * Affine::rotate(angle)
                        * Affine::translate((-half, below)),
                    paint: None,
                });
            }
        }
        placed
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Line, Shape};

    use super::*;
    use crate::over_parley::{Fonts, Paragraph, Style};

    fn layout(text: &str) -> Layout {
        let mut fonts = Fonts::new();
        let names = fonts
            .register(include_bytes!("../../../../assets/fonts/Sans.ttf").to_vec())
            .unwrap();
        fonts.set_default(&names[0]).unwrap();
        Paragraph::new(
            text,
            Style {
                size: 10.0,
                ..Style::default()
            },
        )
        .layout(&mut fonts)
    }

    #[test]
    fn along_a_straight_line_glyphs_sit_where_the_layout_had_them() {
        let layout = layout("abc");
        let level = Line::new((100.0, 50.0), (200.0, 50.0)).to_path(0.1);
        let placed = layout.along(&level, 0.0);
        let origins: Vec<(f64, f64)> = placed
            .iter()
            .map(|place| {
                let origin = place.transform.translation();
                (origin.x.round(), origin.y.round())
            })
            .collect();
        assert_eq!(origins, [(100.0, 50.0), (106.0, 50.0), (112.0, 50.0)]);
    }

    #[test]
    fn a_glyph_is_turned_to_the_curve_and_one_past_the_end_is_left_out() {
        let layout = layout("abc");
        let down = Line::new((0.0, 0.0), (0.0, 13.0)).to_path(0.1);
        let placed = layout.along(&down, 0.0);
        // The third glyph's middle is fifteen along a line thirteen long.
        assert_eq!(placed.len(), 2);
        let [a, b, c, d, _, _] = placed[0].transform.as_coeffs();
        assert!((a.abs() + d.abs()) < 1e-9 && (b - 1.0).abs() < 1e-9 && (c + 1.0).abs() < 1e-9);
    }

    #[test]
    fn a_closed_contour_is_gone_round_again() {
        let layout = layout("abc");
        let ring = Circle::new((0.0, 0.0), 2.0).to_path(1e-4);
        assert_eq!(layout.along(&ring, 0.0).len(), 3);
    }
}
