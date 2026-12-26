//! A frame made smaller, each pixel the mean of what it covers of the
//! larger one, by the processor. The pass that draws a texture for an
//! encoder does the same on the device.

/// How many whole pixels a side of `length` has, which is at least one. What
/// rounding took from a whole number is given back.
pub(crate) fn whole(length: f64) -> u32 {
    (length + 1e-6).floor().max(1.0) as u32
}

/// How many pixels down a picture has at `across` pixels across, for one
/// that is `width` by `height`: as many whole rows as keep its shape or,
/// where a coding takes only an `even` number, the even one below. What is
/// over at the bottom is left out, for a row that the picture covers in part
/// would be seen through in part.
pub(crate) fn height_at(across: u32, (width, height): (f64, f64), even: bool) -> u32 {
    let down = height * f64::from(across) / width;
    if even { whole(down / 2.0) * 2 } else { whole(down) }
}

/// Makes a frame of four bytes a pixel, the last of which is its alpha and
/// not multiplied into the others, `to` pixels large from `from`. One pixel
/// of it covers `scale` of the larger each way, from the top left corner on,
/// and what is over at the other sides is left out.
pub(crate) fn shrink(pixels: &[u8], from: (u32, u32), to: (u32, u32), scale: f64) -> Vec<u8> {
    let across: Vec<_> = (0..to.0).map(|at| covered(at, scale, from.0)).collect();
    let row = from.0 as usize * 4;
    let mut shrunk = Vec::with_capacity(to.0 as usize * to.1 as usize * 4);
    for down in 0..to.1 {
        let rows = covered(down, scale, from.1);
        for columns in &across {
            let (mut colors, mut alpha, mut whole) = ([0.0; 3], 0.0, 0.0);
            for &(y, high) in &rows {
                for &(x, wide) in columns {
                    let at = y * row + x * 4;
                    let (weight, through) = (high * wide, f64::from(pixels[at + 3]));
                    for (sum, color) in colors.iter_mut().zip(&pixels[at..at + 3]) {
                        *sum += f64::from(*color) * through * weight;
                    }
                    alpha += through * weight;
                    whole += weight;
                }
            }
            shrunk.extend(colors.map(|sum| if alpha > 0.0 { (sum / alpha).round() as u8 } else { 0 }));
            shrunk.push((alpha / whole).round() as u8);
        }
    }
    shrunk
}

/// Which pixels of a side of `length` the `at`-th of the smaller one
/// covers, and how much of each.
fn covered(at: u32, scale: f64, length: u32) -> Vec<(usize, f64)> {
    let start = f64::from(at) * scale;
    let end = (start + scale).min(f64::from(length));
    let last = (end.ceil() as usize).min(length as usize);
    (start as usize..last)
        .map(|pixel| (pixel, (end.min(pixel as f64 + 1.0) - start.max(pixel as f64)).max(0.0)))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_pixel_is_the_mean_of_what_it_covers() {
        // Four across become two, and what cannot be seen colours nothing.
        let pixels = [[0, 0, 0, 255], [200, 100, 50, 255], [10, 20, 30, 0], [90, 80, 70, 255]].concat();
        assert_eq!(shrink(&pixels, (4, 1), (2, 1), 2.0), [[100, 50, 25, 255], [90, 80, 70, 128]].concat());
        // Three become two: the middle one is halved between them.
        let pixels = [[90, 0, 0, 255], [0, 90, 0, 255], [0, 0, 90, 255]].concat();
        assert_eq!(shrink(&pixels, (3, 1), (2, 1), 1.5), [[60, 30, 0, 255], [0, 30, 60, 255]].concat());
        assert_eq!(shrink(&pixels, (3, 1), (3, 1), 1.0), pixels);
        assert_eq!(shrink(&pixels, (3, 1), (2, 1), 1.0), pixels[..8]);
    }

    #[test]
    fn a_shape_is_kept_in_whole_rows_or_in_an_even_number_of_them() {
        assert_eq!(height_at(480, (1440.0, 2220.0), true), 740);
        assert_eq!(height_at(480, (1020.0, 520.0), false), 244);
        assert_eq!(height_at(320, (1020.0, 520.0), false), 163);
        assert_eq!(height_at(480, (480.0, 245.0), true), 244);
        assert_eq!(height_at(480, (480.0, 480.0 / 1020.0 * 519.0), false), 244);
        assert_eq!(height_at(300, (900.0, 600.0), true), 200);
        assert_eq!((height_at(4, (4000.0, 3.0), false), height_at(4, (4000.0, 3.0), true)), (1, 2));
    }
}
