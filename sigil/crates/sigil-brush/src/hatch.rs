use kurbo::{Affine, BezPath, PathEl, Point};
use sigil_core::{Error, Result};

use crate::between::along;
use crate::chance::draw;

/// The most lines one hatching has.
pub const MOST_LINES: usize = 100_000;

/// How far a curve of the region may stand from the straight pieces it is cut
/// by, and as a share of the size of the region, whichever is less.
const TOLERANCE: (f64, f64) = (0.05, 1e-4);

/// How long a line is that is none, as a share of the size of the region.
const NOTHING: f64 = 1e-9;

/// Lines side by side across a region.
#[derive(Clone, Debug, PartialEq)]
pub struct Hatch {
    /// How far one line is from the next. One number stands them at
    /// multiples of it from the origin, so two regions hatched alike meet;
    /// several stand evenly across the region, from its first edge on, and
    /// there is a line however narrow it is.
    pub spacing: Vec<f64>,
    /// Which way the lines run, in radians.
    pub angle: f64,
    /// How far each end of a line may stand to either side of its place, as
    /// a share of the spacing there, or of the region where several spacings
    /// stand across one that is narrower. Every end is drawn apart, so lines
    /// lean.
    pub jitter: f64,
    pub seed: u64,
    /// Whether the region is read by the even-odd rule and not the nonzero one.
    pub even_odd: bool,
}

impl Default for Hatch {
    fn default() -> Self {
        Self { spacing: vec![8.0], angle: 0.0, jitter: 0.0, seed: 0, even_odd: false }
    }
}

impl Hatch {
    fn check(&self) -> Result<()> {
        if self.spacing.is_empty() || !self.spacing.iter().all(|value| value.is_finite() && *value > 0.0) {
            return Err(Error::new(format!("'spacing' of a hatching is one number more than 0 or several, not {:?}", self.spacing)));
        }
        if !self.angle.is_finite() {
            return Err(Error::new(format!("'angle' of a hatching is a finite angle, not {}", self.angle)));
        }
        if !(self.jitter.is_finite() && self.jitter >= 0.0) {
            return Err(Error::new(format!("'jitter' of a hatching is at least 0, not {}", self.jitter)));
        }
        Ok(())
    }

    /// The lines that may meet a region that stands from `top` to `bottom`
    /// across them, in order: the place of each, its spacing, and the
    /// number its chance is drawn by.
    fn lines(&self, top: f64, bottom: f64) -> Result<Vec<(f64, f64, u64)>> {
        let mut lines = Vec::new();
        let mut put = |place, spacing, number: i64| {
            lines.push((place, spacing, number as u64));
            if lines.len() > MOST_LINES {
                return Err(Error::new(format!("a hatching is at most {MOST_LINES} lines, and this one has more: widen its 'spacing'")));
            }
            Ok(())
        };
        if let [spacing] = self.spacing[..] {
            // Lines beyond the region lean into it by as much as the jitter.
            let first = (top / spacing - self.jitter).ceil();
            let last = (bottom / spacing + self.jitter).floor();
            let mut step = first;
            while step <= last {
                // Numbered by where it stands, so a region that moves over its lines keeps them.
                put(step * spacing, spacing, step as i64)?;
                step += 1.0;
            }
        } else if bottom > top {
            let apart = |place: f64| along(&self.spacing, (place - top) / (bottom - top));
            let mut place = top + apart(top).min(bottom - top) / 2.0;
            for number in 0.. {
                if place > bottom {
                    break;
                }
                put(place, apart(place), number)?;
                place += apart(place);
            }
        }
        Ok(lines)
    }
}

/// The lines of a hatching, each cut to where it is inside `region` and a
/// subpath of its own. They all run the same way, one after another across
/// the region. A subpath left open is closed by a straight line, as a fill
/// closes it.
pub fn hatch(region: &BezPath, hatch: &Hatch) -> Result<BezPath> {
    hatch.check()?;
    if !region.is_finite() {
        return Err(Error::new("a hatching is cut to a region whose every point is finite"));
    }
    // Turned so the lines lie level, each at one height.
    let edges = edges(&(Affine::rotate(-hatch.angle) * region));
    let reach = |pick: fn(Point) -> f64| {
        edges.iter().fold((f64::INFINITY, f64::NEG_INFINITY), |(low, high), (start, _)| {
            (low.min(pick(*start)), high.max(pick(*start)))
        })
    };
    let ((left, right), (top, bottom)) = (reach(|point| point.x), reach(|point| point.y));
    let mut cut = BezPath::new();
    if right.partial_cmp(&left) != Some(std::cmp::Ordering::Greater) {
        return Ok(cut);
    }
    let least = (right - left).max(bottom - top) * NOTHING;
    let widest = if hatch.spacing.len() > 1 { bottom - top } else { f64::INFINITY };
    let places = hatch.lines(top, bottom)?;
    let lines: Vec<(Point, Point)> = places
        .iter()
        .map(|&(place, spacing, number)| {
            let aside = |end| hatch.jitter * spacing.min(widest) * (2.0 * draw(hatch.seed, [end, number, 0]) - 1.0);
            (Point::new(left, place + aside(0)), Point::new(right, place + aside(1)))
        })
        .collect();

    let mut met: Vec<Vec<(f64, i32)>> = vec![Vec::new(); lines.len()];
    let lean = hatch.jitter * hatch.spacing.iter().fold(0.0, |most: f64, spacing| most.max(*spacing));
    for (from, to) in edges {
        let first = places.partition_point(|(place, ..)| *place < from.y.min(to.y) - lean);
        let last = places.partition_point(|(place, ..)| *place <= from.y.max(to.y) + lean);
        for index in first..last {
            let (start, end) = lines[index];
            let across = end - start;
            let side = |point: Point| across.cross(point - start);
            let (before, after) = (side(from), side(to));
            if (before < 0.0) != (after < 0.0) {
                let point = from.lerp(to, before / (before - after));
                met[index].push(((point.x - left) / (right - left), if before < after { 1 } else { -1 }));
            }
        }
    }

    let back = Affine::rotate(hatch.angle);
    for ((start, end), mut met) in lines.into_iter().zip(met) {
        met.sort_by(|one, other| one.0.total_cmp(&other.0));
        let (mut winding, mut begun) = (0, None);
        for (share, turn) in met {
            winding += turn;
            let inside = if hatch.even_odd { winding % 2 != 0 } else { winding != 0 };
            match (begun, inside) {
                (None, true) => begun = Some(share),
                (Some(from), false) => {
                    begun = None;
                    if (share - from) * (right - left) > least {
                        cut.move_to(back * start.lerp(end, from));
                        cut.line_to(back * start.lerp(end, share));
                    }
                }
                _ => {}
            }
        }
    }
    Ok(cut)
}

/// Every straight piece of an area's outline, each subpath closed.
fn edges(region: &BezPath) -> Vec<(Point, Point)> {
    let mut edges = Vec::new();
    let (mut first, mut last) = (Point::ZERO, Point::ZERO);
    let mut to = |from: &mut Point, point: Point| {
        if *from != point {
            edges.push((*from, point));
        }
        *from = point;
    };
    let bounds = region.control_box();
    let tolerance = TOLERANCE.0.min(TOLERANCE.1 * bounds.width().max(bounds.height()));
    kurbo::flatten(region, tolerance, |element| match element {
        PathEl::MoveTo(point) => {
            to(&mut last, first);
            (first, last) = (point, point);
        }
        PathEl::LineTo(point) => to(&mut last, point),
        _ => to(&mut last, first),
    });
    to(&mut last, first);
    edges
}
