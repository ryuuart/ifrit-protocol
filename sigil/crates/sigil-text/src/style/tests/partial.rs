use std::hash::BuildHasher;

use fontique::FontWeight;
use icu_locale_core::langid;
use sigil_core::Color;
use sigil_picture::Paint;

use crate::style::{Decoration, Family, Partial, ShapingStyle, Style, VerticalForm, feature, variation};
use crate::unicode::TextTransform;

#[test]
fn a_chained_axis_is_set_in_place_in_the_order_first_named() {
    let style = Style::default()
        .variation(variation(b"wght", 500.0))
        .variation(variation(b"opsz", 36.0))
        .variation(variation(b"wght", 700.0));
    assert_eq!(style.shaping.variations, [variation(b"wght", 700.0), variation(b"opsz", 36.0)]);
    let style = style.variation(variation(b"GRAD", 80.0));
    assert_eq!(style.shaping.variations[2], variation(b"GRAD", 80.0));

    // A chain that ends at the same place compares equal, so both share
    // one face and every shaped segment.
    let same = Style::default()
        .variation(variation(b"wght", 700.0))
        .variation(variation(b"opsz", 36.0))
        .variation(variation(b"GRAD", 80.0));
    assert_eq!(style, same);
}

#[test]
fn a_shaping_style_is_equal_and_hashes_alike_by_the_bits_of_its_floats() {
    let hasher = hashbrown::DefaultHashBuilder::default();
    let a = Style::default().size(12.0).variation(variation(b"wght", 650.0)).shaping;
    let b = Style::default().size(12.0).variation(variation(b"wght", 650.0)).shaping;
    assert_eq!(a, b);
    assert_eq!(hasher.hash_one(&a), hasher.hash_one(&b));
    let signed = ShapingStyle {
        letter_spacing: -0.0,
        ..a.clone()
    };
    assert_ne!(a, signed, "a negative zero is another key");
    let nan = ShapingStyle {
        size: f32::NAN,
        ..a.clone()
    };
    assert_eq!(nan, nan.clone(), "a NaN finds itself");
}

#[test]
fn a_baseline_shift_is_placement_and_never_reshapes() {
    let shifted = Partial {
        baseline_shift: Some(6.0),
        ..Partial::default()
    };
    assert!(!shifted.reshapes());
    assert!(!shifted.is_empty());
    assert_eq!(Style::default().with(&shifted).paint.baseline_shift, 6.0);
    assert_eq!(Style::default().paint.baseline_shift, 0.0);
}

#[test]
fn a_partial_lays_over_a_style_field_by_field() {
    let base = Style::default().size(20.0).letter_spacing(2.0).condense(0.9).fill(Color::WHITE);
    let red = Paint::Solid(Color::rgb(1.0, 0.0, 0.0));
    let total = base.with(&Partial {
        fill: Some(red.clone()),
        weight: Some(FontWeight::BOLD),
        ..Partial::default()
    });
    assert_eq!(total.paint.fill, red, "a named field wins");
    assert_eq!(total.shaping.weight, FontWeight::BOLD);
    assert_eq!(total.shaping.size, 20.0, "a field it is silent about stands");
    assert_eq!(total.shaping.letter_spacing, 2.0);
    assert_eq!(total.shaping.scale_x, 0.9);

    // The partial that names nothing lies over anything as nothing.
    assert!(Partial::default().is_empty());
    let zero = Partial {
        letter_spacing: Some(0.0),
        ..Partial::default()
    };
    assert!(!zero.is_empty(), "a field set to zero is a field that was set");
    assert_eq!(base.with(&Partial::default()), base);
}

#[test]
fn an_unset_field_comes_down_through_every_partial() {
    let tracked = Partial {
        letter_spacing: Some(3.0),
        ..Partial::default()
    };
    let heading = Partial {
        size: Some(32.0),
        weight: Some(FontWeight::new(800.0)),
        ..Partial::default()
    };
    let inherited = Style::default().with(&tracked).with(&heading);
    assert_eq!(inherited.shaping.size, 32.0);
    assert_eq!(inherited.shaping.letter_spacing, 3.0, "the tracking nobody restated came down");
    assert_eq!(inherited.shaping.family, Family::Default, "and so did the default family");
    assert_eq!(inherited.shaping.weight, FontWeight::new(800.0));

    // An axis already set is replaced where it stands.
    let varied = Style::default()
        .variation(variation(b"wght", 300.0))
        .variation(variation(b"opsz", 12.0))
        .with(&Partial {
            variations: vec![variation(b"wght", 900.0)],
            ..Partial::default()
        });
    assert_eq!(varied.shaping.variations, [variation(b"wght", 900.0), variation(b"opsz", 12.0)]);
}

#[test]
fn a_merge_copies_fields_and_sets_axes_in_place() {
    let mut folded = Partial {
        size: Some(24.0),
        letter_spacing: Some(1.0),
        variations: vec![variation(b"wght", 300.0)],
        ..Partial::default()
    };
    let green = Paint::Solid(Color::rgb(0.0, 1.0, 0.0));
    folded.merge(&Partial {
        fill: Some(green.clone()),
        letter_spacing: Some(4.0),
        variations: vec![variation(b"wght", 700.0), variation(b"wdth", 80.0)],
        ..Partial::default()
    });
    assert_eq!(folded.size, Some(24.0));
    assert_eq!(folded.letter_spacing, Some(4.0), "a field the second names wins");
    assert_eq!(folded.fill, Some(green));
    assert_eq!(folded.variations, [variation(b"wght", 700.0), variation(b"wdth", 80.0)]);

    let mut keep = Partial {
        size: Some(11.0),
        ..Partial::default()
    };
    keep.merge(&Partial::default());
    assert_eq!(
        keep,
        Partial {
            size: Some(11.0),
            ..Partial::default()
        }
    );
}

#[test]
fn the_shaping_controls_and_the_decorations_land_on_the_style() {
    let japanese = langid!("ja");
    let style = Style::default().with(&Partial {
        language: Some(Some(japanese)),
        features: Some(vec![feature(b"smcp", 1)]),
        word_spacing: Some(3.0),
        decorations: Some(vec![Decoration::underline()]),
        ..Partial::default()
    });
    assert_eq!(style.shaping.language, Some(langid!("ja")));
    assert_eq!(style.shaping.features, [feature(b"smcp", 1)]);
    assert_eq!(style.shaping.word_spacing, 3.0);
    assert_eq!(style.paint.decorations, [Decoration::underline()]);

    let initial = Style::default();
    assert_eq!(initial.shaping.language, None);
    assert!(initial.shaping.features.is_empty());
    assert_eq!(initial.shaping.word_spacing, 0.0);
    assert!(initial.paint.decorations.is_empty());
    assert_eq!(initial.paint.fill, Paint::Solid(Color::BLACK));

    // A stated "no language" is a statement.
    let unstated = style.with(&Partial {
        language: Some(None),
        ..Partial::default()
    });
    assert_eq!(unstated.shaping.language, None);
}

#[test]
fn a_stated_list_replaces_the_one_beneath_and_an_unstated_one_keeps_it() {
    let base = Style::default().feature(feature(b"liga", 1)).decoration(Decoration::strike_through());
    let replaced = base.with(&Partial {
        features: Some(vec![feature(b"smcp", 1)]),
        ..Partial::default()
    });
    assert_eq!(replaced.shaping.features, [feature(b"smcp", 1)]);
    assert_eq!(replaced.paint.decorations.len(), 1, "unstated: the decorations beneath");
    let none = base.with(&Partial {
        decorations: Some(Vec::new()),
        ..Partial::default()
    });
    assert!(none.paint.decorations.is_empty(), "an empty list stated is a list, and it replaces");
}

#[test]
fn a_stated_default_family_is_the_default_and_an_unstated_one_comes_down() {
    let base = Style::default().family(Family::named("Sigil Instrument Sans"));
    let silent = Partial {
        size: Some(12.0),
        ..Partial::default()
    };
    assert_eq!(base.with(&silent).shaping.family, Family::named("Sigil Instrument Sans"));
    let reset = Partial {
        family: Some(Family::Default),
        ..Partial::default()
    };
    assert_eq!(base.with(&reset).shaping.family, Family::Default);
    assert!(reset.reshapes(), "a family stated, even the default, reshapes");
    assert!(!reset.is_empty());
}

#[test]
fn only_a_field_that_can_move_a_glyph_reshapes() {
    let cases = [
        (Partial::default(), false),
        (
            Partial {
                fill: Some(Paint::Solid(Color::rgb(1.0, 0.0, 0.0))),
                ..Partial::default()
            },
            false,
        ),
        (
            Partial {
                decorations: Some(vec![Decoration::underline()]),
                ..Partial::default()
            },
            false,
        ),
        (
            Partial {
                size: Some(12.0),
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                letter_spacing: Some(1.0),
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                language: Some(Some(langid!("ja"))),
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                word_spacing: Some(2.0),
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                variations: vec![variation(b"wght", 700.0)],
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                transform: Some(TextTransform::Uppercase),
                ..Partial::default()
            },
            true,
        ),
        (
            Partial {
                vertical_form: Some(VerticalForm::Upright),
                ..Partial::default()
            },
            true,
        ),
    ];
    for (index, (partial, reshapes)) in cases.iter().enumerate() {
        assert_eq!(partial.reshapes(), *reshapes, "case {index}");
    }
}
