use icu_properties::props::Script;

use super::{distinct_clusters, latin, near, shape};
use crate::shape::Direction;
use crate::style::{Family, Style};
use crate::testing::{
    self, ARABIC_FAMILY, ARABIC_SENTENCE, CUNEIFORM_FAMILY, CUNEIFORM_TEXT, DEVANAGARI_FAMILY, DEVANAGARI_TEXT, LETTER,
    MARKS_FAMILY,
};

fn arabic() -> Style {
    Style::default().family(Family::named(ARABIC_FAMILY))
}

#[test]
fn lam_and_alef_fuse_into_one_glyph() {
    let mut fonts = testing::fonts();
    let fused = shape(&mut fonts, "لا", &arabic(), Script::Arabic, Direction::RightToLeft);
    assert_eq!(fused.glyphs.len(), 1, "lam-alef is one glyph");
    assert_eq!(fused.clusters, [0]);
}

#[test]
fn a_non_joiner_keeps_lam_and_alef_apart() {
    let mut fonts = testing::fonts();
    let apart = shape(
        &mut fonts,
        "ل\u{200C}ا",
        &arabic(),
        Script::Arabic,
        Direction::RightToLeft,
    );
    let fused = shape(&mut fonts, "لا", &arabic(), Script::Arabic, Direction::RightToLeft);
    assert!(apart.glyphs.len() > fused.glyphs.len(), "{apart:?}");
    assert_ne!(apart.glyphs[0].id, fused.glyphs[0].id);
}

#[test]
fn right_to_left_glyphs_come_in_the_order_they_sit() {
    // The glyphs run left to right along the line, so the clusters of right
    // to left text run backwards and the pen still only moves forward.
    let mut fonts = testing::fonts();
    for word in ARABIC_SENTENCE.split(' ') {
        let shaped = shape(&mut fonts, word, &arabic(), Script::Arabic, Direction::RightToLeft);
        assert!(shaped.glyphs.iter().all(|glyph| glyph.id != 0), "{word} is covered");
        if shaped.clusters.len() >= 2 {
            assert!(
                shaped.clusters.first() > shaped.clusters.last(),
                "{word}: {:?}",
                shaped.clusters
            );
        }
        assert!(shaped.glyphs.windows(2).all(|pair| pair[0].x < pair[1].x));
        assert_eq!(*shaped.clusters.iter().min().unwrap(), 0);
    }
}

#[test]
fn a_virama_fuses_letters_into_one_cluster() {
    let mut fonts = testing::fonts();
    let style = Style::default().family(Family::named(DEVANAGARI_FAMILY));
    let namaste = DEVANAGARI_TEXT.split(' ').next().unwrap();
    let shaped = shape(&mut fonts, namaste, &style, Script::Devanagari, Direction::LeftToRight);
    assert!(shaped.glyphs.iter().all(|glyph| glyph.id != 0));
    assert!(
        distinct_clusters(&shaped) < namaste.chars().count(),
        "{:?}",
        shaped.clusters
    );
    assert!(shaped.glyphs.len() >= 3);
}

#[test]
fn a_character_beyond_the_basic_plane_is_one_cluster_at_its_first_byte() {
    let mut fonts = testing::fonts();
    let style = Style::default().family(Family::named(CUNEIFORM_FAMILY));
    let shaped = shape(
        &mut fonts,
        CUNEIFORM_TEXT,
        &style,
        Script::Cuneiform,
        Direction::LeftToRight,
    );
    assert!(shaped.glyphs.iter().all(|glyph| glyph.id != 0));
    assert_eq!(shaped.clusters, [0, 4, 8, 12]);
}

#[test]
fn every_cluster_names_a_byte_of_the_shaped_text() {
    let mut fonts = testing::fonts();
    let samples = [
        ("office", Style::default(), Script::Latin, Direction::LeftToRight),
        ("العربية", arabic(), Script::Arabic, Direction::RightToLeft),
        (
            "नमस्ते",
            Style::default().family(Family::named(DEVANAGARI_FAMILY)),
            Script::Devanagari,
            Direction::LeftToRight,
        ),
    ];
    for (text, style, script, direction) in samples {
        let shaped = shape(&mut fonts, text, &style, script, direction);
        assert!(!shaped.glyphs.is_empty());
        assert_eq!(*shaped.clusters.iter().min().unwrap(), 0, "{text}");
        assert!(
            shaped
                .clusters
                .iter()
                .all(|&cluster| text.is_char_boundary(cluster) && cluster < text.len()),
            "{text}"
        );
    }
}

#[test]
fn a_combining_mark_stays_in_its_base_cluster_and_adds_no_advance() {
    let mut fonts = testing::fonts();
    let marks = Style::default().family(Family::named(MARKS_FAMILY));
    let plain = latin(&mut fonts, "cafe", &marks);
    let decomposed = latin(&mut fonts, "cafe\u{301}", &marks);
    assert_eq!(decomposed.glyphs.len(), 5);
    assert_eq!(decomposed.advance, plain.advance);
    assert_eq!(decomposed.clusters, [0, 1, 2, 3, 3]);
}

#[test]
fn a_stack_of_marks_adds_ink_and_no_advance() {
    let mut fonts = testing::fonts();
    let marks = Style::default().family(Family::named(MARKS_FAMILY)).size(32.0);
    let plain = latin(&mut fonts, "ZALGO TEXT", &marks);
    let stacked = latin(&mut fonts, "Z̴̢̨̛̲̦̹̰̓̈́͊͘A̵̛̪̯̜̩͆̈́͝L̷̨̡̲̤̬̝̑̓͑̕G̵̢̺̙͎̺̤̓͛̾Ơ̶̢͙̟̲̦̿̽͋̚ T̷̨̗̰͉̼̯͛̋E̴̡̨̩̱͕̪͗̎X̷̢̳̮̱̪̿̈́͘T̴̛̬̠̦̞͙̋̄͝", &marks);
    assert!(
        stacked.glyphs.iter().all(|glyph| glyph.id != 0),
        "the face covers its own stack"
    );
    assert!(stacked.glyphs.len() > plain.glyphs.len());
    assert!(
        near(stacked.advance, plain.advance),
        "{} against {}",
        stacked.advance,
        plain.advance
    );
    assert_eq!(distinct_clusters(&stacked), 10);
}

#[test]
fn a_column_steps_each_glyph_by_its_line_and_centres_it() {
    // Sans has no vertical forms, advances or origins, so a column steps
    // each glyph by its line, ascent to descent, and the shaper centres
    // each glyph's ink in its step: its horizontal origin half its advance
    // left of the column's centre, and its baseline far enough below the
    // pen that the ink, a letter of x-height, sits mid-step.
    let mut fonts = testing::fonts();
    let shaped = shape(
        &mut fonts,
        "ab",
        &Style::default(),
        Script::Latin,
        Direction::TopToBottom,
    );
    assert!(shaped.vertical);
    assert_eq!(shaped.advances, [16.0, 16.0]);
    assert_eq!(shaped.advance, 32.0);
    let places: Vec<(f32, f32)> = shaped.glyphs.iter().map(|glyph| (glyph.x, glyph.y)).collect();
    let ink = 8.0;
    let baseline = (16.0 - ink) / 2.0 + ink;
    assert!(
        near(places[0].1, baseline) && near(places[1].1, 16.0 + baseline),
        "{places:?}"
    );
    assert_eq!((places[0].0, places[1].0), (-LETTER / 2.0, -LETTER / 2.0));

    // Condensation narrows where a glyph sits across the column, never the
    // column's step.
    let condensed = shape(
        &mut fonts,
        "ab",
        &Style::default().condense(0.5),
        Script::Latin,
        Direction::TopToBottom,
    );
    assert_eq!(condensed.advances, [16.0, 16.0]);
    assert_eq!(condensed.glyphs[0].x, -LETTER / 4.0);
}
