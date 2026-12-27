//! A layout's lines run along a curve.

use std::f64::consts::PI;

use sigil_picture::kurbo::{Affine, BezPath, ParamCurve, PathSeg, Vec2};
use sigil_picture::{heading, segment_length, segment_parameter};

use crate::{Layout, Placed};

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
            let run = segment_length(segment, ACCURACY);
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
                let parameter = segment_parameter(*segment, left.min(*run), ACCURACY);
                let point = segment.eval(parameter).to_vec2();
                return Some((point, heading(*segment, parameter)));
            }
            left -= run;
        }
        None
    }
}

/// A length along a path: units of it, or a share of the whole path.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Distance {
    Units(f64),
    Share(f64),
}

impl Distance {
    fn of(self, length: f64) -> f64 {
        match self {
            Self::Units(units) => units,
            Self::Share(share) => share * length,
        }
    }
}

/// Which part of the text stands at the start stated. The names are those
/// of the SVG `text-anchor` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextAnchor {
    #[default]
    Start,
    Middle,
    End,
}

/// Which side of the path the text stands on, by SVG's names for one who
/// travels it.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Side {
    /// The left, the text running as the path does.
    #[default]
    Left,
    /// The right, the text running the other way from the path's end, which
    /// the start is then measured from.
    Right,
    /// The left, unless most of the text would read upside down there: then
    /// the same part of the path from its right.
    Auto,
}

/// What gives way when text is brought to a length. The names are those of
/// the SVG `lengthAdjust` attribute.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum LengthAdjust {
    /// The room between its clusters.
    #[default]
    Spacing,
    /// That and the glyphs, which are narrowed or widened with it.
    SpacingAndGlyphs,
}

/// How a layout's lines run along a path.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Along {
    /// Where along the path the part of the text `anchor` names stands.
    pub start: Distance,
    pub anchor: TextAnchor,
    pub side: Side,
    /// How far off the path the first line's baseline is, towards the side
    /// its letters rise to.
    pub offset: f64,
    /// The length each line is brought to, and what gives way.
    pub length: Option<(Distance, LengthAdjust)>,
    /// Whether each glyph is turned as the path heads where it stands.
    pub follows: bool,
    /// The angle each glyph is turned by beside that, in radians, about the
    /// middle of its foot.
    pub turned: f64,
}

impl Default for Along {
    fn default() -> Self {
        Self {
            start: Distance::Units(0.0),
            anchor: TextAnchor::Start,
            side: Side::Left,
            offset: 0.0,
            length: None,
            follows: true,
            turned: 0.0,
        }
    }
}

/// One glyph in the run of text: where its middle is from the text's own
/// start and how much it is widened.
struct Set {
    run: usize,
    index: usize,
    middle: f64,
    widened: f64,
}

impl Layout {
    /// Where every glyph goes when the layout's lines run along the first
    /// contour of `path`, the first line's baseline on the curve itself or
    /// beside it, as `along` says. Later lines run beside it, each as far
    /// from it as its baseline is below the first.
    ///
    /// Each glyph is turned to the curve where its middle lies. A glyph
    /// whose middle falls past the end of an open contour is left out; a
    /// closed contour is gone round again. The lines are those of text set
    /// across: a column runs down the page and not along a path.
    pub fn along(&self, path: &BezPath, along: &Along) -> Vec<Placed> {
        let contour = Contour::of(path);
        let (set, extent) = self.brought_to(along.length.map(|(length, adjust)| (length.of(contour.length), adjust)));
        let start = along.start.of(contour.length);
        let first = |anchor: TextAnchor, start: f64| match anchor {
            TextAnchor::Start => start - extent.0,
            TextAnchor::Middle => start - (extent.0 + extent.1) / 2.0,
            TextAnchor::End => start - extent.1,
        };
        let on_the_left = (first(along.anchor, start), false);
        let (from, reversed) = match along.side {
            Side::Left => on_the_left,
            Side::Right => (on_the_left.0, true),
            Side::Auto => {
                // Each glyph has a say, and the text is turned over whole.
                let upright = |set: &Set| {
                    contour.at(on_the_left.0 + set.middle).map_or(0.0, |(_, angle)| {
                        let turn = if along.follows { angle + along.turned } else { along.turned };
                        // A glyph on its side is neither way up.
                        if turn.cos().abs() < 1e-6 { 0.0 } else { turn.cos().signum() }
                    })
                };
                if set.iter().map(upright).sum::<f64>() < 0.0 {
                    // What stood at the start stands there still, read the
                    // other way.
                    let anchor = match along.anchor {
                        TextAnchor::Start => TextAnchor::End,
                        TextAnchor::Middle => TextAnchor::Middle,
                        TextAnchor::End => TextAnchor::Start,
                    };
                    (first(anchor, contour.length - start), true)
                } else {
                    on_the_left
                }
            }
        };
        let first_baseline = self.lines.first().map_or(0.0, |line| f64::from(line.baseline));
        set.iter()
            .filter_map(|set| {
                let distance = from + set.middle;
                let (point, heading) = if reversed {
                    contour.at(contour.length - distance).map(|(point, angle)| (point, angle + PI))?
                } else {
                    contour.at(distance)?
                };
                let run = &self.runs[set.run];
                let glyph = &run.glyphs.glyphs[set.index];
                let baseline = self.lines.get(run.line).map_or(first_baseline, |line| f64::from(line.baseline));
                let off = along.offset - (baseline - first_baseline);
                let turn = if along.follows { heading + along.turned } else { along.turned };
                Some(Placed {
                    run: set.run,
                    index: set.index,
                    transform: Affine::translate(point + off * Vec2::new(heading.sin(), -heading.cos()))
                        * Affine::rotate(turn)
                        * Affine::scale_non_uniform(set.widened, 1.0)
                        * Affine::translate((
                            -f64::from(run.advances[set.index]) / 2.0,
                            f64::from(glyph.y) - baseline,
                        )),
                    paint: None,
                    variations: Vec::new(),
                })
            })
            .collect()
    }

    /// Every glyph where its line has it, or with a `length` where it goes
    /// when each line is brought to that, and how far from and to the lines
    /// then reach.
    fn brought_to(&self, length: Option<(f64, LengthAdjust)>) -> (Vec<Set>, (f64, f64)) {
        // How each line is brought there: the factor on every distance from
        // its left, and the room added between one cluster and the next.
        let clusters: Vec<Vec<(usize, usize)>> =
            if length.is_some() { self.clusters_across() } else { vec![Vec::new(); self.lines.len()] };
        let brought: Vec<(f64, f64)> = self
            .lines
            .iter()
            .zip(&clusters)
            .map(|(line, clusters)| match length {
                Some((length, LengthAdjust::SpacingAndGlyphs)) if line.width > 0.0 => {
                    (length / f64::from(line.width), 0.0)
                }
                Some((length, LengthAdjust::Spacing)) if clusters.len() > 1 => {
                    (1.0, (length - f64::from(line.width)) / (clusters.len() - 1) as f64)
                }
                _ => (1.0, 0.0),
            })
            .collect();
        let mut numbers = self.numbered().clusters.iter();
        let mut set = Vec::new();
        for (run_index, run) in self.runs.iter().enumerate() {
            let left = self.lines.get(run.line).map_or(0.0, |line| f64::from(line.left));
            let (factor, room) = brought.get(run.line).copied().unwrap_or((1.0, 0.0));
            for (index, glyph) in run.glyphs.glyphs.iter().enumerate() {
                let middle = f64::from(glyph.x) + f64::from(run.advances[index]) / 2.0;
                let cluster = numbers.next().copied().unwrap_or_default();
                // How many clusters of its line are before its own.
                let before = if room == 0.0 {
                    0
                } else {
                    let clusters = &clusters[run.line];
                    match clusters.binary_search_by_key(&cluster, |(cluster, _)| *cluster) {
                        Ok(at) => clusters[at].1,
                        Err(_) => clusters.len() - 1,
                    }
                };
                set.push(Set {
                    run: run_index,
                    index,
                    middle: left + (middle - left) * factor + room * before as f64,
                    widened: factor,
                });
            }
        }
        let reach = self.lines.iter().zip(&brought).zip(&clusters).filter(|((line, _), _)| line.width > 0.0).map(
            |((line, (factor, room)), clusters)| {
                let left = f64::from(line.left);
                (left, left + f64::from(line.width) * factor + room * clusters.len().saturating_sub(1) as f64)
            },
        );
        let extent = reach.reduce(|one, other| (one.0.min(other.0), one.1.max(other.1))).unwrap_or((0.0, 0.0));
        (set, extent)
    }

    /// For each line its clusters, each with how many stand to the left of
    /// it there. White space that hangs past the end of a line, which is not
    /// in its width, has none.
    fn clusters_across(&self) -> Vec<Vec<(usize, usize)>> {
        let mut lines: Vec<Vec<(f32, usize)>> = vec![Vec::new(); self.lines.len()];
        for glyph in self.glyphs() {
            let line = &self.lines[glyph.line];
            if glyph.x < line.left + line.width {
                lines[glyph.line].push((glyph.x, glyph.cluster));
            }
        }
        lines
            .into_iter()
            .map(|mut line| {
                line.sort_by(|one, other| one.0.total_cmp(&other.0));
                // A cluster of several glyphs stands where its first does.
                line.dedup_by_key(|(_, cluster)| *cluster);
                let mut order: Vec<(usize, usize)> =
                    line.into_iter().enumerate().map(|(before, (_, cluster))| (cluster, before)).collect();
                order.sort_unstable();
                order
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Circle, Line, Shape};

    use super::*;
    use crate::{Align, Paragraph, Style};

    fn layout(text: &str) -> Layout {
        let mut fonts = crate::testing::fonts();
        Paragraph::new(
            text,
            Style {
                family: crate::testing::SANS.into(),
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
        let placed = layout.along(&level, &Along::default());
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
        let placed = layout.along(&down, &Along::default());
        // The third glyph's middle is fifteen along a line thirteen long.
        assert_eq!(placed.len(), 2);
        let [a, b, c, d, _, _] = placed[0].transform.as_coeffs();
        assert!((a.abs() + d.abs()) < 1e-9 && (b - 1.0).abs() < 1e-9 && (c + 1.0).abs() < 1e-9);
    }

    #[test]
    fn a_curve_that_turns_back_where_rounding_puts_its_end_is_gone_along() {
        let back = BezPath::from_svg("M49 0 Q50.00000000000001 0 50 0 L70 0").unwrap();
        let ends: Vec<f64> = layout("abc").along(&back, &Along::default()).iter().map(|place| place.transform.translation().x.round()).collect();
        assert_eq!(ends, [49.0, 55.0, 61.0]);
    }

    #[test]
    fn a_closed_contour_is_gone_round_again() {
        let layout = layout("abc");
        let ring = Circle::new((0.0, 0.0), 2.0).to_path(1e-4);
        assert_eq!(layout.along(&ring, &Along::default()).len(), 3);
    }

    /// Where each glyph's origin goes along a level line from 0 to 100, to
    /// a tenth of a unit.
    fn origins(text: &str, along: Along) -> Vec<(f64, f64)> {
        let level = Line::new((0.0, 0.0), (100.0, 0.0)).to_path(0.1);
        let tenth = |value: f64| (value * 10.0).round() / 10.0 + 0.0;
        layout(text)
            .along(&level, &along)
            .iter()
            .map(|place| {
                let origin = place.transform.translation();
                (tenth(origin.x), tenth(origin.y))
            })
            .collect()
    }

    #[test]
    fn the_part_named_stands_at_a_share_of_the_path_and_off_it() {
        // Two letters are twelve long.
        let at = |anchor| Along { start: Distance::Share(0.5), anchor, ..Along::default() };
        assert_eq!(origins("ab", at(TextAnchor::Start)), [(50.0, 0.0), (56.0, 0.0)]);
        assert_eq!(origins("ab", at(TextAnchor::Middle)), [(44.0, 0.0), (50.0, 0.0)]);
        assert_eq!(origins("ab", at(TextAnchor::End)), [(38.0, 0.0), (44.0, 0.0)]);
        // Off it is the way the letters rise, and a later line runs below.
        let off = origins("a\nb", Along { offset: 3.0, ..Along::default() });
        assert_eq!(off, [(0.0, -3.0), (0.0, 7.0)]);
    }

    #[test]
    fn the_start_named_is_that_of_the_letters_wherever_the_layout_has_its_lines() {
        let level = Line::new((0.0, 0.0), (100.0, 0.0)).to_path(0.1);
        let set = |align, indent| {
            let style = Style { family: crate::testing::SANS.into(), size: 10.0, ..Style::default() };
            Paragraph { align, text_indent: crate::TextIndent { length: indent, ..Default::default() }, width: Some(60.0), ..Paragraph::new("abc", style) }
                .layout(&mut crate::testing::fonts())
        };
        let whole = Along { length: Some((Distance::Share(1.0), LengthAdjust::Spacing)), ..Along::default() };
        for layout in [set(Align::Start, 0.0), set(Align::Center, 0.0), set(Align::End, 0.0), set(Align::Start, 20.0)] {
            for (along, expected) in [(Along::default(), [0.0, 6.0, 12.0]), (whole, [0.0, 47.0, 94.0])] {
                let placed = layout.along(&level, &along);
                let origins: Vec<f64> = placed.iter().map(|place| place.transform.translation().x.round()).collect();
                assert_eq!(origins, expected);
            }
        }
    }

    #[test]
    fn on_the_right_the_text_runs_from_the_paths_end() {
        let right = Along { side: Side::Right, start: Distance::Units(10.0), ..Along::default() };
        assert_eq!(origins("ab", right), [(90.0, 0.0), (84.0, 0.0)]);
        let offset = Along { offset: 2.0, ..right };
        assert_eq!(origins("ab", offset), [(90.0, 2.0), (84.0, 2.0)]);
    }

    #[test]
    fn text_that_would_read_upside_down_is_turned_over_where_it_stands() {
        let back = Line::new((100.0, 0.0), (0.0, 0.0)).to_path(0.1);
        let auto = Along { side: Side::Auto, start: Distance::Units(10.0), ..Along::default() };
        let placed = layout("ab").along(&back, &auto);
        // It took the path from 90 to 78 and does so still, read from 78.
        let origins: Vec<f64> = placed.iter().map(|place| place.transform.translation().x.round()).collect();
        assert_eq!(origins, [78.0, 84.0]);
        assert!((placed[0].transform.as_coeffs()[0] - 1.0).abs() < 1e-9);
        // Text that reads the right way up is left as it is.
        assert_eq!(self::origins("ab", auto), self::origins("ab", Along { side: Side::Left, ..auto }));
    }

    #[test]
    fn a_line_brought_to_a_length_opens_between_its_letters_or_widens_them() {
        let to = |adjust| Along { length: Some((Distance::Share(1.0), adjust)), ..Along::default() };
        // Eighteen brought to a hundred is forty-one more in each gap.
        assert_eq!(origins("abc", to(LengthAdjust::Spacing)), [(0.0, 0.0), (47.0, 0.0), (94.0, 0.0)]);
        assert_eq!(origins("abc", to(LengthAdjust::SpacingAndGlyphs)), [(0.0, 0.0), (33.3, 0.0), (66.7, 0.0)]);
        let level = Line::new((0.0, 0.0), (100.0, 0.0)).to_path(0.1);
        let widened = layout("abc").along(&level, &to(LengthAdjust::SpacingAndGlyphs))[1].transform.as_coeffs();
        assert!((widened[0] - 100.0 / 18.0).abs() < 1e-5 && widened[3] == 1.0);
        // One letter has no gap to open, and is anchored as it is.
        let ended = Along { anchor: TextAnchor::End, start: Distance::Share(1.0), ..to(LengthAdjust::Spacing) };
        assert_eq!(origins("a", ended), [(94.0, 0.0)]);
        assert_eq!(origins("ab", ended), [(0.0, 0.0), (94.0, 0.0)]);
    }

    #[test]
    fn a_glyph_turned_beside_the_path_is_turned_about_the_middle_of_its_foot() {
        let spoke = Along { turned: -PI / 2.0, start: Distance::Units(10.0), ..Along::default() };
        // The middle of the letter, thirteen along, is where it was.
        assert_eq!(origins("a", spoke), [(13.0, 3.0)]);
        let level = Along { follows: false, ..Along::default() };
        let down = Line::new((0.0, 0.0), (0.0, 50.0)).to_path(0.1);
        let placed = layout("ab").along(&down, &level);
        assert!(placed.iter().all(|place| place.transform.as_coeffs()[..4] == [1.0, 0.0, 0.0, 1.0]));
    }
}
