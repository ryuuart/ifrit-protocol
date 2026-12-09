//! The tests of one character.

use icu_properties::CodePointMapData;
use icu_properties::props::VerticalOrientation;

use crate::unicode::{
    Orientation, forces_right_to_left, inherits_face, is_full_width, is_hard_line_break, is_letter, is_upper_case,
    is_white_space, lowercase_character, orientation,
};

#[test]
fn white_space_excludes_the_no_break_spaces() {
    assert!(is_white_space(' '));
    assert!(is_white_space('\t'));
    assert!(is_white_space('\n'));
    assert!(is_white_space('\u{3000}'), "ideographic space");
    assert!(!is_white_space('\u{00A0}'), "no-break space");
    assert!(!is_white_space('\u{202F}'), "narrow no-break space");
    assert!(!is_white_space('a'));
}

#[test]
fn every_mandatory_break_character_says_so_and_no_other_does() {
    assert!(is_hard_line_break('\n'));
    assert!(is_hard_line_break('\r'));
    assert!(is_hard_line_break('\u{0085}'), "next line");
    assert!(is_hard_line_break('\u{2028}'), "line separator");
    assert!(is_hard_line_break('\u{2029}'), "paragraph separator");
    assert!(is_hard_line_break('\u{000B}'), "vertical tab");
    assert!(is_hard_line_break('\u{000C}'), "form feed");
    assert!(!is_hard_line_break(' '));
    assert!(!is_hard_line_break('\t'));
}

#[test]
fn a_format_character_takes_the_face_of_what_it_follows() {
    assert!(inherits_face('\u{200D}'), "zero width joiner");
    assert!(inherits_face('\u{FE0F}'), "variation selector");
    assert!(inherits_face('\u{0301}'), "combining acute");
    assert!(inherits_face(' '));
    assert!(inherits_face('\u{00AD}'), "the soft hyphen is a format character");
    assert!(!inherits_face('a'));
    assert!(!inherits_face('中'));
    assert!(!inherits_face('\u{1F600}'));
}

#[test]
fn only_a_character_whose_own_class_is_right_to_left_forces_it() {
    // The question is the character's own class, so a mark that takes the
    // direction of what it follows forces nothing, however right to left
    // the block around it reads.
    assert!(!forces_right_to_left('a'));
    assert!(!forces_right_to_left('中'));
    assert!(!forces_right_to_left('\u{0000}'));
    assert!(forces_right_to_left('\u{05D0}'), "Hebrew alef");
    assert!(!forces_right_to_left('\u{0591}'), "a Hebrew accent, a mark");
    assert!(forces_right_to_left('\u{0627}'), "Arabic alef");
    assert!(forces_right_to_left('\u{200F}'), "right-to-left mark");
    assert!(forces_right_to_left('\u{FB1D}'), "Hebrew presentation form");
    assert!(!forces_right_to_left('\u{200E}'), "left-to-right mark");
    assert!(forces_right_to_left('\u{1E900}'), "Adlam, beyond the first plane");
}

#[test]
fn upper_case_is_asked_of_the_character_itself() {
    assert!(is_upper_case('A'));
    assert!(is_upper_case('Ü'));
    assert!(!is_upper_case('a'));
    assert!(!is_upper_case('中'), "a script with no case has no upper case");
}

#[test]
fn letters_and_their_lower_case_forms_are_asked_one_character_at_a_time() {
    assert!(is_letter('a'));
    assert!(is_letter('ü'));
    assert!(is_letter('中'), "a script with no case has letters too");
    assert!(!is_letter('2'));
    assert!(!is_letter('-'));
    assert!(!is_letter(' '));
    assert_eq!(lowercase_character('Ü'), 'ü');
    assert_eq!(lowercase_character('Λ'), 'λ');
    assert_eq!(lowercase_character('ü'), 'ü');
    assert_eq!(lowercase_character('中'), '中', "no lower case, returned as it is");
}

#[test]
fn each_character_says_whether_a_column_stands_it_upright_or_turns_it() {
    let property = CodePointMapData::<VerticalOrientation>::new();
    assert_eq!(property.get('中'), VerticalOrientation::Upright);
    assert_eq!(property.get('a'), VerticalOrientation::Rotated);
    assert_eq!(
        property.get('\u{3001}'),
        VerticalOrientation::TransformedUpright,
        "ideographic comma"
    );
    assert_eq!(
        property.get('\u{30FC}'),
        VerticalOrientation::TransformedRotated,
        "prolonged sound mark"
    );
    assert_eq!(orientation('中'), Orientation::Upright);
    assert_eq!(orientation('a'), Orientation::Sideways);
    assert_eq!(orientation('\u{3001}'), Orientation::Upright);
    assert_eq!(
        orientation('\u{30FC}'),
        Orientation::Upright,
        "the face's vertical form turns it"
    );
}

#[test]
fn full_width_is_a_property_of_the_character_and_not_of_its_script() {
    assert!(is_full_width('中'));
    assert!(is_full_width('あ'), "hiragana");
    assert!(is_full_width('한'), "hangul");
    assert!(
        is_full_width('Ａ'),
        "fullwidth Latin stands in a full-width cell like the kanji around it"
    );
    assert!(!is_full_width('A'));
    assert!(!is_full_width('ก'), "Thai");
    assert!(!is_full_width(' '));
}
