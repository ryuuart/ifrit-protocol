//! The names a program calls and declares, read from its text.

use std::collections::HashSet;

/// The names a program calls and those it declares outside its functions.
#[derive(Default)]
pub(super) struct Names<'a> {
    pub(super) called: HashSet<&'a str>,
    /// Those of functions, types and values alike, since each is what the name
    /// means all through the program.
    pub(super) declared: HashSet<&'a str>,
    /// How many braces it opens and does not close.
    pub(super) left_open: i32,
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
                let declares = matches!(last, "fn" | "struct" | "alias" | "const" | "override" | "var");
                if declares && names.left_open == 0 {
                    names.declared.insert(word);
                }
                last = word;
                rest = after;
            } else if first == '<' && last == "var" {
                // The name stands after where the variable is kept.
                rest = rest.split_once('>').map_or("", |(_, after)| after);
            } else {
                match first {
                    '(' => _ = names.called.insert(last),
                    '{' => names.left_open += 1,
                    '}' => names.left_open -= 1,
                    _ => {}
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_program_declares_what_stands_outside_its_functions() {
        let names = Names::of(
            "struct Drop { wide: f32 } alias Ink = vec3<f32>; const chance = 0.3; override fine: f32 = 1.0;
            var<private> kept: f32; var<workgroup> shared: u32;
            fn grain(noise: f32) -> f32 { var<function> sum = 0.0; const half = 0.5; let floor = noise; return sum; }",
        );
        assert_eq!(names.declared, HashSet::from(["Drop", "Ink", "chance", "fine", "kept", "shared", "grain"]));
        assert_eq!(names.left_open, 0);
    }

    #[test]
    fn a_brace_in_a_comment_neither_opens_nor_closes() {
        assert_eq!(Names::of("fn a() { // }\n /* } */ if (b) {").left_open, 2);
    }
}
