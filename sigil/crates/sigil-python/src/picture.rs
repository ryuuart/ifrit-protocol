use std::f64::consts::FRAC_PI_2;

use kurbo::{
    Affine, BezPath, Cap, Circle, Join, Line, PathEl, Point, Rect, Shape, Stroke, Vec2,
};
use peniko::{BlendMode, Compose, Extend, Fill, ImageQuality, Mix};
use pyo3::buffer::{Element, PyBuffer};
use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict, PyString, PyTuple};
use sigil_picture::{Filter, Layer, Op, Paint, check_dashes, cpu, outline_tolerance};

use crate::convert::{affine, color, colors, refused, rows};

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

    /// A rectangle with rounded corners. `radius` is one radius for every
    /// corner, or four in the order top left, top right, bottom right,
    /// bottom left, each a number or `(across, down)` for a corner that is
    /// a quarter of an ellipse. Radii too large for the rectangle are all
    /// scaled down together until the two on every side fit it, as CSS
    /// scales a box's corners; radii that fit are drawn as given. However
    /// large a radius is, an infinite one too, it is scaled down so; one
    /// that is not a number is refused.
    #[staticmethod]
    fn rounded_rect(x: f64, y: f64, width: f64, height: f64, radius: &Bound<'_, PyAny>) -> PyResult<Self> {
        let radii = if let Ok(radius) = radius.extract::<f64>() {
            [Vec2::new(corner_radius(radius)?, corner_radius(radius)?); 4]
        } else {
            let corners = radius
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

    #[staticmethod]
    #[pyo3(signature = (points, closed=true))]
    fn polygon(points: Vec<(f64, f64)>, closed: bool) -> PyResult<Self> {
        let mut inner = BezPath::new();
        for (index, point) in points.into_iter().enumerate() {
            finite([("points", point.0), ("points", point.1)])?;
            if index == 0 {
                inner.move_to(point);
            } else {
                inner.line_to(point);
            }
        }
        if closed && !inner.is_empty() {
            inner.close_path();
        }
        Ok(Self { inner })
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

    fn quad_to(&mut self, cx: f64, cy: f64, x: f64, y: f64) -> PyResult<()> {
        self.started()?;
        finite([("cx", cx), ("cy", cy), ("x", x), ("y", y)])?;
        self.inner.quad_to((cx, cy), (x, y));
        Ok(())
    }

    fn curve_to(&mut self, c1x: f64, c1y: f64, c2x: f64, c2y: f64, x: f64, y: f64) -> PyResult<()> {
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

    /// The path's bounding box as `(left, top, right, bottom)`.
    fn bounds(&self) -> (f64, f64, f64, f64) {
        let bounds = self.inner.bounding_box();
        (bounds.x0, bounds.y0, bounds.x1, bounds.y1)
    }

    fn transformed(&self, transform: [f64; 6]) -> PyResult<Self> {
        finite(transform.map(|coefficient| ("transform", coefficient)))?;
        Ok(Self {
            inner: kurbo::Affine::new(transform) * &self.inner,
        })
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
    /// heading there, as `(x, y, angle)` with the angle in radians. A
    /// distance before the start or past the end is held at that end. Where
    /// a segment goes nowhere the heading is that of the nearest that does,
    /// and 0 on a path that goes nowhere at all.
    fn sample(&self, distance: f64) -> PyResult<(f64, f64, f64)> {
        sigil_picture::sample(&self.inner, distance)
            .map(|(point, heading)| (point.x, point.y, heading))
            .ok_or_else(|| PyValueError::new_err("an empty path has no points to sample"))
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
    /// gap)`: how far along the path it is, as `sample` counts it, and how
    /// far from the point given.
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

    fn started(&self) -> PyResult<()> {
        if self.inner.elements().is_empty() {
            return Err(PyValueError::new_err(
                "a path starts with move_to: there is no point to continue from yet",
            ));
        }
        Ok(())
    }
}

/// The two ends of each of many lines, from a buffer of numbers of any kind
/// an array holds, or from a sequence.
fn line_ends(ends: &Bound<'_, PyAny>) -> PyResult<Vec<[f64; 4]>> {
    const EXPECTED: &str = "'ends' is an array of (x0, y0, x1, y1), or of two points (x, y), a row for each line";
    let buffer = numbers::<f64>(ends, |number| number)
        .or_else(|| numbers::<f32>(ends, f64::from))
        .or_else(|| numbers::<i64>(ends, |number| number as f64))
        .or_else(|| numbers::<i32>(ends, f64::from));
    if let Some(read) = buffer {
        let (shape, numbers) = read?;
        if !numbers.is_empty() && !matches!(shape[..], [_, 4] | [_, 2, 2]) {
            return Err(PyValueError::new_err(format!("{EXPECTED}, not one of shape {shape:?}")));
        }
        return Ok(numbers.as_chunks().0.to_vec());
    }
    if let Ok(rows) = ends.extract::<Vec<[f64; 4]>>() {
        return Ok(rows);
    }
    let pairs = ends.extract::<Vec<[[f64; 2]; 2]>>().map_err(|_| PyTypeError::new_err(EXPECTED))?;
    Ok(pairs.into_iter().map(|[[x0, y0], [x1, y1]]| [x0, y0, x1, y1]).collect())
}

/// The shape and the numbers of a buffer of `T`, or `None` for anything else.
fn numbers<T: Element>(value: &Bound<'_, PyAny>, read: fn(T) -> f64) -> Option<PyResult<(Vec<usize>, Vec<f64>)>> {
    let buffer = PyBuffer::<T>::get(value).ok()?;
    let numbers = buffer.to_vec(value.py());
    Some(numbers.map(|numbers| (buffer.shape().to_vec(), numbers.into_iter().map(read).collect())))
}

/// Refuses the first number that is not finite, by the name of the argument
/// it was given as.
fn finite<const COUNT: usize>(given: [(&str, f64); COUNT]) -> PyResult<()> {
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
        return Ok(Vec2::new(corner_radius(radius)?, corner_radius(radius)?));
    }
    let (across, down) = value.extract::<(f64, f64)>().map_err(|_| corner_refused())?;
    Ok(Vec2::new(corner_radius(across)?, corner_radius(down)?))
}

/// The largest a radius is taken as. Two of them still sum to a finite
/// number, so a corner given one, or given an infinite radius, takes all
/// the room its sides have once the corners are scaled down to fit.
const LARGEST_RADIUS: f64 = f64::MAX / 4.0;

/// One radius as a corner is drawn with it: its size whatever its sign, no
/// larger than [`LARGEST_RADIUS`], or a refusal of one that is not a number.
fn corner_radius(radius: f64) -> PyResult<f64> {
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

/// A colour that changes across a shape.
///
/// `spread_method` says what lies before the first stop and past the last,
/// in the words SVG gives a gradient's `spreadMethod`: `pad` carries the end
/// colours on, `repeat` begins the colours again and `reflect` runs them
/// back and forth.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Gradient {
    pub(crate) inner: peniko::Gradient,
}

#[pymethods]
impl Gradient {
    /// Colours along the line from `(x0, y0)` to `(x1, y1)`. Each stop is
    /// `(offset, colour)` with the offset from 0 to 1.
    #[staticmethod]
    #[pyo3(signature = (x0, y0, x1, y1, stops, *, spread_method="pad"))]
    fn linear(
        x0: f64,
        y0: f64,
        x1: f64,
        y1: f64,
        stops: Vec<(f32, Bound<'_, PyAny>)>,
        spread_method: &str,
    ) -> PyResult<Self> {
        finite([("x0", x0), ("y0", y0), ("x1", x1), ("y1", y1)])?;
        Self::with(peniko::Gradient::new_linear((x0, y0), (x1, y1)), stops, spread_method)
    }

    /// Colours outward from a centre to a radius. `focus` is the point the
    /// first colour stands at, the centre when it is not said: the circle
    /// the last colour is reached at stays where it is, as with the `fx` and
    /// `fy` of SVG. From a focus outside the circle the colours fill the
    /// cone from it to the circle and nothing beside that.
    #[staticmethod]
    #[pyo3(signature = (x, y, radius, stops, *, focus=None, spread_method="pad"))]
    fn radial(
        x: f64,
        y: f64,
        radius: f32,
        stops: Vec<(f32, Bound<'_, PyAny>)>,
        focus: Option<(f64, f64)>,
        spread_method: &str,
    ) -> PyResult<Self> {
        let focus = focus.unwrap_or((x, y));
        finite([("x", x), ("y", y), ("radius", f64::from(radius)), ("focus", focus.0), ("focus", focus.1)])?;
        Self::with(peniko::Gradient::new_two_point_radial(focus, 0.0, (x, y), radius), stops, spread_method)
    }

    /// Colours around a centre from the angle `start` to `end`, in radians
    /// clockwise from the x axis, as a canvas's conic gradient counts them.
    /// The two may be said in any turn, so a whole one from any angle is
    /// `start` and `start + tau`, and an `end` before `start` runs the
    /// colours the other way. The rest of the turn is the last colour, but
    /// where the sweep lies between 0 and a whole turn each end's colour is
    /// carried on to the x axis.
    #[staticmethod]
    #[pyo3(signature = (x, y, start, end, stops, *, spread_method="pad"))]
    fn sweep(
        x: f64,
        y: f64,
        start: f32,
        end: f32,
        stops: Vec<(f32, Bound<'_, PyAny>)>,
        spread_method: &str,
    ) -> PyResult<Self> {
        finite([("x", x), ("y", y), ("start", f64::from(start)), ("end", f64::from(end))])?;
        Ok(Self {
            inner: sigil_picture::sweep(Point::new(x, y), start, end, &Self::stops(stops)?, extend(spread_method)?),
        })
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }
}

impl Gradient {
    fn with(gradient: peniko::Gradient, stops: Vec<(f32, Bound<'_, PyAny>)>, spread_method: &str) -> PyResult<Self> {
        Ok(Self {
            inner: gradient.with_extend(extend(spread_method)?).with_stops(Self::stops(stops)?.as_slice()),
        })
    }

    fn stops(stops: Vec<(f32, Bound<'_, PyAny>)>) -> PyResult<Vec<(f32, peniko::Color)>> {
        if stops.len() < 2 {
            return Err(PyValueError::new_err("a gradient needs at least two stops"));
        }
        let mut read = Vec::with_capacity(stops.len());
        for (offset, value) in &stops {
            finite([("stops", f64::from(*offset))])?;
            read.push((*offset, peniko::Color::from(color(value)?)));
        }
        Ok(read)
    }
}

/// What a paint does past its edge, by SVG's word for it.
fn extend(spread_method: &str) -> PyResult<Extend> {
    match spread_method {
        "pad" => Ok(Extend::Pad),
        "repeat" => Ok(Extend::Repeat),
        "reflect" => Ok(Extend::Reflect),
        other => Err(PyValueError::new_err(format!(
            "'{other}' is not a spread_method: use pad, repeat or reflect"
        ))),
    }
}

/// How an image is sampled, by CSS's word for it.
fn quality(image_rendering: &str) -> PyResult<ImageQuality> {
    match image_rendering {
        "auto" => Ok(ImageQuality::Medium),
        "pixelated" => Ok(ImageQuality::Low),
        other => Err(PyValueError::new_err(format!(
            "'{other}' is not an image_rendering: use auto or pixelated"
        ))),
    }
}

/// An image as a paint that says what it does past its own edge and how it
/// is sampled, made by `Image.pattern`.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Pattern {
    image: sigil_picture::Image,
    extend: Extend,
    quality: ImageQuality,
}

#[pymethods]
impl Pattern {
    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        let spread_method = match self.extend {
            Extend::Pad => "pad",
            Extend::Repeat => "repeat",
            Extend::Reflect => "reflect",
        };
        let image_rendering = if self.quality == ImageQuality::Low { "pixelated" } else { "auto" };
        format!(
            "Image({}x{}).pattern({spread_method:?}, image_rendering={image_rendering:?})",
            self.image.width(),
            self.image.height()
        )
    }
}

/// Pixels: straight-alpha RGBA, eight bits a channel, rows from the top.
#[pyclass(module = "sigil._native", frozen, from_py_object)]
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Image {
    pub(crate) inner: sigil_picture::Image,
}

#[pymethods]
impl Image {
    /// An image from its pixels, `width * height * 4` bytes. Anything that
    /// holds bytes as a buffer (`bytes`, a `bytearray`, a `memoryview`, an
    /// `array.array` of bytes, an array of NumPy's) is copied whole; any
    /// other sequence of numbers is read one at a time.
    #[staticmethod]
    fn from_rgba8(py: Python<'_>, width: u32, height: u32, data: &Bound<'_, PyAny>) -> PyResult<Self> {
        let pixels = match PyBuffer::<u8>::get(data) {
            Ok(buffer) => buffer.to_vec(py)?,
            Err(_) => data.extract::<Vec<u8>>().map_err(|_| {
                PyTypeError::new_err(format!(
                    "an image's pixels are bytes, or a buffer or sequence of numbers from 0 to 255, not {}",
                    data.get_type().name().map_or_else(|_| "that".to_owned(), |name| name.to_string())
                ))
            })?,
        };
        sigil_picture::Image::from_rgba8(width, height, pixels)
            .map(|inner| Self { inner })
            .map_err(refused)
    }

    #[staticmethod]
    fn from_png(data: &[u8]) -> PyResult<Self> {
        sigil_picture::Image::from_png(data)
            .map(|inner| Self { inner })
            .map_err(refused)
    }

    #[getter]
    fn width(&self) -> u32 {
        self.inner.width()
    }

    #[getter]
    fn height(&self) -> u32 {
        self.inner.height()
    }

    fn rgba8<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        PyBytes::new(py, self.inner.rgba8())
    }

    /// The image as PNG bytes. Other threads run while it is encoded.
    fn to_png<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        let encoded = py.detach(|| self.inner.to_png());
        PyBytes::new(py, &encoded)
    }

    /// The image as a paint that goes on past its own edge: `repeat` lays it
    /// again and again, `reflect` turns every other one over, and `pad`
    /// carries its edge on, as an image given as a paint itself does.
    /// `image_rendering` is `auto` to mix neighbouring pixels where the
    /// image is drawn at another size, or `pixelated` to show the nearest.
    #[pyo3(signature = (spread_method="repeat", *, image_rendering="auto"))]
    fn pattern(&self, spread_method: &str, image_rendering: &str) -> PyResult<Pattern> {
        Ok(Pattern {
            image: self.inner.clone(),
            extend: extend(spread_method)?,
            quality: quality(image_rendering)?,
        })
    }

    fn pixel(&self, x: u32, y: u32) -> PyResult<(u8, u8, u8, u8)> {
        if x >= self.inner.width() || y >= self.inner.height() {
            return Err(PyValueError::new_err(format!(
                "({x}, {y}) is outside an image of {} by {}",
                self.inner.width(),
                self.inner.height()
            )));
        }
        let [r, g, b, a] = self.inner.pixel(x, y);
        Ok((r, g, b, a))
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }

    fn __repr__(&self) -> String {
        format!("Image({}x{})", self.inner.width(), self.inner.height())
    }
}

/// What a shape is painted with: a colour, a gradient, an image, a pattern
/// of one, or
/// `(name, width, height)`, the texture a device is handed under a name,
/// laid over that many units from the shape's origin.
pub(crate) fn paint(value: &Bound<'_, PyAny>) -> PyResult<Paint> {
    if let Ok((name, width, height)) = value.extract::<(String, f64, f64)>() {
        return Ok(Paint::Surface { name, width, height });
    }
    if let Ok(gradient) = value.cast::<Gradient>() {
        return Ok(Paint::Gradient(gradient.get().inner.clone()));
    }
    if let Ok(image) = value.cast::<Image>() {
        return Ok(Paint::Image {
            image: image.get().inner.clone(),
            extend: Extend::Pad,
            quality: ImageQuality::Medium,
        });
    }
    if let Ok(pattern) = value.cast::<Pattern>() {
        let Pattern { image, extend, quality } = pattern.get().clone();
        return Ok(Paint::Image { image, extend, quality });
    }
    color(value).map(Paint::Solid).map_err(|problem| {
        // Text can only be a colour, so what is wrong with it is said.
        if value.is_instance_of::<PyString>() {
            return problem;
        }
        PyTypeError::new_err("a paint is a colour, a Gradient, an Image, a Pattern or a surface's name with its size")
    })
}

/// Refuses what a picture cannot be painted with, as recording a fill with
/// it would.
#[pyfunction]
pub(crate) fn check_paint(value: &Bound<'_, PyAny>) -> PyResult<()> {
    paint(value).map(drop)
}

/// A blend by its name. How the colours of a layer mix with what is
/// beneath goes by the names CSS gives `mix-blend-mode`; which of the two
/// shows where they overlap goes by the names a 2D canvas gives its
/// compositing operations, where the source is the layer and the
/// destination what is beneath it; `add` sums them.
fn blend(name: &str) -> PyResult<BlendMode> {
    let compose = match name {
        "add" => Some(Compose::Plus),
        "source-in" => Some(Compose::SrcIn),
        "source-out" => Some(Compose::SrcOut),
        "source-atop" => Some(Compose::SrcAtop),
        "destination-over" => Some(Compose::DestOver),
        "destination-in" => Some(Compose::DestIn),
        "destination-out" => Some(Compose::DestOut),
        "destination-atop" => Some(Compose::DestAtop),
        "xor" => Some(Compose::Xor),
        _ => None,
    };
    if let Some(compose) = compose {
        return Ok(BlendMode::new(Mix::Normal, compose));
    }
    let mix = match name {
        "normal" => Mix::Normal,
        "multiply" => Mix::Multiply,
        "screen" => Mix::Screen,
        "overlay" => Mix::Overlay,
        "darken" => Mix::Darken,
        "lighten" => Mix::Lighten,
        "color-dodge" => Mix::ColorDodge,
        "color-burn" => Mix::ColorBurn,
        "hard-light" => Mix::HardLight,
        "soft-light" => Mix::SoftLight,
        "difference" => Mix::Difference,
        "exclusion" => Mix::Exclusion,
        "hue" => Mix::Hue,
        "saturation" => Mix::Saturation,
        "color" => Mix::Color,
        "luminosity" => Mix::Luminosity,
        other => {
            return Err(PyValueError::new_err(format!(
                "'{other}' is not a blend: use a CSS mix-blend-mode name, a canvas compositing name such as \
                 'destination-out', or 'add'"
            )));
        }
    };
    Ok(BlendMode::new(mix, Compose::SrcOver))
}

/// A picture that counts every time it is reached to be changed, so that
/// whoever saw it at one count knows at the same count that it is as it
/// was, without reading it again.
#[derive(Clone, Debug, Default)]
pub(crate) struct Counted {
    picture: sigil_picture::Picture,
    edits: u64,
}

impl Counted {
    /// How many times the picture has been reached to be changed.
    pub(crate) fn edits(&self) -> u64 {
        self.edits
    }
}

impl From<sigil_picture::Picture> for Counted {
    fn from(picture: sigil_picture::Picture) -> Self {
        Self { picture, edits: 0 }
    }
}

impl PartialEq for Counted {
    fn eq(&self, other: &Self) -> bool {
        self.picture == other.picture
    }
}

impl std::ops::Deref for Counted {
    type Target = sigil_picture::Picture;

    fn deref(&self) -> &Self::Target {
        &self.picture
    }
}

impl std::ops::DerefMut for Counted {
    fn deref_mut(&mut self) -> &mut Self::Target {
        self.edits += 1;
        &mut self.picture
    }
}

/// A drawing recorded as a list of operations.
#[pyclass(module = "sigil._native", from_py_object)]
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Picture {
    pub(crate) inner: Counted,
}

#[pymethods]
impl Picture {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    #[pyo3(signature = (path, paint, transform=None, even_odd=false, paint_transform=None))]
    fn fill(
        &mut self,
        path: &Path,
        paint: &Bound<'_, PyAny>,
        transform: Option<[f64; 6]>,
        even_odd: bool,
        paint_transform: Option<[f64; 6]>,
    ) -> PyResult<()> {
        self.inner.record(Op::Fill {
            shape: path.inner.clone(),
            rule: if even_odd { Fill::EvenOdd } else { Fill::NonZero },
            paint: self::paint(paint)?,
            paint_transform: affine(paint_transform),
            transform: affine(transform),
        });
        Ok(())
    }

    #[pyo3(signature = (path, paint, width=1.0, transform=None, cap="butt", join="miter",
                        miter_limit=4.0, dash=None, dash_offset=0.0, paint_transform=None))]
    #[allow(clippy::too_many_arguments)]
    fn stroke(
        &mut self,
        path: &Path,
        paint: &Bound<'_, PyAny>,
        width: f64,
        transform: Option<[f64; 6]>,
        cap: &str,
        join: &str,
        miter_limit: f64,
        dash: Option<Vec<f64>>,
        dash_offset: f64,
        paint_transform: Option<[f64; 6]>,
    ) -> PyResult<()> {
        let cap = match cap {
            "butt" => Cap::Butt,
            "round" => Cap::Round,
            "square" => Cap::Square,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a line cap: use butt, round or square"
                )));
            }
        };
        let join = match join {
            "miter" => Join::Miter,
            "round" => Join::Round,
            "bevel" => Join::Bevel,
            other => {
                return Err(PyValueError::new_err(format!(
                    "'{other}' is not a line join: use miter, round or bevel"
                )));
            }
        };
        let mut stroke = Stroke::new(width)
            .with_caps(cap)
            .with_join(join)
            .with_miter_limit(miter_limit);
        if let Some(dash) = dash {
            stroke = stroke.with_dashes(dash_offset, dash);
        }
        check_dashes(&path.inner, &stroke).map_err(refused)?;
        self.inner.record(Op::Stroke {
            shape: path.inner.clone(),
            stroke,
            paint: self::paint(paint)?,
            paint_transform: affine(paint_transform),
            transform: affine(transform),
        });
        Ok(())
    }

    /// An image with its top-left corner on the origin, one pixel a unit,
    /// or the part of it inside `source`, `(x, y, width, height)` in its
    /// pixels, with that rectangle's top-left corner there.
    #[pyo3(signature = (image, transform=None, opacity=1.0, source=None, image_rendering="auto"))]
    fn image(
        &mut self,
        image: &Image,
        transform: Option<[f64; 6]>,
        opacity: f32,
        source: Option<[f64; 4]>,
        image_rendering: &str,
    ) -> PyResult<()> {
        let source = source
            .map(|[x, y, width, height]| {
                finite([("source", x), ("source", y), ("source", width), ("source", height)])?;
                Ok::<_, PyErr>(Rect::new(x, y, x + width, y + height))
            })
            .transpose()?;
        self.inner
            .image_part(&image.inner, source, quality(image_rendering)?, affine(transform), opacity);
        Ok(())
    }

    /// `mark` drawn at many places as one operation. `places` is a buffer
    /// of 64-bit numbers, six a place, the coefficients of the transform
    /// from the mark's units to those `transform` places. `fills` and
    /// `strokes` are buffers of 32-bit numbers, four a place: the colour
    /// what the mark fills, or strokes, has there in place of its own.
    /// `opacities`, one 32-bit number a place, multiply those of its images,
    /// and `tints`, laid out as `fills` is, all the colours it paints.
    /// With `even_strokes` a place moves the outline of a stroke and leaves
    /// its width and its paint as they are where the mark is placed.
    /// `blend` is how each mark meets what is beneath it, the marks before
    /// it among that, by a name `push` takes.
    #[pyo3(signature = (mark, places, transform=None, fills=None, strokes=None, opacities=None, tints=None,
                        even_strokes=false, blend="normal"))]
    #[allow(clippy::too_many_arguments)]
    fn instances(
        &mut self,
        py: Python<'_>,
        mark: &Picture,
        places: PyBuffer<f64>,
        transform: Option<[f64; 6]>,
        fills: Option<PyBuffer<f32>>,
        strokes: Option<PyBuffer<f32>>,
        opacities: Option<PyBuffer<f32>>,
        tints: Option<PyBuffer<f32>>,
        even_strokes: bool,
        blend: &str,
    ) -> PyResult<()> {
        let places: Vec<Affine> = rows("places", py, &places)?.into_iter().map(Affine::new).collect();
        let mut instances = sigil_picture::Instances::new(
            &mark.inner,
            places,
            fills.map(|fills| colors("fills", py, &fills)).transpose()?,
            strokes.map(|strokes| colors("strokes", py, &strokes)).transpose()?,
            affine(transform),
        )
        .map_err(refused)?;
        if let Some(opacities) = opacities {
            instances = instances.with_opacities(opacities.to_vec(py)?).map_err(refused)?;
        }
        if let Some(tints) = tints {
            instances = instances.with_tints(colors("tints", py, &tints)?).map_err(refused)?;
        }
        if even_strokes {
            instances = instances.with_even_strokes();
        }
        instances = instances.with_blend(self::blend(blend)?).map_err(refused)?;
        if !instances.is_empty() {
            self.inner.record(Op::Instances(instances));
        }
        Ok(())
    }

    /// The texture a device is handed under `name`, laid over the rectangle
    /// from the origin to `(width, height)`.
    #[pyo3(signature = (name, width, height, transform=None, opacity=1.0))]
    fn surface(&mut self, name: &str, width: f64, height: f64, transform: Option<[f64; 6]>, opacity: f32) {
        self.inner.surface(name, width, height, affine(transform), opacity);
    }

    /// The names of the surfaces this picture shows, each once, in the
    /// order they are first shown.
    fn surfaces(&self) -> Vec<String> {
        self.inner.surfaces()
    }

    /// Gives each surface named by a key of `names` the name it maps to.
    fn rename_surfaces(&mut self, names: std::collections::HashMap<String, String>) {
        self.inner.rename_surfaces(&names);
    }

    /// A rounded rectangle blurred in closed form: a soft shadow with no
    /// offscreen pass. `within` is an outline the shadow is confined to,
    /// filled by the non-zero rule. With `inverted` the shadow is everything
    /// but the rectangle, falling off inwards, as a shadow cast into a box
    /// is; it needs `within` to bound it.
    #[pyo3(signature = (x, y, width, height, radius, sigma, color, transform=None, within=None, inverted=false))]
    #[allow(clippy::too_many_arguments)]
    fn blurred_rect(
        &mut self,
        x: f64,
        y: f64,
        width: f64,
        height: f64,
        radius: f64,
        sigma: f64,
        color: &Bound<'_, PyAny>,
        transform: Option<[f64; 6]>,
        within: Option<&Path>,
        inverted: bool,
    ) -> PyResult<()> {
        if inverted && within.is_none() {
            return Err(PyValueError::new_err(
                "an inverted blurred rectangle covers everything outside it: give `within` to bound it",
            ));
        }
        self.inner.record(Op::BlurredRect {
            rect: Rect::new(x, y, x + width, y + height),
            radius,
            sigma: sigma.max(0.01),
            color: self::color(color)?,
            within: within.map(|path| path.inner.clone()),
            inverted,
            transform: affine(transform),
        });
        Ok(())
    }

    /// Opens a layer: what is drawn until the matching `pop` is drawn apart
    /// and composited as one. `shadow` is `(dx, dy, sigma, colour)`.
    #[pyo3(signature = (clip=None, transform=None, opacity=1.0, blend="normal", blur=None, shadow=None))]
    fn push(
        &mut self,
        clip: Option<&Path>,
        transform: Option<[f64; 6]>,
        opacity: f32,
        blend: &str,
        blur: Option<f32>,
        shadow: Option<(f32, f32, f32, Bound<'_, PyAny>)>,
    ) -> PyResult<()> {
        if !opacity.is_finite() {
            return Err(PyValueError::new_err(format!("'opacity' of a layer is a finite number, not {opacity}")));
        }
        let sigma = blur.or(shadow.as_ref().map(|shadow| shadow.2)).unwrap_or(0.0);
        if !(sigma.is_finite() && sigma >= 0.0) {
            let name = if blur.is_some() { "blur" } else { "shadow" };
            return Err(PyValueError::new_err(format!("'{name}' of a layer is a blur of 0 or more, not {sigma}")));
        }
        let filter = match (blur, shadow) {
            (Some(_), Some(_)) => {
                return Err(PyValueError::new_err(
                    "a layer takes one filter: nest two layers for a blur and a shadow",
                ));
            }
            (Some(sigma), None) => Some(Filter::Blur { sigma }),
            (None, Some((dx, dy, sigma, color))) => Some(Filter::DropShadow {
                dx,
                dy,
                sigma,
                color: self::color(&color)?,
            }),
            (None, None) => None,
        };
        self.inner.push(Layer {
            clip: clip.map(|clip| clip.inner.clone()),
            transform: affine(transform),
            blend: self::blend(blend)?,
            opacity: opacity.clamp(0.0, 1.0),
            filter,
        });
        Ok(())
    }

    fn pop(&mut self) {
        self.inner.pop();
    }

    /// Records another picture inside this one, under `transform`.
    #[pyo3(signature = (other, transform=None))]
    fn append(&mut self, other: &Picture, transform: Option<[f64; 6]>) {
        self.inner.append(&other.inner, affine(transform));
    }

    /// A rectangle `(left, top, right, bottom)` in the picture's units
    /// outside which drawing it changes no pixel, at any scale, or `None`
    /// when it changes none. It may be larger than the ink, never smaller;
    /// a side is infinite where the picture can change pixels without
    /// bound. Worked out once, and kept until the picture changes.
    fn ink_bounds(&self) -> Option<(f64, f64, f64, f64)> {
        self.inner
            .ink_bounds()
            .map(|bounds| (bounds.x0, bounds.y0, bounds.x1, bounds.y1))
    }

    /// What the picture drawn alone into a texture is, at `scale` pixels a
    /// unit: the pixels it covers from its origin, `(left, top, right,
    /// bottom)`, what the texture's corner is a multiple of on the frame,
    /// and what drawing the picture costs in glyphs, as one row of six.
    /// `None` when a texture of it cannot stand for it.
    fn alone(&self, scale: f64) -> Option<(i64, i64, i64, i64, u32, f64)> {
        self.inner.alone(scale).map(|alone| {
            let covers = alone.covers;
            let [left, top, right, bottom] = [covers.x0, covers.y0, covers.x1, covers.y1].map(|side| side as i64);
            (left, top, right, bottom, alone.corner, alone.cost)
        })
    }

    /// This picture with each surface named in `pictures` drawn from the
    /// picture it maps to instead, under the surface's transform and
    /// opacity, whole. A surface used as a paint is left as it is.
    fn with_surfaces(&self, pictures: std::collections::HashMap<String, PyRef<'_, Picture>>) -> Self {
        Self {
            inner: self
                .inner
                .with_surfaces(|name| pictures.get(name).map(|picture| &*picture.inner))
                .into(),
        }
    }

    /// The picture as text, one line an operation.
    fn transcript(&self) -> String {
        self.inner.transcript()
    }

    fn copy(&self) -> Self {
        self.clone()
    }

    fn __len__(&self) -> usize {
        self.inner.ops().len()
    }

    fn __eq__(&self, other: &Self) -> bool {
        self == other
    }
}

/// Rasterises a picture on the CPU. With `reference` the result is the
/// same bytes on every machine, which is what a plate is compared against;
/// without it the machine's vector instructions and cores are used.
#[pyfunction]
#[pyo3(signature = (picture, width, height, scale=1.0, background=None, reference=true))]
pub(crate) fn render_cpu(
    py: Python<'_>,
    picture: &Picture,
    width: f64,
    height: f64,
    scale: f64,
    background: Option<&Bound<'_, PyAny>>,
    reference: bool,
) -> PyResult<Image> {
    let options = cpu::Options {
        scale,
        background: background.map(color).transpose()?,
        precision: if reference { cpu::Precision::Reference } else { cpu::Precision::Fast },
    };
    let picture = picture.inner.clone();
    py.detach(move || cpu::render(&picture, width, height, &options))
        .map(|inner| Image { inner })
        .map_err(refused)
}

/// Compares a candidate image with a reference, pixel by pixel, sorted by
/// the kind of pixel a difference lands on: `clear` where the reference is
/// empty, `graze` on edges both images agree are edges, `content`
/// everywhere else. Each bucket reports `pixels`, `differing`, `max` and
/// `mean`.
#[pyfunction]
pub(crate) fn compare_images<'py>(
    py: Python<'py>,
    reference: &Image,
    candidate: &Image,
) -> PyResult<Bound<'py, PyDict>> {
    let comparison =
        sigil_picture::compare(&reference.inner, &candidate.inner).map_err(refused)?;
    let report = PyDict::new(py);
    for (name, bucket) in [
        ("clear", &comparison.clear),
        ("graze", &comparison.graze),
        ("content", &comparison.content),
    ] {
        let entry = PyDict::new(py);
        entry.set_item("pixels", bucket.pixels)?;
        entry.set_item("differing", bucket.differing)?;
        entry.set_item("max", bucket.max)?;
        entry.set_item("mean", bucket.mean)?;
        report.set_item(name, entry)?;
    }
    report.set_item("identical", comparison.identical())?;
    Ok(report)
}
