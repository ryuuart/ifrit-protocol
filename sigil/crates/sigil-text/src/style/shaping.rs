//! What the shaper reads of a style.

use std::hash::{Hash, Hasher};

use fontique::{FontStyle, FontWeight, FontWidth};
use harfrust::Feature;
use harfrust::font::Variation;
use icu_locale_core::LanguageIdentifier;

use crate::style::{Family, VerticalForm};
use crate::style::bits::{Bitwise, BitwiseSlice};
use crate::unicode::TextTransform;

/// Everything about a style that can move a glyph: the face it is set in,
/// its size, its tracking and condensation, its language, features and
/// axes, the case it is shown in and how it stands in a column.
///
/// A change to any field but `word_spacing` shapes the text it covers
/// again. Anything that only changes how placed glyphs are painted belongs
/// in [`PaintStyle`](crate::style::PaintStyle) instead.
///
/// Two styles are equal, and hash alike, when every float in them has the
/// same bits.
#[derive(Clone, Debug)]
pub struct ShapingStyle {
    pub family: Family,
    /// The weight asked of the family. A family answers with its nearest
    /// face, and a face with a `wght` axis is set at this weight.
    pub weight: FontWeight,
    /// The width asked of the family, answered as the weight is, on `wdth`.
    pub width: FontWidth,
    /// Upright, italic or oblique. A family with no such face answers with
    /// an axis that leans, or with a slant drawn onto its upright face.
    pub slant: FontStyle,
    /// The em size, in the page's units.
    pub size: f32,
    /// Added after each cluster of a segment, its last one too.
    pub letter_spacing: f32,
    /// Added to the white space after a word once it is measured, so it
    /// is not part of what a shaped segment is; the result never falls
    /// below zero.
    pub word_spacing: f32,
    /// Glyphs and their advances are scaled across by this, which is how a
    /// face with no `wdth` axis is condensed. Letter spacing is not scaled,
    /// and down a column only a glyph's width is, never its advance.
    pub scale_x: f32,
    /// The language the text is in, which chooses fallback faces and the
    /// face's localised forms. `None` states none.
    pub language: Option<LanguageIdentifier>,
    /// OpenType features, each over the whole of a shaped segment.
    pub features: Vec<Feature>,
    /// Positions on the face's axes, applied after the weight, width and
    /// slant chose theirs, so an axis named here wins. Order matters to a
    /// style's identity: keep one order wherever a style is built.
    pub variations: Vec<Variation>,
    /// The case the text is shown in. The text keeps its own case; what is
    /// shaped is the text mapped, under the style's language.
    pub transform: TextTransform,
    /// How the text stands in a vertical column; a horizontal paragraph
    /// reads none of it.
    pub vertical_form: VerticalForm,
}

impl Default for ShapingStyle {
    fn default() -> Self {
        Self {
            family: Family::Default,
            weight: FontWeight::NORMAL,
            width: FontWidth::NORMAL,
            slant: FontStyle::Normal,
            size: 16.0,
            letter_spacing: 0.0,
            word_spacing: 0.0,
            scale_x: 1.0,
            language: None,
            features: Vec::new(),
            variations: Vec::new(),
            transform: TextTransform::None,
            vertical_form: VerticalForm::Auto,
        }
    }
}

impl ShapingStyle {
    /// The attributes a family is matched against.
    pub fn attributes(&self) -> fontique::Attributes {
        fontique::Attributes::new(self.width, self.slant, self.weight)
    }

    /// Sets the axis `variation` names, in place where it already stands
    /// so a style built by the same calls keeps one order.
    pub fn set_variation(&mut self, variation: Variation) {
        match self.variations.iter_mut().find(|present| present.tag == variation.tag) {
            Some(present) => present.value = variation.value,
            None => self.variations.push(variation),
        }
    }

    /// The style as a value that is `Eq` and `Hash`.
    #[allow(clippy::type_complexity, reason = "a tuple is what compares and hashes field by field")]
    fn identity(
        &self,
    ) -> (
        &Family,
        u32,
        u32,
        (u8, Option<u32>),
        [u32; 4],
        &Option<LanguageIdentifier>,
        FeatureList<'_>,
        BitwiseSlice<'_, Variation>,
        TextTransform,
        VerticalForm,
    ) {
        (
            &self.family,
            self.weight.bits(),
            self.width.bits(),
            self.slant.bits(),
            [self.size.bits(), self.letter_spacing.bits(), self.word_spacing.bits(), self.scale_x.bits()],
            &self.language,
            FeatureList(&self.features),
            BitwiseSlice(&self.variations),
            self.transform,
            self.vertical_form,
        )
    }
}

impl PartialEq for ShapingStyle {
    fn eq(&self, other: &Self) -> bool {
        self.identity() == other.identity()
    }
}

impl Eq for ShapingStyle {}

impl Hash for ShapingStyle {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.identity().hash(state);
    }
}

/// A list of features as a value that is `Eq`.
///
/// harfrust's feature is integers and a tag throughout but declares only
/// `PartialEq`, which here is already an equivalence.
#[derive(Clone, Copy, Debug, Hash, PartialEq)]
pub(crate) struct FeatureList<'a>(pub &'a [Feature]);

impl Eq for FeatureList<'_> {}
