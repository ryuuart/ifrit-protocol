use std::f64::consts::FRAC_PI_2;

use kurbo::{BezPath, Circle, Line, PathEl, Point, Rect, Shape, Vec2};
use peniko::Fill;
use pyo3::buffer::{Element, PyBuffer};
use pyo3::exceptions::{PyImportError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyByteArray, PyTuple};
use sigil_picture::outline_tolerance;

use crate::convert::refused;

/// An outline: straight and curved segments, open or closed.
#[pyclass(module = "sigil._native", from_py_object)]
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Path {
    pub(crate) inner: BezPath,
}

#[pymethods]
impl Path {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    #[staticmethod]
    fn rect(x: f64, y: f64, width: f64, height: f64) -> PyResult<Self> {
        finite([("x", x), ("y", y), ("width", width), ("height", height)])?;
        Ok(Self::of(&Rect::new(x, y, x + width, y + height)))
    }

    /// A rectangle with rounded corners. `corner_radius` is one radius
    /// for every corner, or four in the order top left, top right, bottom
    /// right, bottom left, each a number or `(across, down)` for a corner
    /// that is a quarter of an ellipse. Radii too large for the rectangle are all
    /// scaled down together until the two on every side fit it, as CSS
    /// scales a box's corners; radii that fit are drawn as given. However
    /// large a radius is, an infinite one too, it is scaled down so; one
    /// that is not a number is refused.
    #[staticmethod]
    fn rounded_rect(x: f64, y: f64, width: f64, height: f64, corner_radius: &Bound<'_, PyAny>) -> PyResult<Self> {
        let radii = if let Ok(radius) = corner_radius.extract::<f64>() {
            [Vec2::new(drawable_radius(radius)?, drawable_radius(radius)?); 4]
        } else {
            let corners = corner_radius
                .extract::<(Bound<'_, PyAny>, Bound<'_, PyAny>, Bound<'_, PyAny>, Bound<'_, PyAny>)>()
                .map_err(|_| corner_refused())?;
            [corner(&corners.0)?, corner(&corners.1)?, corner(&corners.2)?, corner(&corners.3)?]
        };
        finite([("x", x), ("y", y), ("width", width), ("height", height)])?;
        Ok(Self {
            inner: sigil_picture::joined(rounded(Rect::new(x, y, x + width, y + height).abs(), radii)),
        })
    }

    #[staticmethod]
    fn circle(x: f64, y: f64, radius: f64) -> PyResult<Self> {
        finite([("x", x), ("y", y), ("radius", radius)])?;
        Ok(Self {
            inner: sigil_picture::joined(Self::of(&Circle::new((x, y), radius)).inner),
        })
    }

    #[staticmethod]
    fn ellipse(x: f64, y: f64, radius_x: f64, radius_y: f64) -> PyResult<Self> {
        finite([("x", x), ("y", y), ("radius_x", radius_x), ("radius_y", radius_y)])?;
        Ok(Self {
            inner: sigil_picture::ellipse(Point::new(x, y), Vec2::new(radius_x, radius_y)),
        })
    }

    #[staticmethod]
    fn line(x0: f64, y0: f64, x1: f64, y1: f64) -> PyResult<Self> {
        finite([("x0", x0), ("y0", y0), ("x1", x1), ("y1", y1)])?;
        Ok(Self::of(&Line::new((x0, y0), (x1, y1))))
    }

    /// Separate lines, each a subpath of its own, from an array of their
    /// ends: a row `(x0, y0, x1, y1)` for each line, or two points for each.
    /// An array of numbers is read whole.
    #[staticmethod]
    fn lines(ends: &Bound<'_, PyAny>) -> PyResult<Self> {
        let ends = line_ends(ends)?;
        let mut elements = Vec::with_capacity(ends.len() * 2);
        for [x0, y0, x1, y1] in ends {
            finite([("ends", x0), ("ends", y0), ("ends", x1), ("ends", y1)])?;
            elements.extend([PathEl::MoveTo((x0, y0).into()), PathEl::LineTo((x1, y1).into())]);
        }
        Ok(Self {
            inner: BezPath::from_vec(elements),
        })
    }

    /// The straight sides between `points`, one after another, and with
    /// `closed` the one back to the first. The points are any run of pairs
    /// `(x, y)`, or an array of shape `(n, 2)`, which is read whole.
    #[staticmethod]
    #[pyo3(signature = (points, closed=true))]
    fn polygon(points: &Bound<'_, PyAny>, closed: bool) -> PyResult<Self> {
        let mut elements = Vec::new();
        sides(&mut elements, "points", &corners("points", points)?, closed)?;
        Ok(Self {
            inner: BezPath::from_vec(elements),
        })
    }

    /// Many polygons, each a subpath of its own as `polygon` makes one, from
    /// an array of shape `(n, corners, 2)`, which is read whole, or from a
    /// run of polygons that need not have as many corners as one another.
    #[staticmethod]
    #[pyo3(signature = (polygons, closed=true))]
    fn polygons(polygons: &Bound<'_, PyAny>, closed: bool) -> PyResult<Self> {
        const EXPECTED: &str = "'polygons' is an array of shape (n, corners, 2), or a run of polygons, each a run of (x, y)";
        let mut elements = Vec::new();
        if let Some(read) = array(polygons) {
            let (shape, numbers) = read?;
            if !numbers.is_empty() {
                let [_, across, 2] = shape[..] else {
                    return Err(PyValueError::new_err(format!("{EXPECTED}, not an array of shape {shape:?}")));
                };
                elements.reserve(numbers.len() / 2 + shape[0]);
                for polygon in numbers.as_chunks().0.chunks(across) {
                    sides(&mut elements, "polygons", polygon, closed)?;
                }
            }
        } else {
            for polygon in polygons.try_iter().map_err(|_| PyTypeError::new_err(EXPECTED))? {
                let polygon = corners("polygons", &polygon?).map_err(|_| PyTypeError::new_err(EXPECTED))?;
                sides(&mut elements, "polygons", &polygon, closed)?;
            }
        }
        Ok(Self {
            inner: BezPath::from_vec(elements),
        })
    }

    /// A path from the `d` attribute of an SVG `<path>`.
    #[staticmethod]
    fn from_svg(data: &str) -> PyResult<Self> {
        let refuse = |problem: &str| PyValueError::new_err(format!("that is not SVG path data: {problem}"));
        let inner = BezPath::from_svg(data).map_err(|problem| refuse(&problem.to_string()))?;
        if !inner.is_finite() {
            return Err(refuse("a number in it is not finite"));
        }
        Ok(Self { inner })
    }

    fn to_svg(&self) -> String {
        self.inner.to_svg()
    }

    fn move_to(&mut self, x: f64, y: f64) -> PyResult<()> {
        finite([("x", x), ("y", y)])?;
        self.inner.move_to((x, y));
        Ok(())
    }

    fn line_to(&mut self, x: f64, y: f64) -> PyResult<()> {
        self.started()?;
        finite([("x", x), ("y", y)])?;
        self.inner.line_to((x, y));
        Ok(())
    }

    fn quadratic_curve_to(&mut self, cx: f64, cy: f64, x: f64, y: f64) -> PyResult<()> {
        self.started()?;
        finite([("cx", cx), ("cy", cy), ("x", x), ("y", y)])?;
        self.inner.quad_to((cx, cy), (x, y));
        Ok(())
    }

    fn bezier_curve_to(&mut self, c1x: f64, c1y: f64, c2x: f64, c2y: f64, x: f64, y: f64) -> PyResult<()> {
        self.started()?;
        finite([("c1x", c1x), ("c1y", c1y), ("c2x", c2x), ("c2y", c2y), ("x", x), ("y", y)])?;
        self.inner.curve_to((c1x, c1y), (c2x, c2y), (x, y));
        Ok(())
    }

    fn close(&mut self) -> PyResult<()> {
        self.started()?;
        self.inner.close_path();
        Ok(())
    }

    /// The path's bounding box as `(x, y, width, height)`.
    fn bounds(&self) -> (f64, f64, f64, f64) {
        let bounds = self.inner.bounding_box();
        (bounds.x0, bounds.y0, bounds.width(), bounds.height())
    }

    /// The path moved by `transform`: a `sigil.Transform`, or the six
    /// numbers of one, or a function that says where each place of the page
    /// goes::
    ///
    ///     outline.transformed(lambda x, y: (x + 8 * numpy.sin(y / 20), y))
    ///
    /// The function is called once, with two arrays of NumPy's, all the x
    /// and all the y of the places the path is written with, and answers two
    /// as long, or one number for all of either. The sides and curves of the path are cut
    /// first into pieces no longer than `step`, a 64th of the larger side of
    /// its bounds until given, so a straight side bends, in short lines. A
    /// curve stays one, its control points moved as its ends are, and a
    /// closed path stays closed.
    #[pyo3(signature = (transform, *, step=None))]
    fn transformed(&self, py: Python<'_>, transform: &Bound<'_, PyAny>, step: Option<f64>) -> PyResult<Self> {
        let coefficients = match transform.getattr_opt("coefficients")? {
            Some(coefficients) => row::<6>(&coefficients),
            None => row(transform),
        };
        match coefficients {
            Ok(_) if step.is_some() => Err(PyValueError::new_err(
                "'step' is how long the pieces are that a function moves, and 'transform' is none",
            )),
            Ok(coefficients) => {
                finite(coefficients.map(|coefficient| ("transform", coefficient)))?;
                Ok(Self {
                    inner: kurbo::Affine::new(coefficients) * &self.inner,
                })
            }
            Err(_) if transform.is_callable() => self.moved_by(py, &transform.clone().unbind(), step),
            Err(_) => Err(PyTypeError::new_err(
                "'transform' is a sigil.Transform, six numbers, or a function of all the x and all the y of a path's places",
            )),
        }
    }

    /// The path with every subpath run the other way round. Under the
    /// non-zero rule a subpath run against the one that holds it is a hole
    /// in it.
    fn reversed(&self) -> Self {
        Self {
            inner: self.inner.reverse_subpaths(),
        }
    }

    /// Adds the subpaths of `other` after this path's own.
    fn extend(&mut self, other: &Path) {
        self.inner.extend(other.inner.elements().iter().copied());
    }

    /// The path's segments as SVG writes them, each the letter of its
    /// command and the numbers after it: `("M", (x, y))`, `("L", (x, y))`,
    /// `("Q", (cx, cy, x, y))`, `("C", (c1x, c1y, c2x, c2y, x, y))` and
    /// `("Z", ())`, in absolute coordinates.
    fn segments<'py>(&self, py: Python<'py>) -> PyResult<Vec<(&'static str, Bound<'py, PyTuple>)>> {
        self.inner
            .elements()
            .iter()
            .map(|element| {
                let (letter, points): (_, &[Point]) = match element {
                    PathEl::MoveTo(point) => ("M", &[*point]),
                    PathEl::LineTo(point) => ("L", &[*point]),
                    PathEl::QuadTo(control, point) => ("Q", &[*control, *point]),
                    PathEl::CurveTo(first, second, point) => ("C", &[*first, *second, *point]),
                    PathEl::ClosePath => ("Z", &[]),
                };
                let numbers: Vec<f64> = points.iter().flat_map(|point| [point.x, point.y]).collect();
                Ok((letter, PyTuple::new(py, numbers)?))
            })
            .collect()
    }

    /// The path's subpaths, each as a path of its own.
    fn subpaths(&self) -> Vec<Self> {
        sigil_picture::subpaths(&self.inner).into_iter().map(|inner| Self { inner }).collect()
    }

    /// Whether every subpath is closed. A path with none is not.
    fn is_closed(&self) -> bool {
        sigil_picture::is_closed(&self.inner)
    }

    /// The points of the straight lines that stand for the path, no further
    /// from its curves than about `tolerance` units, or than rounding tells
    /// them from the curve where that is further, every subpath's after
    /// the one before. A closed subpath does not say the point it began at
    /// again, so `polygon(path.points(), path.is_closed())` is one subpath
    /// drawn in straight lines.
    #[pyo3(signature = (tolerance=0.1))]
    fn points(&self, tolerance: f64) -> PyResult<Vec<(f64, f64)>> {
        finite([("tolerance", tolerance)])?;
        if tolerance <= 0.0 {
            return Err(PyValueError::new_err(format!("'tolerance' is more than 0, not {tolerance}")));
        }
        Ok(sigil_picture::points(&self.inner, tolerance).into_iter().map(Into::into).collect())
    }

    /// The length of the path, every subpath end to end.
    fn length(&self) -> f64 {
        sigil_picture::length(&self.inner)
    }

    /// The area the path encloses, every subpath taken as closed. It is
    /// positive for a path that runs the way `rect` does and negative for
    /// one that runs against it, so its sign says which way round a path
    /// was drawn; a hole counts against the subpath that holds it.
    fn area(&self) -> f64 {
        self.inner.area()
    }

    /// The point `distance` along the path and the direction the path is
    /// heading there, as `(x, y, angle)` with the angle in radians, where
    /// SVG's `getPointAtLength` answers the point alone. A distance before
    /// the start or past the end is held at that end. Where a segment goes
    /// nowhere the heading is that of the nearest that does, and 0 on a path
    /// that goes nowhere at all.
    fn point_at_length(&self, distance: f64) -> PyResult<(f64, f64, f64)> {
        sigil_picture::sample(&self.inner, distance)
            .map(|(point, heading)| (point.x, point.y, heading))
            .ok_or_else(|| PyValueError::new_err("an empty path has no points to stand at"))
    }

    /// Whether `(x, y)` is in the area the path fills, as a canvas's
    /// `isPointInPath` says: by the `nonzero` rule or the `evenodd`, with
    /// each subpath left open closed by a line, and on the edge too.
    #[pyo3(signature = (x, y, fill_rule="nonzero"))]
    fn contains(&self, x: f64, y: f64, fill_rule: &str) -> PyResult<bool> {
        finite([("x", x), ("y", y)])?;
        let rule = match fill_rule {
            "nonzero" => Fill::NonZero,
            "evenodd" => Fill::EvenOdd,
            other => return Err(PyValueError::new_err(format!("'{other}' is not a fill rule: use nonzero or evenodd"))),
        };
        Ok(sigil_picture::contains(&self.inner, Point::new(x, y), rule))
    }

    /// The place on the path nearest to `(x, y)`, as `(x, y, distance,
    /// gap)`: how far along the path it is, as `point_at_length` counts it,
    /// and how far from the point given.
    fn nearest(&self, x: f64, y: f64) -> PyResult<(f64, f64, f64, f64)> {
        finite([("x", x), ("y", y)])?;
        let from = Point::new(x, y);
        sigil_picture::nearest(&self.inner, from)
            .map(|(place, distance)| (place.x, place.y, distance, place.distance(from)))
            .ok_or_else(|| PyValueError::new_err("an empty path has no place nearest to a point"))
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        format!("Path({:?})", self.inner.to_svg())
    }
}

impl Path {
    fn of(shape: &impl Shape) -> Self {
        Self {
            inner: shape.to_path(outline_tolerance(shape.bounding_box())),
        }
    }

    /// The path with its places moved by a function of Python's.
    fn moved_by(&self, py: Python<'_>, function: &Py<PyAny>, step: Option<f64>) -> PyResult<Self> {
        let mut raised = None;
        let moved = py.detach(|| {
            sigil_path::transformed(&self.inner, step, |places| {
                raised = Python::attach(|py| answered(function.bind(py), places)).err();
            })
        });
        match raised {
            Some(error) => Err(error),
            None => Ok(Self { inner: moved.map_err(refused)? }),
        }
    }

    fn started(&self) -> PyResult<()> {
        if self.inner.elements().is_empty() {
            return Err(PyValueError::new_err(
                "a path starts with move_to: there is no point to continue from yet",
            ));
        }
        Ok(())
    }
}

/// Moves `places` to where `function` answers, handed all the x and all the
/// y of them as arrays.
fn answered(function: &Bound<'_, PyAny>, places: &mut [Point]) -> PyResult<()> {
    let py = function.py();
    let numpy = py.import("numpy").map_err(|problem| {
        if problem.is_instance_of::<PyImportError>(py) {
            PyImportError::new_err("a path moved by a function needs NumPy: install it with `pip install numpy`")
        } else {
            problem
        }
    })?;
    let array = |read: fn(&Point) -> f64| {
        let bytes: Vec<u8> = places.iter().flat_map(|place| read(place).to_ne_bytes()).collect();
        numpy.call_method1("frombuffer", (PyByteArray::new(py, &bytes), "d"))
    };
    let answer = function.call1((array(|place| place.x)?, array(|place| place.y)?))?;
    let count = places.len();
    let refused = || {
        PyValueError::new_err(format!(
            "the function answers two arrays, all the x and all the y, each of {count} numbers as it was handed, or one number for all"
        ))
    };
    let answer: Vec<_> = answer.try_iter().map_err(|_| refused())?.collect::<PyResult<_>>()?;
    let [x, y] = &answer[..] else {
        return Err(refused());
    };
    let read = |numbers: &Bound<'_, PyAny>| {
        let whole = numpy.call_method1("asarray", (numbers, "d")).and_then(|numbers| numpy.call_method1("broadcast_to", (numbers, (count,))));
        let (_, read) = self::numbers::<f64>(&whole.map_err(|_| refused())?, |number| number).ok_or_else(refused)??;
        Ok::<_, PyErr>(read)
    };
    for ((place, x), y) in places.iter_mut().zip(read(x)?).zip(read(y)?) {
        *place = Point::new(x, y);
    }
    Ok(())
}

/// Adds the sides between `corners` to a path, as a subpath.
fn sides(elements: &mut Vec<PathEl>, name: &str, corners: &[[f64; 2]], closed: bool) -> PyResult<()> {
    for (index, [x, y]) in corners.iter().copied().enumerate() {
        finite([(name, x), (name, y)])?;
        let corner = Point::new(x, y);
        elements.push(if index == 0 { PathEl::MoveTo(corner) } else { PathEl::LineTo(corner) });
    }
    if closed && !corners.is_empty() {
        elements.push(PathEl::ClosePath);
    }
    Ok(())
}

/// Points given as `name`: from an array of shape `(n, 2)`, or from any run
/// of pairs.
fn corners(name: &str, points: &Bound<'_, PyAny>) -> PyResult<Vec<[f64; 2]>> {
    let expected = || format!("'{name}' is a run of points (x, y), or an array of shape (n, 2)");
    if let Some(read) = array(points) {
        let (shape, numbers) = read?;
        if !numbers.is_empty() && !matches!(shape[..], [_, 2]) {
            return Err(PyValueError::new_err(format!("{}, not one of shape {shape:?}", expected())));
        }
        return Ok(numbers.as_chunks().0.to_vec());
    }
    let refused = |_| PyTypeError::new_err(expected());
    points.try_iter().map_err(refused)?.map(|point| row(&point?).map_err(refused)).collect()
}

/// So many numbers in a run of any kind: a tuple, a list, a row of an array.
fn row<const COUNT: usize>(value: &Bound<'_, PyAny>) -> PyResult<[f64; COUNT]> {
    let mut given = value.try_iter()?;
    let mut numbers = [0.0; COUNT];
    for number in &mut numbers {
        *number = given.next().ok_or_else(|| PyValueError::new_err("too few numbers"))??.extract()?;
    }
    if given.next().is_some() {
        return Err(PyValueError::new_err("too many numbers"));
    }
    Ok(numbers)
}

/// The two ends of each of many lines, from an array of numbers or from any
/// run of rows.
fn line_ends(ends: &Bound<'_, PyAny>) -> PyResult<Vec<[f64; 4]>> {
    const EXPECTED: &str = "'ends' is an array of (x0, y0, x1, y1), or of two points (x, y), a row for each line";
    if let Some(read) = array(ends) {
        let (shape, numbers) = read?;
        if !numbers.is_empty() && !matches!(shape[..], [_, 4] | [_, 2, 2]) {
            return Err(PyValueError::new_err(format!("{EXPECTED}, not one of shape {shape:?}")));
        }
        return Ok(numbers.as_chunks().0.to_vec());
    }
    let refused = |_| PyTypeError::new_err(EXPECTED);
    let line = |line: PyResult<Bound<'_, PyAny>>| {
        let line = line?;
        if let Ok(ends) = row(&line) {
            return Ok(ends);
        }
        let ends: [[f64; 2]; 2] = corners("ends", &line).map_err(refused)?.try_into().map_err(|_| PyTypeError::new_err(EXPECTED))?;
        Ok([ends[0][0], ends[0][1], ends[1][0], ends[1][1]])
    };
    ends.try_iter().map_err(refused)?.map(line).collect()
}

/// The shape and the numbers of an array, of any kind of number one is
/// commonly made of, or `None` for anything else.
fn array(value: &Bound<'_, PyAny>) -> Option<PyResult<(Vec<usize>, Vec<f64>)>> {
    numbers::<f64>(value, |number| number)
        .or_else(|| numbers::<f32>(value, f64::from))
        .or_else(|| numbers::<i64>(value, |number| number as f64))
        .or_else(|| numbers::<i32>(value, f64::from))
}

/// The shape and the numbers of a buffer of `T`, or `None` for anything else.
fn numbers<T: Element>(value: &Bound<'_, PyAny>, read: fn(T) -> f64) -> Option<PyResult<(Vec<usize>, Vec<f64>)>> {
    let buffer = PyBuffer::<T>::get(value).ok()?;
    let numbers = buffer.to_vec(value.py());
    Some(numbers.map(|numbers| (buffer.shape().to_vec(), numbers.into_iter().map(read).collect())))
}

/// Refuses the first number that is not finite, by the name of the argument
/// it was given as.
pub(crate) fn finite<const COUNT: usize>(given: [(&str, f64); COUNT]) -> PyResult<()> {
    match given.iter().find(|(_, value)| !value.is_finite()) {
        Some((name, value)) => Err(PyValueError::new_err(format!(
            "'{name}' is a finite number, not {}",
            if value.is_nan() { "nan".to_owned() } else { value.to_string() }
        ))),
        None => Ok(()),
    }
}

fn corner_refused() -> PyErr {
    PyTypeError::new_err(
        "a corner radius is one number, or four for the top left, top right, bottom right and bottom left corners, \
         each a number or (across, down)",
    )
}

/// One corner's radii, across and down, from a number or a pair.
fn corner(value: &Bound<'_, PyAny>) -> PyResult<Vec2> {
    if let Ok(radius) = value.extract::<f64>() {
        return Ok(Vec2::new(drawable_radius(radius)?, drawable_radius(radius)?));
    }
    let (across, down) = value.extract::<(f64, f64)>().map_err(|_| corner_refused())?;
    Ok(Vec2::new(drawable_radius(across)?, drawable_radius(down)?))
}

/// The largest a radius is taken as. Two of them still sum to a finite
/// number, so a corner given one, or given an infinite radius, takes all
/// the room its sides have once the corners are scaled down to fit.
const LARGEST_RADIUS: f64 = f64::MAX / 4.0;

/// One radius as a corner is drawn with it: its size whatever its sign, no
/// larger than [`LARGEST_RADIUS`], or a refusal of one that is not a number.
fn drawable_radius(radius: f64) -> PyResult<f64> {
    if radius.is_nan() {
        return Err(PyValueError::new_err("a corner radius is a number, not nan"));
    }
    Ok(radius.abs().min(LARGEST_RADIUS))
}

/// A rectangle with each corner a quarter of an ellipse, the corners
/// clockwise from the top left, scaled down together where the two on a
/// side do not fit it.
///
/// kurbo's `RoundedRect` has circular corners and cuts each radius to half
/// the shorter side on its own, so its elements are written here in the
/// order and at the tolerance it writes them, from elliptical arcs.
fn rounded(rect: Rect, radii: [Vec2; 4]) -> BezPath {
    let [top_left, top_right, bottom_right, bottom_left] = radii;
    let fits = [
        (rect.width(), top_left.x + top_right.x),
        (rect.width(), bottom_left.x + bottom_right.x),
        (rect.height(), top_left.y + bottom_left.y),
        (rect.height(), top_right.y + bottom_right.y),
    ]
    .into_iter()
    .filter(|(_, total)| *total > 0.0)
    .fold(1.0_f64, |fits, (side, total)| fits.min(side / total));
    let [top_left, top_right, bottom_right, bottom_left] = radii.map(|radius| radius * fits);
    let tolerance = outline_tolerance(rect);
    let quarter = |center: Point, radius: Vec2, quadrant: f64| {
        kurbo::Arc::new(center, radius, FRAC_PI_2 * quadrant, FRAC_PI_2, 0.0).append_iter(tolerance)
    };
    let mut path = BezPath::new();
    path.move_to((rect.x0, rect.y0 + top_left.y));
    path.extend(quarter(Point::new(rect.x0 + top_left.x, rect.y0 + top_left.y), top_left, 2.0));
    path.line_to((rect.x1 - top_right.x, rect.y0));
    path.extend(quarter(Point::new(rect.x1 - top_right.x, rect.y0 + top_right.y), top_right, 3.0));
    path.line_to((rect.x1, rect.y1 - bottom_right.y));
    path.extend(quarter(Point::new(rect.x1 - bottom_right.x, rect.y1 - bottom_right.y), bottom_right, 0.0));
    path.line_to((rect.x0 + bottom_left.x, rect.y1));
    path.extend(quarter(Point::new(rect.x0 + bottom_left.x, rect.y1 - bottom_left.y), bottom_left, 1.0));
    path.close_path();
    path
}
