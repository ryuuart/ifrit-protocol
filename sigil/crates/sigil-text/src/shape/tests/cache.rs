use std::sync::Arc;

use icu_properties::props::Script;

use super::{latin, near, shape};
use crate::shape::{Direction, ShapeCounts};
use crate::style::{Family, Style, feature, variation};
use crate::testing::{self, LETTER, VARIABLE_FAMILY};

#[test]
fn a_request_that_reads_alike_is_handed_the_same_segment() {
    let mut fonts = testing::fonts();
    let style = Style::default();
    let first = latin(&mut fonts, "word", &style);
    let again = latin(&mut fonts, "word", &style);
    assert!(Arc::ptr_eq(&first, &again));
    assert_eq!(
        fonts.shape_counts(),
        ShapeCounts {
            hits: 1,
            misses: 1,
            entries: 1
        }
    );

    // Each thing the shaper reads is part of what a request reads as.
    let others = [
        latin(&mut fonts, "word", &style.clone().size(17.0)),
        latin(&mut fonts, "word", &style.clone().feature(feature(b"liga", 0))),
        latin(&mut fonts, "word", &style.clone().letter_spacing(1.0)),
        latin(&mut fonts, "word", &style.clone().condense(0.5)),
        shape(&mut fonts, "word", &style, Script::Latin, Direction::RightToLeft),
        shape(&mut fonts, "word", &style, Script::Latin, Direction::TopToBottom),
        shape(&mut fonts, "word", &style, Script::Common, Direction::LeftToRight),
        latin(&mut fonts, "word", &style.clone().language("en".parse().unwrap())),
        latin(&mut fonts, "words", &style),
    ];
    for other in &others {
        assert!(!Arc::ptr_eq(&first, other));
    }
    assert_eq!(
        fonts.shape_counts(),
        ShapeCounts {
            hits: 1,
            misses: 10,
            entries: 10
        }
    );

    // What only the painter reads is not.
    let painted = style
        .clone()
        .fill(sigil_core::Color::WHITE)
        .baseline_shift(3.0)
        .word_spacing(5.0);
    assert!(Arc::ptr_eq(&first, &latin(&mut fonts, "word", &painted)));
}

#[test]
fn condensation_narrows_advances_and_keys_the_cache() {
    let mut fonts = testing::fonts();
    let full = latin(&mut fonts, "MMMM", &Style::default().size(32.0)).advance;
    let condensed = latin(&mut fonts, "MMMM", &Style::default().size(32.0).condense(0.82)).advance;
    assert!(near(full, 4.0 * 2.0 * LETTER));
    assert!(near(condensed, full * 0.82), "{condensed} against {full}");
    latin(&mut fonts, "MMMM", &Style::default().size(32.0));
    latin(&mut fonts, "MMMM", &Style::default().size(32.0).condense(0.82));
    assert_eq!(fonts.shape_counts().misses, 2, "both warm, each its own");
}

#[test]
fn a_varied_face_keys_the_cache_alike_each_time_it_is_asked_for() {
    let mut fonts = testing::fonts();
    let style = Style::default()
        .family(Family::named(VARIABLE_FAMILY))
        .variation(variation(b"wght", 700.0));
    let first = latin(&mut fonts, "stable", &style);
    let again = latin(&mut fonts, "stable", &style);
    assert!(Arc::ptr_eq(&first, &again), "repeated variations hit the cache");
}

#[test]
fn a_purge_shapes_again_and_lands_on_the_same_glyphs() {
    let mut fonts = testing::fonts();
    let text = "warm caches shape 中 and ascii alike";
    let before = latin(&mut fonts, text, &Style::default());
    fonts.purge_shapes();
    assert_eq!(fonts.shape_counts(), ShapeCounts::default());
    let after = latin(&mut fonts, text, &Style::default());
    assert!(!Arc::ptr_eq(&before, &after));
    assert_eq!(*before, *after);

    // A purge of everything makes the face again, under a new id, and the
    // glyphs come out the same.
    fonts.purge();
    fonts.purge();
    let fresh = latin(&mut fonts, text, &Style::default());
    assert_eq!(
        fonts.shape_counts(),
        ShapeCounts {
            hits: 0,
            misses: 1,
            entries: 1
        }
    );
    assert_ne!(fresh.face, after.face);
    assert_eq!(
        (&fresh.glyphs, &fresh.advances, &fresh.clusters),
        (&after.glyphs, &after.advances, &after.clusters)
    );
}

#[test]
fn empty_text_is_no_glyphs() {
    let mut fonts = testing::fonts();
    let empty = latin(&mut fonts, "", &Style::default());
    assert!(empty.glyphs.is_empty() && empty.advances.is_empty() && empty.clusters.is_empty());
    assert_eq!(empty.advance, 0.0);
}
