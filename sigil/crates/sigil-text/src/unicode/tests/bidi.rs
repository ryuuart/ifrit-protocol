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

    let neutral: Vec<_> = levels("...", BaseDirection::Auto).runs().collect();
    assert_eq!(neutral, [(0..3, level(0))], "no strong character: left to right");
}
