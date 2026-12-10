//! The shape cache seen through a paragraph: what is shaped once, what an
//! edit or a restyle sends back through it, and the lazy frontier.

use std::sync::Arc;

use icu_locale_core::langid;
use icu_properties::props::Script;
use sigil_core::Color;

use super::{sans, since};
use crate::fonts::Fonts;
use crate::paragraph::Paragraph;
use crate::style::{PaintStyle, Style};
use crate::testing::{self, LETTER, SPACE};

fn red() -> PaintStyle {
    PaintStyle {
        fill: Color::rgb(1.0, 0.0, 0.0).into(),
        ..PaintStyle::default()
    }
}

#[test]
fn two_identical_words_are_shaped_once() {
    let mut fonts = testing::fonts();
    fonts.purge_shapes();
    let mut paragraph = Paragraph::new("tick tock tick tock tick", sans(16.0));
    paragraph.shape(&mut fonts);
    // Three distinct things are shaped: "tick", "tock" and the space after
    // them. Every repeat is answered by the cache.
    let counts = fonts.shape_counts();
    assert_eq!(counts.misses, 3);
    assert!(counts.hits > 0);
}

#[test]
fn an_edit_reshapes_only_the_edited_word() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("the quick brown fox jumps over the lazy dog again and again", sans(16.0));
    paragraph.shape(&mut fonts);
    let before = fonts.shape_counts();
    paragraph.replace(4..9, "swift");
    paragraph.shape(&mut fonts);
    let (hits, misses) = since(before, fonts.shape_counts());
    assert!(misses <= 1, "only the new word misses: {misses}");
    assert!(hits > 10, "every other word and the glue hit: {hits}");
}

#[test]
fn a_paint_only_restyle_never_reshapes() {
    // Paint moves no glyph, so the words, the shaped words and the words
    // revision stand, and nothing is shaped or even asked of the cache.
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("colorful words change their paint only", sans(16.0));
    paragraph.shape(&mut fonts);
    let shaped = paragraph.shaped().to_vec();
    let revision = paragraph.words_revision();
    let before = fonts.shape_counts();

    paragraph.set_paint(9..14, red());
    assert_eq!(paragraph.spans().len(), 3);
    assert_eq!(paragraph.words_revision(), revision);
    assert_eq!(paragraph.shaped().len(), shaped.len());
    paragraph.shape(&mut fonts);
    assert_eq!(fonts.shape_counts(), before);
    for (now, then) in paragraph.shaped().iter().zip(&shaped) {
        assert!(Arc::ptr_eq(&now.segments()[0].shaped, &then.segments()[0].shaped));
    }
}

#[test]
fn a_paint_boundary_inside_a_word_does_not_cut_it() {
    // The ligature of "ffi" straddles the change of colour, and the word is
    // still one segment shaped as the unpainted word is.
    let mut fonts = testing::fonts();
    let mut plain = Paragraph::new("office", sans(16.0));
    let mut painted = plain.clone();
    painted.set_paint(1..3, red());
    plain.shape(&mut fonts);
    painted.shape(&mut fonts);
    assert_eq!(painted.spans().len(), 3);
    let segments = painted.shaped()[0].segments();
    assert_eq!(segments.len(), 1);
    assert!(Arc::ptr_eq(&segments[0].shaped, &plain.shaped()[0].segments()[0].shaped));
    assert_eq!(painted.style_at(2).paint, red(), "the paint is found by text position");
}

#[test]
fn a_font_size_restyle_reshapes_only_the_covered_words() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("alpha beta gamma delta epsilon", sans(16.0));
    paragraph.shape(&mut fonts);
    let before = fonts.shape_counts();
    paragraph.set_style(6..10, sans(24.0));
    paragraph.shape(&mut fonts);
    // "beta" at 24 is new, and the space after it, which takes its size.
    let (_, misses) = since(before, fonts.shape_counts());
    assert!(misses <= 2, "{misses}");
    assert_eq!(paragraph.shaped()[1].width, 4.0 * 24.0 * 0.6);
}

#[test]
fn cluster_indices_ascend_across_a_shaped_word() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("office", sans(16.0));
    paragraph.shape(&mut fonts);
    let clusters = &paragraph.shaped()[0].segments()[0].shaped.clusters;
    assert!(clusters.is_sorted(), "{clusters:?}");
}

#[test]
fn the_same_word_in_two_paragraphs_shares_one_shaped_segment() {
    let mut fonts = testing::fonts();
    let mut first = Paragraph::new("stable", sans(16.0));
    let mut second = Paragraph::new("stable", sans(16.0));
    first.shape(&mut fonts);
    second.shape(&mut fonts);
    assert!(Arc::ptr_eq(
        &first.shaped()[0].segments()[0].shaped,
        &second.shaped()[0].segments()[0].shaped
    ));
}

#[test]
fn a_purge_refills_identically() {
    let shape_fresh = |fonts: &mut Fonts| {
        let mut paragraph = Paragraph::new("warm caches shape 中 and ascii alike", sans(16.0));
        paragraph.shape(fonts);
        paragraph.shaped().iter().map(|word| word.width).collect::<Vec<f32>>()
    };
    let mut fonts = testing::fonts();
    let before = shape_fresh(&mut fonts);
    fonts.purge();
    let after = shape_fresh(&mut fonts);
    // Everything is shaped again from cold and lands on the same widths.
    let counts = fonts.shape_counts();
    assert!(counts.misses > 0);
    assert_eq!(counts.hits, 0);
    assert_eq!(after, before);
}

#[test]
fn a_purge_leaves_fallback_answering_as_before() {
    let mut fonts = testing::fonts();
    let sans = fonts.face(&Style::default().shaping).unwrap();
    let simplified = langid!("zh-Hans");
    let latin = fonts.resolve(&sans, 'a', Script::Latin, None);
    let han = fonts.resolve(&sans, '中', Script::Han, Some(&simplified));
    for _ in 0..2 {
        fonts.purge();
        let again = fonts.resolve(&sans, '中', Script::Han, Some(&simplified));
        assert!(again.glyph('中').is_some());
        assert_eq!(again.font().data.id(), han.font().data.id(), "the same file");
        assert_eq!(fonts.resolve(&sans, 'a', Script::Latin, None), latin);
    }
}

#[test]
fn shaping_goes_only_as_far_as_asked_and_never_twice() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("one two three four five", sans(16.0));
    paragraph.shape_to(&mut fonts, 2);
    assert_eq!((paragraph.words().len(), paragraph.shaped().len()), (5, 2));
    assert_eq!(paragraph.shaped()[1].width, 3.0 * LETTER);
    assert_eq!(paragraph.shaped()[0].space_width, SPACE);
    let before = fonts.shape_counts();
    paragraph.shape_to(&mut fonts, 1);
    assert_eq!(paragraph.shaped().len(), 2, "a frontier never goes back");
    assert_eq!(fonts.shape_counts(), before);
    paragraph.shape_to(&mut fonts, 100);
    assert_eq!(paragraph.shaped().len(), 5);
}

#[test]
fn another_collection_or_revision_restarts_the_frontier() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("one two three", sans(16.0));
    paragraph.shape_to(&mut fonts, 2);
    let words_revision = paragraph.words_revision();

    // A face registered can change what a character resolves to.
    fonts.register(testing::HAN_SERIF.to_vec()).unwrap();
    paragraph.shape_to(&mut fonts, 1);
    assert_eq!(paragraph.shaped().len(), 1, "shaped again from the first word");
    assert_eq!(paragraph.words_revision(), words_revision, "the analysis stands");

    let mut other = testing::fonts();
    paragraph.shape_to(&mut fonts, 3);
    paragraph.shape_to(&mut other, 1);
    assert_eq!(paragraph.shaped().len(), 1);
    assert_eq!(paragraph.shaped()[0].segments()[0].shaped.face, other.face(&Style::default().shaping).unwrap());
}

#[test]
fn a_word_is_cut_where_its_script_its_direction_or_its_face_changes() {
    let mut fonts = testing::fonts();
    let marks = fonts
        .face(&super::face(testing::MARKS_FAMILY).shaping)
        .unwrap();
    // Sans does not map the horned O, and Marks, registered later, does: the
    // word is three segments, the middle one in Marks.
    let mut paragraph = Paragraph::new("a\u{01A0}b", sans(16.0));
    paragraph.shape(&mut fonts);
    let segments = paragraph.shaped()[0].segments();
    let cuts: Vec<std::ops::Range<usize>> = segments.iter().map(|segment| segment.text.clone()).collect();
    assert_eq!(cuts, [0..1, 1..3, 3..4]);
    assert_eq!(segments[1].shaped.face, marks);
    assert_eq!(segments[1].offset, segments[0].shaped.advance);

    // Latin and Arabic joined in one word: another script, another level.
    let mut paragraph = Paragraph::new("ab\u{0644}\u{0627}", sans(16.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.words().len(), 1);
    let segments = paragraph.shaped()[0].segments();
    let cuts: Vec<std::ops::Range<usize>> = segments.iter().map(|segment| segment.text.clone()).collect();
    assert_eq!(cuts, [0..2, 2..6]);
    let width: f32 = segments.iter().map(|segment| segment.shaped.advance).sum();
    assert_eq!(paragraph.shaped()[0].width, width);
}

#[test]
fn a_collection_with_no_face_shapes_nothing_and_fails_nothing() {
    let mut fonts = Fonts::new();
    let mut paragraph = Paragraph::new("no faces at all", sans(16.0));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped().len(), 4);
    assert!(paragraph.shaped().iter().all(|word| word.width == 0.0 && word.segments().is_empty()));
    assert!(paragraph.strut(&mut fonts).is_none());
}
