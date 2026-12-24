//! What a run is drawn with where its family has no face for what is asked:
//! an upright face slanted for an italic, and a lighter one emboldened.
//!
//! The font library says which run needs either. How far each goes is said
//! here.

use sigil_picture::kurbo::Affine;

use crate::paragraph::Ink;

/// What slants the glyphs of `run`, each about its own origin, where its
/// face is an upright one standing in for an italic.
pub(crate) fn slant(run: &parley::layout::Run<'_, Ink>) -> Option<Box<Affine>> {
    // A letter's top is at the lesser y, and leans to the right.
    run.synthesis().skew().map(|degrees| Affine::skew(-f64::from(degrees).to_radians().tan(), 0.0).into())
}

/// How far outside its outline each glyph of `run` is filled on every side,
/// where its face is a lighter one standing in for a bold; nought where it is
/// not.
///
/// Browsers thicken a stem by a share of the size that is larger in small
/// type: a twenty-fourth of an em up to nine units, a thirty-second from
/// thirty-six, and evenly between the two. Half of it is on each side.
pub(crate) fn embolden(run: &parley::layout::Run<'_, Ink>) -> f32 {
    const SMALL: (f32, f32) = (9.0, 1.0 / 24.0);
    const LARGE: (f32, f32) = (36.0, 1.0 / 32.0);
    if !run.synthesis().embolden() {
        return 0.0;
    }
    let size = run.font_size();
    let between = ((size - SMALL.0) / (LARGE.0 - SMALL.0)).clamp(0.0, 1.0);
    size * (SMALL.1 + (LARGE.1 - SMALL.1) * between) / 2.0
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Affine, Rect, Shape};
    use sigil_picture::{Image, Picture, cpu};

    use crate::testing::{SANS, fonts};
    use crate::{Layout, Paragraph, Style};

    fn set(text: &str, style: Style) -> Layout {
        Paragraph::new(text, Style { family: SANS.into(), size: 100.0, ..style }).layout(&mut fonts())
    }

    /// `layout` drawn with its corner twenty pixels in from the left.
    fn drawn(layout: &Layout) -> Image {
        let mut picture = Picture::new();
        layout.draw(&mut picture, Affine::translate((20.0, 0.0)));
        cpu::render(&picture, 140.0, 130.0, &cpu::Options::default()).unwrap()
    }

    /// The first column inked in the topmost row of `image` that is, and in
    /// the lowest.
    fn left_edges(image: &Image) -> (u32, u32) {
        let rows: Vec<u32> = (0..image.height())
            .filter_map(|y| (0..image.width()).find(|x| image.pixel(*x, y)[3] > 127))
            .collect();
        (rows[0], rows[rows.len() - 1])
    }

    #[test]
    fn a_letter_slanted_for_want_of_an_italic_leans_the_way_the_line_reads() {
        // The face is one upright drawing whose H is seven tenths of an em
        // tall, so its top is that many tangents of fourteen degrees right.
        let layout = set("H", Style { italic: true, ..Style::default() });
        let leans = 70.0 * 14.0_f64.to_radians().tan();
        let outline = layout.glyph_outline(0, 0).unwrap();
        let points: Vec<_> = outline.elements().iter().filter_map(|element| element.end_point()).collect();
        let left = |y: f64| {
            points.iter().filter(|point| (point.y - y).abs() < 0.1).map(|point| point.x).fold(f64::INFINITY, f64::min)
        };
        assert!((left(-70.0) - left(0.0) - leans).abs() < 0.1, "{points:?}");
        let (top, foot) = left_edges(&drawn(&layout));
        assert!((f64::from(top) - f64::from(foot) - leans).abs() < 2.0, "{top} {foot}");
    }

    #[test]
    fn a_letter_bolder_than_any_face_of_its_family_grows_on_every_side() {
        // The face's H is forty wide and seventy tall. Type of a hundred is
        // a thirty-second of its size bolder, half of that on each side.
        let (plain, bold) = (set("H", Style::default()), set("H", Style { weight: 700.0, ..Style::default() }));
        let outline = |layout: &Layout| layout.glyph_outline(0, 0).unwrap().bounding_box();
        assert_eq!(outline(&plain), Rect::new(10.0, -70.0, 50.0, 0.0));
        let grown = outline(&plain).inflate(100.0 / 64.0, 100.0 / 64.0);
        let found = outline(&bold);
        assert!((found.x0 - grown.x0).abs() < 1e-3 && (found.x1 - grown.x1).abs() < 1e-3, "{found:?} is not {grown:?}");
        assert!((found.y0 - grown.y0).abs() < 1e-3 && (found.y1 - grown.y1).abs() < 1e-3, "{found:?} is not {grown:?}");
        // What is drawn covers as many pixels as the outline does.
        let image = drawn(&bold);
        let covered: f64 = image.rgba8().iter().skip(3).step_by(4).map(|alpha| f64::from(*alpha) / 255.0).sum();
        assert!((covered - grown.area()).abs() < 5.0, "{covered} for {}", grown.area());
        // It stands where it stood, and so does what follows it.
        assert_eq!(bold.width, plain.width);
    }

    #[test]
    fn small_type_is_emboldened_by_a_larger_share_of_its_size_and_a_bold_face_not_at_all() {
        let grown = |family: &str, size: f32, weight: f32| {
            let style = Style { family: family.into(), size, weight, ..Style::default() };
            Paragraph::new("H", style).layout(&mut fonts()).runs[0].glyphs.embolden
        };
        for (size, share) in [(6.0, 24.0), (9.0, 24.0), (36.0, 32.0), (90.0, 32.0)] {
            assert!((grown(SANS, size, 700.0) - size / share / 2.0).abs() < 1e-5, "{size}");
        }
        let between = grown(SANS, 22.5, 700.0) / 22.5;
        assert!((between - (1.0 / 48.0 + 1.0 / 64.0) / 2.0).abs() < 1e-5, "{between}");
        assert_eq!(grown(SANS, 20.0, 400.0), 0.0);
        // A face with an axis for its weight is bold by that.
        assert_eq!(grown("Sigil Instrument Variable", 20.0, 700.0), 0.0);
    }
}
