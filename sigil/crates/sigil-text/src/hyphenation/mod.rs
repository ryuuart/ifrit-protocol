//! Where a word may be broken with a hyphen.
//!
//! A [`Hyphenator`] names the places inside a word where it may break, for
//! the language it is set in; [`Limits`] decide which words are asked and
//! which of the places named are kept. [`Patterns`] is Liang's method over
//! a table in TeX's pattern format, and [`Dictionaries`] the published
//! tables of many languages behind the same question. [`soften`] writes
//! the kept places into a text as soft hyphens. Positions are byte offsets
//! into the word's UTF-8 text.

mod dictionaries;
mod hyphenator;
mod language;
mod limits;
mod patterns;
mod soften;

#[cfg(test)]
mod tests;

pub use dictionaries::Dictionaries;
pub use hyphenator::Hyphenator;
pub use limits::Limits;
pub use patterns::Patterns;
pub use soften::soften;
