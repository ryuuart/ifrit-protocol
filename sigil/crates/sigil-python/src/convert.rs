//! Python values read as the primitives' vocabulary.

use std::sync::Arc;

use kurbo::Affine;
use pyo3::buffer::{Element, PyBuffer};
use pyo3::exceptions::{PyRuntimeError, PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyString;
use sigil_core::{Color, Part};

/// A refusal of what the caller wrote.
pub(crate) fn refused(error: sigil_core::Error) -> PyErr {
    PyValueError::new_err(error.message().to_owned())
}

/// A failure of the machine, not of what the caller wrote.
pub(crate) fn failed(error: sigil_core::Error) -> PyErr {
    PyRuntimeError::new_err(error.message().to_owned())
}

/// The part of a frame `width` by `height` units that a region of it is,
/// where one is given: its left, its top, its width and its height.
pub(crate) fn part(region: Option<[f64; 4]>, width: f64, height: f64, scale: f64) -> PyResult<Option<Part>> {
    region.map(|region| Part::of(region, (width, height), scale)).transpose().map_err(refused)
}

/// A colour: CSS text, or three or four numbers from 0 to 1 as straight
/// red, green, blue and alpha.
pub(crate) fn color(value: &Bound<'_, PyAny>) -> PyResult<Color> {
    if let Ok(text) = value.cast::<PyString>() {
        return Color::parse(text.to_str()?).map_err(refused);
    }
    if let Ok((r, g, b, a)) = value.extract::<(f32, f32, f32, f32)>() {
        return Ok(Color::rgba(r, g, b, a));
    }
    if let Ok((r, g, b)) = value.extract::<(f32, f32, f32)>() {
        return Ok(Color::rgb(r, g, b));
    }
    Err(PyTypeError::new_err(
        "a colour is CSS text, or three or four numbers from 0 to 1",
    ))
}

/// The numbers of a buffer taken `COLUMNS` at a time, whatever its shape.
pub(crate) fn rows<T: Element, const COLUMNS: usize>(
    name: &str,
    py: Python<'_>,
    buffer: &PyBuffer<T>,
) -> PyResult<Vec<[T; COLUMNS]>> {
    let numbers = buffer.to_vec(py)?;
    let (rows, rest) = numbers.as_chunks::<COLUMNS>();
    if !rest.is_empty() {
        return Err(PyValueError::new_err(format!("'{name}' holds {COLUMNS} numbers a place, not {} in all", numbers.len())));
    }
    Ok(rows.to_vec())
}

/// A buffer of colours: straight red, green, blue and alpha for each.
pub(crate) fn colors(name: &str, py: Python<'_>, buffer: &PyBuffer<f32>) -> PyResult<Vec<Color>> {
    let colors = rows::<_, 4>(name, py, buffer)?;
    Ok(colors.into_iter().map(|[r, g, b, a]| Color::rgba(r, g, b, a)).collect())
}

/// A transform as its six coefficients, or the identity when none is given.
pub(crate) fn affine(coefficients: Option<[f64; 6]>) -> Affine {
    coefficients.map_or(Affine::IDENTITY, Affine::new)
}

/// Reads CSS colour text into straight red, green, blue and alpha.
#[pyfunction]
pub(crate) fn parse_color(text: &str) -> PyResult<(f32, f32, f32, f32)> {
    let color = Color::parse(text).map_err(refused)?;
    Ok((color.r, color.g, color.b, color.a))
}

/// Reads a CSS time such as `300ms` or `1.5s` into seconds.
#[pyfunction]
pub(crate) fn parse_duration(text: &str) -> PyResult<f64> {
    sigil_core::parse_duration(text).map_err(refused)
}

/// Routes what the primitives report to `reporter(source, message)`, or back
/// to standard error when given `None`.
#[pyfunction]
#[pyo3(signature = (reporter=None))]
pub(crate) fn set_reporter(reporter: Option<Py<PyAny>>) {
    sigil_core::set_reporter(reporter.map(|reporter| {
        let reporter: sigil_core::Reporter = Arc::new(move |source: &str, message: &str| {
            Python::attach(|py| {
                if let Err(problem) = reporter.call1(py, (source, message)) {
                    problem.print(py);
                }
            });
        });
        reporter
    }));
}
