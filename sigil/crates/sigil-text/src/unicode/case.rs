//! Case: the text a style asks to be shown in another case, mapped under
//! the text's language, and the single-character lower case a text is
//! matched against a table with.
//!
//! A mapping is Unicode's full one, so the text may grow ("ß" in upper
//! case is "SS") and a byte offset into the mapped text need not name the
//! character it came from. Where breaks are found the text is unmapped.

use std::borrow::Cow;

use icu_casemap::CaseMapper;
use icu_casemap::options::{LeadingAdjustment, TitlecaseOptions, TrailingCase};
use icu_locale_core::LanguageIdentifier;

/// The case a style asks text to be shown in.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextTransform {
    /// As written.
    #[default]
    None,
    /// Every character in upper case.
    Uppercase,
    /// Every character in lower case.
    Lowercase,
    /// The first character of each word in title case and the rest as
    /// written; nothing else of the word is lowered.
    Capitalize,
}

impl TextTransform {
    /// `text` shown in this case under `language`, borrowed when the
    /// mapping changes nothing.
    ///
    /// `opens_word` says whether `text` begins a word: [`Capitalize`]
    /// changes only a text that does, and then only its first character.
    /// A language with rules of its own maps by them ("i" in Turkish upper
    /// case is "İ"); [`LanguageIdentifier::UNKNOWN`] maps by the root rules.
    ///
    /// [`Capitalize`]: TextTransform::Capitalize
    pub fn apply<'text>(self, text: &'text str, language: &LanguageIdentifier, opens_word: bool) -> Cow<'text, str> {
        let mapper = CaseMapper::new();
        match self {
            TextTransform::None => Cow::Borrowed(text),
            TextTransform::Uppercase => mapper.uppercase_to_string(text, language),
            TextTransform::Lowercase => mapper.lowercase_to_string(text, language),
            TextTransform::Capitalize => {
                let Some(first) = text.chars().next().filter(|_| opens_word) else {
                    return Cow::Borrowed(text);
                };
                // The first character alone is mapped, so nothing after it
                // is lowered and no digraph reaches past it.
                let (head, rest) = text.split_at(first.len_utf8());
                let mut options = TitlecaseOptions::default();
                options.leading_adjustment = Some(LeadingAdjustment::None);
                options.trailing_case = Some(TrailingCase::Unchanged);
                match mapper.titlecase_segment_with_only_case_data_to_string(head, language, options) {
                    Cow::Borrowed(_) => Cow::Borrowed(text),
                    Cow::Owned(mut mapped) => {
                        mapped.push_str(rest);
                        Cow::Owned(mapped)
                    }
                }
            }
        }
    }
}

/// The simple lower case of one character, under no language: one
/// character in and one out, so it stands where its input stood. A
/// character with no lower case comes back as it is.
pub fn lowercase_character(character: char) -> char {
    CaseMapper::new().simple_lowercase(character)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn an_unchanged_text_is_borrowed() {
        let root = LanguageIdentifier::UNKNOWN;
        assert!(matches!(
            TextTransform::Uppercase.apply("ABC", &root, true),
            Cow::Borrowed(_)
        ));
        assert!(matches!(
            TextTransform::Capitalize.apply("Abc", &root, true),
            Cow::Borrowed(_)
        ));
    }

    #[test]
    fn capitalize_leaves_a_text_that_does_not_open_a_word() {
        let root = LanguageIdentifier::UNKNOWN;
        assert_eq!(TextTransform::Capitalize.apply("abc", &root, false), "abc");
        assert_eq!(TextTransform::Capitalize.apply("abc", &root, true), "Abc");
    }
}
