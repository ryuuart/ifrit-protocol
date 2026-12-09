//! A style stated in part: every field optional, so a span says only what
//! it changes.

use fontique::{FontStyle, FontWeight, FontWidth};
use harfrust::Feature;
use harfrust::font::Variation;
use icu_locale_core::LanguageIdentifier;
use sigil_picture::Paint;

use crate::style::{Decoration, Family, Style, VerticalForm};
use crate::unicode::TextTransform;

/// The fields of a style a span states, each `None` where it states
/// nothing and the style it lies over stands.
///
/// A list is one value: features and decorations, when stated, replace the
/// list beneath whole, as CSS's `font-feature-settings` does. Variations
/// are the exception, each axis set in place, so an axis stated beneath
/// and not here stands.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Partial {
    pub family: Option<Family>,
    pub weight: Option<FontWeight>,
    pub width: Option<FontWidth>,
    pub slant: Option<FontStyle>,
    pub size: Option<f32>,
    pub letter_spacing: Option<f32>,
    pub word_spacing: Option<f32>,
    pub scale_x: Option<f32>,
    /// `Some(None)` states that the text is in no language in particular.
    pub language: Option<Option<LanguageIdentifier>>,
    pub features: Option<Vec<Feature>>,
    /// Axes set over those beneath, each in place; empty states none.
    pub variations: Vec<Variation>,
    pub transform: Option<TextTransform>,
    pub vertical_form: Option<VerticalForm>,
    pub fill: Option<Paint>,
    pub baseline_shift: Option<f32>,
    pub decorations: Option<Vec<Decoration>>,
}

impl Partial {
    /// Whether it states nothing, and so lies over any style as nothing.
    pub fn is_empty(&self) -> bool {
        *self == Self::default()
    }

    /// Whether applying it can move a glyph, so the text it covers is
    /// shaped or measured again, rather than only painted again.
    ///
    /// Word spacing is here although it is not part of a shaped segment:
    /// it changes a word's measured white space, which is what the line
    /// breaker reads.
    pub fn reshapes(&self) -> bool {
        self.family.is_some()
            || self.weight.is_some()
            || self.width.is_some()
            || self.slant.is_some()
            || self.size.is_some()
            || self.letter_spacing.is_some()
            || self.word_spacing.is_some()
            || self.scale_x.is_some()
            || self.language.is_some()
            || self.features.is_some()
            || !self.variations.is_empty()
            || self.transform.is_some()
            || self.vertical_form.is_some()
    }

    /// Folds `over` into this partial: every field `over` states replaces
    /// this one's, and its axes are set in place.
    pub fn merge(&mut self, over: &Partial) {
        fn take<T: Clone>(into: &mut Option<T>, over: &Option<T>) {
            if over.is_some() {
                into.clone_from(over);
            }
        }
        take(&mut self.family, &over.family);
        take(&mut self.weight, &over.weight);
        take(&mut self.width, &over.width);
        take(&mut self.slant, &over.slant);
        take(&mut self.size, &over.size);
        take(&mut self.letter_spacing, &over.letter_spacing);
        take(&mut self.word_spacing, &over.word_spacing);
        take(&mut self.scale_x, &over.scale_x);
        take(&mut self.language, &over.language);
        take(&mut self.features, &over.features);
        for variation in &over.variations {
            match self.variations.iter_mut().find(|present| present.tag == variation.tag) {
                Some(present) => present.value = variation.value,
                None => self.variations.push(*variation),
            }
        }
        take(&mut self.transform, &over.transform);
        take(&mut self.vertical_form, &over.vertical_form);
        take(&mut self.fill, &over.fill);
        take(&mut self.baseline_shift, &over.baseline_shift);
        take(&mut self.decorations, &over.decorations);
    }
}

impl Style {
    /// This style with every field `partial` states replaced.
    pub fn with(&self, partial: &Partial) -> Style {
        let mut style = self.clone();
        let shaping = &mut style.shaping;
        let paint = &mut style.paint;
        if let Some(family) = &partial.family {
            shaping.family = family.clone();
        }
        if let Some(weight) = partial.weight {
            shaping.weight = weight;
        }
        if let Some(width) = partial.width {
            shaping.width = width;
        }
        if let Some(slant) = partial.slant {
            shaping.slant = slant;
        }
        if let Some(size) = partial.size {
            shaping.size = size;
        }
        if let Some(spacing) = partial.letter_spacing {
            shaping.letter_spacing = spacing;
        }
        if let Some(spacing) = partial.word_spacing {
            shaping.word_spacing = spacing;
        }
        if let Some(scale) = partial.scale_x {
            shaping.scale_x = scale;
        }
        if let Some(language) = &partial.language {
            shaping.language.clone_from(language);
        }
        if let Some(features) = &partial.features {
            shaping.features.clone_from(features);
        }
        for variation in &partial.variations {
            shaping.set_variation(*variation);
        }
        if let Some(transform) = partial.transform {
            shaping.transform = transform;
        }
        if let Some(form) = partial.vertical_form {
            shaping.vertical_form = form;
        }
        if let Some(fill) = &partial.fill {
            paint.fill = fill.clone();
        }
        if let Some(shift) = partial.baseline_shift {
            paint.baseline_shift = shift;
        }
        if let Some(decorations) = &partial.decorations {
            paint.decorations.clone_from(decorations);
        }
        style
    }
}
