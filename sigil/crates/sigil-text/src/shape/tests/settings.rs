use super::{distinct_clusters, latin, near};
use crate::style::{Family, Style, feature, variation};
use crate::testing::{self, EM, HYPHEN, LETTER, MARKS_FAMILY, SPACE, VARIABLE_FAMILY};

#[test]
fn a_letter_and_a_space_advance_as_the_face_states() {
    let mut fonts = testing::fonts();
    let shaped = latin(&mut fonts, "a b", &Style::default());
    assert_eq!(shaped.advances, [LETTER, SPACE, LETTER]);
    assert_eq!(shaped.advance, 2.0 * LETTER + SPACE);
    let places: Vec<(f32, f32)> = shaped.glyphs.iter().map(|glyph| (glyph.x, glyph.y)).collect();
    assert_eq!(places, [(0.0, 0.0), (LETTER, 0.0), (LETTER + SPACE, 0.0)]);
    assert_eq!(shaped.clusters, [0, 1, 2]);
    assert_eq!(
        latin(&mut fonts, "a-b", &Style::default()).advances,
        [LETTER, HYPHEN, LETTER]
    );
}

#[test]
fn a_ligature_is_on_unless_switched_off() {
    // `ffi` joins into one glyph of 1500 units under `liga`, which a face
    // applies unasked; its glyph names the first of the three characters.
    let mut fonts = testing::fonts();
    let ligated = latin(&mut fonts, "office", &Style::default());
    assert_eq!(ligated.glyphs.len(), 4);
    assert_eq!(ligated.clusters, [0, 1, 4, 5]);
    assert!(near(ligated.advance, (3.0 * 600.0 + 1500.0) * 16.0 / EM));
    assert!(ligated.clusters.is_sorted());

    let apart = latin(&mut fonts, "office", &Style::default().feature(feature(b"liga", 0)));
    assert_eq!(apart.glyphs.len(), 6);
    assert_eq!(apart.clusters, [0, 1, 2, 3, 4, 5]);
    assert!(near(apart.advance, 6.0 * LETTER));
}

#[test]
fn tabular_figures_make_every_digit_one_width() {
    let mut fonts = testing::fonts();
    let proportional = latin(&mut fonts, "0123456789", &Style::default());
    let tabular = latin(&mut fonts, "0123456789", &Style::default().feature(feature(b"tnum", 1)));
    let mut widths = proportional.advances.clone();
    widths.dedup();
    assert_eq!(
        widths.len(),
        10,
        "proportional digits differ: {:?}",
        proportional.advances
    );
    assert!(
        tabular.advances.iter().all(|&advance| near(advance, LETTER)),
        "{:?}",
        tabular.advances
    );
}

#[test]
fn an_axis_that_moves_advances_moves_them() {
    // The Variable face's letters advance 500, 600 and 800 units at weights
    // 100, 400 and 900, and 400, 600 and 1000 at widths 50, 100 and 200;
    // its grade moves only ink. An axis it does not have changes nothing.
    let mut fonts = testing::fonts();
    let text = "hamburgefonstiv";
    let letters = text.len() as f32;
    let variable = Style::default().family(Family::named(VARIABLE_FAMILY)).size(32.0);
    let at = |fonts: &mut _, style: Style| latin(fonts, text, &style).advance;
    let regular = at(&mut fonts, variable.clone());
    assert!(near(regular, letters * 600.0 * 32.0 / EM));
    let heavy = at(&mut fonts, variable.clone().variation(variation(b"wght", 900.0)));
    assert!(near(heavy, letters * 800.0 * 32.0 / EM), "{heavy}");
    let both = at(
        &mut fonts,
        variable
            .clone()
            .variation(variation(b"wght", 900.0))
            .variation(variation(b"wdth", 50.0)),
    );
    assert!(
        both < heavy && both > 0.0,
        "wght and wdth both reach the shaper: {both}"
    );
    let narrow = at(&mut fonts, variable.clone().variation(variation(b"wdth", 50.0)));
    assert!(near(narrow, letters * 400.0 * 32.0 / EM), "{narrow}");
    let graded = at(&mut fonts, variable.clone().variation(variation(b"GRAD", 150.0)));
    assert!(near(graded, regular));
    let unknown = at(&mut fonts, variable.variation(variation(b"zzzz", 42.0)));
    assert!(near(unknown, regular));
}

#[test]
fn letter_spacing_is_added_once_a_cluster() {
    let mut fonts = testing::fonts();
    let spaced = Style::default().letter_spacing(2.0);

    // Four clusters, one of them a ligature of three letters.
    let ligated = latin(&mut fonts, "office", &Style::default());
    let ligated_spaced = latin(&mut fonts, "office", &spaced);
    assert!(near(ligated_spaced.advance, ligated.advance + 4.0 * 2.0));
    assert_eq!(ligated_spaced.advances[1], ligated.advances[1] + 2.0);

    // One cluster of a base and two marks: spaced once, after the last.
    let marks = spaced.family(Family::named(MARKS_FAMILY));
    let stacked = latin(&mut fonts, "e\u{301}\u{302}", &marks);
    assert_eq!(distinct_clusters(&stacked), 1);
    assert_eq!(stacked.advances, [LETTER, 0.0, 2.0]);
    assert_eq!(stacked.advance, LETTER + 2.0);

    // Spacing is never condensed.
    let condensed = latin(&mut fonts, "ab", &Style::default().letter_spacing(2.0).condense(0.5));
    assert_eq!(condensed.advances, [LETTER / 2.0 + 2.0, LETTER / 2.0 + 2.0]);
}
