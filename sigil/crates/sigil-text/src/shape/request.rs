//! What one segment of text is shaped from.

use harfrust::Feature;
use icu_locale_core::LanguageIdentifier;
use icu_properties::props::Script;

use crate::fonts::Face;
use crate::style::ShapingStyle;

/// The way a segment's glyphs follow one another.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum Direction {
    /// Across a line, left to right.
    #[default]
    LeftToRight,
    /// Across a line, right to left. The glyphs still come back in the
    /// order they sit on the line, left to right.
    RightToLeft,
    /// Down a column, top to bottom, in the face's vertical forms.
    TopToBottom,
}

impl Direction {
    /// Whether the glyphs run down a column rather than across a line.
    pub fn is_vertical(self) -> bool {
        self == Direction::TopToBottom
    }
}

/// A segment of text in one face, one script and one direction, with
/// everything the shaper reads to set it.
///
/// The text must not cross a change of face, script or direction: the one
/// who cuts text into segments decides those, and the shaper takes them as
/// given.
#[derive(Clone, Copy, Debug)]
pub struct ShapeRequest<'a> {
    /// The text, whose byte offsets the shaped clusters name.
    pub text: &'a str,
    /// The face it is set in.
    pub face: &'a Face,
    /// The em size, in the units every length that comes back is in.
    pub size: f32,
    /// The script the text is written in, which picks the face's rules for
    /// it.
    pub script: Script,
    /// The way the glyphs follow one another.
    pub direction: Direction,
    /// The language, which picks a face's forms for it where it has them.
    pub language: Option<&'a LanguageIdentifier>,
    /// OpenType features switched on or off over the whole segment.
    pub features: &'a [Feature],
    /// Space added after each cluster, in the units of `size`, never
    /// condensed.
    pub letter_spacing: f32,
    /// How much the glyphs are condensed or expanded across a line: one is
    /// as the face draws them.
    pub scale_x: f32,
}

impl<'a> ShapeRequest<'a> {
    /// `text` in `face`, at what `style` asks of the shaper.
    pub fn new(text: &'a str, face: &'a Face, style: &'a ShapingStyle, script: Script, direction: Direction) -> Self {
        Self {
            text,
            face,
            size: style.size,
            script,
            direction,
            language: style.language.as_ref(),
            features: &style.features,
            letter_spacing: style.letter_spacing,
            scale_x: style.scale_x,
        }
    }
}
