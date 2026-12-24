//! The instrument faces the tests of this crate name.

use crate::{Annotation, Fonts, Layout, Run};

/// The family whose letters advance 0.6 em, whose space advances 0.3 em,
/// whose hyphen and full stop advance 0.4 em, and which sets `ffi` as one
/// glyph.
pub(crate) const SANS: &str = "Sigil Instrument Sans";

/// The family of one Han character and one kana, each a whole em.
pub(crate) const HAN: &str = "Sigil Instrument Han Sans";

/// The Han family, then the Latin one for what it lacks.
pub(crate) const HAN_THEN_SANS: &str = "'Sigil Instrument Han Sans', 'Sigil Instrument Sans'";

/// The machine's fonts, with the instrument face in `file` registered under the
/// family it states, which no machine need have.
pub(crate) fn with_face(file: &str) -> Fonts {
    let mut fonts = Fonts::new();
    let faces = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../assets/fonts");
    fonts.register_file(faces.join(file), None).expect("an instrument face");
    fonts
}

/// The machine's fonts, once the instrument families are seen among them.
pub(crate) fn fonts() -> Fonts {
    let mut fonts = Fonts::new();
    for family in [SANS, HAN] {
        assert!(
            fonts.has(family),
            "the font '{family}' is not installed: run `python assets/fonts/install.py`"
        );
    }
    fonts
}

/// `kept` with the face of each run taken from `fresh`, once the two faces are
/// seen to hold the same bytes: two collections find the same file as two
/// faces of their own.
pub(crate) fn same_faces(mut kept: Layout, fresh: &Layout) -> Layout {
    fn runs<'a>(own: &'a [Run], annotations: &'a [Annotation]) -> impl Iterator<Item = &'a Run> {
        own.iter().chain(annotations.iter().flat_map(|annotation| &annotation.runs))
    }
    if runs(&kept.runs, &kept.annotations).count() == runs(&fresh.runs, &fresh.annotations).count() {
        let own = kept.runs.iter_mut().chain(kept.annotations.iter_mut().flat_map(|annotation| &mut annotation.runs));
        for (run, other) in own.zip(runs(&fresh.runs, &fresh.annotations)) {
            let (a, b) = (&run.glyphs.font, &other.glyphs.font);
            if a.data.as_ref() == b.data.as_ref() && a.index == b.index {
                run.glyphs.font = b.clone();
            }
        }
    }
    kept
}
