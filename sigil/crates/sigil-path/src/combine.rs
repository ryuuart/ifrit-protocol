use std::collections::HashMap;
use std::ops::{Add, AddAssign};
use std::panic::catch_unwind;

use kurbo::{Affine, BezPath, CubicBez, ParamCurve, PathEl, PathSeg, Point, Shape, Vec2};
use linesweeper::topology::{Topology, WindingNumber};
use peniko::Fill;
use sigil_core::{Error, Result};

/// What is kept of the areas several paths fill.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Operation {
    /// What any of them covers.
    Unite,
    /// What every one of them covers.
    Intersect,
    /// What the first covers and no other does.
    Subtract,
    /// What an odd number of them covers: of two, what one covers alone.
    Exclude,
}

impl Operation {
    /// Whether a place that `covers` says which of `count` paths cover is kept.
    fn keeps(self, count: usize, covers: impl Fn(usize) -> bool) -> bool {
        match self {
            Self::Unite => (0..count).any(covers),
            Self::Intersect => count > 0 && (0..count).all(covers),
            Self::Subtract => count > 0 && covers(0) && !(1..count).any(covers),
            Self::Exclude => (0..count).filter(|&path| covers(path)).count() % 2 == 1,
        }
    }
}

/// How many times each path winds round a place, for the paths that do, in
/// the order of the paths.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
struct Windings(Vec<(usize, i32)>);

impl Windings {
    fn of(&self, path: usize) -> i32 {
        self.0.binary_search_by_key(&path, |(path, _)| *path).map_or(0, |index| self.0[index].1)
    }
}

impl AddAssign for Windings {
    fn add_assign(&mut self, other: Self) {
        for (path, turns) in other.0 {
            match self.0.binary_search_by_key(&path, |(path, _)| *path) {
                Ok(index) => {
                    self.0[index].1 += turns;
                    if self.0[index].1 == 0 {
                        self.0.remove(index);
                    }
                }
                Err(index) => self.0.insert(index, (path, turns)),
            }
        }
    }
}

impl Add for Windings {
    type Output = Self;

    fn add(mut self, other: Self) -> Self {
        self += other;
        self
    }
}

impl WindingNumber for Windings {
    type Tag = usize;

    fn single(path: usize, positive: bool) -> Self {
        Self(vec![(path, if positive { 1 } else { -1 })])
    }

    fn of_tag(&self, path: usize) -> Self {
        Self(self.0.iter().copied().filter(|(own, _)| *own == path).collect())
    }
}

/// How large the farthest coordinate is made before the paths are worked
/// on, as a power of two.
const REACH: i32 = 10;

/// How far the result may stand from the paths it was made of, where the
/// farthest coordinate is near two to the power of [`REACH`].
const ACCURACY: f64 = 1e-6;

/// How far paths are turned, in radians, to be tried a second time.
const TURN: f64 = 0.3;

/// The path round what `operation` keeps of the areas `paths` fill, each
/// path read by the fill rule beside it. A subpath left open is closed by a
/// straight line, as a fill closes it.
///
/// Curves stay curves, and a subpath that surrounds next to nothing for the
/// size of the paths is left out. No two subpaths of the result cross, and
/// a hole runs against the subpath that holds it, so either fill rule fills
/// the same area. A path with nothing in it fills nothing, and where nothing
/// is kept the result is a path with nothing in it.
///
/// Refuses a path with a coordinate that is not finite, and paths so many of
/// whose edges meet in one place that they cannot be told apart.
pub fn combine(operation: Operation, paths: &[(&BezPath, Fill)]) -> Result<BezPath> {
    let reach = paths.iter().try_fold(0.0_f64, |reach, (path, _)| {
        check_finite(path)?;
        let bounds = path.control_box();
        Ok::<_, Error>([bounds.x0, bounds.y0, bounds.x1, bounds.y1].iter().fold(reach, |reach, edge| reach.max(edge.abs())))
    })?;
    if reach == 0.0 {
        return Ok(BezPath::new());
    }
    // A power of two changes no digit of a coordinate, so an edge the
    // operation leaves alone comes back as it was given.
    let scale = 2.0_f64.powi((REACH - reach.log2().ceil() as i32).clamp(-1000, 1000));
    let scaled: Vec<BezPath> = paths.iter().map(|(path, _)| closed(&(Affine::scale(scale) * *path))).collect();
    let keeps = |windings: &Windings| {
        operation.keeps(paths.len(), |index| match paths[index].1 {
            Fill::NonZero => windings.of(index) != 0,
            Fill::EvenOdd => windings.of(index) % 2 != 0,
        })
    };
    // workaround: linesweeper panics on a few paths where one edge ends at
    // the very height two others cross at. Turned a little, they no longer do.
    let result = catch_unwind(|| kept(&scaled, keeps)).or_else(|_| {
        let turned: Vec<BezPath> = scaled.iter().map(|path| Affine::rotate(TURN) * path.clone()).collect();
        catch_unwind(|| Ok(Affine::rotate(-TURN) * kept(&turned, keeps)?))
    });
    let result = result.map_err(|_| Error::new("the paths could not be combined: too many of their edges meet in one place"))??;
    Ok(Affine::scale(scale.recip()) * result)
}

/// The contours round the places in the closed `paths` that `keeps` says of
/// the times each path winds round them, tidied.
fn kept(paths: &[BezPath], keeps: impl Fn(&Windings) -> bool) -> Result<BezPath> {
    let topology = Topology::<Windings>::from_paths(paths.iter().enumerate().map(|(index, path)| (path, index)), ACCURACY)
        .map_err(|problem| Error::new(format!("the paths could not be combined: {problem}")))?;
    let contours = topology.contours(keeps);
    let mut result = BezPath::new();
    for contour in joined(contours.contours().map(|contour| &contour.path)) {
        result.extend(tidied(&contour));
    }
    Ok(result)
}

/// Refuses a path with a coordinate that is not finite.
pub(crate) fn check_finite(path: &BezPath) -> Result<()> {
    if path.is_finite() { Ok(()) } else { Err(Error::new("a path has a coordinate that is not a finite number")) }
}

/// `path` with every subpath closed, and every curve in parts that each
/// bend one way.
///
/// workaround: linesweeper loses part of the area beside a cubic that bends
/// one way and then the other, and keeps it all when the cubic comes to it
/// cut where the bend turns.
fn closed(path: &BezPath) -> BezPath {
    let mut result = BezPath::new();
    for subpath in sigil_picture::subpaths(path) {
        if subpath.elements().len() < 2 {
            continue;
        }
        let mut here = Point::ORIGIN;
        for element in subpath.elements() {
            if let PathEl::CurveTo(first, second, end) = *element {
                let cubic = CubicBez::new(here, first, second, end);
                let mut from = 0.0;
                for turn in cubic.inflections().into_iter().filter(|turn| *turn > 0.0 && *turn < 1.0) {
                    result.push(PathSeg::Cubic(cubic.subsegment(from..turn)).as_path_el());
                    from = turn;
                }
                let last = if from == 0.0 { cubic } else { cubic.subsegment(from..1.0) };
                result.push(PathEl::CurveTo(last.p1, last.p2, end));
            } else {
                result.push(*element);
            }
            here = element.end_point().unwrap_or(here);
        }
        if subpath.elements().last() != Some(&PathEl::ClosePath) {
            result.close_path();
        }
    }
    result
}

/// How near two places are to be one point.
const POINT: f64 = 8.0 * ACCURACY;

/// How far apart two results may stand along a curve both keep the edge of,
/// each having cut it in other places and fitted it anew.
const APART: f64 = 1e-2;

/// How many times longer than it is wide a remainder between two such
/// curves is at the least.
const THIN: f64 = 100.0;

/// The closed `contours` as they are once what lies between two edges that
/// are one is no gap: where an edge of one goes back along an edge of
/// another, both are left out and the two contours become one.
///
/// workaround: linesweeper takes two curves with the same ends for one only
/// where their control points agree to its accuracy, and leaves two areas
/// side by side where a curve was fitted anew a little further off.
fn joined<'a>(contours: impl Iterator<Item = &'a BezPath>) -> Vec<BezPath> {
    let mut edges: Vec<PathSeg> = Vec::new();
    let (mut after, mut before): (Vec<usize>, Vec<usize>) = (Vec::new(), Vec::new());
    for contour in contours {
        let first = edges.len();
        edges.extend(contour.segments());
        let count = edges.len() - first;
        after.extend((0..count).map(|edge| first + (edge + 1) % count));
        before.extend((0..count).map(|edge| first + (edge + count - 1) % count));
    }
    let mut places = Places::default();
    let ends: Vec<[usize; 2]> = edges.iter().map(|edge| [edge.start(), edge.end()].map(|end| places.of(end))).collect();
    let mut left_out = vec![false; edges.len()];
    let mut going: HashMap<_, Vec<usize>> = HashMap::new();
    for edge in 0..edges.len() {
        let [start, end] = ends[edge];
        let curve = edges[edge].to_cubic();
        let near = APART.min((curve.p3 - curve.p0).hypot() / THIN);
        let back = going.get_mut(&[end, start]).and_then(|candidates| {
            let back = candidates.iter().position(|&other| {
                let other = edges[other].to_cubic();
                (curve.p1 - other.p2).hypot() <= near && (curve.p2 - other.p1).hypot() <= near
            })?;
            Some(candidates.swap_remove(back))
        });
        let Some(back) = back else {
            going.entry([start, end]).or_default().push(edge);
            continue;
        };
        (left_out[edge], left_out[back]) = (true, true);
        let [(came, goes), (back_came, back_goes)] = [edge, back].map(|edge| (before[edge], after[edge]));
        (after[came], before[back_goes]) = (back_goes, came);
        (after[back_came], before[goes]) = (goes, back_came);
    }
    let mut joined = Vec::new();
    for first in 0..edges.len() {
        if left_out[first] {
            continue;
        }
        let mut contour = BezPath::new();
        contour.move_to(edges[first].start());
        let mut edge = first;
        while !left_out[edge] {
            left_out[edge] = true;
            contour.push(edges[edge].as_path_el());
            edge = after[edge];
        }
        contour.close_path();
        joined.push(contour);
    }
    joined
}

/// Numbers for places, where two no further apart than a point is wide are
/// one.
#[derive(Default)]
struct Places {
    seen: Vec<Point>,
    /// The places in each square of a grid as wide as a point.
    squares: HashMap<(i64, i64), Vec<usize>>,
}

impl Places {
    fn of(&mut self, point: Point) -> usize {
        let (column, row) = ((point.x / POINT).floor() as i64, (point.y / POINT).floor() as i64);
        let around = (-1..=1).flat_map(|across| (-1..=1).map(move |down| (column + across, row + down)));
        let seen = around.filter_map(|square| self.squares.get(&square)).flatten().copied();
        let nearest = seen.map(|place| (place, (self.seen[place] - point).hypot())).min_by(|one, other| one.1.total_cmp(&other.1));
        if let Some((place, _)) = nearest.filter(|(_, apart)| *apart <= POINT) {
            return place;
        }
        self.seen.push(point);
        self.squares.entry((column, row)).or_default().push(self.seen.len() - 1);
        self.seen.len() - 1
    }
}

/// One closed contour with no more in it than its shape needs: lines that
/// go on in one direction made one, lines and curves too short to tell from
/// a point left out, and no line drawn back to the start that closing draws.
/// Empty for a contour that has closed up to a line.
///
/// workaround: linesweeper parts a curve at each place it crosses another,
/// and where rounding finds that place twice it leaves a curve between the two
/// that heads any way at all.
fn tidied(contour: &BezPath) -> Vec<PathEl> {
    // The area is taken from beside the contour. From far off it is the
    // difference of large numbers, and a contour of none has some.
    let near = Affine::translate(-contour.control_box().center().to_vec2()) * contour;
    let (area, perimeter) = (near.area().abs(), near.perimeter(ACCURACY));
    if area <= perimeter * POINT || area <= perimeter * APART && area * 4.0 * THIN <= perimeter * perimeter {
        return Vec::new();
    }
    let mut elements: Vec<PathEl> = Vec::new();
    let end = |elements: &[PathEl], back: usize| elements.iter().nth_back(back).and_then(PathEl::end_point);
    let onward = |from: Point, through: Point, to: Point| {
        let (before, after): (Vec2, Vec2) = (through - from, to - through);
        before.dot(after) > 0.0 && before.cross(after).abs() <= POINT * (to - from).hypot()
    };
    for element in contour.elements() {
        match (element, end(&elements, 0)) {
            (PathEl::ClosePath, _) => {}
            (PathEl::LineTo(to), Some(here)) => {
                if (*to - here).hypot() <= POINT {
                    continue;
                }
                match (elements.last(), end(&elements, 1)) {
                    (Some(PathEl::LineTo(_)), Some(from)) if onward(from, here, *to) => {
                        elements.pop();
                    }
                    _ => {}
                }
                elements.push(*element);
            }
            (PathEl::QuadTo(..) | PathEl::CurveTo(..), Some(here)) if reaches(element, here) <= POINT => {}
            _ => elements.push(*element),
        }
    }
    let Some(PathEl::MoveTo(start)) = elements.first().copied() else {
        return Vec::new();
    };
    if let (Some(PathEl::LineTo(last)), true) = (elements.last(), elements.len() > 2)
        && (*last - start).hypot() <= POINT
    {
        elements.pop();
    }
    // What was left out at the end came back to the start.
    if let Some(PathEl::QuadTo(_, last) | PathEl::CurveTo(_, _, last)) = elements.last_mut()
        && (*last - start).hypot() <= POINT
    {
        *last = start;
    }
    // The start may itself stand part of the way along a line.
    if let (Some(last), Some(PathEl::LineTo(next))) = (end(&elements, 0), elements.get(1))
        && onward(last, start, *next)
    {
        elements[0] = PathEl::MoveTo(last);
        if matches!(elements.last(), Some(PathEl::LineTo(_))) {
            elements.pop();
        }
    }
    elements.push(PathEl::ClosePath);
    elements
}

/// How far from `here` the farthest of the points is that `element` is
/// written with.
fn reaches(element: &PathEl, here: Point) -> f64 {
    let points: &[Point] = match element {
        PathEl::MoveTo(end) | PathEl::LineTo(end) => &[*end],
        PathEl::QuadTo(control, end) => &[*control, *end],
        PathEl::CurveTo(first, second, end) => &[*first, *second, *end],
        PathEl::ClosePath => &[],
    };
    points.iter().map(|point| (*point - here).hypot()).fold(0.0, f64::max)
}

#[cfg(test)]
mod tests;
