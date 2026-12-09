//! What the shaper promises, through the cache every caller shapes by.

use std::sync::Arc;

use icu_properties::props::Script;

use crate::fonts::Fonts;
use crate::shape::{Direction, ShapeRequest, Shaped};
use crate::style::Style;

mod cache;
mod scripts;
mod settings;

/// `text` in the face `style` matches, through the cache.
fn shape(fonts: &mut Fonts, text: &str, style: &Style, script: Script, direction: Direction) -> Arc<Shaped> {
    let face = fonts.face(&style.shaping).expect("the style matches a face");
    fonts.shape(&ShapeRequest::new(text, &face, &style.shaping, script, direction))
}

/// `text` in the face `style` matches, as Latin across a line.
fn latin(fonts: &mut Fonts, text: &str, style: &Style) -> Arc<Shaped> {
    shape(fonts, text, style, Script::Latin, Direction::LeftToRight)
}

/// The distinct cluster values of a shaped segment.
fn distinct_clusters(shaped: &Shaped) -> usize {
    let mut clusters = shaped.clusters.clone();
    clusters.sort_unstable();
    clusters.dedup();
    clusters.len()
}

/// Whether two lengths agree to well within what a reader could see.
fn near(a: f32, b: f32) -> bool {
    (a - b).abs() <= 1e-3 * a.abs().max(b.abs()).max(1.0)
}
