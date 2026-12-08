use sigil_core::{Error, Result};

use crate::Image;

/// How far apart two images are over one kind of pixel.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Bucket {
    /// How many pixels of this kind there are.
    pub pixels: u64,
    /// How many of them differ at all.
    pub differing: u64,
    /// The largest difference in any channel of any pixel, 0 to 255.
    pub max: u8,
    /// The mean, over every pixel of this kind, of its largest channel
    /// difference.
    pub mean: f64,
}

/// The difference between a reference image and a candidate, split by what
/// kind of pixel differs.
///
/// A comparison judges nothing: it reports, and the caller decides what is
/// near enough. The split is what makes a tolerance meaningful, because a
/// difference of 40 on an antialiased edge is two rasterisers rounding a
/// half-covered pixel differently, and the same 40 in the middle of a flat
/// fill is a wrong colour.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Comparison {
    /// Pixels the reference leaves fully transparent: ink here is ink that
    /// should not exist.
    pub clear: Bucket,
    /// Pixels that sit on an edge in both images.
    pub graze: Bucket,
    /// Everything else: the interiors of shapes.
    pub content: Bucket,
}

impl Comparison {
    /// True when the two images agree in every byte.
    pub fn identical(&self) -> bool {
        self.clear.differing == 0 && self.graze.differing == 0 && self.content.differing == 0
    }

    /// True when no pixel differs by more than the given amounts: `edges`
    /// for pixels on an edge in both images, `interiors` for all others.
    pub fn within(&self, edges: u8, interiors: u8) -> bool {
        self.graze.max <= edges && self.content.max <= interiors && self.clear.max <= interiors
    }
}

/// Compares `candidate` against `reference`, pixel by pixel.
///
/// The two must be the same size; a candidate of another size is a different
/// picture, not a near one, and is refused.
pub fn compare(reference: &Image, candidate: &Image) -> Result<Comparison> {
    if (reference.width(), reference.height()) != (candidate.width(), candidate.height()) {
        return Err(Error::new(format!(
            "the reference is {} by {} and the candidate {} by {}",
            reference.width(),
            reference.height(),
            candidate.width(),
            candidate.height()
        )));
    }
    let (width, height) = (reference.width(), reference.height());
    let reference_edges = edges(reference);
    let candidate_edges = edges(candidate);

    let mut comparison = Comparison::default();
    let mut sums = [0u64; 3];
    for y in 0..height {
        for x in 0..width {
            let index = (y * width + x) as usize;
            let expected = reference.pixel(x, y);
            let actual = candidate.pixel(x, y);
            let difference = (0..4)
                .map(|channel| expected[channel].abs_diff(actual[channel]))
                .max()
                .unwrap_or(0);
            let (bucket, sum) = if expected[3] == 0 {
                (&mut comparison.clear, &mut sums[0])
            } else if reference_edges[index] && candidate_edges[index] {
                (&mut comparison.graze, &mut sums[1])
            } else {
                (&mut comparison.content, &mut sums[2])
            };
            bucket.pixels += 1;
            if difference > 0 {
                bucket.differing += 1;
                bucket.max = bucket.max.max(difference);
                *sum += u64::from(difference);
            }
        }
    }
    for (bucket, sum) in [
        (&mut comparison.clear, sums[0]),
        (&mut comparison.graze, sums[1]),
        (&mut comparison.content, sums[2]),
    ] {
        if bucket.pixels > 0 {
            bucket.mean = sum as f64 / bucket.pixels as f64;
        }
    }
    Ok(comparison)
}

/// The least any channel must vary across a pixel's neighbourhood for the
/// pixel to count as lying on an edge.
const EDGE_CONTRAST: u8 = 24;

/// For each pixel, whether any channel varies by at least [`EDGE_CONTRAST`]
/// across the three-by-three block around it.
fn edges(image: &Image) -> Vec<bool> {
    let (width, height) = (image.width() as i64, image.height() as i64);
    let mut edges = vec![false; (width * height) as usize];
    for y in 0..height {
        for x in 0..width {
            let mut low = [u8::MAX; 4];
            let mut high = [u8::MIN; 4];
            for dy in -1..=1 {
                for dx in -1..=1 {
                    let (nx, ny) = (x + dx, y + dy);
                    if nx < 0 || ny < 0 || nx >= width || ny >= height {
                        continue;
                    }
                    let pixel = image.pixel(nx as u32, ny as u32);
                    for channel in 0..4 {
                        low[channel] = low[channel].min(pixel[channel]);
                        high[channel] = high[channel].max(pixel[channel]);
                    }
                }
            }
            edges[(y * width + x) as usize] =
                (0..4).any(|channel| high[channel] - low[channel] >= EDGE_CONTRAST);
        }
    }
    edges
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A white square on a transparent ground, `inset` pixels in from each
    /// side, with one pixel overridden.
    fn square(inset: u32, patch: Option<(u32, u32, [u8; 4])>) -> Image {
        let size = 16u32;
        let mut rgba = vec![0u8; (size * size * 4) as usize];
        for y in 0..size {
            for x in 0..size {
                let inside = (inset..size - inset).contains(&x) && (inset..size - inset).contains(&y);
                let pixel = match patch {
                    Some((px, py, value)) if (px, py) == (x, y) => value,
                    _ if inside => [255, 255, 255, 255],
                    _ => [0, 0, 0, 0],
                };
                let offset = ((y * size + x) * 4) as usize;
                rgba[offset..offset + 4].copy_from_slice(&pixel);
            }
        }
        Image::from_rgba8(size, size, rgba).unwrap()
    }

    #[test]
    fn a_difference_lands_in_the_bucket_for_the_kind_of_pixel_it_is_on() {
        let reference = square(4, None);
        let cases = [
            ("interior", (8, 8, [215, 255, 255, 255]), [0, 0, 40]),
            ("edge", (4, 8, [255, 255, 255, 215]), [0, 40, 0]),
            ("clear ground", (0, 0, [0, 0, 0, 40]), [40, 0, 0]),
        ];
        for (name, patch, expected) in cases {
            let comparison = compare(&reference, &square(4, Some(patch))).unwrap();
            let maxima = [comparison.clear.max, comparison.graze.max, comparison.content.max];
            assert_eq!(maxima, expected, "{name}");
            assert!(!comparison.identical(), "{name}");
        }
        assert!(compare(&reference, &square(4, None)).unwrap().identical());
    }

    #[test]
    fn a_tolerance_is_the_callers_and_edges_are_judged_apart_from_interiors() {
        let reference = square(4, None);
        let grazed = compare(&reference, &square(4, Some((4, 8, [255, 255, 255, 215])))).unwrap();
        assert!(grazed.within(48, 2));
        assert!(!grazed.within(8, 2));

        let recoloured = compare(&reference, &square(4, Some((8, 8, [215, 255, 255, 255])))).unwrap();
        assert!(!recoloured.within(48, 2));
    }

    #[test]
    fn images_of_different_sizes_are_refused() {
        let small = Image::from_rgba8(2, 2, vec![0; 16]).unwrap();
        assert!(compare(&square(4, None), &small).is_err());
    }
}
