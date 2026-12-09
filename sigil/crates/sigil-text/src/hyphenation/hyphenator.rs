//! The one question asked of something outside the engine: where a word
//! may be broken with a hyphen.
//!
//! Where lines may break between words is a fact about Unicode, and the
//! analysis finds it alone. Where a word may be broken inside itself is a
//! fact about a language, so the analysis asks a hyphenator, and a breaker
//! later decides which of the places it named a line takes.

use std::fmt::Debug;

use icu_locale_core::LanguageIdentifier;

/// Something that knows where words of some languages may be broken with a
/// hyphen.
///
/// A paragraph holds one as `Arc<dyn Hyphenator>`, which is why the trait
/// is object safe and asks for `Send + Sync`. It must answer the same word
/// in the same language the same way every time: the words it breaks are
/// shaped once and kept, and a hyphenator that changed its mind would leave
/// them disagreeing with a fresh analysis.
pub trait Hyphenator: Debug + Send + Sync {
    /// The byte offsets inside `word` where it may be broken, ascending,
    /// each on a character boundary and strictly between the word's start
    /// and its end.
    ///
    /// `word` is one word as the analysis cut it, without the white space
    /// after it and without a soft hyphen typed at its end. `language` is
    /// the language the word is set in; `None` is a text that never said,
    /// and a hyphenator answers it with no points rather than with a guess.
    /// A word or a language the hyphenator knows nothing of has no points.
    fn break_points(&self, word: &str, language: Option<&LanguageIdentifier>) -> Vec<usize>;
}
