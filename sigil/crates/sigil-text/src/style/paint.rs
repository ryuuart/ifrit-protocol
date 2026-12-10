//! What only the painter reads of a style.

use sigil_core::Color;
use sigil_picture::Paint;

/// How placed glyphs are painted: their fill, how far they sit off their
/// baseline, and the lines drawn with them.
///
/// Nothing here can move a glyph along its line, so changing any of it
/// paints again and never shapes again.
#[derive(Clone, Debug, PartialEq)]
pub struct PaintStyle {
    /// What the glyphs are filled with.
    pub fill: Paint,
    /// How far the glyphs sit above their line's baseline; negative sinks
    /// them below it. Placement, so it shares every shaped segment with an
    /// unshifted style.
    pub baseline_shift: f32,
    /// Line decorations, in the order they are drawn: highlights beneath
    /// every glyph, the others above them.
    pub decorations: Vec<Decoration>,
}

impl Default for PaintStyle {
    fn default() -> Self {
        Self {
            fill: Paint::Solid(Color::BLACK),
            baseline_shift: 0.0,
            decorations: Vec::new(),
        }
    }
}

/// One line drawn with text: a band of a thickness at an offset from the
/// baseline, filled.
///
/// Thickness and offset default to the face's own, so
/// `Decoration::default()` is the face's underline in the text's colour.
#[derive(Clone, Debug, PartialEq)]
pub struct Decoration {
    pub kind: DecorationKind,
    pub span: DecorationSpan,
    pub side: DecorationSide,
    /// The band's fill, taken as it is. `None` is the text's own fill,
    /// except under a highlight, where an opaque fill would hide the text,
    /// so a highlight with none is the text's colour at a quarter of its
    /// alpha.
    pub fill: Option<Paint>,
    /// The band's thickness; `None` is the face's own for the kind (the
    /// ascent and descent together for a highlight), never under one unit.
    pub thickness: Option<f32>,
    /// Where the band's top edge sits below the baseline, y down; `None`
    /// is the face's own for the kind and side (the ascent line for a
    /// highlight). An offset names a side of its own, so `side` is then
    /// ignored.
    pub offset: Option<f32>,
    /// For an underline only: the band is broken where glyph ink crosses
    /// it.
    pub skip_ink: bool,
}

impl Default for Decoration {
    fn default() -> Self {
        Self {
            kind: DecorationKind::Underline,
            span: DecorationSpan::Range,
            side: DecorationSide::Own,
            fill: None,
            thickness: None,
            offset: None,
            skip_ink: true,
        }
    }
}

impl Decoration {
    /// The face's underline in the text's colour.
    pub fn underline() -> Self {
        Self::default()
    }

    /// The face's strike-through in the text's colour.
    pub fn strike_through() -> Self {
        Self {
            kind: DecorationKind::StrikeThrough,
            ..Self::default()
        }
    }
}

/// Which line a decoration is, and so which of the face's metrics place it
/// by default.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum DecorationKind {
    #[default]
    Underline,
    StrikeThrough,
    Overline,
    /// A band behind the glyphs, drawn beneath every pass of them.
    Highlight,
}

/// How far one band runs along a line.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum DecorationSpan {
    /// Across the whole decorated range, the white space between its words
    /// included.
    #[default]
    Range,
    /// One band a word, broken at every gap.
    Word,
}

/// Which side of the text's own axis a band takes.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum DecorationSide {
    /// The kind's own: an underline below the line and right of a column,
    /// an overline above the line and left of a column.
    #[default]
    Own,
    /// The two swap.
    Opposite,
}
