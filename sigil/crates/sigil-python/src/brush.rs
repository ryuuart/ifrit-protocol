use pyo3::buffer::PyBuffer;
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use sigil_brush::{Drive, Hatch, Input, ScatterOver, Spacing, Stroke};

use crate::convert::refused;
use crate::outline::Path;

/// A drive as an object with its attributes says it.
#[derive(FromPyObject)]
pub(crate) struct Driven {
    input: String,
    factors: Vec<f64>,
    over: (f64, f64),
}

/// A brush as an object with its attributes says it.
#[derive(FromPyObject)]
pub(crate) struct Settings {
    size: f64,
    dab: f64,
    /// The spacing, and whether it is in units and not a share of the dab.
    #[pyo3(attribute("_spaced"))]
    spacing: (f64, bool),
    jitter: f64,
    count: usize,
    bristles: usize,
    scatter: f64,
    scatter_over: String,
    offset: f64,
    density: f64,
    streak: f64,
    flow: f64,
    roundness: f64,
    rotate: f64,
    follow: bool,
    pressure: Vec<f64>,
    size_by: Vec<Driven>,
    dab_by: Vec<Driven>,
    spacing_by: Vec<Driven>,
    offset_by: Vec<Driven>,
    scatter_by: Vec<Driven>,
    density_by: Vec<Driven>,
    flow_by: Vec<Driven>,
    roundness_by: Vec<Driven>,
    rotate_by: Vec<Driven>,
}

fn drives(given: Vec<Driven>) -> PyResult<Vec<Drive>> {
    given
        .into_iter()
        .map(|drive| {
            let input = Input::parse(&drive.input).map_err(refused)?;
            Ok(Drive { input, factors: drive.factors, over: drive.over })
        })
        .collect()
}

impl Settings {
    fn brush(self) -> PyResult<sigil_brush::Brush> {
        Ok(sigil_brush::Brush {
            size: self.size,
            dab: self.dab,
            spacing: match self.spacing {
                (share, false) => Spacing::Share(share),
                (units, true) => Spacing::Units(units),
            },
            jitter: self.jitter,
            count: self.count,
            bristles: self.bristles,
            scatter: self.scatter,
            scatter_over: ScatterOver::parse(&self.scatter_over).map_err(refused)?,
            offset: self.offset,
            density: self.density,
            streak: self.streak,
            flow: self.flow,
            roundness: self.roundness,
            rotate: self.rotate,
            follow: self.follow,
            pressure: self.pressure,
            size_by: drives(self.size_by)?,
            dab_by: drives(self.dab_by)?,
            spacing_by: drives(self.spacing_by)?,
            offset_by: drives(self.offset_by)?,
            scatter_by: drives(self.scatter_by)?,
            density_by: drives(self.density_by)?,
            flow_by: drives(self.flow_by)?,
            roundness_by: drives(self.roundness_by)?,
            rotate_by: drives(self.rotate_by)?,
        })
    }
}

/// What was observed along a path: the pressure, speed, tilt, azimuth,
/// twist and seconds, and the distances they stand at.
type Hand = [PyBuffer<f64>; 7];

fn stroke(py: Python<'_>, hand: Hand, seed: u64, part: (f64, f64)) -> PyResult<Stroke> {
    let [pressure, speed, tilt, azimuth, twist, seconds, at] = hand;
    Ok(Stroke {
        pressure: pressure.to_vec(py)?,
        speed: speed.to_vec(py)?,
        tilt: tilt.to_vec(py)?,
        azimuth: azimuth.to_vec(py)?,
        twist: twist.to_vec(py)?,
        seconds: seconds.to_vec(py)?,
        at: at.to_vec(py)?,
        seed,
        part,
    })
}

/// The bytes of numbers, eight a number, in the machine's order.
fn bytes<'py>(py: Python<'py>, numbers: impl Iterator<Item = f64>) -> Bound<'py, PyBytes> {
    PyBytes::new(py, &numbers.flat_map(f64::to_ne_bytes).collect::<Vec<u8>>())
}

/// A brush's places, turns, sizes and opacities, each as bytes.
type Laid<'py> = (Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>);

/// Refuses a brush no dab can be laid by, naming the setting.
#[pyfunction]
pub(crate) fn check_brush(brush: Settings) -> PyResult<()> {
    brush.brush()?.check().map_err(refused)
}

/// The dabs `brush` lays along `path`, each list as the bytes of 64-bit
/// floats: `(x, y)` a dab, a turn in radians, `(across, down)` and an
/// opacity. `brush` is a `sigil.brush.Brush`, read by its attributes, and
/// `hand` is what was observed along the path, as buffers of 64-bit floats:
/// the pressure, speed, tilt, azimuth, twist and seconds, and the distances
/// they stand at. An empty one was not observed.
#[pyfunction]
pub(crate) fn lay_dabs<'py>(
    py: Python<'py>,
    path: PyRef<'py, Path>,
    brush: Settings,
    hand: Hand,
    seed: u64,
    part: (f64, f64),
) -> PyResult<Laid<'py>> {
    let brush = brush.brush()?;
    let stroke = stroke(py, hand, seed, part)?;
    let path = &path.inner;
    let dabs = py.detach(|| sigil_brush::lay(path, &brush, &stroke)).map_err(refused)?;
    Ok((
        bytes(py, dabs.positions.into_iter().flatten()),
        bytes(py, dabs.rotations.into_iter()),
        bytes(py, dabs.scales.into_iter().flatten()),
        bytes(py, dabs.opacities.into_iter().map(f64::from)),
    ))
}

/// Lines side by side cut to what `region` fills, each a subpath: `spacing`
/// apart, or standing across the region by several of them, running at
/// `angle` radians, with each end moved aside by as much as `jitter` of the
/// spacing.
#[pyfunction]
pub(crate) fn hatch_path(
    py: Python<'_>,
    region: PyRef<'_, Path>,
    spacing: Vec<f64>,
    angle: f64,
    jitter: f64,
    seed: u64,
    even_odd: bool,
) -> PyResult<Path> {
    let region = &region.inner;
    let lines = Hatch { spacing, angle, jitter, seed, even_odd };
    let inner = py.detach(|| sigil_brush::hatch(region, &lines)).map_err(refused)?;
    Ok(Path { inner })
}

/// The outline of a band along `path`, `width` wide, or as wide along it as
/// several of them say, times what each of `width_by` answers. `hand` is
/// what was observed along the path, as `lay_dabs` takes it.
#[pyfunction]
pub(crate) fn ribbon_path(
    py: Python<'_>,
    path: PyRef<'_, Path>,
    width: Vec<f64>,
    width_by: Vec<Driven>,
    hand: Hand,
    part: (f64, f64),
) -> PyResult<Path> {
    let stroke = stroke(py, hand, 0, part)?;
    let width_by = drives(width_by)?;
    let path = &path.inner;
    let inner = py.detach(|| sigil_brush::ribbon(path, &width, &width_by, &stroke)).map_err(refused)?;
    Ok(Path { inner })
}
