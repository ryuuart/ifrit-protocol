//! Where a line may end, and which of those places a line must end at.
//!
//! The places are those of the Unicode line breaking algorithm, found by
//! ICU's line segmenter with its dictionaries, so the scripts written
//! without spaces between words (Thai, Lao, Khmer, Myanmar) break between
//! their words. A paragraph tailors the algorithm with [`LineBreakRules`].

use icu_locale_core::LanguageIdentifier;
use icu_segmenter::LineSegmenter;
use icu_segmenter::iterators::LineBreakIterator;
use icu_segmenter::options::{LineBreakOptions, LineBreakStrictness, LineBreakWordOption};
use icu_segmenter::scaffold::Utf8;

use super::class::is_hard_line_break;

/// One place a line may end: the byte offset just past the last character
/// the line would hold, and whether the text demands the line end there.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct LineBreak {
    /// The byte offset one past the character the break follows.
    pub offset: usize,
    /// Whether the line must end here: the break follows a character whose
    /// line-break class breaks unconditionally. A carriage return followed
    /// by a line feed is one mandatory break, after the line feed.
    pub mandatory: bool,
}

/// The rules a paragraph sets for where its lines may break, owned so the
/// paragraph can keep them.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct LineBreakRules {
    /// How strictly punctuation and small kana are kept from the start of a
    /// line, as CSS `line-break` says. The default is strict, which is what
    /// an untailored text gets.
    pub strictness: LineBreakStrictness,
    /// Whether lines may break inside words, or not between letters of
    /// ideographic text either, as CSS `word-break` says.
    pub word_break: LineBreakWordOption,
    /// The language of the content. Chinese and Japanese allow some breaks
    /// under the normal and loose strictness that other languages do not.
    pub language: Option<LanguageIdentifier>,
}

impl LineBreakRules {
    // The segmenter is built from static tables, each call, which costs a
    // few lookups and no allocation.
    fn segmenter(&self) -> icu_segmenter::LineSegmenterBorrowed<'static> {
        let mut options = LineBreakOptions::default();
        options.strictness = Some(self.strictness);
        options.word_option = Some(self.word_break);
        options.content_locale = self.language.as_ref();
        LineSegmenter::new_dictionary(options)
    }
}

/// Every place in `text` a line may end, in order.
///
/// The end of the text is always the last; the start of the text is never
/// one, except that an empty text answers with the single place 0. The end
/// of the text is mandatory only when it follows a hard break character.
pub fn line_breaks<'text>(text: &'text str, rules: &LineBreakRules) -> LineBreaks<'text> {
    let mut segments = rules.segmenter().segment_str(text);
    // The segmenter reports the start of the text first, which is no place
    // a line can end.
    segments.next();
    LineBreaks {
        text,
        segments,
        empty: text.is_empty(),
    }
}

/// The places a line may end in a text, in order; made by [`line_breaks`].
#[derive(Debug)]
pub struct LineBreaks<'text> {
    text: &'text str,
    segments: LineBreakIterator<'static, 'text, Utf8>,
    // An empty text still has one place, at 0, which the segmenter does not
    // repeat after the start.
    empty: bool,
}

impl Iterator for LineBreaks<'_> {
    type Item = LineBreak;

    fn next(&mut self) -> Option<LineBreak> {
        if self.empty {
            self.empty = false;
            return Some(LineBreak {
                offset: 0,
                mandatory: false,
            });
        }
        let offset = self.segments.next()?;
        let mandatory = self.text[..offset].chars().next_back().is_some_and(is_hard_line_break);
        Some(LineBreak { offset, mandatory })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_break_follows_the_space_and_the_last_ends_the_text() {
        let offsets: Vec<usize> = line_breaks("one two", &LineBreakRules::default())
            .map(|entry| entry.offset)
            .collect();
        assert_eq!(offsets, [4, 7]);
    }

    #[test]
    fn a_text_ending_in_a_line_feed_ends_in_a_mandatory_break() {
        let breaks: Vec<LineBreak> = line_breaks("a\n", &LineBreakRules::default()).collect();
        assert_eq!(
            breaks,
            [LineBreak {
                offset: 2,
                mandatory: true
            }]
        );
    }

    #[test]
    fn thai_breaks_between_the_words_of_the_dictionary() {
        // ภาษา ไทย ง่าย นิด เดียว, written with no spaces between them.
        let text = "ภาษาไทยง่ายนิดเดียว";
        let offsets: Vec<usize> = line_breaks(text, &LineBreakRules::default())
            .map(|entry| entry.offset)
            .collect();
        assert_eq!(offsets, [12, 21, 33, 42, 57]);
    }
}
