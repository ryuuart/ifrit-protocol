//! A text's whole style: what the shaper reads beside what only the
//! painter reads, and the chained settings a style is built with.

use fontique::{FontStyle, FontWeight, FontWidth};
use harfrust::Feature;
use harfrust::font::Variation;
use icu_locale_core::LanguageIdentifier;
use sigil_picture::Paint;

use crate::style::{Decoration, Family, PaintStyle, ShapingStyle, VerticalForm};
use crate::unicode::TextTransform;

/// The style of a run of text, split by who reads it.
///
/// The split is about who owns a glyph's advance, not about what is
/// visible: a change belongs to `paint` only if it cannot move a glyph.
///
/// ```
/// # use sigil_text::style::Style;
/// let heading = Style::default().size(24.0).weight(700.0).letter_spacing(0.5);
/// assert_eq!(heading.shaping.size, 24.0);
/// ```
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Style {
    pub shaping: ShapingStyle,
    pub paint: PaintStyle,
}

impl Style {
    pub fn family(mut self, family: impl Into<Family>) -> Self {
        self.shaping.family = family.into();
        self
    }

    pub fn size(mut self, size: f32) -> Self {
        self.shaping.size = size;
        self
    }

    /// The weight asked of the family, from 1 to 1000, 400 regular.
    pub fn weight(mut self, weight: f32) -> Self {
        self.shaping.weight = FontWeight::new(weight);
        self
    }

    pub fn width(mut self, width: FontWidth) -> Self {
        self.shaping.width = width;
        self
    }

    pub fn slant(mut self, slant: FontStyle) -> Self {
        self.shaping.slant = slant;
        self
    }

    pub fn letter_spacing(mut self, spacing: f32) -> Self {
        self.shaping.letter_spacing = spacing;
        self
    }

    pub fn word_spacing(mut self, spacing: f32) -> Self {
        self.shaping.word_spacing = spacing;
        self
    }

    /// Condenses glyphs and their advances across by `scale`.
    pub fn condense(mut self, scale: f32) -> Self {
        self.shaping.scale_x = scale;
        self
    }

    pub fn language(mut self, language: LanguageIdentifier) -> Self {
        self.shaping.language = Some(language);
        self
    }

    /// Adds a feature after those already set.
    pub fn feature(mut self, feature: Feature) -> Self {
        self.shaping.features.push(feature);
        self
    }

    /// Sets one axis, in place where it is already set, so two styles built
    /// by the same calls in any number of repeats keep one order.
    pub fn variation(mut self, variation: Variation) -> Self {
        self.shaping.set_variation(variation);
        self
    }

    /// Shows the text in another case; the text itself keeps its own.
    pub fn transform(mut self, transform: TextTransform) -> Self {
        self.shaping.transform = transform;
        self
    }

    pub fn vertical_form(mut self, form: VerticalForm) -> Self {
        self.shaping.vertical_form = form;
        self
    }

    pub fn fill(mut self, fill: impl Into<Paint>) -> Self {
        self.paint.fill = fill.into();
        self
    }

    pub fn baseline_shift(mut self, shift: f32) -> Self {
        self.paint.baseline_shift = shift;
        self
    }

    /// Adds a decoration after those already set.
    pub fn decoration(mut self, decoration: Decoration) -> Self {
        self.paint.decorations.push(decoration);
        self
    }
}
