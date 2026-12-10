//! Everything that decides where a paragraph's text may break and which
//! way it is set: one value, compared whole, so a paragraph analyses again
//! only when something in it differs.

use std::sync::Arc;

use crate::hyphenation::{Hyphenator, Limits};
use crate::paragraph::Kinsoku;
use crate::unicode::{BaseDirection, LineBreakRules};

/// Which way a paragraph's lines run.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum WritingMode {
    /// Lines run across the page and stack down it.
    #[default]
    Horizontal,
    /// Lines run down the page as columns; which way the columns stack is
    /// the flow's business. Upright text is shaped top to bottom, and text
    /// lying on its side is shaped as a horizontal line is.
    Vertical,
}

/// The settings of a paragraph that decide where its text may break and
/// which way it is set.
///
/// Built with struct update syntax over the default:
///
/// ```
/// # use sigil_text::paragraph::{Kinsoku, Settings, WritingMode};
/// let settings = Settings {
///     writing_mode: WritingMode::Vertical,
///     kinsoku: Kinsoku::japanese(),
///     ..Settings::default()
/// };
/// assert!(settings.soft_hyphens);
/// ```
///
/// Two settings are equal when every field is, the hyphenator by identity:
/// two handles to one hyphenator are equal, two hyphenators that would
/// answer alike are not.
#[derive(Clone, Debug)]
pub struct Settings {
    /// Which way the lines run.
    pub writing_mode: WritingMode,
    /// The direction the bidirectional levels are resolved against.
    pub base_direction: BaseDirection,
    /// How strictly the Unicode line breaking rules are applied, and for
    /// which language.
    pub line_breaks: LineBreakRules,
    /// Whether a typed soft hyphen and a point a hyphenator gives are places
    /// a line may break. Off, a word with a soft hyphen in it is one word
    /// and no hyphenator is asked.
    pub soft_hyphens: bool,
    /// What is asked where a word may break inside itself; `None` leaves
    /// the typed soft hyphens as the only such places.
    pub hyphenator: Option<Arc<dyn Hyphenator>>,
    /// Which words are offered to the hyphenator and which of its points
    /// are kept.
    pub hyphenation_limits: Limits,
    /// The characters that may not open or close a line.
    pub kinsoku: Kinsoku,
}

impl Default for Settings {
    /// Horizontal, the direction found from the text, the untailored line
    /// breaking rules, soft hyphens on, no hyphenator, the default limits
    /// and no kinsoku.
    fn default() -> Self {
        Self {
            writing_mode: WritingMode::Horizontal,
            base_direction: BaseDirection::Auto,
            line_breaks: LineBreakRules::default(),
            soft_hyphens: true,
            hyphenator: None,
            hyphenation_limits: Limits::default(),
            kinsoku: Kinsoku::default(),
        }
    }
}

impl Settings {
    fn hyphenators_equal(&self, other: &Self) -> bool {
        match (&self.hyphenator, &other.hyphenator) {
            (None, None) => true,
            (Some(a), Some(b)) => std::ptr::addr_eq(Arc::as_ptr(a), Arc::as_ptr(b)),
            _ => false,
        }
    }
}

impl PartialEq for Settings {
    fn eq(&self, other: &Self) -> bool {
        self.writing_mode == other.writing_mode
            && self.base_direction == other.base_direction
            && self.line_breaks == other.line_breaks
            && self.soft_hyphens == other.soft_hyphens
            && self.hyphenators_equal(other)
            && self.hyphenation_limits == other.hyphenation_limits
            && self.kinsoku == other.kinsoku
    }
}
