//! The instrument faces tests shape with, and a collection holding them.
//!
//! Each instrument face carries exactly the property a case asks about: a
//! known advance, a ligature, an axis that moves advances, a script's
//! coverage, a mark with no advance. A case set in them answers the same
//! on every machine.

use crate::fonts::Fonts;

/// Letters, punctuation and the space at known advances, x-height 500,
/// cap height 700, an `ffi` ligature under `liga`, proportional digits
/// that `tnum` makes even.
pub(crate) const SANS: &[u8] = include_bytes!("../../../assets/fonts/Sans.ttf");
/// `wght` and `wdth` axes that move advances, and `GRAD` that moves only
/// ink.
pub(crate) const VARIABLE: &[u8] = include_bytes!("../../../assets/fonts/Variable.ttf");
/// A `slnt` axis and no italic.
pub(crate) const OBLIQUE: &[u8] = include_bytes!("../../../assets/fonts/Oblique.ttf");
/// An `ital` axis and no `slnt`.
pub(crate) const ITALIC: &[u8] = include_bytes!("../../../assets/fonts/Italic.ttf");
/// Diagonals that lean past their advances.
pub(crate) const OPTICAL: &[u8] = include_bytes!("../../../assets/fonts/Optical.ttf");
/// Latin bases and every combining diacritical mark, each mark with no
/// advance and a glyph of its own.
pub(crate) const MARKS: &[u8] = include_bytes!("../../../assets/fonts/Marks.ttf");
/// The letters of [`ARABIC_SENTENCE`], and lam and alef joined under
/// `rlig`.
pub(crate) const ARABIC: &[u8] = include_bytes!("../../../assets/fonts/Arabic.ttf");
/// The letters of [`DEVANAGARI_TEXT`].
pub(crate) const DEVANAGARI: &[u8] = include_bytes!("../../../assets/fonts/Devanagari.ttf");
/// Four characters beyond the basic plane: [`CUNEIFORM_TEXT`].
pub(crate) const CUNEIFORM: &[u8] = include_bytes!("../../../assets/fonts/Cuneiform.ttf");
/// One Han character and one kana.
pub(crate) const HAN_SANS: &[u8] = include_bytes!("../../../assets/fonts/HanSans.ttf");
/// The same two characters as a second family.
pub(crate) const HAN_SERIF: &[u8] = include_bytes!("../../../assets/fonts/HanSerif.ttf");

pub(crate) const SANS_FAMILY: &str = "Sigil Instrument Sans";
pub(crate) const VARIABLE_FAMILY: &str = "Sigil Instrument Variable";
pub(crate) const MARKS_FAMILY: &str = "Sigil Instrument Marks";
pub(crate) const ARABIC_FAMILY: &str = "Sigil Instrument Arabic";
pub(crate) const DEVANAGARI_FAMILY: &str = "Sigil Instrument Devanagari";
pub(crate) const CUNEIFORM_FAMILY: &str = "Sigil Instrument Cuneiform";
pub(crate) const HAN_SANS_FAMILY: &str = "Sigil Instrument Han Sans";
pub(crate) const HAN_SERIF_FAMILY: &str = "Sigil Instrument Han Serif";

/// The Arabic face's sentence.
pub(crate) const ARABIC_SENTENCE: &str = "العربية تكتب من اليمين إلى اليسار";
/// The Devanagari face's words, a virama among them.
pub(crate) const DEVANAGARI_TEXT: &str = "नमस्ते दुनिया";
/// The Cuneiform face's four characters.
pub(crate) const CUNEIFORM_TEXT: &str = "\u{12000}\u{12031}\u{12038}\u{1204D}";

/// The Sans face's em, in its design units.
pub(crate) const EM: f32 = 1000.0;
/// A Sans letter's advance at 16px.
pub(crate) const LETTER: f32 = 9.6;
/// The Sans space's advance at 16px.
pub(crate) const SPACE: f32 = 4.8;
/// The Sans hyphen's advance at 16px.
pub(crate) const HYPHEN: f32 = 6.4;

/// A collection of every instrument face, with Sans its default family and
/// nothing from the machine.
pub(crate) fn fonts() -> Fonts {
    let mut fonts = Fonts::new();
    for bytes in [
        SANS, VARIABLE, OBLIQUE, ITALIC, OPTICAL, MARKS, ARABIC, DEVANAGARI, CUNEIFORM, HAN_SANS, HAN_SERIF,
    ] {
        fonts.register(bytes.to_vec()).expect("an instrument face registers");
    }
    fonts.set_default(SANS_FAMILY).expect("Sans is registered");
    fonts
}
