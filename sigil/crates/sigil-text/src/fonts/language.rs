//! A language as fontique and harfrust each name one, worked out once for
//! each language identifier a text is set in.
//!
//! Both take a language as a tag, and spelling an identifier as a tag
//! formats a string; the memo does that the first time an identifier is
//! seen, so choosing a fallback face or shaping a word never does.

use fontique::Language as FallbackLanguage;
use harfrust::Language as ShapingLanguage;
use hashbrown::HashMap;
use icu_locale_core::LanguageIdentifier;

/// What one language identifier is called by the two crates that read it.
pub(crate) struct LanguageTags {
    /// The language, script and region fontique chooses fallback families
    /// by. Variants are dropped: fontique has no place for them.
    pub(crate) fallback: Option<FallbackLanguage>,
    /// The whole tag harfrust picks a face's language system by.
    pub(crate) shaping: Option<ShapingLanguage>,
}

impl LanguageTags {
    fn of(language: &LanguageIdentifier) -> Self {
        let tag = language.to_string();
        Self {
            fallback: FallbackLanguage::parse(&tag).ok(),
            shaping: ShapingLanguage::new(&tag),
        }
    }
}

/// Every language identifier asked about so far, with its tags.
#[derive(Default)]
pub(crate) struct LanguageMemo {
    known: HashMap<LanguageIdentifier, LanguageTags>,
}

impl LanguageMemo {
    /// The tags of `language`, worked out now if it has not been seen.
    pub(crate) fn tags(&mut self, language: &LanguageIdentifier) -> &LanguageTags {
        if !self.known.contains_key(language) {
            self.known.insert(language.clone(), LanguageTags::of(language));
        }
        &self.known[language]
    }
}

#[cfg(test)]
mod tests {
    use icu_locale_core::langid;

    use super::*;

    #[test]
    fn a_variant_reaches_the_shaper_and_not_fallback() {
        let mut memo = LanguageMemo::default();
        let tags = memo.tags(&langid!("de-CH-1901"));
        assert_eq!(
            tags.fallback.map(|language| language.as_str().to_owned()).as_deref(),
            Some("de-CH")
        );
        assert_eq!(tags.shaping.as_ref().map(ShapingLanguage::as_str), Some("de-ch-1901"));
        let script = memo.tags(&langid!("zh-Hant"));
        assert_eq!(
            script.fallback.map(|language| language.as_str().to_owned()).as_deref(),
            Some("zh-Hant")
        );
    }
}
