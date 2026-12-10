//! Line breaks, grapheme clusters, words and sentences. Offsets are bytes.

use icu_locale_core::langid;
use icu_segmenter::options::LineBreakStrictness;

use crate::unicode::{LineBreak, LineBreakRules, grapheme_boundaries, line_breaks, sentence_starts, word_boundaries};

// The offsets alone, for the cases where whether a break is mandatory is
// not what is under test.
fn break_offsets(text: &str, rules: &LineBreakRules) -> Vec<usize> {
    line_breaks(text, rules).map(|entry| entry.offset).collect()
}

fn untailored(text: &str) -> Vec<usize> {
    break_offsets(text, &LineBreakRules::default())
}

fn japanese(strictness: LineBreakStrictness) -> LineBreakRules {
    LineBreakRules {
        strictness,
        language: Some(langid!("ja")),
        ..LineBreakRules::default()
    }
}

#[test]
fn line_breaks_follow_spaces_and_end_at_the_text() {
    assert_eq!(untailored("one two\nthree"), [4, 8, 13]);
    assert_eq!(untailored(""), [0]);
    assert_eq!(untailored("word"), [4]);
}

#[test]
fn the_text_says_which_breaks_it_demands() {
    // A carriage return and line feed together are one mandatory break,
    // and the vertical tab and form feed are mandatory too.
    let breaks: Vec<LineBreak> = line_breaks("a\r\nb\u{000B}c", &LineBreakRules::default()).collect();
    assert_eq!(
        breaks,
        [
            LineBreak {
                offset: 3,
                mandatory: true
            },
            LineBreak {
                offset: 5,
                mandatory: true
            },
            LineBreak {
                offset: 6,
                mandatory: false
            },
        ],
        "the end of the text is not mandatory unless a hard break precedes it"
    );
    assert!(line_breaks("one two", &LineBreakRules::default()).all(|entry| !entry.mandatory));
}

#[test]
fn the_strictness_is_where_a_scripts_own_prohibitions_come_from() {
    // Strict rules forbid a break before a small kana; loose ones allow it.
    let text = "\u{3068}\u{3063}\u{3066}";
    let loose = break_offsets(text, &japanese(LineBreakStrictness::Loose));
    let strict = break_offsets(text, &japanese(LineBreakStrictness::Strict));
    assert!(strict.len() < loose.len());
    assert_eq!(
        strict,
        untailored(text),
        "the strict rules are what an untailored text already gets"
    );
}

#[test]
fn grapheme_clusters_are_what_a_reader_calls_characters() {
    // A base and its combining mark, and a pair of regional indicators, are
    // each one cluster however many bytes they take.
    assert_eq!(grapheme_boundaries("e\u{0301}x").collect::<Vec<_>>(), [0, 3, 4]);
    assert_eq!(grapheme_boundaries("\u{1F1EF}\u{1F1F5}").collect::<Vec<_>>(), [0, 8]);
    assert_eq!(grapheme_boundaries("").collect::<Vec<_>>(), [0]);
}

#[test]
fn lines_break_between_ideographs_and_not_at_a_no_break_space() {
    assert_eq!(untailored("中文字"), [3, 6, 9]);
    assert_eq!(untailored("a\u{00A0}b c"), [5, 6]);
    assert_eq!(
        untailored("co\u{00AD}op"),
        [4, 6],
        "a soft hyphen opens a break right after itself"
    );
}

#[test]
fn word_boundaries_bracket_every_word() {
    assert_eq!(
        word_boundaries("one two, three").collect::<Vec<_>>(),
        [0, 3, 4, 7, 8, 9, 14]
    );
    assert_eq!(word_boundaries("").collect::<Vec<_>>(), [0]);
    assert_eq!(word_boundaries("中文 abc").collect::<Vec<_>>(), [0, 6, 7, 10]);
}

#[test]
fn a_sentence_starts_after_a_terminator_only() {
    assert_eq!(
        sentence_starts("One. Two! Three? Four").collect::<Vec<_>>(),
        [0, 5, 10, 17]
    );
    assert_eq!(
        sentence_starts("e.g. this is it. Yes").collect::<Vec<_>>(),
        [0, 17],
        "a full stop before a lower-case letter ends no sentence"
    );
    assert_eq!(sentence_starts("no terminator").collect::<Vec<_>>(), [0]);
    assert_eq!(sentence_starts("").count(), 0);
}
