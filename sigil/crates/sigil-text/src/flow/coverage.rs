//! An image's own alpha as a shape text stands off.
//!
//! The image is resolved inside a box in flow coordinates, a pixel inside
//! where its alpha passes a threshold. Pixels have no outline to grow, so
//! the margin is read off a distance field over the coverage: everything
//! within the margin of a covered pixel is occupied, which is a disc's
//! growth of the ink.

use std::fmt;
use std::ops::Range;
use std::sync::{Arc, Mutex, PoisonError};

use sigil_picture::Image;
use sigil_picture::kurbo::Rect;

use crate::flow::distance_field::DistanceField;
use crate::flow::{Axis, FlowShape};

/// The longest side a coverage raster may have, in pixels. A raster has
/// one pixel a unit of layout, so its staircase is finer than any standoff
/// it measures, until a very large shape would ask for a very large
/// raster.
pub const LARGEST_RASTER: f64 = 2048.0;

/// An image's alpha, standing inside `bounds`.
pub struct Coverage {
    image: Image,
    bounds: Rect,
    threshold: f32,
    /// The raster built for the last margin asked about, rebuilt when a
    /// margin needs another whole pixel.
    raster: Mutex<Option<Arc<Raster>>>,
}

/// The coverage of the image grown to cover one margin, and its field.
struct Raster {
    /// The margin rounded up to a whole unit this raster leaves room for.
    margin: f64,
    /// Where the raster stands in flow coordinates.
    area: Rect,
    /// Raster pixels a unit of layout.
    scale: f64,
    field: DistanceField,
}

impl Coverage {
    /// `image` stretched over `bounds`, a pixel inside where its alpha is
    /// greater than `threshold`, a fraction of full opacity. At 0.5 the
    /// edge is where an unantialiased rasteriser would put it; a higher
    /// threshold admits words further into a soft edge.
    pub fn new(image: Image, bounds: Rect, threshold: f32) -> Self {
        Self {
            image,
            bounds: bounds.abs(),
            threshold,
            raster: Mutex::new(None),
        }
    }

    pub fn image(&self) -> &Image {
        &self.image
    }

    pub fn threshold(&self) -> f32 {
        self.threshold
    }

    /// The raster for `margin`, built when the one kept was built for
    /// another whole margin. An animating standoff rebuilds a few times
    /// rather than every frame.
    fn raster(&self, margin: f64) -> Option<Arc<Raster>> {
        let wanted = margin.max(0.0).ceil();
        let mut kept = self.raster.lock().unwrap_or_else(PoisonError::into_inner);
        if let Some(raster) = kept.as_ref().filter(|raster| raster.margin == wanted) {
            return Some(raster.clone());
        }
        let raster = self.rasterise(wanted).map(Arc::new);
        kept.clone_from(&raster);
        raster
    }

    /// The image drawn into an alpha raster round its bounds grown by
    /// `margin` and a pixel, thresholded, and measured.
    fn rasterise(&self, margin: f64) -> Option<Raster> {
        let area = self.bounds.inflate(margin + 1.0, margin + 1.0);
        if area.width() <= 0.0 || area.height() <= 0.0 {
            return None;
        }
        let scale = (LARGEST_RASTER / area.width().max(area.height()).max(1.0)).min(1.0);
        let width = ((area.width() * scale).ceil() as usize).max(1);
        let height = ((area.height() * scale).ceil() as usize).max(1);
        let cutoff = self.threshold.clamp(0.0, 1.0) * 255.0;
        let mut covered = vec![false; width * height];
        for (row, line) in covered.chunks_exact_mut(width).enumerate() {
            let y = area.y0 + (row as f64 + 0.5) / scale;
            for (column, pixel) in line.iter_mut().enumerate() {
                let x = area.x0 + (column as f64 + 0.5) / scale;
                *pixel = f32::from(self.alpha_at(x, y)) > cutoff;
            }
        }
        Some(Raster {
            margin,
            area,
            scale,
            field: DistanceField::of(&covered, width, height),
        })
    }

    /// The image's alpha at the flow point (`x`, `y`): sampled between its
    /// four nearest pixels and held at its edges inside the bounds, and
    /// nothing outside them.
    fn alpha_at(&self, x: f64, y: f64) -> u8 {
        let bounds = self.bounds;
        let (columns, rows) = (self.image.width(), self.image.height());
        if columns == 0 || rows == 0 || x < bounds.x0 || x >= bounds.x1 || y < bounds.y0 || y >= bounds.y1 {
            return 0;
        }
        // The pixel centres stand half a pixel in from the image's edges.
        let u = (x - bounds.x0) * f64::from(columns) / bounds.width() - 0.5;
        let v = (y - bounds.y0) * f64::from(rows) / bounds.height() - 0.5;
        let alpha = |column: f64, row: f64| {
            let column = column.clamp(0.0, f64::from(columns - 1)) as u32;
            let row = row.clamp(0.0, f64::from(rows - 1)) as u32;
            f64::from(self.image.pixel(column, row)[3])
        };
        let (left, top) = (u.floor(), v.floor());
        let (across, down) = (u - left, v - top);
        let upper = alpha(left, top) * (1.0 - across) + alpha(left + 1.0, top) * across;
        let lower = alpha(left, top + 1.0) * (1.0 - across) + alpha(left + 1.0, top + 1.0) * across;
        (upper * (1.0 - down) + lower * down).round() as u8
    }
}

impl FlowShape for Coverage {
    fn occupied(&self, axis: Axis, band: Range<f64>, margin: f64) -> Vec<Range<f64>> {
        let Some(raster) = self.raster(margin) else {
            return Vec::new();
        };
        let field = &raster.field;
        let scale = raster.scale;
        let reach = (margin * scale) as f32;
        let columns = axis == Axis::Columns;
        // The band runs across the raster; the answer runs along it.
        let (across_count, along_count) = if columns {
            (field.width, field.height)
        } else {
            (field.height, field.width)
        };
        let across_origin = axis.across(raster.area.origin());
        let along_origin = axis.along(raster.area.origin());
        let first = ((band.start - across_origin) * scale).floor().max(0.0) as usize;
        let last = ((band.end - across_origin) * scale)
            .ceil()
            .min(across_count as f64 - 1.0);
        let distance = |along: usize, across: usize| {
            if columns {
                field.at(across, along)
            } else {
                field.at(along, across)
            }
        };
        let place = |along: usize| along_origin + along as f64 / scale;
        let mut occupied = Vec::new();
        let mut run_start = None;
        for along in 0..along_count {
            let covered = last >= 0.0 && (first..=last as usize).any(|across| distance(along, across) <= reach);
            match (run_start, covered) {
                (None, true) => run_start = Some(along),
                (Some(start), false) => {
                    occupied.push(place(start)..place(along));
                    run_start = None;
                }
                _ => {}
            }
        }
        if let Some(start) = run_start {
            occupied.push(place(start)..place(along_count));
        }
        occupied
    }

    fn bounds(&self) -> Rect {
        self.bounds
    }
}

impl Clone for Coverage {
    fn clone(&self) -> Self {
        let kept = self.raster.lock().unwrap_or_else(PoisonError::into_inner).clone();
        Self {
            image: self.image.clone(),
            bounds: self.bounds,
            threshold: self.threshold,
            raster: Mutex::new(kept),
        }
    }
}

/// Two coverages are equal when they read the same image in the same
/// place at the same threshold; what either has measured is not compared.
impl PartialEq for Coverage {
    fn eq(&self, other: &Self) -> bool {
        self.image == other.image && self.bounds == other.bounds && self.threshold == other.threshold
    }
}

impl fmt::Debug for Coverage {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("Coverage")
            .field("image", &self.image)
            .field("bounds", &self.bounds)
            .field("threshold", &self.threshold)
            .finish()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// An image `width` by `height` opaque in the pixels `ink` says.
    fn stencil(width: u32, height: u32, ink: impl Fn(u32, u32) -> bool) -> Image {
        let rgba = (0..height)
            .flat_map(|y| (0..width).map(move |x| (x, y)))
            .flat_map(|(x, y)| [0, 0, 0, if ink(x, y) { 255 } else { 0 }])
            .collect();
        Image::from_rgba8(width, height, rgba).unwrap()
    }

    #[test]
    fn a_square_of_ink_occupies_its_own_stretch_of_a_band_through_it() {
        let image = stencil(10, 10, |x, y| (3..7).contains(&x) && (3..7).contains(&y));
        let shape = Coverage::new(image, Rect::new(0.0, 0.0, 100.0, 100.0), 0.5);
        let through = shape.occupied(Axis::Lines, 45.0..55.0, 0.0);
        assert_eq!(through.len(), 1);
        assert!(
            (through[0].start - 30.0).abs() <= 1.0 && (through[0].end - 70.0).abs() <= 1.0,
            "{through:?}"
        );
        assert!(shape.occupied(Axis::Lines, 5.0..15.0, 0.0).is_empty());
    }

    #[test]
    fn a_margin_grows_the_ink_by_a_disc() {
        // A pixel of image a unit of layout, so the corner is not softened
        // by sampling between pixels.
        let image = stencil(100, 100, |x, y| (30..70).contains(&x) && (30..70).contains(&y));
        let shape = Coverage::new(image, Rect::new(0.0, 0.0, 100.0, 100.0), 0.5);
        let beside = shape.occupied(Axis::Lines, 45.0..55.0, 10.0);
        assert!(
            (beside[0].start - 20.0).abs() <= 1.0 && (beside[0].end - 80.0).abs() <= 1.0,
            "{beside:?}"
        );
        // Eight above the ink, the disc reaches six along past its corner.
        let above = shape.occupied(Axis::Lines, 21.0..22.0, 10.0);
        assert!(
            (above[0].start - 24.0).abs() <= 1.5 && (above[0].end - 76.0).abs() <= 1.5,
            "{above:?}"
        );
    }
}
