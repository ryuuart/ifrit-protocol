//! Which pixels of a frame a region of it is.

use pyo3::prelude::*;
use sigil_core::Part;

use crate::convert::refused;

/// The part of a frame `width` by `height` units that a region of it is,
/// where one is given: its left, its top, its width and its height.
pub(crate) fn part(region: Option<[f64; 4]>, width: f64, height: f64, scale: f64) -> PyResult<Option<Part>> {
    region.map(|region| Part::of(region, (width, height), scale)).transpose().map_err(refused)
}

/// The pixels a region of a frame `width` by `height` units is, at `scale`
/// pixels a unit: how many of the frame's are left of it and above it, and how
/// many it has across and down.
#[pyfunction]
pub(crate) fn part_of(region: [f64; 4], width: f64, height: f64, scale: f64) -> PyResult<(u32, u32, u32, u32)> {
    let part = Part::of(region, (width, height), scale).map_err(refused)?;
    Ok((part.left, part.top, part.width, part.height))
}

/// How many pixels a unit makes a region from `left` on and `across` units
/// wide `pixels` pixels wide.
#[pyfunction]
pub(crate) fn scale_for_width(left: f64, across: f64, pixels: u32) -> f64 {
    Part::scale_for_width(left, across, pixels)
}
