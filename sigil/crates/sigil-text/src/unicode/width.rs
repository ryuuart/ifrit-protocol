//! Full width: whether a character is set in a full-width cell, as an
//! ideograph is. A full-width character has no spaces around it, and the
//! gap beside it is where a justified line of such text spends its slack.

use icu_properties::CodePointMapData;
use icu_properties::props::EastAsianWidth;

/// Whether a character is set in a full-width cell: its East Asian width
/// is wide or fullwidth.
///
/// It is a property of the character and not of its script, so fullwidth
/// Latin set among kanji answers as the kanji do, and an ambiguous-width
/// character answers no.
pub fn is_full_width(character: char) -> bool {
    matches!(
        CodePointMapData::<EastAsianWidth>::new().get(character),
        EastAsianWidth::Wide | EastAsianWidth::Fullwidth
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_ambiguous_width_character_is_not_full_width() {
        assert!(!is_full_width('\u{00B1}'));
        assert!(is_full_width('\u{3000}'));
    }
}
