//! How a decoration is drawn from one end to the other: whole, double, in
//! dots or dashes, or as a wave, and how much room across the line that
//! takes.

use sigil_picture::kurbo::{Affine, BezPath, Cap, Circle, CubicBez, ParamCurve, PathEl, Point, Rect, Shape, Stroke};
use sigil_picture::{Paint, Picture};

use super::Decoration;

/// What a line under, over or through a text looks like. The names are those
/// of the CSS `text-decoration-style` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextDecorationStyle {
    /// One bar.
    #[default]
    Solid,
    /// Two bars, each as thick as one would be, half that apart and never
    /// less than one unit.
    Double,
    /// Round dots, as wide as the line is thick and as far apart.
    Dotted,
    /// Dashes, which start and end the line.
    Dashed,
    /// A wave whose stroke is as thick as the line.
    Wavy,
}

/// How long one wave is, and how far the points its curves are drawn to stand
/// off its middle, for a line one unit thick.
const WAVE: (f64, f64) = (4.5, 3.25);
/// How far such a curve comes of the way to those points.
const CREST: f64 = 0.288_675_134_594_812_9;

impl TextDecorationStyle {
    /// How much room a line this thick takes across the text.
    pub(super) fn across(self, thickness: f64) -> f64 {
        match self {
            Self::Solid | Self::Dotted | Self::Dashed => thickness,
            Self::Double => 2.0 * thickness + between(thickness),
            Self::Wavy => thickness * (1.0 + 2.0 * WAVE.1 * CREST),
        }
    }
}

/// The room between the two bars of a double line.
fn between(thickness: f64) -> f64 {
    (thickness / 2.0).max(1.0)
}

/// Where the marks of a broken line stand along a `length`: as near `gap`
/// apart as has the first and the last end with it.
fn marks(length: f64, mark: f64, gap: f64) -> Vec<f64> {
    let gaps = ((length - mark) / (mark + gap)).round();
    if gaps < 1.0 {
        return vec![0.0];
    }
    let pitch = (length - mark) / gaps;
    (0..=gaps as usize).map(|index| pitch * index as f64).collect()
}

impl Decoration {
    /// Records the line into `picture`: what of it lies along its bars.
    /// `vertical` says it runs down a column.
    pub(crate) fn draw(&self, picture: &mut Picture, paint: &Paint, vertical: bool, transform: Affine) {
        let turned = |along: f64, across: f64| if vertical { Point::new(across, along) } else { Point::new(along, across) };
        let rect = |along: (f64, f64), across: (f64, f64)| Rect::from_points(turned(along.0, across.0), turned(along.1, across.1));
        let ends = |rect: Rect| if vertical { ((rect.y0, rect.y1), (rect.x0, rect.x1)) } else { ((rect.x0, rect.x1), (rect.y0, rect.y1)) };
        let thickness = f64::from(self.thickness);
        let (along, across) = ends(self.rect);
        let length = along.1 - along.0;
        let bars = self.bars.iter().map(|bar| ends(*bar).0);
        match self.style {
            TextDecorationStyle::Solid => {
                for bar in &self.bars {
                    picture.fill(bar, paint.clone(), transform);
                }
            }
            TextDecorationStyle::Double => {
                for bar in bars {
                    picture.fill(&rect(bar, (across.0, across.0 + thickness)), paint.clone(), transform);
                    picture.fill(&rect(bar, (across.1 - thickness, across.1)), paint.clone(), transform);
                }
            }
            TextDecorationStyle::Dotted => {
                let bars: Vec<(f64, f64)> = bars.collect();
                let middle = (across.0 + across.1) / 2.0;
                let mut dots = BezPath::new();
                for start in marks(length, thickness, thickness).into_iter().map(|start| along.0 + start) {
                    // A dot is drawn whole or not at all.
                    if bars.iter().any(|bar| bar.0 <= start + 0.01 && start + thickness <= bar.1 + 0.01) {
                        let dot = Circle::new(turned(start + thickness / 2.0, middle), thickness / 2.0);
                        dots.extend(dot.path_elements(0.01));
                    }
                }
                if !dots.is_empty() {
                    picture.fill(&dots, paint.clone(), transform);
                }
            }
            TextDecorationStyle::Dashed => {
                // A thin line's dashes are longer for their thickness, or
                // they would read as dots.
                let (dash, gap) = if thickness >= 3.0 { (2.0, 1.0) } else { (3.0, 2.0) };
                let starts = marks(length, dash * thickness, gap * thickness);
                let mut dashes = BezPath::new();
                for bar in bars {
                    for start in starts.iter().map(|start| along.0 + start) {
                        let end = if starts.len() == 1 { along.1 } else { start + dash * thickness };
                        let (from, to) = (start.max(bar.0), end.min(bar.1));
                        // What the ink of a letter leaves of one may be too
                        // little to be a dash.
                        if to - from >= thickness.min(end - start) {
                            dashes.extend(rect((from, to), across).path_elements(0.01));
                        }
                    }
                }
                if !dashes.is_empty() {
                    picture.fill(&dashes, paint.clone(), transform);
                }
            }
            TextDecorationStyle::Wavy => {
                let middle = (across.0 + across.1) / 2.0;
                let mut waves = BezPath::new();
                for bar in bars {
                    for (index, curve) in wave(bar.0 - along.0, bar.1 - along.0, thickness).into_iter().enumerate() {
                        let at = |point: Point| turned(along.0 + point.x, middle + point.y);
                        if index == 0 {
                            waves.move_to(at(curve.p0));
                        }
                        waves.push(PathEl::CurveTo(at(curve.p1), at(curve.p2), at(curve.p3)));
                    }
                }
                if !waves.is_empty() {
                    picture.stroke(&waves, &Stroke::new(thickness).with_caps(Cap::Butt), paint.clone(), transform);
                }
            }
        }
    }
}

/// The wave of a line this thick between two places along it, about its
/// middle. It is the same wave wherever a letter breaks it.
fn wave(from: f64, to: f64, thickness: f64) -> Vec<CubicBez> {
    let (length, reach) = (WAVE.0 * thickness, WAVE.1 * thickness);
    let mut curves = Vec::new();
    let mut index = (from / length).floor();
    while index * length < to {
        let start = index * length;
        let middle = start + length / 2.0;
        let whole = CubicBez::new((start, 0.0), (middle, reach), (middle, -reach), (start + length, 0.0));
        // Along a wave the curve only goes on, so one place on it is as far.
        let at = |along: f64| {
            let share = ((along - start) / length).clamp(0.0, 1.0);
            let (mut low, mut high) = (0.0_f64, 1.0_f64);
            for _ in 0..32 {
                let half = (low + high) / 2.0;
                if 1.5 * half * (1.0 - half) + half.powi(3) < share { low = half } else { high = half }
            }
            if share <= 0.0 { 0.0 } else if share >= 1.0 { 1.0 } else { high }
        };
        let (first, last) = (at(from), at(to));
        if last > first {
            curves.push(whole.subsegment(first..last));
        }
        index += 1.0;
    }
    curves
}

#[cfg(test)]
mod tests {
    use std::borrow::Cow;

    use sigil_core::Color;
    use sigil_picture::{Op, cpu, subpaths};

    use super::*;
    use crate::DecorationLine;

    fn near(a: f64, b: f64) -> bool {
        (a - b).abs() < 0.01
    }

    /// A line from 10 to `end`, whose top is at 20.
    fn line(style: TextDecorationStyle, thickness: f32, end: f64) -> Decoration {
        let rect = Rect::new(10.0, 20.0, end, 20.0 + style.across(f64::from(thickness)));
        Decoration {
            line: 0,
            kind: DecorationLine::Underline,
            rect,
            bars: vec![rect],
            style,
            thickness,
            color: Color::BLACK,
            own_color: false,
            colored_by: None,
        }
    }

    fn drawn(line: &Decoration, vertical: bool) -> Picture {
        let mut picture = Picture::new();
        line.draw(&mut picture, &Paint::Solid(Color::BLACK), vertical, Affine::IDENTITY);
        picture
    }

    #[test]
    fn the_marks_of_a_broken_line_start_and_end_with_it() {
        assert_eq!(marks(10.0, 2.0, 2.0), [0.0, 4.0, 8.0]);
        let fitted = marks(11.0, 2.0, 2.0);
        assert_eq!(fitted.len(), 3);
        assert!(near(fitted[2] + 2.0, 11.0));
        assert_eq!(marks(1.0, 2.0, 2.0), [0.0]);
    }

    #[test]
    fn each_style_paints_its_line_and_stays_in_its_band() {
        use TextDecorationStyle::{Dashed, Dotted, Double, Solid, Wavy};
        // The share of the band that is inked, over a width of forty.
        for (style, inked) in [(Solid, 1.0), (Double, 0.8), (Dotted, 0.785 / 2.0), (Dashed, 0.8), (Wavy, 0.45)] {
            let one = line(style, 4.0, 50.0);
            let image = cpu::render(&drawn(&one, false), 60.0, 60.0, &cpu::Options::default()).expect("the picture is drawn");
            let mut ink = 0.0;
            for y in 0..60 {
                for x in 0..60 {
                    let alpha = f64::from(image.pixel(x, y)[3]) / 255.0;
                    ink += alpha;
                    let (x, y) = (f64::from(x), f64::from(y));
                    let within = x + 1.0 > one.rect.x0 && x < one.rect.x1 && y + 1.0 > one.rect.y0 && y < one.rect.y1;
                    // A wave is cut across its own direction, a little past the end.
                    assert!(alpha == 0.0 || within || style == Wavy, "{style:?} inks {x}, {y}");
                }
            }
            let share = ink / one.rect.area();
            assert!((share - inked).abs() < 0.08, "{style:?} {share}");
        }
    }

    #[test]
    fn a_wave_is_cut_where_it_is_broken_and_goes_on_as_it_was() {
        let whole = wave(0.0, 45.0, 2.0);
        assert_eq!(whole.len(), 5);
        assert!(whole.windows(2).all(|two| near(two[0].p3.x, two[1].p0.x)));
        let part = wave(10.0, 20.0, 2.0);
        assert!(near(part[0].p0.x, 10.0));
        assert!(near(part[part.len() - 1].p3.x, 20.0));
        // The same height at the same place.
        let on_whole = whole[1].subsegment(0.0..1.0);
        let place = (0..=1000)
            .map(|step| on_whole.eval(f64::from(step) / 1000.0))
            .min_by(|a, b| (a.x - 10.0).abs().total_cmp(&(b.x - 10.0).abs()));
        assert!(place.is_some_and(|place| (place.y - part[0].p0.y).abs() < 0.05));
        // Its crests are where the band's edges are, less half the stroke.
        let height = whole.iter().map(|curve| curve.bounding_box().y1).fold(0.0, f64::max);
        assert!(near(2.0 * height + 2.0, TextDecorationStyle::Wavy.across(2.0)));
    }

    #[test]
    fn a_dot_a_letter_reaches_into_is_left_out_whole() {
        let starts = |line: &Decoration, vertical| -> Vec<f64> {
            let picture = drawn(line, vertical);
            let [Op::Fill { shape, .. }] = &picture.ops().map(Cow::into_owned).collect::<Vec<_>>()[..] else {
                panic!("one fill and not {}", picture.transcript());
            };
            let bounds = subpaths(shape).into_iter().map(|dot| dot.bounding_box());
            bounds.map(|dot| if vertical { dot.y0 } else { dot.x0 }.round()).collect()
        };
        let mut one = line(TextDecorationStyle::Dotted, 2.0, 28.0);
        assert_eq!(starts(&one, false), [10.0, 14.0, 18.0, 22.0, 26.0]);
        one.bars = vec![Rect::new(10.0, 20.0, 15.0, 22.0), Rect::new(19.0, 20.0, 28.0, 22.0)];
        assert_eq!(starts(&one, false), [10.0, 22.0, 26.0]);
        // Down a column the dots run down it.
        one.rect = Rect::new(20.0, 10.0, 22.0, 28.0);
        one.bars = vec![one.rect];
        assert_eq!(starts(&one, true), [10.0, 14.0, 18.0, 22.0, 26.0]);
    }
}
