//! The CPU executor: a picture to pixels on any machine, with no graphics
//! stack.

use kurbo::Affine;
use sigil_core::{Color, Error, Part, Result};
use vello_common::geometry::RectU16;
use vello_cpu::{Level, Pixmap, RasterizerSettings, RenderContext, RenderMode, RenderSettings, Resources};

use crate::filters::Surround;
use crate::replay::{ImageSources, impl_target, replay};
use crate::{Image, Picture};

/// How many pixels an executor addresses a side: the whole buckets of a
/// hundred and twenty-eight, by which it sorts what covers what, that sixteen
/// bits hold.
pub(crate) const LARGEST_SIDE: u16 = 65_408;

/// Where less than the whole of a drawing is drawn at once, it begins a whole
/// number of these many pixels in. A filter works on tiles of four pixels and
/// halves of them, which fall on the same pixels there as they do in the whole.
pub(crate) const CUT_STEP: u32 = 128;

/// What is drawn for `part` to be cut out of, where a side can have `most`
/// pixels.
///
/// A layer that the edge of a surface cuts has another blur along that edge,
/// so a picture with a filter is drawn whole. One with none, and one whose
/// whole is too large, is drawn from a few pixels before the part.
pub(crate) fn drawn_for(picture: &Picture, part: Part, most: u32) -> Part {
    let (across, down) = part.whole;
    if picture.contents().filtered && across.max(down) <= most {
        return Part::all(across, down);
    }
    let along = |from: u32, length: u32| {
        let before = from % CUT_STEP;
        if before + length <= most { (from - before, before + length) } else { (from, length) }
    };
    let ((left, width), (top, height)) = (along(part.left, part.width), along(part.top, part.height));
    Part { left, top, width, height, whole: part.whole }
}

impl_target!(CpuTarget, RenderContext, Resources, Pixmaps);

/// The CPU executor samples an image's pixels where they already are.
pub(crate) struct Pixmaps;

impl ImageSources for Pixmaps {
    const MARKS_CLIPS: bool = false;

    fn source(&mut self, image: &Image, part: Option<RectU16>) -> Option<vello_common::paint::ImageSource> {
        Some(match part {
            Some(part) => image.part(part).pixmap_source(),
            None => image.pixmap_source(),
        })
    }

    fn surface(&mut self, _name: &str) -> Option<crate::replay::SurfaceSource> {
        None
    }

    /// The glyph renderer draws them itself.
    fn glyph_images(&mut self, _run: &crate::GlyphRun, _transform: Affine) -> Vec<crate::replay::GlyphImage> {
        Vec::new()
    }
}

/// How the CPU executor trades speed against reproducibility.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Precision {
    /// The fastest route the machine offers: its widest vector instructions
    /// and eight-bit arithmetic. Two machines may disagree in the last bit
    /// of an antialiased edge.
    #[default]
    Fast,
    /// Scalar float arithmetic on one thread. Slower, and the route a
    /// picture is rendered by when its pixels are going to be compared,
    /// because nothing about it depends on which vector instructions the
    /// machine has or how many cores it has.
    Reference,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Options {
    /// Pixels per picture unit. A picture 640 by 360 rendered at 2 is an
    /// image 1280 by 720.
    pub scale: f64,
    /// What the surface holds before the picture is drawn. `None` is
    /// transparent.
    pub background: Option<Color>,
    pub precision: Precision,
    /// The part of the surface to draw, or `None` for all of it. The image is
    /// then as large as the part, and has the pixels the whole has there.
    pub part: Option<Part>,
}

impl Default for Options {
    fn default() -> Self {
        Self {
            scale: 1.0,
            background: None,
            precision: Precision::Fast,
            part: None,
        }
    }
}

/// Rasterises `picture` onto a surface `width` by `height` picture units.
///
/// A picture that shows a surface is refused: a surface is a texture on a
/// graphics device, and this executor has none to read it from.
pub fn render(picture: &Picture, width: f64, height: f64, options: &Options) -> Result<Image> {
    if let Some(name) = picture.surfaces().first() {
        return Err(Error::new(format!(
            "the picture shows a surface named '{name}', which is a texture on a graphics device: \
             only a device draws it"
        )));
    }
    let part = match options.part {
        Some(part) => part,
        None => {
            let (width, height) = pixel_size(width, height, options.scale)?;
            Part::all(width.into(), height.into())
        }
    };
    let drawn = drawn_for(picture, part, LARGEST_SIDE.into());
    let corner = Affine::translate((-f64::from(drawn.left), -f64::from(drawn.top)));
    let (pixel_width, pixel_height) = pixel_size(drawn.width.into(), drawn.height.into(), 1.0)?;
    let settings = match options.precision {
        Precision::Fast => RenderSettings::default(),
        Precision::Reference => RenderSettings {
            level: Level::fallback(),
            num_threads: 0,
        },
    };
    let mut context = RenderContext::new_with(pixel_width, pixel_height, settings);
    let mut resources = Resources::new();

    if let Some(background) = options.background {
        context.set_paint(vello_cpu::peniko::Color::from(background));
        context.fill_rect(&kurbo::Rect::new(
            0.0,
            0.0,
            f64::from(pixel_width),
            f64::from(pixel_height),
        ));
    }
    // Every operation is drawn, whatever lands outside the surface: this
    // executor is the reference what the device leaves out is held to.
    replay(
        picture,
        &mut CpuTarget {
            context: &mut context,
            resources: &mut resources,
            images: &mut Pixmaps,
        },
        corner * Affine::scale(options.scale),
        None,
        Surround::new(pixel_width, pixel_height, f64::from(LARGEST_SIDE)),
        &mut |_, _| false,
    );

    let mut pixmap = Pixmap::new(pixel_width, pixel_height);
    context.flush();
    context.render_with(
        &mut pixmap,
        &mut resources,
        RasterizerSettings {
            render_mode: match options.precision {
                Precision::Fast => RenderMode::OptimizeSpeed,
                Precision::Reference => RenderMode::OptimizeQuality,
            },
            ..RasterizerSettings::default()
        },
    );
    let mut pixels = pixmap.take_rgba8(peniko::ImageAlphaType::Alpha);
    if drawn != part {
        let (before, above) = ((part.left - drawn.left) as usize * 4, (part.top - drawn.top) as usize);
        let rows = pixels.chunks_exact(usize::from(pixel_width) * 4).skip(above).take(part.height as usize);
        pixels = rows.flat_map(|row| &row[before..][..part.width as usize * 4]).copied().collect();
    }
    Image::from_rgba8(part.width, part.height, pixels)
}

/// The surface in whole pixels: each side rounded up so no part of the
/// picture's extent falls off, and refused when it is empty or larger than
/// an executor addresses.
pub(crate) fn pixel_size(width: f64, height: f64, scale: f64) -> Result<(u16, u16)> {
    let side = |length: f64, name: &str| -> Result<u16> {
        let pixels = (length * scale).ceil();
        if !(1.0..=f64::from(LARGEST_SIDE)).contains(&pixels) {
            return Err(Error::new(format!(
                "a surface {name} of {length} at scale {scale} is {pixels} pixels; it must be between 1 and {LARGEST_SIDE}"
            )));
        }
        Ok(pixels as u16)
    };
    Ok((side(width, "width")?, side(height, "height")?))
}

#[cfg(test)]
mod tests {
    use kurbo::{Affine, Circle, Rect, Shape};
    use peniko::{Extend, ImageQuality};

    use super::*;
    use crate::{Filter, Layer, Op, Paint};

    fn reference() -> Options {
        Options {
            precision: Precision::Reference,
            ..Options::default()
        }
    }

    #[test]
    fn a_fill_covers_its_shape_and_leaves_the_rest_transparent() {
        let mut picture = Picture::new();
        picture.fill(
            &Rect::new(2.0, 1.0, 6.0, 4.0),
            Color::parse("#ff3366").unwrap(),
            Affine::IDENTITY,
        );
        let image = render(&picture, 8.0, 5.0, &reference()).unwrap();

        assert_eq!((image.width(), image.height()), (8, 5));
        for y in 0..5 {
            for x in 0..8 {
                let inside = (2..6).contains(&x) && (1..4).contains(&y);
                let expected = if inside { [255, 51, 102, 255] } else { [0, 0, 0, 0] };
                assert_eq!(image.pixel(x, y), expected, "pixel ({x}, {y})");
            }
        }
    }

    /// Four pixels side by side: red, green, blue and white.
    fn strip() -> Image {
        let pixels = [[255, 0, 0, 255], [0, 255, 0, 255], [0, 0, 255, 255], [255; 4]].concat();
        Image::from_rgba8(4, 1, pixels).unwrap()
    }

    #[test]
    fn a_part_of_an_image_shows_no_pixel_from_beside_it() {
        let mut picture = Picture::new();
        // Green and blue, four times as large, then the same with half of
        // what is asked for past the image's end.
        let part = Some(Rect::new(1.0, 0.0, 3.0, 1.0));
        picture.image_part(&strip(), part, ImageQuality::Medium, Affine::scale(4.0), 1.0);
        let past = Some(Rect::new(3.0, 0.0, 5.0, 1.0));
        picture.image_part(&strip(), past, ImageQuality::Medium, Affine::translate((8.0, 0.0)) * Affine::scale(4.0), 1.0);
        let image = render(&picture, 16.0, 4.0, &reference()).unwrap();
        assert_eq!(image.pixel(0, 1), [0, 255, 0, 255]);
        assert_eq!(image.pixel(7, 1), [0, 0, 255, 255]);
        let [red, green, blue, _] = image.pixel(3, 1);
        assert!(red == 0 && green > 0 && blue > 0, "the two are mixed where they meet");
        assert_eq!(image.pixel(8, 1), [255; 4]);
        assert_eq!(image.pixel(12, 1), [0; 4]);
        assert_eq!(picture.ink_bounds(), Some(Rect::new(0.0, 0.0, 12.0, 4.0)));
    }

    #[test]
    fn an_image_shown_by_its_nearest_pixel_is_blocks_of_its_own_colours() {
        let mut picture = Picture::new();
        picture.image_part(&strip(), None, ImageQuality::Low, Affine::scale(4.0), 1.0);
        picture.fill(
            &Rect::new(0.0, 4.0, 16.0, 5.0),
            Paint::Image { image: strip(), extend: Extend::Repeat, quality: ImageQuality::Low },
            Affine::IDENTITY,
        );
        let image = render(&picture, 16.0, 5.0, &reference()).unwrap();
        for x in 0..16 {
            assert_eq!(image.pixel(x, 2), strip().pixel(x / 4, 0), "column {x}");
            assert_eq!(image.pixel(x, 4), strip().pixel(x % 4, 0), "column {x} of the paint");
        }
    }

    #[test]
    fn scale_multiplies_the_pixels_and_keeps_the_picture() {
        let mut picture = Picture::new();
        picture.fill(&Rect::new(0.0, 0.0, 2.0, 2.0), Color::WHITE, Affine::IDENTITY);
        let options = Options {
            scale: 3.0,
            background: Some(Color::BLACK),
            ..reference()
        };
        let image = render(&picture, 4.0, 4.0, &options).unwrap();

        assert_eq!((image.width(), image.height()), (12, 12));
        assert_eq!(image.pixel(5, 5), [255, 255, 255, 255]);
        assert_eq!(image.pixel(6, 6), [0, 0, 0, 255]);
    }

    #[test]
    fn the_same_picture_rasterises_to_the_same_bytes_every_time() {
        let mut picture = Picture::new();
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 3.0 }),
            opacity: 0.8,
            ..Layer::default()
        });
        picture.fill(
            &Circle::new((32.0, 32.0), 17.3),
            Color::parse("#8bd0bd").unwrap(),
            Affine::rotate(0.3),
        );
        picture.pop();

        let first = render(&picture, 64.0, 64.0, &reference()).unwrap();
        for _ in 0..3 {
            assert_eq!(render(&picture, 64.0, 64.0, &reference()).unwrap(), first);
        }
    }

    #[test]
    fn a_blur_spreads_ink_beyond_the_shape_it_filters() {
        let mut picture = Picture::new();
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 4.0 }),
            ..Layer::default()
        });
        picture.fill(&Rect::new(24.0, 24.0, 40.0, 40.0), Color::WHITE, Affine::IDENTITY);
        picture.pop();
        let image = render(&picture, 64.0, 64.0, &reference()).unwrap();

        let outside = image.pixel(20, 32)[3];
        let centre = image.pixel(32, 32)[3];
        assert!(outside > 0, "ink reached past the edge: alpha {outside}");
        assert!(centre > outside, "the centre {centre} is denser than the spill {outside}");
        assert_eq!(image.pixel(2, 2)[3], 0, "far corners stay clear");
    }

    #[test]
    fn a_blurred_rectangle_fades_as_the_same_rectangle_blurred_as_a_layer() {
        let rect = Rect::new(40.0, 20.0, 140.0, 180.0);
        let sigma = 6.0;
        let mut closed = Picture::new();
        closed.record(Op::BlurredRect {
            rect,
            radius: 0.0,
            sigma,
            color: Color::BLACK,
            within: None,
            inverted: false,
            transform: Affine::IDENTITY,
        });
        let mut layered = Picture::new();
        layered.push(Layer {
            filter: Some(Filter::Blur { sigma: sigma as f32 }),
            ..Layer::default()
        });
        layered.fill(&rect, Color::BLACK, Affine::IDENTITY);
        layered.pop();
        let closed = render(&closed, 180.0, 200.0, &reference()).unwrap();
        let layered = render(&layered, 180.0, 200.0, &reference()).unwrap();

        // Across the left edge, from well outside to well inside.
        let edge = |image: &Image| (10..70).map(|x| i32::from(image.pixel(x, 100)[3])).collect::<Vec<_>>();
        let (closed, layered) = (edge(&closed), edge(&layered));
        let apart = closed.iter().zip(&layered).map(|(a, b)| (a - b).abs()).max().unwrap();
        assert!(apart <= 3, "the edges differ by {apart}: {closed:?} against {layered:?}");
    }

    #[test]
    fn a_layers_clip_is_filled_by_the_rule_it_states_whatever_was_filled_before_it() {
        // Two squares one inside the other, wound the same way: the
        // non-zero rule fills the inner one, the even-odd rule leaves it a hole.
        let mut squares = Rect::new(0.0, 0.0, 40.0, 40.0).to_path(0.1);
        squares.extend(Rect::new(10.0, 10.0, 30.0, 30.0).to_path(0.1));
        let ink = Color::parse("#f5d66e").unwrap();
        let clipped = |clip_rule: peniko::Fill, before: Option<peniko::Fill>| {
            let mut picture = Picture::new();
            if let Some(rule) = before {
                picture.fill_with(&Rect::new(50.0, 0.0, 60.0, 10.0), rule, ink, Affine::IDENTITY);
            }
            picture.push(Layer {
                clip: Some(squares.clone()),
                clip_rule,
                ..Layer::default()
            });
            picture.fill(&Rect::new(0.0, 0.0, 40.0, 40.0), ink, Affine::IDENTITY);
            picture.pop();
            render(&picture, 64.0, 40.0, &reference()).unwrap().pixel(20, 20)
        };
        for (rule, inner) in [(peniko::Fill::NonZero, [245, 214, 110, 255]), (peniko::Fill::EvenOdd, [0; 4])] {
            let found = [None, Some(peniko::Fill::NonZero), Some(peniko::Fill::EvenOdd)].map(|before| clipped(rule, before));
            assert_eq!(found, [inner; 3], "{rule:?}");
        }
    }

    #[test]
    fn a_layer_left_open_is_closed_at_the_end_of_the_picture() {
        let ink = Color::parse("#f5d66e").unwrap();
        let mut open = Picture::new();
        open.push(Layer {
            opacity: 0.5,
            ..Layer::default()
        });
        open.fill(&Rect::new(2.0, 2.0, 6.0, 6.0), ink, Affine::IDENTITY);
        let mut closed = open.clone();
        closed.pop();
        let open = render(&open, 8.0, 8.0, &reference()).unwrap();
        assert!(open == render(&closed, 8.0, 8.0, &reference()).unwrap());
    }

    #[test]
    fn an_empty_or_oversized_surface_is_refused() {
        let picture = Picture::new();
        assert!(render(&picture, 0.0, 10.0, &Options::default()).is_err());
        assert!(render(&picture, 70000.0, 10.0, &Options::default()).is_err());
        let past = f64::from(LARGEST_SIDE) + 1.0;
        assert!(render(&picture, past, 1.0, &Options::default()).is_err());
        assert!(render(&picture, 1.0, past, &Options::default()).is_err());
    }

    /// No number a picture can hold keeps the rest of it from being drawn,
    /// and what of an outline comes near the target is drawn however far
    /// the rest of it runs.
    #[test]
    fn a_part_has_the_pixels_of_the_whole() {
        use crate::test_sharing::{HEIGHT, WIDTH, assert_parts_are_of_the_whole};
        assert_parts_are_of_the_whole(false, |picture, part| {
            render(picture, WIDTH, HEIGHT, &Options { scale: 3.0, part, ..reference() }).unwrap()
        });
    }

    #[test]
    fn a_picture_of_numbers_past_what_a_rasteriser_holds_is_drawn() {
        use crate::test_extremes::{extremes, unseen};
        let mut broken = Vec::new();
        for (name, picture, seen) in extremes() {
            let image = render(&picture, 100.0, 100.0, &Options::default()).unwrap();
            let unseen = unseen(&image, &seen);
            if !unseen.is_empty() {
                broken.push(format!("{name}: {unseen:?}"));
            }
        }
        assert!(broken.is_empty(), "{}", broken.join("\n"));
    }

    /// The largest surface that is not refused is drawn to its last pixel.
    #[test]
    fn the_largest_surface_is_drawn_whole() {
        let mut picture = Picture::new();
        let everywhere = Rect::new(-9.0, -9.0, 70000.0, 70000.0);
        picture.fill(&everywhere, Color::BLACK, Affine::IDENTITY);
        picture.push_clip(&everywhere, Affine::IDENTITY);
        picture.push(Layer {
            filter: Some(Filter::Blur { sigma: 1.0 }),
            ..Layer::default()
        });
        picture.fill(&everywhere, Color::WHITE, Affine::rotate(1e-9));
        picture.pop();
        picture.pop();
        let side = f64::from(LARGEST_SIDE);
        for precision in [Precision::Fast, Precision::Reference] {
            for (width, height) in [(side, 5.0), (5.0, side)] {
                let options = Options {
                    precision,
                    ..Options::default()
                };
                let image = render(&picture, width, height, &options).unwrap();
                assert_eq!(image.pixel(width as u32 - 1, height as u32 - 1), [255; 4], "{width} by {height}");
            }
        }
    }
}
