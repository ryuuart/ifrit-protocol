//! Whether the language a table of break points is written for covers the
//! language a word is set in.

use icu_locale_core::LanguageIdentifier;

/// How specifically `table` covers `word`: `None` when it does not cover
/// it, otherwise the number of subtags `table` names, so that of several
/// tables covering one word the most specific can be chosen.
///
/// A table covers a word when their language subtags are equal and every
/// other subtag the table names (its script, its region, each of its
/// variants) the word names too. A table for `en` covers a word in `en`,
/// `en-US` and `en-GB-oxendict`; a table for `en-GB` covers none of `en`,
/// `en-US` or `enm`.
pub(super) fn coverage(table: &LanguageIdentifier, word: &LanguageIdentifier) -> Option<usize> {
    let covered = table.language == word.language
        && table.script.is_none_or(|script| word.script == Some(script))
        && table.region.is_none_or(|region| word.region == Some(region))
        && table.variants.iter().all(|variant| word.variants.contains(variant));
    covered
        .then(|| 1 + usize::from(table.script.is_some()) + usize::from(table.region.is_some()) + table.variants.len())
}

#[cfg(test)]
mod tests {
    use icu_locale_core::langid;

    use super::*;

    #[test]
    fn a_table_covers_a_word_whose_subtags_it_names_a_part_of() {
        let table = [
            (langid!("en"), langid!("en-US"), Some(1)),
            (langid!("en"), langid!("en"), Some(1)),
            (langid!("en-GB"), langid!("en-GB-oxendict"), Some(2)),
            (langid!("de-1901"), langid!("de-CH-1901"), Some(2)),
            (langid!("sr-Latn"), langid!("sr-Latn-RS"), Some(2)),
            (langid!("en-GB"), langid!("en"), None),
            (langid!("en-GB"), langid!("en-US"), None),
            (langid!("en"), langid!("enm"), None),
            (langid!("sr-Latn"), langid!("sr-Cyrl"), None),
        ];
        for (table, word, expected) in table {
            assert_eq!(coverage(&table, &word), expected, "{table} over {word}");
        }
    }
}
