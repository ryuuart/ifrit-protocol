//! The edges of glyphs that are not antialiased, the dashes of those that are
//! stroked and how much larger emboldened ones are, on each executor.

use kurbo::{Affine, Circle, Stroke};
use sigil_core::Color;

use crate::test_fonts::{fonts, run};
use crate::{Image, Picture, cpu};

const RED: [u8; 4] = [255, 0, 0, 255];

/// Glyphs turned off the grid of pixels, `stroke`d or filled, antialiased or
/// not, and a circle after them.
fn letters(antialias: bool, stroke: Option<f64>) -> Picture {
    let mut run = run(&fonts().pop().unwrap().1, 40.0, Affine::rotate_about(0.3, (60.0, 40.0)), None);
    run.paint = Color::parse("#ff0000").unwrap().into();
    run.stroke = stroke.map(Stroke::new);
    run.antialias = antialias;
    let mut picture = Picture::new();
    picture.glyphs(run);
    picture.fill(&Circle::new((180.0, 60.0), 13.3), Color::parse("#ff0000").unwrap(), Affine::IDENTITY);
    picture
}

/// How many pixels are painted whole and how many in part, left of the
/// circle and round it.
fn painted(image: &Image) -> [(usize, usize); 2] {
    [(0..160), (160..200)].map(|columns| {
        let alphas = columns.flat_map(|x| (0..120).map(move |y| image.pixel(x, y)[3]));
        alphas.fold((0, 0), |(whole, part), alpha| (whole + usize::from(alpha == 255), part + usize::from(!matches!(alpha, 0 | 255))))
    })
}

/// Asserts that `draw` steps the edges of the letters and of nothing after
/// them, where the letters cover half a pixel.
fn assert_stepped(name: &str, mut draw: impl FnMut(&Picture) -> Image) {
    for stroke in [None, Some(2.5)] {
        let (smooth, stepped) = (draw(&letters(true, stroke)), draw(&letters(false, stroke)));
        let [letters, circle] = painted(&smooth);
        assert!(letters.0 > 100 && letters.1 > 100 && circle.1 > 20, "{name}: {letters:?} and {circle:?}");
        assert_eq!(painted(&stepped)[0].1, 0, "{name}, stroked {stroke:?}: no pixel is painted in part");
        assert_eq!(painted(&stepped)[1], circle, "{name}: what follows is antialiased");
        for x in 0..160 {
            for y in 0..120 {
                let (covered, whole) = (smooth.pixel(x, y)[3], stepped.pixel(x, y));
                // A stroke's own edges overlap, and their parts of a pixel add up otherwise.
                if stroke.is_none() && !(120..=136).contains(&covered) {
                    assert_eq!(whole, if covered > 128 { RED } else { [0; 4] }, "{name}: ({x}, {y}) covered {covered}");
                }
            }
        }
    }
}

#[test]
fn a_run_that_is_not_antialiased_is_drawn_in_whole_pixels() {
    for precision in [cpu::Precision::Reference, cpu::Precision::Fast] {
        let options = cpu::Options { precision, ..cpu::Options::default() };
        assert_stepped(&format!("{precision:?}"), |picture| cpu::render(picture, 200.0, 120.0, &options).unwrap());
    }
    let said = letters(false, Some(1.0)).transcript();
    assert!(said.contains(" stroked not antialiased "), "{said}");
}

/// Glyphs `size` times as large as they are set, stroked in dashes: under a
/// transform or `set` so.
fn dashed(size: f64, set: bool) -> Picture {
    let by = if set { size } else { 1.0 };
    let transform = if set { Affine::IDENTITY } else { Affine::scale(size) };
    let mut run = run(&fonts().pop().unwrap().1, 20.0 * by as f32, transform, None);
    for glyph in &mut run.glyphs {
        // They are placed in proportion to their size but for a margin.
        (glyph.x, glyph.y) = ((glyph.x - 12.0) + 3.0 * by as f32, 25.0 * by as f32);
    }
    run.stroke = Some(Stroke::new(1.5 * by).with_dashes(1.0 * by, [4.0 * by, 3.0 * by]));
    let mut picture = Picture::new();
    picture.glyphs(run);
    picture
}

#[test]
fn the_dashes_of_stroked_glyphs_are_enlarged_with_them() {
    let draw = |picture: &Picture| {
        let options = cpu::Options { precision: cpu::Precision::Reference, ..cpu::Options::default() };
        cpu::render(picture, 200.0, 120.0, &options).unwrap()
    };
    let (enlarged, set) = (draw(&dashed(3.0, false)), draw(&dashed(3.0, true)));
    assert!(painted(&set)[0].0 > 100);
    let comparison = crate::compare(&set, &enlarged).unwrap();
    assert!(comparison.within(2, 2), "{comparison:?}");
}

/// Asserts that `draw` draws an emboldened run as it draws the outlines the
/// run says are its glyphs', placed, scaled, turned and slanted.
fn assert_emboldened(name: &str, mut draw: impl FnMut(&Picture) -> Image) {
    let slant = Affine::new([1.0, 0.0, -0.3, 1.0, 0.0, 0.0]);
    for (transform, glyph_transform) in [
        (Affine::IDENTITY, None),
        (Affine::scale(1.5), None),
        (Affine::rotate_about(0.3, (60.0, 40.0)), None),
        (Affine::IDENTITY, Some(slant)),
    ] {
        let mut run = run(&fonts().pop().unwrap().1, 40.0, transform, glyph_transform);
        run.glyphs.truncate(2);
        let drawn = |run: &crate::GlyphRun, draw: &mut dyn FnMut(&Picture) -> Image| {
            let mut picture = Picture::new();
            picture.glyphs(run.clone());
            draw(&picture)
        };
        let plain = drawn(&run, &mut draw);
        run.embolden = 2.0;
        let bold = drawn(&run, &mut draw);
        let mut outlines = Picture::new();
        let face = skrifa::FontRef::from_index(run.font.data.data(), 0).unwrap();
        for glyph in &run.glyphs {
            let bounds = skrifa::MetadataProvider::glyph_metrics(
                &face,
                skrifa::instance::Size::new(run.size),
                skrifa::instance::LocationRef::default(),
            )
            .bounds(skrifa::GlyphId::new(glyph.id))
            .unwrap();
            // A bar is its own box, and grows into a larger one.
            let bar = kurbo::Rect::new(bounds.x_min.into(), (-bounds.y_max).into(), bounds.x_max.into(), (-bounds.y_min).into());
            let grown = run.emboldened(kurbo::Shape::to_path(&bar, 0.1));
            let found = kurbo::Shape::bounding_box(&grown);
            let expected = bar.inflate(2.0, 2.0);
            assert!((found.origin() - expected.origin()).hypot() < 1e-6 && (found.size() - expected.size()).to_vec2().hypot() < 1e-6);
            let place = transform * Affine::translate((f64::from(glyph.x), f64::from(glyph.y)));
            outlines.fill(&grown, Color::parse("#8bd0bd").unwrap(), place * glyph_transform.unwrap_or(Affine::IDENTITY));
        }
        assert!(painted(&bold)[0].0 > painted(&plain)[0].0 + 100, "{name}: {transform:?} is bolder");
        let comparison = crate::compare(&draw(&outlines), &bold).unwrap();
        assert!(comparison.within(3, 2), "{name}, {transform:?}, {glyph_transform:?}: {comparison:?}");
    }
}

#[test]
fn an_emboldened_run_is_drawn_as_its_outlines_grown_on_every_side() {
    let options = cpu::Options { precision: cpu::Precision::Reference, ..cpu::Options::default() };
    assert_emboldened("the reference", |picture| cpu::render(picture, 200.0, 120.0, &options).unwrap());
    let mut run = run(&fonts().pop().unwrap().1, 40.0, Affine::IDENTITY, None);
    let plain = run.clone();
    run.embolden = 1.25;
    let [plain, bold] = [plain, run].map(|run| {
        let mut picture = Picture::new();
        picture.glyphs(run);
        picture
    });
    assert_ne!(plain, bold);
    assert!(bold.transcript().contains(" emboldened 1.25"), "{}", bold.transcript());
}

#[cfg(feature = "gpu")]
#[test]
fn an_emboldened_run_is_drawn_as_its_outlines_grown_on_every_side_on_the_device() {
    let Ok(mut headless) = crate::gpu::Headless::new() else {
        eprintln!("skipped: this machine offers no graphics adapter");
        return;
    };
    assert_emboldened("the device", |picture| headless.render(picture, 200.0, 120.0, 1.0, None).unwrap());
}

#[cfg(feature = "gpu")]
#[test]
fn a_run_that_is_not_antialiased_is_drawn_in_whole_pixels_on_the_device() {
    let Ok(mut headless) = crate::gpu::Headless::new() else {
        eprintln!("skipped: this machine offers no graphics adapter");
        return;
    };
    assert_stepped("the device", |picture| headless.render(picture, 200.0, 120.0, 1.0, None).unwrap());
}
