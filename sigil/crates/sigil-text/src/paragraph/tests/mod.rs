//! What a paragraph promises: the words analysis cuts, what shaping makes of
//! them and what an edit sends back through the cache.

use crate::paragraph::Paragraph;
use crate::shape::ShapeCounts;
use crate::style::{Family, Style};

mod breaks;
mod correctness;
mod document;
mod itemization;
mod shaping;
mod typography;

/// The instrument Sans at `size`, which puts every letter on one advance.
fn sans(size: f32) -> Style {
    Style::default().size(size)
}

/// The instrument face of family `name` at 16 px.
fn face(name: &str) -> Style {
    Style::default().family(Family::named(name))
}

/// Each word's content, as text.
fn contents(paragraph: &Paragraph) -> Vec<&str> {
    paragraph
        .words()
        .iter()
        .map(|word| &paragraph.text()[word.text.clone()])
        .collect()
}

/// How the cache was used between two readings of its counts: hits, then
/// misses.
fn since(before: ShapeCounts, after: ShapeCounts) -> (u64, u64) {
    (after.hits - before.hits, after.misses - before.misses)
}

/// Whether two lengths agree to well within what a reader could see.
fn near(a: f32, b: f32) -> bool {
    (a - b).abs() <= 1e-3 * a.abs().max(b.abs()).max(1.0)
}
