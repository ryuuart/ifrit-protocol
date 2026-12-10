//! The characters a line may not open or close with.

use crate::unicode::{line_end_prohibited, line_start_prohibited};

#[test]
fn the_prohibited_listings_are_ascending_and_disjoint() {
    let start: Vec<char> = line_start_prohibited().collect();
    let end: Vec<char> = line_end_prohibited().collect();
    assert!(!start.is_empty());
    assert!(!end.is_empty());
    assert!(
        start.windows(2).all(|pair| pair[0] < pair[1]),
        "ascending, and a character carries one class so it is listed once"
    );
    assert!(end.windows(2).all(|pair| pair[0] < pair[1]));
    assert!(
        start.iter().all(|character| end.binary_search(character).is_err()),
        "no character is kept from both ends of a line"
    );
}

#[test]
fn the_classes_are_the_marks_the_names_say() {
    let start: Vec<char> = line_start_prohibited().collect();
    let end: Vec<char> = line_end_prohibited().collect();
    let holds = |listing: &[char], character: char| listing.binary_search(&character).is_ok();
    assert!(holds(&start, '、'), "ideographic comma, closing punctuation");
    assert!(holds(&start, '」'), "closing bracket");
    assert!(holds(&start, ')'), "closing parenthesis");
    assert!(holds(&start, 'ー'), "prolonged sound mark, a nonstarter");
    assert!(holds(&start, 'ぁ'), "small kana, a conditional Japanese starter");
    assert!(holds(&start, '!'), "exclamation");
    assert!(holds(&start, ':'), "infix numeric separator");
    assert!(holds(&end, '('), "opening parenthesis");
    assert!(holds(&end, '「'), "opening bracket");
    assert!(!holds(&start, 'a'));
    assert!(!holds(&end, 'a'));
    assert!(!holds(&start, '中'), "an ideograph opens a line freely");
}
