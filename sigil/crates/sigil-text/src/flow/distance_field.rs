//! How far every pixel of a raster is from the nearest covered one.
//!
//! The exact Euclidean distance, so "within m of the ink" is a disc's
//! growth of the ink and not a square's. It is two passes of one
//! transform, along every row and then down every column, each linear in
//! the length of the line.

/// Squared distance standing for "no covered pixel on this line yet": far
/// beyond any raster, with room left to add to it.
const UNREACHED: f32 = f32::MAX * 0.25;

/// The distance in pixels from every pixel to the nearest covered one,
/// row by row.
#[derive(Clone, PartialEq)]
pub(crate) struct DistanceField {
    pub(crate) width: usize,
    pub(crate) height: usize,
    distance: Vec<f32>,
}

impl DistanceField {
    /// What a pixel answers when nothing on the raster is covered, or when
    /// it lies off the raster: further than any distance the raster holds.
    pub(crate) const OUTSIDE: f32 = 1e30;

    /// The field over `covered`, a raster `width` wide given row by row.
    pub(crate) fn of(covered: &[bool], width: usize, height: usize) -> Self {
        if width == 0 || height == 0 {
            return Self {
                width: 0,
                height: 0,
                distance: Vec::new(),
            };
        }
        let mut distance: Vec<f32> = covered.iter().map(|&ink| if ink { 0.0 } else { UNREACHED }).collect();
        let longest = width.max(height);
        let mut line = vec![0.0; longest];
        let mut envelope = Envelope::with_capacity(longest);
        for row in distance.chunks_exact_mut(width) {
            line[..width].copy_from_slice(row);
            envelope.transform(&line[..width], row);
        }
        let mut column = vec![0.0; height];
        for x in 0..width {
            for (y, value) in line[..height].iter_mut().enumerate() {
                *value = distance[y * width + x];
            }
            envelope.transform(&line[..height], &mut column);
            for (y, value) in column.iter().enumerate() {
                distance[y * width + x] = *value;
            }
        }
        // The passes carry squared distances, because the envelope is built
        // of parabolas; the answer is in pixels.
        for value in &mut distance {
            *value = if *value >= UNREACHED {
                Self::OUTSIDE
            } else {
                value.max(0.0).sqrt()
            };
        }
        Self {
            width,
            height,
            distance,
        }
    }

    /// The distance at column `x`, row `y`.
    pub(crate) fn at(&self, x: usize, y: usize) -> f32 {
        if x >= self.width || y >= self.height {
            return Self::OUTSIDE;
        }
        self.distance[y * self.width + x]
    }
}

/// The working space of the one-dimensional transform, kept between lines.
struct Envelope {
    vertex: Vec<usize>,
    boundary: Vec<f32>,
}

impl Envelope {
    fn with_capacity(length: usize) -> Self {
        Self {
            vertex: vec![0; length + 1],
            boundary: vec![0.0; length + 2],
        }
    }

    /// The lowest of the parabolas standing at every index of `samples`,
    /// each with its vertex at that sample's height, read at every index
    /// into `out`.
    ///
    /// 1. Sweep left to right keeping the parabolas that still show, each
    ///    with the point where it takes over from the one before, popping
    ///    those a new parabola covers.
    /// 2. Sweep again reading the envelope off at every index.
    fn transform(&mut self, samples: &[f32], out: &mut [f32]) {
        let crossing = |samples: &[f32], index: usize, vertex: usize| {
            let (index_f, vertex_f) = (index as f32, vertex as f32);
            ((samples[index] + index_f * index_f) - (samples[vertex] + vertex_f * vertex_f))
                / (2.0 * index_f - 2.0 * vertex_f)
        };
        let mut top = 0;
        self.vertex[0] = 0;
        self.boundary[0] = -UNREACHED;
        self.boundary[1] = UNREACHED;
        for index in 1..samples.len() {
            let mut meets = crossing(samples, index, self.vertex[top]);
            while meets <= self.boundary[top] {
                top -= 1;
                meets = crossing(samples, index, self.vertex[top]);
            }
            top += 1;
            self.vertex[top] = index;
            self.boundary[top] = meets;
            self.boundary[top + 1] = UNREACHED;
        }
        top = 0;
        for (index, value) in out.iter_mut().enumerate().take(samples.len()) {
            while self.boundary[top + 1] < index as f32 {
                top += 1;
            }
            let offset = index as f32 - self.vertex[top] as f32;
            *value = offset * offset + samples[self.vertex[top]];
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_pixel_is_its_euclidean_distance_from_the_one_covered_pixel() {
        let (width, height) = (9, 7);
        let mut covered = vec![false; width * height];
        covered[3 * width + 4] = true;
        let field = DistanceField::of(&covered, width, height);
        for y in 0..height {
            for x in 0..width {
                let wanted = ((x as f32 - 4.0).powi(2) + (y as f32 - 3.0).powi(2)).sqrt();
                assert!((field.at(x, y) - wanted).abs() < 1e-5, "({x}, {y})");
            }
        }
    }

    #[test]
    fn a_raster_with_nothing_covered_is_outside_everywhere() {
        let field = DistanceField::of(&[false; 12], 4, 3);
        assert_eq!(field.at(2, 1), DistanceField::OUTSIDE);
        assert_eq!(field.at(9, 9), DistanceField::OUTSIDE);
    }
}
