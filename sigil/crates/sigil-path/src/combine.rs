use std::ops::{Add, AddAssign};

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

/// The path round what `operation` keeps of the areas `paths` fill, each
/// path read by the fill rule beside it. A subpath left open is closed by a
/// straight line, as a fill closes it.
///
/// Curves stay curves. No two subpaths of the result cross, and a hole runs
/// against the subpath that holds it, so either fill rule fills the same
/// area. A path with nothing in it fills nothing, and where nothing is kept
/// the result is a path with nothing in it.
///
/// Refuses a path with a coordinate that is not finite.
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
    let topology = Topology::<Windings>::from_paths(scaled.iter().enumerate().map(|(index, path)| (path, index)), ACCURACY)
        .map_err(|problem| Error::new(format!("the paths could not be combined: {problem}")))?;
    let contours = topology.contours(|windings| {
        operation.keeps(paths.len(), |index| match paths[index].1 {
            Fill::NonZero => windings.of(index) != 0,
            Fill::EvenOdd => windings.of(index) % 2 != 0,
        })
    });
    let mut result = BezPath::new();
    for contour in contours.contours() {
        result.extend(tidied(&contour.path));
    }
    Ok(Affine::scale(scale.recip()) * result)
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

/// One closed contour with no more in it than its shape needs: lines that
/// go on in one direction made one, lines too short to tell from a point
/// left out, and no line drawn back to the start that closing draws. Empty
/// for a contour that has closed up to a line.
fn tidied(contour: &BezPath) -> Vec<PathEl> {
    const POINT: f64 = 8.0 * ACCURACY;
    // A curve in one path and the same curve in another are cut at other
    // places and fitted anew, and stand this far apart for it, which leaves
    // a contour along them as thin.
    const APART: f64 = 1e-2;
    // How many times longer than it is wide such a contour is at the least.
    const THIN: f64 = 100.0;
    let (area, perimeter) = (contour.area().abs(), contour.perimeter(ACCURACY));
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

#[cfg(test)]
mod tests;
