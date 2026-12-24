//! The instrument faces the tests of this crate name.

use crate::Fonts;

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
