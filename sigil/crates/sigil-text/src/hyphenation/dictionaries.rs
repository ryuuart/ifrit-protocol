//! The pattern tables the `hyphenation` crate carries, one a language,
//! behind the engine's [`Hyphenator`].

use std::collections::HashMap;
use std::fmt;
use std::sync::{Arc, Mutex, PoisonError};

use ::hyphenation::{Hyphenator as _, Language, Load, Standard};
use icu_locale_core::{LanguageIdentifier, langid};

use super::Hyphenator;
use super::language::coverage;
use crate::unicode::{is_letter, lowercase_character};

/// Every language with a table, as the language identifier a word must
/// name for that table to answer it. Of several entries covering a word's
/// language the most specific wins, so `en-GB` takes British English and
/// any other `en` American.
const TABLES: &[(LanguageIdentifier, Language)] = &[
    (langid!("af"), Language::Afrikaans),
    (langid!("am"), Language::Ethiopic),
    (langid!("as"), Language::Assamese),
    (langid!("be"), Language::Belarusian),
    (langid!("bg"), Language::Bulgarian),
    (langid!("bn"), Language::Bengali),
    (langid!("ca"), Language::Catalan),
    (langid!("cop"), Language::Coptic),
    (langid!("cs"), Language::Czech),
    (langid!("cu"), Language::SlavonicChurch),
    (langid!("cy"), Language::Welsh),
    (langid!("da"), Language::Danish),
    (langid!("de"), Language::German1996),
    (langid!("de-1901"), Language::German1901),
    (langid!("de-1996"), Language::German1996),
    (langid!("de-CH-1901"), Language::GermanSwiss),
    (langid!("el"), Language::GreekMono),
    (langid!("el-monoton"), Language::GreekMono),
    (langid!("el-polyton"), Language::GreekPoly),
    (langid!("en"), Language::EnglishUS),
    (langid!("en-GB"), Language::EnglishGB),
    (langid!("en-US"), Language::EnglishUS),
    (langid!("eo"), Language::Esperanto),
    (langid!("es"), Language::Spanish),
    (langid!("et"), Language::Estonian),
    (langid!("eu"), Language::Basque),
    (langid!("fi"), Language::Finnish),
    (langid!("fr"), Language::French),
    (langid!("fur"), Language::Friulan),
    (langid!("ga"), Language::Irish),
    (langid!("gl"), Language::Galician),
    (langid!("grc"), Language::GreekAncient),
    (langid!("gu"), Language::Gujarati),
    (langid!("hi"), Language::Hindi),
    (langid!("hr"), Language::Croatian),
    (langid!("hsb"), Language::Uppersorbian),
    (langid!("hu"), Language::Hungarian),
    (langid!("hy"), Language::Armenian),
    (langid!("ia"), Language::Interlingua),
    (langid!("id"), Language::Indonesian),
    (langid!("is"), Language::Icelandic),
    (langid!("it"), Language::Italian),
    (langid!("ka"), Language::Georgian),
    (langid!("kmr"), Language::Kurmanji),
    (langid!("kn"), Language::Kannada),
    (langid!("la"), Language::Latin),
    (langid!("lt"), Language::Lithuanian),
    (langid!("lv"), Language::Latvian),
    (langid!("mk"), Language::Macedonian),
    (langid!("ml"), Language::Malayalam),
    (langid!("mn"), Language::Mongolian),
    (langid!("mr"), Language::Marathi),
    (langid!("mul-Ethi"), Language::Ethiopic),
    (langid!("nb"), Language::NorwegianBokmal),
    (langid!("nl"), Language::Dutch),
    (langid!("nn"), Language::NorwegianNynorsk),
    (langid!("no"), Language::NorwegianBokmal),
    (langid!("oc"), Language::Occitan),
    (langid!("or"), Language::Oriya),
    (langid!("pa"), Language::Panjabi),
    (langid!("pi"), Language::Pali),
    (langid!("pl"), Language::Polish),
    (langid!("pms"), Language::Piedmontese),
    (langid!("pt"), Language::Portuguese),
    (langid!("rm"), Language::Romansh),
    (langid!("ro"), Language::Romanian),
    (langid!("ru"), Language::Russian),
    (langid!("sa"), Language::Sanskrit),
    (langid!("sh"), Language::SerbocroatianLatin),
    (langid!("sh-Cyrl"), Language::SerbocroatianCyrillic),
    (langid!("sk"), Language::Slovak),
    (langid!("sl"), Language::Slovenian),
    (langid!("sq"), Language::Albanian),
    (langid!("sr"), Language::SerbianCyrillic),
    (langid!("sr-Latn"), Language::SerbocroatianLatin),
    (langid!("sv"), Language::Swedish),
    (langid!("ta"), Language::Tamil),
    (langid!("te"), Language::Telugu),
    (langid!("th"), Language::Thai),
    (langid!("ti"), Language::Ethiopic),
    (langid!("tk"), Language::Turkmen),
    (langid!("tr"), Language::Turkish),
    (langid!("uk"), Language::Ukrainian),
    (langid!("zh-Latn-pinyin"), Language::Chinese),
];

/// The table that answers a word in `language`, if any does.
fn table_for(language: &LanguageIdentifier) -> Option<Language> {
    TABLES
        .iter()
        .filter_map(|(table, named)| coverage(table, language).map(|specificity| (specificity, *named)))
        .max_by_key(|&(specificity, _)| specificity)
        .map(|(_, named)| named)
}

/// The `hyphenation` crate's tables, which are TeX's published pattern
/// files with their exception lists, as one [`Hyphenator`] for every
/// language they cover.
///
/// A word gets the points [`Patterns`](super::Patterns) gives it when
/// reading the same language's TeX table (its patterns, then `exceptions`
/// and its hyphenated words): letters are lower-cased one character at a
/// time, a word holding any character that is not a letter gets none, and
/// the places considered run from before the second letter to before the
/// second-last. Two kinds of word differ. An exception the TeX list spells
/// with a capital ("Alex-an-der") is never matched here, because the crate
/// keeps its exceptions as spelled and a word is looked up lower-cased, so
/// the patterns answer it instead. And an exception's hyphen before its
/// last letter ("lar-ce-n") is dropped here and kept by `Patterns`. The
/// minimum letters a TeX table asks to stay either side of a hyphen are not
/// applied here; [`Limits`](super::Limits) applies the paragraph's.
///
/// A language's table is read the first time a word in it is asked about
/// and kept for the life of the value. A language no table covers, and a
/// table that cannot be read, give no points.
#[derive(Default)]
pub struct Dictionaries {
    loaded: Mutex<HashMap<Language, Option<Arc<Standard>>>>,
}

impl Dictionaries {
    /// No table read yet.
    pub fn new() -> Self {
        Self::default()
    }

    /// The table of `language`, read now if it has not been.
    fn table(&self, language: Language) -> Option<Arc<Standard>> {
        let mut loaded = self.loaded.lock().unwrap_or_else(PoisonError::into_inner);
        loaded
            .entry(language)
            .or_insert_with(|| {
                let mut table = Standard::from_embedded(language).ok()?;
                // The crate keeps a table's own minimum letters either side
                // of a break; these let it name every place Liang's method
                // considers, and the paragraph's limits decide which stay.
                table.minima = (1, 2);
                Some(Arc::new(table))
            })
            .clone()
    }
}

impl fmt::Debug for Dictionaries {
    /// The languages whose tables have been read, not the tables.
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        let loaded = self.loaded.lock().unwrap_or_else(PoisonError::into_inner);
        let mut languages: Vec<&Language> = loaded.keys().collect();
        languages.sort();
        formatter
            .debug_struct("Dictionaries")
            .field("loaded", &languages)
            .finish()
    }
}

impl Hyphenator for Dictionaries {
    fn break_points(&self, word: &str, language: Option<&LanguageIdentifier>) -> Vec<usize> {
        let Some(table) = language.and_then(table_for).and_then(|language| self.table(language)) else {
            return Vec::new();
        };
        // The word lowered a character at a time, with where each lowered
        // character starts and where it came from. A lowered character may
        // be longer or shorter in bytes than the original.
        let mut lowered = String::with_capacity(word.len());
        let mut starts = Vec::with_capacity(word.len());
        for (offset, character) in word.char_indices() {
            if !is_letter(character) {
                return Vec::new();
            }
            starts.push((lowered.len(), offset));
            lowered.push(lowercase_character(character));
        }
        table
            .opportunities(&lowered)
            .into_iter()
            .filter_map(|point| {
                let index = starts.binary_search_by_key(&point, |&(lowered, _)| lowered).ok()?;
                Some(starts[index].1)
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn broken(dictionaries: &Dictionaries, word: &str, language: &str) -> String {
        let language: LanguageIdentifier = language.parse().unwrap();
        let mut text = word.to_owned();
        for point in dictionaries.break_points(word, Some(&language)).into_iter().rev() {
            text.insert(point, '-');
        }
        text
    }

    #[test]
    fn a_word_breaks_by_the_table_of_its_language() {
        let dictionaries = Dictionaries::new();
        let table = [
            ("hyphenation", "en", "hy-phen-a-tion"),
            ("hyphenation", "en-US", "hy-phen-a-tion"),
            ("HYPHENATION", "en-US", "HY-PHEN-A-TION"),
            ("Silbentrennung", "de", "Sil-ben-tren-nung"),
            ("SILBENTRENNUNG", "de-DE", "SIL-BEN-TREN-NUNG"),
            ("Übersetzung", "de", "Über-set-zung"),
            ("ÜBERSETZUNG", "de", "ÜBER-SET-ZUNG"),
            // A language no table covers, and a word that is not all
            // letters, are left whole.
            ("hyphenation", "tlh", "hyphenation"),
            ("hyphen-ation", "en", "hyphen-ation"),
            ("hyphenation2", "en", "hyphenation2"),
        ];
        for (word, language, expected) in table {
            assert_eq!(
                broken(&dictionaries, word, language),
                expected,
                "{word:?} in {language}"
            );
        }
        assert!(dictionaries.break_points("hyphenation", None).is_empty());
    }

    #[test]
    fn british_english_has_a_table_of_its_own() {
        let dictionaries = Dictionaries::new();
        assert_eq!(table_for(&langid!("en-GB")), Some(Language::EnglishGB));
        assert_eq!(table_for(&langid!("en-AU")), Some(Language::EnglishUS));
        assert_eq!(table_for(&langid!("de-CH-1901")), Some(Language::GermanSwiss));
        assert_eq!(table_for(&langid!("de-DE-1901")), Some(Language::German1901));
        assert_eq!(broken(&dictionaries, "progress", "en-GB"), "pro-gress");
        assert_eq!(broken(&dictionaries, "progress", "en-US"), "progress");
    }

    #[test]
    fn a_table_is_read_once_and_kept() {
        let dictionaries = Dictionaries::new();
        let english = langid!("en");
        assert!(dictionaries.loaded.lock().unwrap().is_empty());
        dictionaries.break_points("hyphenation", Some(&english));
        let first = dictionaries.table(Language::EnglishUS).unwrap();
        dictionaries.break_points("specimen", Some(&english));
        assert!(Arc::ptr_eq(&first, &dictionaries.table(Language::EnglishUS).unwrap()));
        assert_eq!(format!("{dictionaries:?}"), "Dictionaries { loaded: [EnglishUS] }");
    }
}
