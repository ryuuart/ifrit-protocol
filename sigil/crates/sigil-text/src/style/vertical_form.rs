//! How text a style covers stands in a vertical column.

/// How the characters of a style stand in a vertical column. A horizontal
/// paragraph reads none of this.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum VerticalForm {
    /// Each character as Unicode says it stands: upright unless its
    /// vertical orientation lays it on its side, as Latin's does.
    #[default]
    Auto,
    /// Every character upright, shaped down the column.
    Upright,
    /// Every character on its side, shaped as a horizontal line and turned
    /// a quarter clockwise.
    Sideways,
    /// The characters set across the column as one horizontal group, such
    /// as the two digits of a date among upright kanji.
    TateChuYoko,
}
