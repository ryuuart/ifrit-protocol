//! Itemization through a paragraph: words across scripts, fallback faces,
//! a caller's resolver, mandatory breaks, full width and direction.

use std::sync::{Arc, Mutex};

use icu_locale_core::{LanguageIdentifier, langid};
use icu_properties::props::Script;

use super::{contents, face, sans};
use crate::fonts::Face;
use crate::paragraph::Paragraph;
use crate::style::{Family, Style};
use crate::testing::{self, ARABIC_FAMILY, ARABIC_SENTENCE, CUNEIFORM_FAMILY, CUNEIFORM_TEXT, HAN_SANS_FAMILY, HAN_SERIF_FAMILY};

#[test]
fn mixed_latin_and_cjk_split_into_words() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("Skia は速い and 빠르다 也很快", sans(16.0));
    paragraph.shape(&mut fonts);
    assert!(paragraph.words().len() > 4);
    let ideographic = paragraph.words().iter().any(|word| word.ideographic);
    let latin = paragraph
        .words()
        .iter()
        .zip(paragraph.shaped())
        .any(|(word, shaped)| !word.ideographic && shaped.width > 0.0);
    assert!(ideographic && latin);
}

#[test]
fn cjk_gets_a_break_opportunity_at_nearly_every_character() {
    // Analysis alone: no font is needed to find the words.
    let mut paragraph = Paragraph::new("日本語のテキスト", sans(16.0));
    paragraph.analyse();
    assert!(paragraph.words().len() >= 4, "{:?}", contents(&paragraph));
    assert!(paragraph.words().iter().all(|word| word.ideographic));
}

#[test]
fn fallback_resolves_cjk_glyphs() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("abc中あxyz", sans(16.0));
    paragraph.shape(&mut fonts);
    let han = fonts.face(&face(HAN_SANS_FAMILY).shaping).unwrap();
    let mut faces = Vec::new();
    for shaped in paragraph.shaped() {
        for segment in shaped.segments() {
            assert!(segment.shaped.glyphs.iter().all(|glyph| glyph.id != 0), "a missing glyph");
            faces.push(segment.shaped.face.clone());
        }
    }
    assert!(faces.contains(&han));
}

#[test]
fn a_caller_s_fallback_resolver_controls_selection() {
    // The stock search would give あ to the first Han face registered; the
    // resolver hands it to the second, which makes its answer observable.
    let mut fonts = testing::fonts();
    let preferred = fonts.face(&face(HAN_SERIF_FAMILY).shaping).unwrap();
    assert!(preferred.glyph('あ').is_some());
    let asked: Arc<Mutex<Vec<Option<LanguageIdentifier>>>> = Arc::default();
    let (record, answer) = (Arc::clone(&asked), preferred.clone());
    fonts.set_fallback_resolver(move |_: &Face, character: char, _: Script, language: Option<&LanguageIdentifier>| {
        record.lock().unwrap().push(language.cloned());
        (character == 'あ').then(|| answer.clone())
    });

    let mut paragraph = Paragraph::new("あ", sans(16.0).language(langid!("ja")));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].segments()[0].shaped.face, preferred);
    assert_eq!(*asked.lock().unwrap(), [Some(langid!("ja"))], "asked once, in the text's language");
}

#[test]
fn a_newline_is_a_mandatory_break_between_two_words() {
    let mut paragraph = Paragraph::new("first line\nsecond", sans(16.0));
    paragraph.analyse();
    let breaks: Vec<bool> = paragraph.words().iter().map(|word| word.mandatory_break).collect();
    assert_eq!(breaks, [false, true, false]);
}

#[test]
fn the_pair_and_the_form_feed_are_mandatory_breaks_too() {
    // A carriage return and line feed together are one break, and a form
    // feed is a break as well.
    let mut paragraph = Paragraph::new("first\r\nsecond\u{0C}third", sans(16.0));
    paragraph.analyse();
    let mandatory = paragraph.words().iter().filter(|word| word.mandatory_break).count();
    assert_eq!(mandatory, 2);
    assert_eq!(contents(&paragraph), ["first", "second", "third"]);
}

#[test]
fn full_width_latin_is_set_like_the_kanji_around_it() {
    let mut paragraph = Paragraph::new("\u{FF21}\u{FF22}\u{FF23}", sans(16.0));
    paragraph.analyse();
    assert!(!paragraph.words().is_empty());
    assert!(paragraph.words().iter().all(|word| word.ideographic));
}

#[test]
fn a_right_to_left_word_is_shaped_right_to_left() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("العربية", face(ARABIC_FAMILY));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.words().len(), 1);
    assert!(paragraph.words()[0].level.is_rtl());
    let clusters = &paragraph.shaped()[0].segments()[0].shaped.clusters;
    assert!(clusters.len() >= 2);
    // Glyphs come in the order they sit, so the clusters run backwards.
    assert!(clusters.first() > clusters.last());
}

#[test]
fn every_word_of_an_arabic_sentence_reads_right_to_left() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new(ARABIC_SENTENCE, face(ARABIC_FAMILY));
    paragraph.shape(&mut fonts);
    assert!(paragraph.words().len() >= 5);
    for (word, shaped) in paragraph.words().iter().zip(paragraph.shaped()) {
        assert!(word.level.is_rtl());
        let clusters = &shaped.segments()[0].shaped.clusters;
        if clusters.len() >= 2 {
            assert!(clusters.first() > clusters.last());
        }
    }
}

#[test]
fn clusters_beyond_the_basic_plane_land_on_character_starts() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new(CUNEIFORM_TEXT, face(CUNEIFORM_FAMILY));
    paragraph.shape(&mut fonts);
    let mut clusters = Vec::new();
    for shaped in paragraph.shaped() {
        for segment in shaped.segments() {
            clusters.extend(segment.shaped.clusters.iter().map(|cluster| segment.text.start + cluster));
        }
    }
    assert!(!clusters.is_empty());
    // Each character is four bytes.
    assert!(clusters.iter().all(|cluster| cluster % 4 == 0), "{clusters:?}");
}

#[test]
fn a_family_the_collection_lacks_gives_way_to_the_default() {
    let mut fonts = testing::fonts();
    let mut paragraph = Paragraph::new("abc", Style::default().family(Family::named("Nowhere")));
    paragraph.shape(&mut fonts);
    assert_eq!(paragraph.shaped()[0].width, 3.0 * testing::LETTER);
}
