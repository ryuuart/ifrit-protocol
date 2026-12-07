//! Pixels made ready for a surface: what kind of thing a texture holds,
//! its smaller levels, and the maps worked out from an author's drawings.

use std::sync::OnceLock;

use sigil_core::{Error, Result};

/// What a texture's bytes are.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Texel {
    /// Straight sRGB colour, as a picture is drawn.
    Color,
    /// Numbers from nothing to one, a byte each, read as they are: a
    /// surface map or a map of normals.
    Data,
}

/// The map a relief is lit by, from a drawing of how high each point
/// stands: white is raised and black is not.
///
/// `rgba` is `width * height` pixels whose red is the height. `depth` is
/// how far white stands above black, in pixels of the drawing, and
/// `shoulder` is how many pixels a sharp edge is rounded over, so that
/// the side of a raised letter is a slope a light can catch. The result
/// is as large: each pixel is the way the surface faces there, with x to
/// the right of the drawing, y toward its top and z out of it, each
/// carried from -1..1 into a byte.
pub fn relief_normals(width: u32, height: u32, rgba: &[u8], depth: f32, shoulder: f32) -> Result<Vec<u8>> {
    let (width, height) = (width as usize, height as usize);
    if width == 0 || height == 0 || rgba.len() != width * height * 4 {
        return Err(Error::new(format!(
            "a relief of {width} by {height} is not what {} bytes hold",
            rgba.len()
        )));
    }
    let mut heights: Vec<f32> = rgba.chunks_exact(4).map(|pixel| f32::from(pixel[0]) / 255.0).collect();
    // Three passes of a moving mean are close to a Gaussian of the same
    // spread, at a cost that does not grow with the spread.
    let reach = (shoulder / 2.0).round() as usize;
    if reach > 0 {
        let mut other = vec![0.0; heights.len()];
        for _ in 0..3 {
            smooth(&heights, &mut other, width, height, reach, true);
            smooth(&other, &mut heights, width, height, reach, false);
        }
    }
    let at = |x: usize, y: usize| heights[y * width + x];
    let mut normals = Vec::with_capacity(rgba.len());
    for y in 0..height {
        for x in 0..width {
            let (left, right) = (at(x.saturating_sub(1), y), at((x + 1).min(width - 1), y));
            let (above, below) = (at(x, y.saturating_sub(1)), at(x, (y + 1).min(height - 1)));
            // A surface that climbs to the right faces left, and one
            // that climbs toward the top of the drawing faces down it.
            let across = -(right - left) * 0.5 * depth;
            let upward = -(above - below) * 0.5 * depth;
            let length = (across * across + upward * upward + 1.0).sqrt();
            for part in [across / length, upward / length, 1.0 / length] {
                normals.push(((part * 0.5 + 0.5) * 255.0).round() as u8);
            }
            normals.push(255);
        }
    }
    Ok(normals)
}

/// A moving mean over `reach` pixels each way, along rows or columns,
/// with the edge's value standing in past the edge.
fn smooth(from: &[f32], into: &mut [f32], width: usize, height: usize, reach: usize, along_rows: bool) {
    let (lines, length) = if along_rows { (height, width) } else { (width, height) };
    let span = (2 * reach + 1) as f32;
    for line in 0..lines {
        let index = |step: usize| if along_rows { line * width + step } else { step * width + line };
        let clamped = |step: isize| from[index(step.clamp(0, length as isize - 1) as usize)];
        let mut sum: f32 = (-(reach as isize)..=reach as isize).map(clamped).sum();
        for step in 0..length {
            into[index(step)] = sum / span;
            sum += clamped(step as isize + reach as isize + 1) - clamped(step as isize - reach as isize);
        }
    }
}

/// One map of how rough and how metallic a surface is at every point,
/// from a drawing of each: white is fully rough, or fully metal.
///
/// Each drawing is `width * height` pixels whose red is the amount; a
/// drawing that is not given counts as white everywhere, which leaves
/// the material's own number to stand alone. The result carries
/// roughness in green and metal in blue, as the renderer reads them.
pub fn surface_map(width: u32, height: u32, roughness: Option<&[u8]>, metallic: Option<&[u8]>) -> Result<Vec<u8>> {
    let pixels = width as usize * height as usize;
    for (name, map) in [("roughness", roughness), ("metal", metallic)] {
        if map.is_some_and(|map| map.len() != pixels * 4) {
            return Err(Error::new(format!(
                "the drawing of {name} is not {width} by {height}, the size of the map it is part of"
            )));
        }
    }
    let mut map = Vec::with_capacity(pixels * 4);
    for pixel in 0..pixels {
        let amount = |drawing: Option<&[u8]>| drawing.map_or(255, |drawing| drawing[pixel * 4]);
        map.extend_from_slice(&[255, amount(roughness), amount(metallic), 255]);
    }
    Ok(map)
}

/// A texture's pixels followed by each smaller level of it, down to one
/// pixel, and how many levels that is.
///
/// Bevy makes smaller levels in a compute pass over storage textures, which
/// an sRGB texture cannot be bound as, so the levels are made here. Each
/// pixel of a level is the mean of the four above it. Colour is averaged
/// in linear light and weighted by coverage, so that a see-through edge
/// keeps its colour; numbers are averaged as they are.
pub(crate) fn with_smaller_levels(width: u32, height: u32, mut data: Vec<u8>, texel: Texel) -> (Vec<u8>, u32) {
    let (decode, encode) = (decoding(), encoding());
    let (mut width, mut height) = (width as usize, height as usize);
    let mut start = 0;
    let mut levels = 1;
    while width > 1 || height > 1 {
        let (below_width, below_height) = ((width / 2).max(1), (height / 2).max(1));
        let mut below = Vec::with_capacity(below_width * below_height * 4);
        let above = &data[start..];
        for y in 0..below_height {
            let rows = [y * 2, (y * 2 + 1).min(height - 1)];
            for x in 0..below_width {
                let columns = [x * 2, (x * 2 + 1).min(width - 1)];
                if texel == Texel::Data {
                    for channel in 0..4 {
                        let sum: u32 = rows
                            .iter()
                            .flat_map(|row| columns.iter().map(move |column| (row * width + column) * 4 + channel))
                            .map(|at| u32::from(above[at]))
                            .sum();
                        below.push(((sum + 2) / 4) as u8);
                    }
                    continue;
                }
                let mut sum = [0.0_f32; 4];
                for row in rows {
                    for column in columns {
                        let at = (row * width + column) * 4;
                        let covered = f32::from(above[at + 3]) / 255.0;
                        for channel in 0..3 {
                            sum[channel] += decode[above[at + channel] as usize] * covered;
                        }
                        sum[3] += covered;
                    }
                }
                for channel in 0..3 {
                    let light = if sum[3] > 0.0 { sum[channel] / sum[3] } else { 0.0 };
                    below.push(encoded(encode, light));
                }
                below.push((sum[3] * 0.25 * 255.0).round() as u8);
            }
        }
        start = data.len();
        data.extend_from_slice(&below);
        (width, height) = (below_width, below_height);
        levels += 1;
    }
    (data, levels)
}

/// How finely linear light is divided where it is turned back into sRGB.
const ENCODING_STEPS: usize = 4096;

/// Linear light for each sRGB byte.
pub(crate) fn decoding() -> &'static [f32; 256] {
    static TABLE: OnceLock<[f32; 256]> = OnceLock::new();
    TABLE.get_or_init(|| {
        std::array::from_fn(|byte| {
            let encoded = byte as f32 / 255.0;
            if encoded <= 0.04045 { encoded / 12.92 } else { ((encoded + 0.055) / 1.055).powf(2.4) }
        })
    })
}

/// The sRGB byte for linear light from nothing to one, in even steps.
pub(crate) fn encoding() -> &'static [u8] {
    static TABLE: OnceLock<Vec<u8>> = OnceLock::new();
    TABLE.get_or_init(|| {
        (0..=ENCODING_STEPS)
            .map(|step| {
                let light = step as f32 / ENCODING_STEPS as f32;
                let encoded = if light <= 0.003_130_8 { light * 12.92 } else { 1.055 * light.powf(1.0 / 2.4) - 0.055 };
                (encoded * 255.0).round() as u8
            })
            .collect()
    })
}

pub(crate) fn encoded(table: &[u8], light: f32) -> u8 {
    table[(light.clamp(0.0, 1.0) * ENCODING_STEPS as f32).round() as usize]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_relief_faces_away_from_what_is_raised() {
        // A drawing three pixels wide: low, a slope, high.
        let heights = [[0, 0, 0, 255], [128, 0, 0, 255], [255, 0, 0, 255]].concat();
        let normals = relief_normals(3, 1, &heights, 4.0, 0.0).unwrap();
        // On the slope the surface climbs to the right, so it faces left
        // and still outward; with no slope up or down, y stays level.
        assert!(normals[4] < 60, "x of the slope {}", normals[4]);
        assert_eq!(normals[5], 128);
        assert!(normals[6] > 128);
        // Flat ground faces straight out.
        let flat = relief_normals(2, 2, &[0; 16], 4.0, 3.0).unwrap();
        assert_eq!(&flat[..4], &[128, 128, 255, 255]);
        assert!(relief_normals(2, 2, &[0; 3], 1.0, 0.0).is_err());
    }

    #[test]
    fn a_shoulder_spreads_an_edge_into_a_slope() {
        let step: Vec<u8> = (0..16).flat_map(|x| [if x < 8 { 0 } else { 255 }, 0, 0, 255]).collect();
        let sharp = relief_normals(16, 1, &step, 2.0, 0.0).unwrap();
        let rounded = relief_normals(16, 1, &step, 2.0, 6.0).unwrap();
        let leaning = |normals: &[u8]| normals.chunks_exact(4).filter(|normal| normal[0] < 120).count();
        assert_eq!(leaning(&sharp), 2);
        assert!(leaning(&rounded) > 6);
    }

    #[test]
    fn a_surface_map_carries_roughness_in_green_and_metal_in_blue() {
        let rough = [64, 0, 0, 255, 200, 0, 0, 255];
        let metal = [255, 0, 0, 255, 0, 0, 0, 255];
        assert_eq!(surface_map(2, 1, Some(&rough), Some(&metal)).unwrap(), [255, 64, 255, 255, 255, 200, 0, 255]);
        assert_eq!(surface_map(2, 1, None, Some(&metal)).unwrap(), [255, 255, 255, 255, 255, 255, 0, 255]);
        assert!(surface_map(2, 1, Some(&rough[..4]), None).is_err());
    }

    #[test]
    fn smaller_levels_of_numbers_are_plain_means() {
        let (data, levels) = with_smaller_levels(2, 2, [[0, 0, 0, 0], [255, 255, 255, 255], [0, 0, 0, 0], [255, 255, 255, 255]].concat(), Texel::Data);
        assert_eq!(levels, 2);
        assert_eq!(&data[16..], &[128, 128, 128, 128]);
    }
}
