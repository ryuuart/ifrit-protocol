use kurbo::Join;
use peniko::Fill;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use sigil_path::Operation;

use crate::convert::refused;
use crate::outline::Path;

/// One pass at a crossing: the path it is on, how far along, the same as a
/// share of the path, its patch and its area.
type Pass = (usize, f64, f64, Path, Path);

/// The path round what `operation` keeps of the areas `paths` fill, each
/// read by the even-odd rule where the flag beside it says so.
#[pyfunction]
pub(crate) fn combine_paths(py: Python<'_>, operation: &str, paths: Vec<(Path, bool)>) -> PyResult<Path> {
    let operation = match operation {
        "union" => Operation::Unite,
        "intersect" => Operation::Intersect,
        "subtract" => Operation::Subtract,
        "exclude" => Operation::Exclude,
        _ => return Err(PyValueError::new_err(format!("'{operation}' is not union, intersect, subtract or exclude"))),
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
    linejoin: &str,
    miterlimit: f64,
) -> PyResult<Path> {
    let join = match linejoin {
        "miter" => Join::Miter,
        "round" => Join::Round,
        "bevel" => Join::Bevel,
        _ => return Err(PyValueError::new_err(format!("'{linejoin}' is not a join: use miter, round or bevel"))),
    };
    let inner = py
        .detach(|| sigil_path::offset(&path.inner, rule(even_odd), distance, join, miterlimit))
        .map_err(refused)?;
    Ok(Path { inner })
}

/// `path` moved to its left by `across`, spread evenly along all of it.
#[pyfunction]
pub(crate) fn displace_path(py: Python<'_>, path: Path, across: Vec<f64>) -> PyResult<Path> {
    let inner = py.detach(|| sigil_path::displace(&path.inner, &across)).map_err(refused)?;
    Ok(Path { inner })
}

/// A crossing: its index, its point, its two passes, whether the first goes
/// over, and its turn to be drawn again.
type Crossing = (usize, (f64, f64), Pass, Pass, bool, usize);

/// Every place `paths` cross, by the first of the two and then along it.
/// `rule` is called with each, decided as paths go that pass over and under
/// in turn, and answers whether the first of its passes goes over; `None`
/// leaves them so.
#[pyfunction]
#[pyo3(signature = (paths, width, rule=None))]
pub(crate) fn path_crossings(py: Python<'_>, paths: Vec<Path>, width: Vec<f64>, rule: Option<Py<PyAny>>) -> PyResult<Vec<Crossing>> {
    let read: Vec<_> = paths.iter().map(|path| &path.inner).collect();
    let mut raised = None;
    let found = py.detach(|| {
        sigil_path::crossings(&read, &width, |crossing| match &rule {
            Some(rule) if raised.is_none() => {
                Python::attach(|py| rule.call1(py, (as_tuple(crossing.clone()),))?.extract::<bool>(py)).unwrap_or_else(|error| {
                    raised = Some(error);
                    crossing.first_over
                })
            }
            _ => crossing.first_over,
        })
    });
    match raised {
        Some(error) => Err(error),
        None => Ok(found.map_err(refused)?.into_iter().map(as_tuple).collect()),
    }
}

fn as_tuple(crossing: sigil_path::Crossing) -> Crossing {
    let [first, second] = crossing
        .passes
        .map(|pass| (pass.path, pass.distance, pass.share, Path { inner: pass.patch }, Path { inner: pass.area }));
    (crossing.index, crossing.point.into(), first, second, crossing.first_over, crossing.turn)
}

fn rule(even_odd: bool) -> Fill {
    if even_odd { Fill::EvenOdd } else { Fill::NonZero }
}
