//! The names a program calls and declares, read from its text.

use std::collections::HashSet;

/// The names a program calls and those it declares as something that is called.
#[derive(Default)]
pub(super) struct Names<'a> {
    pub(super) called: HashSet<&'a str>,
    pub(super) declared: HashSet<&'a str>,
}

impl<'a> Names<'a> {
    pub(super) fn of(program: &'a str) -> Self {
        let mut names = Self::default();
        let mut rest = program;
        let mut last = "";
        while let Some(first) = rest.chars().next() {
            if rest.starts_with("//") {
                rest = rest.split_once('\n').map_or("", |(_, after)| after);
            } else if rest.starts_with("/*") {
                rest = past_comment(rest);
            } else if first.is_whitespace() {
                rest = rest.trim_start();
            } else if first.is_alphanumeric() || first == '_' {
                let end = rest.find(|character: char| !character.is_alphanumeric() && character != '_');
                let (word, after) = rest.split_at(end.unwrap_or(rest.len()));
                if matches!(last, "fn" | "struct" | "alias") {
                    names.declared.insert(word);
                }
                last = word;
                rest = after;
            } else {
                if first == '(' {
                    names.called.insert(last);
                }
                last = "";
                rest = &rest[first.len_utf8()..];
            }
        }
        names
    }
}

/// What follows the comment that `text` begins with, which may hold others.
fn past_comment(text: &str) -> &str {
    let mut rest = &text[2..];
    let mut open = 1;
    while open > 0 {
        let Some(at) = rest.find(['/', '*']) else { return "" };
        rest = &rest[at..];
        let step = if rest.starts_with("/*") {
            open += 1;
            2
        } else if rest.starts_with("*/") {
            open -= 1;
            2
        } else {
            1
        };
        rest = &rest[step..];
    }
    rest
}
