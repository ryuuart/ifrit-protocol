//! Tables read as text and the points they give. Offsets are bytes, so
//! "ü", "ε" and "λ" take two each.

use icu_locale_core::{LanguageIdentifier, langid};

use crate::hyphenation::{Hyphenator, Patterns};

/// A part of Liang's English (US) table, mostly prefix, suffix and
/// consonant-cluster patterns, with fourteen exceptions.
const ENGLISH_SUBSET: &str = include_str!("english_subset.txt");

fn points(patterns: &Patterns, word: &str, language: &str) -> Vec<usize> {
    let language: Option<LanguageIdentifier> = (!language.is_empty()).then(|| language.parse().unwrap());
    patterns.break_points(word, language.as_ref())
}

#[test]
fn a_table_answers_for_the_language_it_declares_and_no_other() {
    let german = Patterns::parse(langid!("de"), "ü1be").unwrap();
    assert_eq!(points(&german, "über", "de-DE"), [2], "ü-ber");
    assert!(
        points(&german, "über", "en-US").is_empty(),
        "no answer beats a misspelling"
    );
    assert!(
        points(&german, "über", "").is_empty(),
        "a text that never said its language"
    );
}

#[test]
fn letters_outside_ascii_are_letters_like_any_other() {
    // The same pattern reaches the word however the word is capitalised,
    // and a table written over one alphabet says nothing about another.
    let german = Patterns::parse(langid!("de"), "ü1be").unwrap();
    let greek = Patterns::parse(langid!("el"), "λ1λη").unwrap();
    assert_eq!(points(&german, "Über", "de"), [2]);
    assert_eq!(points(&greek, "ελλην", "el"), [4]);
}

#[test]
fn a_word_that_is_not_all_letters_is_left_whole() {
    let german = Patterns::parse(langid!("de"), "ü1be 1be").unwrap();
    assert!(points(&german, "über2", "de").is_empty(), "a digit is not a letter");
    assert!(
        points(&german, "über-alles", "de").is_empty(),
        "a word already carrying a hyphen"
    );
}

#[test]
fn exception_spellings_and_comments_survive_the_parse() {
    let german = Patterns::parse(
        langid!("de"),
        "% Über alles, a licence header\nü1be\nexceptions\nüber\n",
    )
    .unwrap();
    assert!(
        points(&german, "über", "de").is_empty(),
        "the exception spelling forbids the break"
    );
    assert_eq!(german.pattern_count(), 1, "the comment held no pattern");
}

#[test]
fn patterns_open_breaks_inside_words() {
    let english = Patterns::parse(langid!("en"), ENGLISH_SUBSET).unwrap();
    assert!(english.pattern_count() > 100);
    let found = points(&english, "hyphenation", "en-US");
    assert!(!found.is_empty());
    assert!(found.iter().all(|&offset| offset > 0 && offset < 11), "{found:?}");
}

#[test]
fn a_table_read_twice_breaks_a_word_the_same_way() {
    let once = Patterns::parse(langid!("en"), ENGLISH_SUBSET).unwrap();
    let twice = Patterns::parse(langid!("en"), ENGLISH_SUBSET).unwrap();
    let found = points(&once, "specimen", "en");
    assert!(!found.is_empty(), "the table breaks no specimen");
    assert_eq!(found, points(&twice, "specimen", "en"));
    assert_eq!(once, twice);
}
