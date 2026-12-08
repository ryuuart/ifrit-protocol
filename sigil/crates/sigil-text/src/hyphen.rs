//! Words broken across lines.
//!
//! A soft hyphen in the text is a place a word may break. It shows nothing
//! where the word stays whole, and where a line ends at one the line ends
//! in a hyphen. [`hyphenate`] writes the soft hyphens a language's own
//! rules give; an author may as well type them.

use std::collections::HashMap;
use std::sync::{Arc, Mutex, OnceLock};

use hyphenation::{Hyphenator, Language, Load, Standard};
use sigil_core::{Error, Result};
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::{FontRef, MetadataProvider};

use crate::Paragraph;

/// The character that marks where a word may break.
pub const SOFT_HYPHEN: char = '\u{ad}';

/// The dictionaries read so far: reading one out of the binary costs far
/// more than hyphenating a paragraph with it.
fn dictionaries() -> &'static Mutex<HashMap<Language, Arc<Standard>>> {
    static READ: OnceLock<Mutex<HashMap<Language, Arc<Standard>>>> = OnceLock::new();
    READ.get_or_init(Mutex::default)
}

fn dictionary(language: &str) -> Result<Arc<Standard>> {
    let named = Language::try_from_code(language.to_lowercase()).ok_or_else(|| {
        Error::new(format!(
            "'{language}' is not a language there are hyphenation rules for: name one by its \
             tag, as en-us, en-gb, de-1996, fr or es"
        ))
    })?;
    let mut read = dictionaries().lock().unwrap_or_else(|poisoned| poisoned.into_inner());
    if let Some(dictionary) = read.get(&named) {
        return Ok(dictionary.clone());
    }
    let dictionary = Arc::new(Standard::from_embedded(named).map_err(|problem| {
        Error::new(format!("the hyphenation rules for '{language}' could not be read: {problem}"))
    })?);
    read.insert(named, dictionary.clone());
    Ok(dictionary)
}

/// `text` with a soft hyphen at every place the rules of `language` let a
/// word break. `language` is a tag such as `en-us`.
///
/// A word is a stretch of letters. One that already holds a soft hyphen is
/// left as its author broke it.
pub fn hyphenate(text: &str, language: &str) -> Result<String> {
    let dictionary = dictionary(language)?;
    let mut hyphenated = String::with_capacity(text.len() + text.len() / 4);
    let mut rest = text;
    while !rest.is_empty() {
        let word = rest
            .find(|character: char| !(character.is_alphabetic() || character == SOFT_HYPHEN))
            .unwrap_or(rest.len());
        if word == 0 {
            let other = rest.find(char::is_alphabetic).unwrap_or(rest.len());
            hyphenated.push_str(&rest[..other]);
            rest = &rest[other..];
            continue;
        }
        let (letters, after) = rest.split_at(word);
        if letters.contains(SOFT_HYPHEN) {
            hyphenated.push_str(letters);
        } else {
            let mut from = 0;
            for at in dictionary.hyphenate(letters).breaks {
                hyphenated.push_str(&letters[from..at]);
                hyphenated.push(SOFT_HYPHEN);
                from = at;
            }
            hyphenated.push_str(&letters[from..]);
        }
        rest = after;
    }
    Ok(hyphenated)
}

/// The glyph a face ends a broken word with and how far it advances at
/// `size`, or `None` when the face has no hyphen of either kind.
pub(crate) fn mark(font: &parley::FontData, size: f32, coords: &[i16]) -> Option<(u32, f32)> {
    let face = FontRef::from_index(font.data.as_ref(), font.index).ok()?;
    let glyph = ['\u{2010}', '-']
        .into_iter()
        .filter_map(|character| face.charmap().map(character))
        .find(|glyph| glyph.to_u32() != 0)?;
    let coords: Vec<NormalizedCoord> = coords.iter().map(|bits| NormalizedCoord::from_bits(*bits)).collect();
    let advance = face.glyph_metrics(Size::new(size), LocationRef::new(&coords)).advance_width(glyph)?;
    Some((glyph.to_u32(), advance))
}

impl Paragraph {
    /// Whether the text holds a place a word may break.
    pub(crate) fn breaks_words(&self) -> bool {
        self.text.contains(SOFT_HYPHEN)
    }
}

/// The first line of `set` at or after `from` that ends where a word
/// broke, and the room its hyphen takes.
pub(crate) fn first_broken(
    set: &parley::Layout<sigil_core::Color>,
    text: &str,
    from: usize,
) -> Option<(usize, f32)> {
    set.lines().enumerate().skip(from).find_map(|(index, line)| {
        if !ends_broken(line.break_reason(), text, line.text_range().end) {
            return None;
        }
        let run = line.runs().last()?;
        let coords: Vec<i16> = run.normalized_coords().iter().map(|coord| coord.to_bits()).collect();
        let (_, advance) = mark(run.font(), run.font_size(), &coords)?;
        Some((index, advance))
    })
}

/// Whether a line that ended for `reason` at byte `end` ended where a
/// word broke.
pub(crate) fn ends_broken(reason: parley::BreakReason, text: &str, end: usize) -> bool {
    reason == parley::BreakReason::Regular && text.get(..end).is_some_and(|set| set.ends_with(SOFT_HYPHEN))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_language_breaks_its_words_and_leaves_the_rest_alone() {
        let soft = |text: &str| text.replace('|', "\u{ad}");
        let table = [
            ("hyphenation", "hy|phen|a|tion"),
            ("Anfractuous, extensive.", "An|frac|tu|ous, ex|ten|sive."),
            ("a 12 the", "a 12 the"),
            ("", ""),
        ];
        for (text, broken) in table {
            assert_eq!(hyphenate(text, "en-us").unwrap(), soft(broken), "{text:?}");
        }
        // A word its author broke is left as it was broken.
        assert_eq!(hyphenate(&soft("hyphen|ation"), "en-us").unwrap(), soft("hyphen|ation"));
        assert!(hyphenate("a", "tlh").unwrap_err().to_string().contains("'tlh' is not a language"));
    }

    /// One face whose letters advance 0.6 em and whose hyphen 0.4 em.
    fn fonts() -> crate::Fonts {
        let mut fonts = crate::Fonts::new();
        let names = fonts
            .register(include_bytes!("../../../assets/fonts/Sans.ttf").to_vec())
            .unwrap();
        fonts.set_default(&names[0]).unwrap();
        fonts
    }

    fn set(text: &str, width: f32, align: crate::Align) -> crate::Layout {
        let style = crate::Style {
            size: 10.0,
            line_height: Some(1.0),
            ..crate::Style::default()
        };
        Paragraph {
            width: Some(width),
            align,
            ..Paragraph::new(text.replace('|', "\u{ad}"), style)
        }
        .layout(&mut fonts())
    }

    #[test]
    fn a_line_that_ends_where_a_word_broke_ends_in_a_hyphen_inside_its_width() {
        // Letters advance six and the hyphen four: six letters and the
        // hyphen are forty wide.
        let roomy = set("aaa|aaa|aaa", 50.0, crate::Align::Start);
        let ends: Vec<usize> = roomy.lines.iter().map(|line| line.text.end).collect();
        assert_eq!(ends, [10, 13]);
        let broken = roomy.runs.iter().rfind(|run| run.line == 0).unwrap();
        assert_eq!(broken.glyphs.glyphs.last().unwrap().x, 36.0);
        assert_eq!(roomy.lines[0].width, 40.0);
        // The same word in one line shows no hyphen at all.
        let whole = set("aaa|aaa", 100.0, crate::Align::Start);
        assert_eq!((whole.lines.len(), whole.lines[0].width), (1, 36.0));

        // Six letters fit in thirty-nine and their hyphen does not, so
        // the word breaks one place sooner.
        let tight = set("aaa|aaa|aaa", 39.0, crate::Align::Start);
        assert_eq!((tight.lines[0].text.end, tight.lines[0].width), (5, 22.0));

        // A line aligned to the end carries its hyphen to the edge and no
        // further.
        let ended = set("aaa|aaa|aaa", 50.0, crate::Align::End);
        let line = &ended.lines[0];
        assert_eq!((line.left, line.width), (10.0, 40.0));
    }
}
