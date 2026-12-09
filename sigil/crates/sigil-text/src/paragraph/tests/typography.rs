//! Typographic settings of a style that reach shaping through a paragraph:
//! the case text is shown in, word spacing, and the forms of a column.

use std::sync::Arc;

use icu_locale_core::langid;

use super::{near, sans, since};
use crate::fonts::{FaceMetrics, Fonts};
use crate::paragraph::{Paragraph, SegmentForm, Settings, WritingMode};
use crate::style::{Style, VerticalForm};
use crate::testing;
use crate::unicode::TextTransform;

fn transformed(text: &str, transform: TextTransform) -> Paragraph {
    Paragraph::new(text, sans(16.0).transform(transform))
}

fn shaped(fonts: &mut Fonts, mut paragraph: Paragraph) -> Paragraph {
    paragraph.shape(fonts);
    paragraph
}

#[test]
fn uppercase_shapes_the_upper_case_and_shares_its_cache_entry() {
    let mut fonts = testing::fonts();
    let upper = shaped(&mut fonts, transformed("hello", TextTransform::Uppercase));
    let reference = shaped(&mut fonts, Paragraph::new("HELLO", sans(16.0)));
    // The mapped text is what keys the cache.
    assert!(Arc::ptr_eq(
        &upper.shaped()[0].segments()[0].shaped,
        &reference.shaped()[0].segments()[0].shaped
    ));
    assert_eq!(upper.text(), "hello", "the text keeps its own case");
}

#[test]
fn a_german_sharp_s_becomes_two_letters_in_upper_case() {
    let mut fonts = testing::fonts();
    let mut upper = transformed("straße", TextTransform::Uppercase);
    let mut reference = Paragraph::new("STRASSE", sans(16.0));
    let (upper, reference) = (upper.natural_width(&mut fonts), reference.natural_width(&mut fonts));
    assert!(near(upper, reference), "{upper} against {reference}");
}

#[test]
fn a_turkish_i_takes_its_dot_in_upper_case() {
    let mut fonts = testing::fonts();
    let turkish = shaped(
        &mut fonts,
        Paragraph::new(
            "istanbul",
            sans(16.0).transform(TextTransform::Uppercase).language(langid!("tr")),
        ),
    );
    let plain = shaped(&mut fonts, transformed("istanbul", TextTransform::Uppercase));
    assert_ne!(
        turkish.shaped()[0].segments()[0].shaped.glyphs,
        plain.shaped()[0].segments()[0].shaped.glyphs
    );
}

#[test]
fn capitalize_raises_only_the_first_letter_of_each_word() {
    let mut fonts = testing::fonts();
    let capitalized = shaped(&mut fonts, transformed("mixedCase words here", TextTransform::Capitalize));
    let reference = shaped(&mut fonts, Paragraph::new("MixedCase Words Here", sans(16.0)));
    assert_eq!(capitalized.shaped().len(), reference.shaped().len());
    for (index, (word, expected)) in capitalized.shaped().iter().zip(reference.shaped()).enumerate() {
        assert!(
            Arc::ptr_eq(&word.segments()[0].shaped, &expected.segments()[0].shaped),
            "word {index}"
        );
    }
}

#[test]
fn word_spacing_widens_the_glue_without_reshaping() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("alpha beta gamma", sans(16.0));
    paragraph.shape(&mut fonts);
    let glue = paragraph.shaped()[0].space_width;
    assert!(glue > 0.0);

    let before = fonts.shape_counts();
    let length = paragraph.text().len();
    paragraph.set_style(0..length, sans(16.0).word_spacing(12.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].space_width, glue + 12.0);
    let (_, misses) = since(before, fonts.shape_counts());
    assert_eq!(misses, 0, "word spacing keys no shaped segment");

    // Negative spacing narrows the glue, never below zero.
    paragraph.set_style(0..length, sans(16.0).word_spacing(-1000.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].space_width, 0.0);
}

#[test]
fn a_soft_hyphen_is_no_glue_and_takes_no_word_spacing() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("co\u{AD}op", sans(16.0).word_spacing(5.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].space_width, 0.0);
}

#[test]
fn a_column_sets_ideographs_upright_and_latin_on_its_side() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("中ab", Style::default());
    paragraph.set_settings(Settings {
        writing_mode: WritingMode::Vertical,
        ..Settings::default()
    });
    paragraph.shape(&mut fonts);
    let forms: Vec<(SegmentForm, bool)> = paragraph
        .shaped()
        .iter()
        .flat_map(|word| word.segments())
        .map(|segment| (segment.form, segment.shaped.vertical))
        .collect();
    assert_eq!(forms, [(SegmentForm::Upright, true), (SegmentForm::Sideways, false)]);
}

#[test]
fn a_tate_chu_yoko_segment_takes_its_face_s_height_and_sits_on_its_baseline() {
    let mut fonts = testing::fonts();
    let style = Style::default().vertical_form(VerticalForm::TateChuYoko);
    let mut paragraph = Paragraph::new("12", style.clone());
    paragraph.set_settings(Settings {
        writing_mode: WritingMode::Vertical,
        ..Settings::default()
    });
    paragraph.shape(&mut fonts);
    let word = &paragraph.shaped()[0];
    let metrics = FaceMetrics::of(&fonts.face(&style.shaping).unwrap(), 16.0);
    assert_eq!(word.segments()[0].form, SegmentForm::TateChuYoko);
    assert_eq!(word.segments()[0].offset, metrics.ascent);
    assert_eq!(word.width, metrics.ascent + metrics.descent);
}
