//! How a character stands in a vertical column: upright, as an ideograph
//! does, or lying on its side, turned a quarter clockwise, as Latin does.

use icu_properties::CodePointMapData;
use icu_properties::props::VerticalOrientation;

/// How a character stands in a vertical column.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Orientation {
    /// Upright, shaped top to bottom.
    Upright,
    /// Turned a quarter clockwise, shaped as a horizontal line would be.
    Sideways,
}

/// How a character stands in a vertical column when nothing overrides it.
///
/// Only the characters whose vertical orientation is rotated lie sideways.
/// Those that are transformed, rotated or upright (brackets, the prolonged
/// sound mark, the ideographic comma) stand upright: a face shaping top to
/// bottom substitutes the vertical forms that turn or move them.
pub fn orientation(character: char) -> Orientation {
    match CodePointMapData::<VerticalOrientation>::new().get(character) {
        VerticalOrientation::Rotated => Orientation::Sideways,
        _ => Orientation::Upright,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_bracket_stands_upright_for_the_face_to_turn() {
        assert_eq!(orientation('\u{300C}'), Orientation::Upright);
        assert_eq!(orientation('('), Orientation::Sideways);
    }
}
