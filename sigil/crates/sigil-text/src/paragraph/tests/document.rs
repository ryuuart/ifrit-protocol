//! The paragraph as a document: what an edit does to the spans around it,
//! the edit log, sentences, settings, equality and the builder.

use sigil_core::Color;

use super::{contents, sans};
use crate::paragraph::{Paragraph, Settings, TextEdit};
use crate::style::{PaintStyle, Partial, Style};
use crate::unicode::{BaseDirection, levels};

fn coloured(red: f32, green: f32, blue: f32) -> Style {
    sans(16.0).fill(Color::rgb(red, green, blue))
}

#[test]
fn a_replace_preserves_the_styles_around_it() {
    let red = coloured(1.0, 0.0, 0.0);
    let blue = coloured(0.0, 0.0, 1.0);
    let mut paragraph = Paragraph::new("red ", red.clone());
    paragraph.push("blue", blue.clone());
    paragraph.replace(4..8, "teal");
    assert_eq!(paragraph.text(), "red teal");
    assert_eq!(paragraph.spans().len(), 2);
    assert_eq!(paragraph.spans()[0].style, red);
    // What is inserted takes the style at the edit point: the blue span's.
    assert_eq!(paragraph.spans()[1].style, blue);
    assert_eq!(paragraph.spans()[1].range, 4..8);
}

#[test]
fn text_inserted_at_a_span_boundary_joins_the_span_it_was_typed_into() {
    // The boundary at the edit point ends one span and starts another: it
    // stays put for the span it ends and moves for the span it starts.
    let first = coloured(1.0, 0.0, 0.0);
    let second = coloured(0.0, 1.0, 0.0);
    let mut paragraph = Paragraph::new("ab", first.clone());
    paragraph.push("cd", second.clone());
    paragraph.replace(2..2, "XY");
    assert_eq!(paragraph.text(), "abXYcd");
    let spans: Vec<_> = paragraph.spans().iter().map(|span| (span.range.clone(), &span.style)).collect();
    assert_eq!(spans, [(0..2, &first), (2..6, &second)]);
    // At the end of the text, the last span's.
    paragraph.replace(6..6, "!");
    assert_eq!(paragraph.spans().last().unwrap().range, 2..7);
}

#[test]
fn an_emptied_paragraph_keeps_the_style_it_was_set_in() {
    let blue = coloured(0.0, 0.0, 1.0);
    let mut paragraph = Paragraph::new("gone", blue.clone());
    paragraph.replace(0..4, "");
    assert!(paragraph.spans().is_empty());
    assert_eq!(*paragraph.style_at(0), blue);
    paragraph.replace(0..0, "back");
    assert_eq!(paragraph.spans()[0].style, blue);
    paragraph.clear();
    paragraph.push("again", Style::default());
    assert_eq!(paragraph.style_at(0), &Style::default(), "a push names its own style");
}

#[test]
fn sentence_starts_follow_the_text_and_survive_paint_edits() {
    let accent = Partial {
        fill: Some(Color::rgb(1.0, 0.0, 0.0).into()),
        ..Partial::default()
    };
    let mut paragraph = Paragraph::builder(sans(18.0))
        .text("Letters leave their lines. ")
        .push(accent)
        .text("Some of them come back!")
        .pop()
        .text(" The rest keep falling.")
        .build();
    let text = paragraph.text().to_owned();
    let starts = paragraph.sentence_starts().to_vec();
    assert_eq!(starts, [0, text.find("Some").unwrap(), text.find("The rest").unwrap()]);

    // Paint is not text: recolouring moves no sentence.
    paragraph.set_paint(
        0..5,
        PaintStyle {
            fill: Color::rgb(0.0, 1.0, 0.0).into(),
            ..PaintStyle::default()
        },
    );
    assert_eq!(paragraph.sentence_starts(), starts);

    // An edit does.
    paragraph.replace(0..0, "Wait. ");
    assert_eq!(paragraph.sentence_starts().len(), 4);
    assert_eq!(paragraph.sentence_starts()[1], 6);
}

#[test]
fn an_empty_text_has_no_sentences() {
    assert!(Paragraph::new("", Style::default()).sentence_starts().is_empty());
}

#[test]
fn a_base_direction_resolves_levels_as_the_unicode_module_does() {
    // A folio label in Persian digits, then English, on a Persian page: the
    // page's own direction decides the levels of the numbers and the dot,
    // which the text alone cannot.
    let text = "۱۵۲۵ · Folio 22v";
    let mut paragraph = Paragraph::new(text, sans(16.0));
    paragraph.analyse();
    let levels_under = |paragraph: &Paragraph, base| {
        let expected = levels(text, base);
        let mut found = Vec::new();
        for word in paragraph.words().iter().filter(|word| !word.text.is_empty()) {
            assert_eq!(word.level, expected.at(word.text.start), "the word at {}", word.text.start);
            found.push(word.level);
        }
        found
    };
    let automatic = levels_under(&paragraph, BaseDirection::Auto);

    // The settings standing set again: the analysis stands.
    let analysed = paragraph.words_revision();
    paragraph.set_settings(paragraph.settings().clone());
    assert_eq!(paragraph.words_revision(), analysed);

    // Another base analyses again, resolved as the unicode module resolves.
    paragraph.set_settings(Settings {
        base_direction: BaseDirection::RightToLeft,
        ..Settings::default()
    });
    assert_ne!(paragraph.words_revision(), analysed);
    assert!(paragraph.words().is_empty(), "stale words are not shown");
    paragraph.analyse();
    let right_to_left = levels_under(&paragraph, BaseDirection::RightToLeft);
    assert_ne!(right_to_left, automatic);
}

#[test]
fn the_edit_log_follows_the_text_and_says_when_it_no_longer_reaches_back() {
    let mut paragraph = Paragraph::new("abc", Style::default());
    let start = paragraph.revision();
    paragraph.replace(1..2, "XYZ");
    paragraph.push("!", Style::default());
    assert_eq!(
        paragraph.edits_since(start),
        Some(
            &[
                TextEdit {
                    start: 1,
                    removed: 1,
                    inserted: 3
                },
                TextEdit {
                    start: 5,
                    removed: 0,
                    inserted: 1
                }
            ][..]
        )
    );
    // A restyle is not a text edit.
    let revision = paragraph.revision();
    paragraph.set_style(0..2, sans(30.0));
    assert_eq!(paragraph.revision(), revision);

    for _ in 0..300 {
        paragraph.replace(0..0, "a");
    }
    assert_eq!(paragraph.edits_since(start), None, "the log no longer reaches back");
    let recent = paragraph.revision() - 100;
    assert_eq!(paragraph.edits_since(recent).map(<[TextEdit]>::len), Some(100));
}

#[test]
fn a_restyle_that_can_move_a_glyph_makes_the_words_stale_and_paint_does_not() {
    let mut paragraph = Paragraph::new("some words", sans(16.0));
    paragraph.analyse();
    let revision = paragraph.words_revision();
    let red = Partial {
        fill: Some(Color::rgb(1.0, 0.0, 0.0).into()),
        ..Partial::default()
    };
    paragraph.apply(0..4, &red);
    assert_eq!((paragraph.words_revision(), paragraph.words().len()), (revision, 2));
    assert_eq!(paragraph.style_at(0).shaping, sans(16.0).shaping);
    paragraph.apply(
        5..10,
        &Partial {
            size: Some(20.0),
            ..Partial::default()
        },
    );
    assert_ne!(paragraph.words_revision(), revision);
    assert_eq!(paragraph.style_at(5).shaping.size, 20.0);
    assert_eq!(paragraph.style_at(0).paint, red_paint(), "what a partial does not state stays");
}

fn red_paint() -> PaintStyle {
    PaintStyle {
        fill: Color::rgb(1.0, 0.0, 0.0).into(),
        ..PaintStyle::default()
    }
}

#[test]
fn equality_compares_content_and_never_what_was_shaped() {
    let mut fonts = crate::testing::fonts();
    let plain = Paragraph::new("same text", sans(16.0));
    let mut shaped = plain.clone();
    shaped.shape(&mut fonts);
    assert_eq!(shaped, plain);
    let mut restyled = plain.clone();
    restyled.set_style(0..4, sans(20.0));
    assert_ne!(restyled, plain);
    let mut resettled = plain.clone();
    resettled.set_settings(Settings {
        soft_hyphens: false,
        ..Settings::default()
    });
    assert_ne!(resettled, plain);
}

#[test]
fn a_builder_lays_each_partial_over_the_style_beneath_it() {
    let paragraph = Paragraph::builder(sans(12.0))
        .text("a ")
        .push(Partial {
            size: Some(20.0),
            ..Partial::default()
        })
        .push(Partial {
            letter_spacing: Some(1.0),
            ..Partial::default()
        })
        .text("b ")
        .pop()
        .pop()
        .pop()
        .text("c")
        .build();
    assert_eq!(paragraph.spans().len(), 3);
    let at = |offset| &paragraph.style_at(offset).shaping;
    assert_eq!((at(0).size, at(2).size, at(2).letter_spacing, at(4).size), (12.0, 20.0, 1.0, 12.0));
    let mut paragraph = paragraph;
    paragraph.analyse();
    assert_eq!(contents(&paragraph), ["a", "b", "c"]);
}
