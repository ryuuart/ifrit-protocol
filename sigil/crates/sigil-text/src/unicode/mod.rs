//! What Unicode says of a text before any font or style is involved.
//!
//! Where a line may break and which breaks the text demands; the grapheme,
//! word and sentence boundaries; the runs of one script; the embedding
//! levels of each direction and the visual order of a line; how a
//! character stands in a vertical column and whether it is full width; how
//! text maps into another case; and the small tests of one character the
//! rest of the engine asks. Positions are byte offsets into the UTF-8
//! text. Nothing here holds state a caller can see.

mod bidi;
mod case;
mod class;
mod grapheme;
mod line_break;
mod line_edge;
mod orientation;
mod script;
mod sentence;
mod width;
mod word;

#[cfg(test)]
mod tests;

pub use bidi::{BaseDirection, Levels, VisualOrder, forces_right_to_left, levels, visual_order};
pub use case::{TextTransform, lowercase_character};
pub use class::{
    OBJECT_REPLACEMENT, SOFT_HYPHEN, TAB, inherits_face, is_hard_line_break, is_letter, is_upper_case, is_white_space,
};
pub use grapheme::grapheme_boundaries;
pub use line_break::{LineBreak, LineBreakRules, LineBreaks, line_breaks};
pub use line_edge::{line_end_prohibited, line_start_prohibited};
pub use orientation::{Orientation, orientation};
pub use script::{ScriptRun, ScriptRuns, is_specific, script_of, script_runs, shaper_script};
pub use sentence::sentence_starts;
pub use width::is_full_width;
pub use word::word_boundaries;
