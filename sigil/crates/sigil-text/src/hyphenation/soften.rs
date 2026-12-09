//! A text prepared once with a soft hyphen at every place its words may
//! break, for an author who would rather keep the hyphenation in the text
//! than ask a hyphenator each time it is set.

use icu_locale_core::LanguageIdentifier;

use super::{Hyphenator, Limits};
use crate::unicode::{SOFT_HYPHEN, word_boundaries};

/// `text` with a soft hyphen inserted at every point `hyphenator` gives a
/// word in `language` that `limits` admits and keeps.
///
/// Words are as Unicode divides the text. Soft hyphens already in the text
/// stay where they are, and none is inserted beside one. [`Patterns`] and
/// [`Dictionaries`] give no points in a word that holds a soft hyphen, so
/// with either, preparing a text twice changes it once.
///
/// [`Patterns`]: super::Patterns
/// [`Dictionaries`]: super::Dictionaries
pub fn soften(
    text: &str,
    hyphenator: &dyn Hyphenator,
    language: Option<&LanguageIdentifier>,
    limits: &Limits,
) -> String {
    let mut softened = String::with_capacity(text.len() + text.len() / 4);
    let mut boundaries = word_boundaries(text);
    let mut start = boundaries.next().unwrap_or(0);
    for end in boundaries {
        let word = &text[start..end];
        let mut copied = 0;
        if limits.admits_word(word) {
            for point in hyphenator.break_points(word, language) {
                if point <= copied || !limits.keeps_point(word, point) {
                    continue;
                }
                if word[..point].ends_with(SOFT_HYPHEN) || word[point..].starts_with(SOFT_HYPHEN) {
                    continue;
                }
                softened.push_str(&word[copied..point]);
                softened.push(SOFT_HYPHEN);
                copied = point;
            }
        }
        softened.push_str(&word[copied..]);
        start = end;
    }
    softened
}

#[cfg(test)]
mod tests {
    use icu_locale_core::langid;

    use super::*;
    use crate::hyphenation::Patterns;

    /// A hyphenator that offers every character boundary inside a word.
    #[derive(Debug)]
    struct Everywhere;

    impl Hyphenator for Everywhere {
        fn break_points(&self, word: &str, _language: Option<&LanguageIdentifier>) -> Vec<usize> {
            (1..word.len()).filter(|&point| word.is_char_boundary(point)).collect()
        }
    }

    fn visible(text: &str) -> String {
        text.replace(SOFT_HYPHEN, "|")
    }

    #[test]
    fn every_kept_point_of_every_word_takes_a_soft_hyphen() {
        let patterns = Patterns::parse(langid!("en"), "n1a 1tion e1n").unwrap();
        let english = langid!("en");
        let softened = soften(
            "A hyphenation, then: national pens.",
            &patterns,
            Some(&english),
            &Limits::default(),
        );
        assert_eq!(visible(&softened), "A hyphe|n|a|tion, then: na|tional pens.");
        let other = langid!("fr");
        let untouched = soften("hyphenation", &patterns, Some(&other), &Limits::default());
        assert_eq!(untouched, "hyphenation");
    }

    #[test]
    fn a_soft_hyphen_in_the_text_stays_and_none_is_set_beside_it() {
        let limits = Limits {
            minimum_letters_before: 1,
            minimum_letters_after: 1,
            ..Limits::default()
        };
        let text = "abc\u{AD}def";
        let softened = soften(text, &Everywhere, None, &limits);
        assert_eq!(visible(&softened), "a|b|c|d|e|f");
        assert_eq!(soften(&softened, &Everywhere, None, &limits), softened);
    }
}
