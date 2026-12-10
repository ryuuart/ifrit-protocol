//! Scripts: which writing system each stretch of a text is in, so a shaper
//! can be told the script of what it shapes.
//!
//! Characters shared between scripts (spaces, digits, most punctuation:
//! the script Common) and marks that take the script of their base (the
//! script Inherited) belong to no run of their own. They join the run
//! before them, and those that open the text join the first run with a
//! script of its own.

use std::ops::Range;
use std::str::CharIndices;

use icu_locale_core::subtags::{self, script};
use icu_properties::props::Script;
use icu_properties::{CodePointMapData, PropertyNamesShort};

/// The script a character is written in. A character no script claims (one
/// not assigned, one for private use) answers [`Script::Common`], so it
/// joins the run around it and never opens a run of its own.
pub fn script_of(character: char) -> Script {
    match CodePointMapData::<Script>::new().get(character) {
        Script::Unknown => Script::Common,
        script => script,
    }
}

/// Whether a script is one of its own, rather than Common or Inherited,
/// which take the script of the text around them.
pub fn is_specific(script: Script) -> bool {
    script != Script::Common && script != Script::Inherited
}

/// The four-letter ISO 15924 code a shaper is told a run's script in
/// ("Latn", "Hani"). Common and Inherited both answer "Zyyy", under which a
/// shaper applies its default rules, as text belonging to no script wants.
pub fn shaper_script(script: Script) -> subtags::Script {
    const COMMON: subtags::Script = script!("Zyyy");
    if !is_specific(script) {
        return COMMON;
    }
    PropertyNamesShort::<Script>::new()
        .get_locale_script(script)
        .unwrap_or(COMMON)
}

/// A stretch of text in one script.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ScriptRun {
    /// The bytes of the text the run covers.
    pub range: Range<usize>,
    /// The run's script: Common only when the whole text has no script of
    /// its own.
    pub script: Script,
}

/// The runs of one script in `text`, in order, covering it without gaps.
/// A text with no script of its own is one Common run, and an empty text
/// is one empty Common run.
pub fn script_runs(text: &str) -> ScriptRuns<'_> {
    ScriptRuns {
        length: text.len(),
        characters: text.char_indices(),
        start: 0,
        script: Script::Common,
        finished: false,
    }
}

/// The script runs of a text, in order; made by [`script_runs`].
#[derive(Debug)]
pub struct ScriptRuns<'text> {
    length: usize,
    characters: CharIndices<'text>,
    start: usize,
    script: Script,
    finished: bool,
}

impl Iterator for ScriptRuns<'_> {
    type Item = ScriptRun;

    fn next(&mut self) -> Option<ScriptRun> {
        if self.finished {
            return None;
        }
        for (offset, character) in self.characters.by_ref() {
            let script = script_of(character);
            if !is_specific(script) {
                continue;
            }
            if !is_specific(self.script) {
                // What opened the text takes the first script of its own.
                self.script = script;
            } else if script != self.script {
                let run = ScriptRun {
                    range: self.start..offset,
                    script: self.script,
                };
                self.start = offset;
                self.script = script;
                return Some(run);
            }
        }
        self.finished = true;
        Some(ScriptRun {
            range: self.start..self.length,
            script: self.script,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_mark_stays_in_the_run_of_its_base() {
        let runs: Vec<ScriptRun> = script_runs("e\u{301}\u{5D0}").collect();
        assert_eq!(
            runs,
            [
                ScriptRun {
                    range: 0..3,
                    script: Script::Latin
                },
                ScriptRun {
                    range: 3..5,
                    script: Script::Hebrew
                },
            ]
        );
    }
}
