//! Where a paragraph's text may break, read off its words: soft hyphens,
//! kinsoku, pattern hyphenation, inline slots and tabs.

use std::sync::{Arc, Weak};

use icu_locale_core::langid;
use icu_segmenter::options::LineBreakStrictness;

use super::{contents, sans};
use crate::hyphenation::{Hyphenator, Limits, Patterns};
use crate::paragraph::{Kinsoku, Paragraph, Placeholder, Settings};
use crate::style::Style;
use crate::testing::{self, LETTER, SPACE};
use crate::unicode::LineBreakRules;

/// A part of Liang's English (US) table.
const ENGLISH_SUBSET: &str = include_str!("../../hyphenation/tests/english_subset.txt");

fn english() -> Arc<dyn Hyphenator> {
    Arc::new(Patterns::parse(langid!("en"), ENGLISH_SUBSET).unwrap())
}

fn english_style() -> Style {
    sans(16.0).language(langid!("en-US"))
}

fn hyphenated(text: &str, hyphenator: Arc<dyn Hyphenator>, limits: Limits) -> Paragraph {
    let mut paragraph = Paragraph::new(text, english_style());
    paragraph.set_settings(Settings {
        hyphenator: Some(hyphenator),
        hyphenation_limits: limits,
        ..Settings::default()
    });
    paragraph.analyse();
    paragraph
}

fn hyphens(paragraph: &Paragraph) -> usize {
    paragraph.words().iter().filter(|word| word.hyphen).count()
}

fn with_settings(text: &str, settings: Settings) -> Paragraph {
    let mut paragraph = Paragraph::new(text, sans(16.0));
    paragraph.set_settings(settings);
    paragraph.analyse();
    paragraph
}

#[test]
fn a_typed_soft_hyphen_ends_a_word_that_draws_a_hyphen_unless_soft_hyphens_are_off() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("co\u{AD}op", sans(16.0));
    paragraph.shape(&mut fonts);
    assert_eq!(contents(&paragraph), ["co", "op"]);
    let word = &paragraph.words()[0];
    assert!(word.hyphen);
    assert_eq!((word.text.clone(), word.end), (0..2, 4), "the soft hyphen is between the two");
    let shaped = &paragraph.shaped()[0];
    assert_eq!(shaped.width, 2.0 * LETTER, "the soft hyphen is not shaped");
    assert_eq!(shaped.hyphen.as_ref().map(|hyphen| hyphen.advance), Some(testing::HYPHEN));

    // Off, the halves are one word with no hyphen to draw.
    let off = Settings {
        soft_hyphens: false,
        ..Settings::default()
    };
    paragraph.set_settings(off);
    paragraph.shape(&mut fonts);
    assert_eq!(contents(&paragraph), ["co\u{AD}op"]);
    assert!(!paragraph.words()[0].hyphen && paragraph.shaped()[0].hyphen.is_none());

    // Back on, the break is back: the choice is not kept.
    paragraph.set_settings(Settings::default());
    paragraph.analyse();
    assert_eq!(paragraph.words().len(), 2);
}

#[test]
fn a_soft_hyphen_followed_by_a_space_keeps_its_break_when_soft_hyphens_are_off() {
    let off = Settings {
        soft_hyphens: false,
        ..Settings::default()
    };
    let paragraph = with_settings("co\u{AD} op", off);
    assert_eq!(contents(&paragraph), ["co", "op"], "the break belongs to the space");
}

#[test]
fn kinsoku_drops_a_break_that_would_leave_a_forbidden_character_at_a_line_s_edge() {
    // The loose rules break before a small kana; the Japanese set does not
    // let one open a line, so it comes down with the character before.
    let loose = LineBreakRules {
        strictness: LineBreakStrictness::Loose,
        ..LineBreakRules::default()
    };
    let text = "あぁあ";
    let plain = with_settings(
        text,
        Settings {
            line_breaks: loose.clone(),
            ..Settings::default()
        },
    );
    assert_eq!(contents(&plain), ["あ", "ぁ", "あ"]);
    let japanese = with_settings(
        text,
        Settings {
            line_breaks: loose,
            kinsoku: Kinsoku::japanese(),
            ..Settings::default()
        },
    );
    assert_eq!(contents(&japanese), ["あぁ", "あ"]);

    // A set of the caller's own works from both sides.
    let starts = with_settings(
        "あ中あ",
        Settings {
            kinsoku: Kinsoku::new(['中'], []),
            ..Settings::default()
        },
    );
    assert_eq!(contents(&starts), ["あ中", "あ"]);
    let ends = with_settings(
        "あ中あ",
        Settings {
            kinsoku: Kinsoku::new([], ['中']),
            ..Settings::default()
        },
    );
    assert_eq!(contents(&ends), ["あ", "中あ"]);
}

#[test]
fn kinsoku_never_drops_a_break_the_text_demands() {
    let paragraph = with_settings(
        "あ\n中",
        Settings {
            kinsoku: Kinsoku::new(['中'], ['\n']),
            ..Settings::default()
        },
    );
    assert_eq!(contents(&paragraph), ["あ", "中"]);
    assert!(paragraph.words()[0].mandatory_break);
}

#[test]
fn pattern_breaks_reach_the_word_list() {
    let paragraph = hyphenated("hyphenation", english(), Limits::default());
    assert!(hyphens(&paragraph) > 0, "{:?}", contents(&paragraph));
    assert_eq!(contents(&paragraph).concat(), "hyphenation", "a pattern point takes no character");
    let last = paragraph.words().last().unwrap();
    assert!(!last.hyphen, "the word's own end draws no hyphen");
}

#[test]
fn a_hyphenator_handed_over_is_kept_for_as_long_as_it_is_asked() {
    // A table built for one document has no owner but the settings it was
    // set in; the paragraph keeps it and asks it again after an edit.
    let mut paragraph = Paragraph::new("hyphenation", english_style());
    let watched: Weak<dyn Hyphenator> = {
        let table = english();
        let watched = Arc::downgrade(&table);
        paragraph.set_settings(Settings {
            hyphenator: Some(table),
            ..Settings::default()
        });
        watched
    };
    paragraph.analyse();
    let kept = watched.upgrade().expect("the paragraph keeps the table");
    assert!(Arc::ptr_eq(paragraph.settings().hyphenator.as_ref().unwrap(), &kept));
    drop(kept);

    paragraph.replace(0..0, "un");
    paragraph.analyse();
    assert!(hyphens(&paragraph) > 0);
}

#[test]
fn the_minimum_word_length_is_settled_in_the_analysis() {
    let limits = Limits {
        minimum_word_length: 40,
        ..Limits::default()
    };
    let paragraph = hyphenated("hyphenation", english(), limits);
    assert_eq!(hyphens(&paragraph), 0);
}

#[test]
fn two_tables_read_from_one_text_break_a_paragraph_alike() {
    let text = "specimen specimen specimen";
    let once = hyphenated(text, english(), Limits::default());
    let twice = hyphenated(text, english(), Limits::default());
    assert!(once.words().len() > 3, "no word was broken");
    assert_eq!(once.words(), twice.words());
}

#[test]
fn a_word_is_hyphenated_in_the_language_of_the_span_it_starts_in() {
    let mut paragraph = Paragraph::new("hyphenation ", english_style());
    paragraph.push("hyphenation", sans(16.0).language(langid!("fr")));
    paragraph.set_settings(Settings {
        hyphenator: Some(english()),
        ..Settings::default()
    });
    paragraph.analyse();
    let french = paragraph.words().iter().filter(|word| word.text.start >= 12);
    assert_eq!(french.clone().count(), 1, "the English table says nothing of French");
    assert!(hyphens(&paragraph) > 0);
}

#[test]
fn a_hyphenator_is_not_asked_when_soft_hyphens_are_off() {
    let mut paragraph = hyphenated("hyphenation", english(), Limits::default());
    let settings = Settings {
        soft_hyphens: false,
        ..paragraph.settings().clone()
    };
    paragraph.set_settings(settings);
    paragraph.analyse();
    assert_eq!(contents(&paragraph), ["hyphenation"]);
}

#[test]
fn a_placeholder_is_peeled_off_the_punctuation_that_joins_it() {
    // Closing punctuation after an inline slot is in the slot's segment.
    let mut fonts = testing::fonts();
    let slot = Placeholder {
        width: 30.0,
        height: 12.0,
        baseline_drop: 0.0,
    };
    let mut paragraph = Paragraph::builder(sans(16.0))
        .text("a ")
        .placeholder(slot)
        .text(". b")
        .build();
    paragraph.shape(&mut fonts);
    let words = paragraph.words();
    let placeholders: Vec<Option<usize>> = words.iter().map(|word| word.placeholder).collect();
    assert_eq!(placeholders, [None, Some(0), None, None]);
    assert_eq!(&paragraph.text()[words[2].text.clone()], ".");
    let shaped = &paragraph.shaped()[1];
    assert_eq!((shaped.width, shaped.segments().len()), (30.0, 0));

    // A new size is a new width.
    paragraph.set_placeholder(0, Placeholder { width: 50.0, ..slot });
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[1].width, 50.0);
}

#[test]
fn a_tab_is_flagged_and_measured_as_a_space() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("a\tb c", sans(16.0));
    paragraph.shape(&mut fonts);
    let tabs: Vec<bool> = paragraph.words().iter().map(|word| word.tab).collect();
    assert_eq!(tabs, [true, false, false]);
    assert_eq!(paragraph.shaped()[0].space_width, SPACE);
}

#[test]
fn a_hard_break_is_no_glue() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("a\nb", sans(16.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].space_width, 0.0);
    assert_eq!(paragraph.words()[0].end, 2);
}

#[test]
fn an_empty_paragraph_has_no_words() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("", Style::default());
    paragraph.shape(&mut fonts);
    assert!(paragraph.words().is_empty() && paragraph.shaped().is_empty());
    assert_eq!(paragraph.natural_width(&mut fonts), 0.0);
}

#[test]
fn an_object_replacement_character_with_no_record_is_text() {
    let mut paragraph = Paragraph::new("a\u{FFFC}b c", sans(16.0));
    paragraph.analyse();
    assert!(paragraph.words().iter().all(|word| word.placeholder.is_none()));
    // Its line-break class still breaks on either side of it.
    assert_eq!(contents(&paragraph), ["a", "\u{FFFC}", "b", "c"]);
}
