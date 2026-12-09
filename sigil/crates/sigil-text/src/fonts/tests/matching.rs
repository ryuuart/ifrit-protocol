use fontique::{FontStyle, FontWidth, GenericFamily};

use crate::style::{Family, Style, variation};
use crate::testing::{self, SANS_FAMILY, VARIABLE_FAMILY};

#[test]
fn one_family_and_style_answer_with_one_face() {
    // A face asked for twice is one face with one id, which is what lets
    // its id key every shaped segment; a family nobody registered is the
    // default family's face.
    let mut fonts = testing::fonts();
    let first = fonts
        .face(&Style::default().family(Family::named(SANS_FAMILY)).shaping)
        .unwrap();
    let again = fonts
        .face(&Style::default().family(Family::named(SANS_FAMILY)).shaping)
        .unwrap();
    assert_eq!(first.id(), again.id());
    assert_eq!(fonts.face(&Style::default().shaping), Some(first.clone()));
    assert_eq!(
        fonts.face(&Style::default().family(GenericFamily::Serif).shaping),
        Some(first.clone())
    );
    assert_eq!(
        fonts.face(
            &Style::default()
                .family(Family::named("No Family Is Named This"))
                .shaping
        ),
        Some(first)
    );
    let variable = fonts
        .face(&Style::default().family(Family::named(VARIABLE_FAMILY)).shaping)
        .unwrap();
    assert_ne!(
        variable.font().data.id(),
        testing::fonts()
            .face(&Style::default().shaping)
            .unwrap()
            .font()
            .data
            .id()
    );
}

#[test]
fn two_names_are_one_family_with_case_aside() {
    let mut fonts = testing::fonts();
    let proper = fonts.face(&Style::default().family(Family::named(SANS_FAMILY)).shaping);
    let lower = fonts.face(
        &Style::default()
            .family(Family::named(&SANS_FAMILY.to_lowercase()))
            .shaping,
    );
    assert!(proper.is_some());
    assert_eq!(proper, lower);
}

#[test]
fn a_weight_and_a_width_reach_a_variable_face_as_its_axes() {
    // Asking a variable family for a weight or a width sets the axis that
    // moves it, so the face is another instance with its own id; asking
    // twice is the same instance.
    let mut fonts = testing::fonts();
    let variable = Style::default().family(Family::named(VARIABLE_FAMILY));
    let regular = fonts.face(&variable.clone().shaping).unwrap();
    let heavy = fonts.face(&variable.clone().weight(900.0).shaping).unwrap();
    let wide = fonts
        .face(&variable.clone().width(FontWidth::from_ratio(2.0)).shaping)
        .unwrap();
    assert!(regular.coords().iter().all(|coord| coord.to_bits() == 0));
    assert_ne!(heavy, regular);
    assert_ne!(wide, regular);
    assert_ne!(heavy, wide);
    assert_eq!(fonts.face(&variable.clone().weight(900.0).shaping), Some(heavy.clone()));

    // An axis set by hand wins over the one a weight sets, and setting it
    // to where the weight put it is the same instance.
    let by_hand = fonts
        .face(
            &variable
                .clone()
                .weight(100.0)
                .variation(variation(b"wght", 900.0))
                .shaping,
        )
        .unwrap();
    assert_eq!(by_hand.coords(), heavy.coords());

    // An axis the face does not have changes nothing.
    let unknown = fonts
        .face(&variable.variation(variation(b"zzzz", 42.0)).shaping)
        .unwrap();
    assert_eq!(unknown, regular);
}

#[test]
fn a_slant_the_face_has_no_form_for_is_drawn_on() {
    // Sans has no italic, so an italic style is Sans with a shear the
    // painter draws; the upright face draws none.
    let mut fonts = testing::fonts();
    let upright = fonts.face(&Style::default().shaping).unwrap();
    let italic = fonts.face(&Style::default().slant(FontStyle::Italic).shaping).unwrap();
    assert_eq!(upright.skew(), None);
    assert!(italic.skew().is_some_and(|angle| angle > 0.0), "{italic:?}");
    assert_ne!(italic, upright);
    assert_eq!(italic.font().data.id(), upright.font().data.id());
}

#[test]
fn a_purge_makes_faces_again_and_they_shape_alike() {
    let mut fonts = testing::fonts();
    let before = fonts.face(&Style::default().shaping).unwrap();
    fonts.purge();
    let after = fonts.face(&Style::default().shaping).unwrap();
    assert_ne!(before.id(), after.id(), "a purged face is made again");
    assert_eq!(before.font(), after.font());
    assert_eq!(fonts.face(&Style::default().shaping), Some(after));
}
