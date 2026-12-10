use icu_locale_core::langid;
use icu_properties::props::Script;

use crate::fonts::{Face, Fonts, inherits_face};
use crate::style::{Family, Style};
use crate::testing::{self, ARABIC_FAMILY, HAN_SANS_FAMILY, HAN_SERIF_FAMILY, MARKS_FAMILY, SANS_FAMILY};

fn family(fonts: &mut Fonts, name: &str) -> Face {
    fonts
        .face(&Style::default().family(Family::named(name)).shaping)
        .unwrap()
}

#[test]
fn a_character_the_primary_maps_is_set_in_the_primary() {
    let mut fonts = testing::fonts();
    let sans = family(&mut fonts, SANS_FAMILY);
    assert_eq!(fonts.resolve(&sans, 'a', Script::Latin, None), sans);
    assert_eq!(fonts.fallback_searches(), 0);
}

#[test]
fn a_character_falls_back_to_the_first_registered_face_that_maps_it() {
    // Neither Sans nor Arabic maps 中, and both Han faces do: the first one
    // registered answers, at the primary's own place in its design space.
    let mut fonts = testing::fonts();
    let sans = family(&mut fonts, SANS_FAMILY);
    let han = fonts.resolve(&sans, '中', Script::Han, None);
    assert_eq!(han, family(&mut fonts, HAN_SANS_FAMILY));
    assert_ne!(han, family(&mut fonts, HAN_SERIF_FAMILY));
    assert!(han.glyph('中').is_some());

    let arabic = fonts.resolve(&sans, 'ل', Script::Arabic, None);
    assert_eq!(arabic, family(&mut fonts, ARABIC_FAMILY));

    // A character no face maps stays in the primary, which draws its
    // missing glyph.
    assert_eq!(fonts.resolve(&sans, '\u{10FFFD}', Script::Unknown, None), sans);
}

#[test]
fn a_resolved_fallback_is_kept_by_the_language_it_was_asked_for() {
    // Two languages asking for one character are two answers to keep, each
    // searched for once; asking again searches no more.
    let mut fonts = testing::fonts();
    let sans = family(&mut fonts, SANS_FAMILY);
    let simplified = Some(&langid!("zh-Hans"));
    let traditional = Some(&langid!("zh-Hant"));
    let hans = fonts.resolve(&sans, '中', Script::Han, simplified);
    let hant = fonts.resolve(&sans, '中', Script::Han, traditional);
    assert_eq!(fonts.fallback_searches(), 2);
    assert_eq!(fonts.resolve(&sans, '中', Script::Han, simplified), hans);
    assert_eq!(fonts.resolve(&sans, '中', Script::Han, traditional), hant);
    assert_eq!(fonts.fallback_searches(), 2);

    // Registering a face can change the answer, so the answers go.
    fonts.register(testing::SANS.to_vec()).unwrap();
    fonts.resolve(&sans, '中', Script::Han, simplified);
    assert_eq!(fonts.fallback_searches(), 3);
}

#[test]
fn a_mark_stays_with_its_base_face() {
    // Marks maps every combining mark and Sans maps none, so a mark after a
    // Sans letter would leave Sans if it chose its own face; it inherits
    // the letter's instead, and a run cuts only where a letter changes face.
    let mut fonts = testing::fonts();
    let sans = family(&mut fonts, SANS_FAMILY);
    let marks = family(&mut fonts, MARKS_FAMILY);
    assert!(sans.glyph('\u{301}').is_none());
    assert_eq!(fonts.resolve(&sans, '\u{301}', Script::Inherited, None), marks);

    let text = "e\u{301}\u{302} 中\u{301}x";
    let runs = fonts.face_runs(text, &sans, Script::Latin, None);
    let han = family(&mut fonts, HAN_SANS_FAMILY);
    let ranges: Vec<_> = runs
        .iter()
        .map(|(range, face)| (&text[range.clone()], face.clone()))
        .collect();
    assert_eq!(
        ranges,
        [
            ("e\u{301}\u{302} ", sans.clone()),
            ("中\u{301}", han),
            ("x", sans.clone())
        ]
    );

    // Text of nothing but such characters is set in the primary.
    assert_eq!(fonts.face_runs("\u{301} ", &sans, Script::Latin, None), [(0..3, sans)]);
}

#[test]
fn what_inherits_a_face_is_marks_joiners_selectors_and_space() {
    let inherits: Vec<char> = [
        '\u{301}', '\u{200D}', '\u{200C}', '\u{FE0F}', ' ', '\u{A0}', '\n', '\u{93F}',
    ]
    .into_iter()
    .filter(|character| !inherits_face(*character))
    .collect();
    assert_eq!(inherits, [] as [char; 0]);
    assert!(!inherits_face('a'));
    assert!(!inherits_face('中'));
    assert!(!inherits_face('-'));
}

#[test]
fn a_resolver_chooses_first_and_none_leaves_the_stock_search() {
    // The resolver hands 中 to the second Han face, which the stock search
    // would never reach, and declines the kana, which the stock search then
    // gives the first.
    let mut fonts = testing::fonts();
    let sans = family(&mut fonts, SANS_FAMILY);
    let han_sans = family(&mut fonts, HAN_SANS_FAMILY);
    let han_serif = family(&mut fonts, HAN_SERIF_FAMILY);
    assert_eq!(fonts.resolve(&sans, '中', Script::Han, None), han_sans);
    let before = fonts.revision();

    let chosen = han_serif.clone();
    fonts.set_fallback_resolver(move |_: &Face, character: char, _: Script, _: Option<&_>| {
        (character == '中').then(|| chosen.clone())
    });
    assert_ne!(fonts.revision(), before, "text shaped before is shaped again");
    assert_eq!(
        fonts.resolve(&sans, '中', Script::Han, None),
        han_serif,
        "the answer kept before the resolver was set is dropped"
    );
    assert_eq!(fonts.resolve(&sans, '\u{3042}', Script::Hiragana, None), han_sans);
    // A character the primary maps never reaches the resolver.
    assert_eq!(fonts.resolve(&sans, 'a', Script::Latin, None), sans);

    fonts.clear_fallback_resolver();
    assert_eq!(fonts.resolve(&sans, '中', Script::Han, None), han_sans);
}
