//! What a shaped paragraph must hold across scripts: clusters that cover
//! the text, a no-break space that holds, a strut that is the face's own.

use super::{face, sans};
use crate::fonts::FaceMetrics;
use crate::paragraph::Paragraph;
use crate::testing::{self, ARABIC_FAMILY, DEVANAGARI_FAMILY};

#[test]
fn cluster_coverage_is_complete() {
    // Ligating Latin, joining Arabic, conjunct Devanagari: every cluster
    // names a byte of the segment's text, and one end of the segment names
    // its first.
    let mut fonts = testing::fonts();
    let samples = [
        ("office", sans(16.0)),
        ("العربية", face(ARABIC_FAMILY)),
        ("नमस्ते", face(DEVANAGARI_FAMILY)),
    ];
    for (sample, style) in samples {
        let mut paragraph = Paragraph::new(sample, style);
        paragraph.shape(&mut fonts);
        for shaped in paragraph.shaped() {
            for segment in shaped.segments() {
                let clusters = &segment.shaped.clusters;
                assert!(!clusters.is_empty() && !segment.shaped.glyphs.is_empty(), "{sample}");
                let first = (*clusters.first().unwrap()).min(*clusters.last().unwrap());
                assert_eq!(first, 0, "{sample}");
                assert!(clusters.iter().all(|&cluster| cluster < segment.text.len()), "{sample}");
            }
        }
    }
}

#[test]
fn a_no_break_space_never_breaks() {
    let mut spaced = Paragraph::new("100 km", sans(16.0));
    let mut glued = Paragraph::new("100\u{A0}km", sans(16.0));
    spaced.analyse();
    glued.analyse();
    assert_eq!(spaced.words().len(), 2);
    assert_eq!(glued.words().len(), 1, "a no-break space is no place to break");
}

#[test]
fn the_strut_matches_the_face_s_metrics() {
    let mut fonts = testing::fonts();
    let paragraph = Paragraph::new("metrics", sans(32.0));
    let strut = paragraph.strut(&mut fonts).unwrap();
    let sans = fonts.face(&sans(32.0).shaping).unwrap();
    assert_eq!(strut, FaceMetrics::of(&sans, 32.0));
    // Sans states an ascent of 800 and a descent of 200 to its em of 1000.
    assert_eq!(strut.ascent, 25.6);
    assert_eq!(strut.line_height(), 32.0);
    assert_eq!(strut.size, 32.0);
}

#[test]
fn a_block_s_strut_is_that_of_the_span_it_begins_in() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("small ", sans(10.0));
    paragraph.push("large", sans(40.0));
    let at = |paragraph: &Paragraph, fonts: &mut _, offset| paragraph.strut_at(fonts, offset).unwrap().size;
    assert_eq!(at(&paragraph, &mut fonts, 0), 10.0);
    assert_eq!(at(&paragraph, &mut fonts, 6), 40.0);
    assert_eq!(at(&paragraph, &mut fonts, 500), 40.0, "past the end, the last span");
    assert_eq!(paragraph.strut(&mut fonts).unwrap().size, 10.0);
    let empty = Paragraph::new("", sans(12.0));
    assert_eq!(at(&empty, &mut fonts, 0), 12.0, "an empty text, the style it would be set in");
}

#[test]
fn the_natural_width_is_the_words_and_the_glue_between_them() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("ab cd ", sans(16.0));
    let width = paragraph.natural_width(&mut fonts);
    assert_eq!(width, 4.0 * testing::LETTER + testing::SPACE, "the last glue left out");
}
