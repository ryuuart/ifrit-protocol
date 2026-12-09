//! Text shown in another case.

use icu_locale_core::{LanguageIdentifier, langid};

use crate::unicode::TextTransform;

const ROOT: LanguageIdentifier = LanguageIdentifier::UNKNOWN;

#[test]
fn a_full_case_mapping_may_lengthen_the_text_it_maps() {
    assert_eq!(TextTransform::Uppercase.apply("hello", &ROOT, true), "HELLO");
    assert_eq!(TextTransform::Lowercase.apply("HeLLo", &ROOT, true), "hello");
    assert_eq!(
        TextTransform::Uppercase.apply("straße", &ROOT, true),
        "STRASSE",
        "a full mapping may lengthen the text"
    );
}

#[test]
fn capitalize_touches_only_the_first_character() {
    assert_eq!(TextTransform::Capitalize.apply("hELLO", &ROOT, true), "HELLO");
    assert_eq!(
        TextTransform::Capitalize.apply("ǆap", &ROOT, true),
        "ǅap",
        "title case differs from upper case for the dz digraph"
    );
    assert_eq!(TextTransform::Capitalize.apply("", &ROOT, true), "");
}

#[test]
fn the_language_changes_the_mapping() {
    assert_eq!(
        TextTransform::Uppercase.apply("istanbul", &langid!("tr"), true),
        "İSTANBUL"
    );
    assert_eq!(
        TextTransform::Uppercase.apply("istanbul", &langid!("en"), true),
        "ISTANBUL"
    );
}
