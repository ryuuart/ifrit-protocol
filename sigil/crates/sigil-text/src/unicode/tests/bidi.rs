//! Embedding levels. Offsets are bytes; the Hebrew letters take two each.

use unicode_bidi::Level;

use crate::unicode::{BaseDirection, Levels, levels};

fn level(number: u8) -> Level {
    Level::new(number).unwrap()
}

#[test]
fn left_to_right_text_is_one_run_at_level_zero() {
    let plain = levels("plain latin text", BaseDirection::Auto);
    assert_eq!(
        plain,
        Levels::Uniform {
            level: level(0),
            length: 16
        }
    );
    assert_eq!(plain.runs().collect::<Vec<_>>(), [(0..16, level(0))]);
    assert_eq!(levels("", BaseDirection::Auto).runs().count(), 0);
}

#[test]
fn right_to_left_text_is_one_run_at_level_one() {
    let hebrew = "שלום";
    let runs: Vec<_> = levels(hebrew, BaseDirection::Auto).runs().collect();
    assert_eq!(runs, [(0..hebrew.len(), level(1))]);
}

#[test]
fn mixed_text_splits_where_the_level_changes() {
    // The Hebrew word sits at level 1 between two stretches at level 0, and
    // the spaces around it take the paragraph's level.
    let text = "abc שלום def";
    let runs: Vec<_> = levels(text, BaseDirection::Auto).runs().collect();
    assert_eq!(runs, [(0..4, level(0)), (4..12, level(1)), (12..text.len(), level(0))]);
}

#[test]
fn the_base_direction_decides_the_level_of_what_has_none() {
    let runs: Vec<_> = levels("abc שלום", BaseDirection::RightToLeft).runs().collect();
    assert!(runs.len() >= 2);
    assert_eq!(
        runs[0].1,
        level(2),
        "Latin embedded in a right-to-left paragraph sits at level 2"
    );
    assert_eq!(runs.last().unwrap().1, level(1));

    let automatic_right_to_left: Vec<_> = levels("...", BaseDirection::AutoRightToLeft).runs().collect();
    assert_eq!(
        automatic_right_to_left,
        [(0..3, level(1))],
        "no strong character: the automatic direction's fallback applies"
    );
    let neutral: Vec<_> = levels("...", BaseDirection::Auto).runs().collect();
    assert_eq!(neutral, [(0..3, level(0))], "no strong character: left to right");
}

#[test]
fn an_automatic_right_to_left_base_falls_back_paragraph_by_paragraph() {
    let base = BaseDirection::AutoRightToLeft;
    assert_eq!(
        levels("plain latin", base),
        Levels::Uniform {
            level: level(0),
            length: 11
        },
        "a strong left-to-right character decides"
    );
    // The first paragraph has a strong character and the second none; the
    // digits of a right-to-left paragraph sit a level above it.
    let runs: Vec<_> = levels("abc\n12 ..", base).runs().collect();
    assert_eq!(runs, [(0..4, level(0)), (4..6, level(2)), (6..9, level(1))]);
    // A carriage return and line feed end one paragraph, at its level.
    let runs: Vec<_> = levels("..\r\nabc", base).runs().collect();
    assert_eq!(runs, [(0..4, level(1)), (4..7, level(0))]);
    // A strong character inside an isolate does not decide.
    let isolated = "\u{2066}abc\u{2069}";
    assert_eq!(levels(isolated, base).at(0), level(1));
}
