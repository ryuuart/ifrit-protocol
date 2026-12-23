use kurbo::Join;
use peniko::Fill;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use sigil_path::Operation;

use crate::convert::refused;
use crate::picture::Path;

/// One pass at a crossing: the path it is on, how far along, and its patch.
type Pass = (usize, f64, Path);

/// The path round what `operation` keeps of the areas `paths` fill, each
/// read by the even-odd rule where the flag beside it says so.
#[pyfunction]
pub(crate) fn combine_paths(py: Python<'_>, operation: &str, paths: Vec<(Path, bool)>) -> PyResult<Path> {
    let operation = match operation {
        "unite" => Operation::Unite,
        "intersect" => Operation::Intersect,
        "subtract" => Operation::Subtract,
        "exclude" => Operation::Exclude,
        _ => return Err(PyValueError::new_err(format!("'{operation}' is not unite, intersect, subtract or exclude"))),
    };
    let read: Vec<_> = paths.iter().map(|(path, even_odd)| (&path.inner, rule(*even_odd))).collect();
    let inner = py.detach(|| sigil_path::combine(operation, &read)).map_err(refused)?;
    Ok(Path { inner })
}

/// The path round the area `path` fills, its edge moved outward by `distance`.
#[pyfunction]
pub(crate) fn offset_path(
    py: Python<'_>,
    path: Path,
    distance: f64,
    even_odd: bool,
    join: &str,
    miter_limit: f64,
) -> PyResult<Path> {
    let join = match join {
        "miter" => Join::Miter,
        "round" => Join::Round,
        "bevel" => Join::Bevel,
        _ => return Err(PyValueError::new_err(format!("'{join}' is not a join: use miter, round or bevel"))),
    };
    let inner = py
        .detach(|| sigil_path::offset(&path.inner, rule(even_odd), distance, join, miter_limit))
        .map_err(refused)?;
    Ok(Path { inner })
}

/// The point of a crossing, the pass that goes over and the one that goes under.
type Crossing = ((f64, f64), Pass, Pass);

/// Every place `paths` cross: the point, the pass that goes over and the
/// one that goes under.
#[pyfunction]
pub(crate) fn path_crossings(py: Python<'_>, paths: Vec<Path>, width: f64) -> PyResult<Vec<Crossing>> {
    let read: Vec<_> = paths.iter().map(|path| &path.inner).collect();
    let found = py.detach(|| sigil_path::crossings(&read, width)).map_err(refused)?;
    let pass = |pass: sigil_path::Pass| (pass.path, pass.distance, Path { inner: pass.patch });
    Ok(found.into_iter().map(|crossing| (crossing.point.into(), pass(crossing.over), pass(crossing.under))).collect())
}

fn rule(even_odd: bool) -> Fill {
    if even_odd { Fill::EvenOdd } else { Fill::NonZero }
}
