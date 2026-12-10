//! The instrument faces the tests of this module name.

use crate::over_parley::Fonts;

/// The family whose letters advance 0.6 em, whose space advances 0.3 em,
/// whose hyphen and full stop advance 0.4 em, and which sets `ffi` as one
/// glyph.
pub(crate) const SANS: &str = "Sigil Instrument Sans";

/// The family of one Han character and one kana, each a whole em.
pub(crate) const HAN: &str = "Sigil Instrument Han Sans";

/// The Han family, then the Latin one for what it lacks.
pub(crate) const HAN_THEN_SANS: &str = "'Sigil Instrument Han Sans', 'Sigil Instrument Sans'";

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
