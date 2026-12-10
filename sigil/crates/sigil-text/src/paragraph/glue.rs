//! The two things shaped apart from a word's content: the glue after it,
//! which a justified line stretches, and the hyphen a line that ends at it
//! draws.

use std::sync::Arc;

use crate::paragraph::Word;
use crate::paragraph::shaping::WordShaper;
use crate::shape::{Direction, Shaped};
use crate::unicode::{SOFT_HYPHEN, TAB, is_hard_line_break};

impl WordShaper<'_> {
    /// The width of the white space after `word`, its style's word spacing
    /// added and never below zero.
    ///
    /// 1. The glue is the text after the content and after a typed soft
    ///    hyphen, up to where the next word begins. Hard breaks are dropped
    ///    from it and a tab is measured as a space; a breaker with tab stops
    ///    replaces a tab's width with the advance to the next stop.
    /// 2. Nothing left is no glue: zero, and no word spacing.
    /// 3. It is shaped in the primary face of the style at its start, in
    ///    the common script, across a line or, in a vertical paragraph, down
    ///    the column. Nearly every glue is one space in the style of the one
    ///    before, so the last glue's width is kept and the same glue again
    ///    is answered without asking the cache.
    /// 4. The word spacing is added after measuring, so it never keys the
    ///    cache and changing it shapes nothing.
    pub(super) fn glue(&mut self, word: &Word) -> f32 {
        // 1. The glue's text.
        let mut start = word.text.end;
        if self.text[start..word.end].starts_with(SOFT_HYPHEN) {
            start += SOFT_HYPHEN.len_utf8();
        }
        let written = &self.text[start..word.end];
        let mut glue = std::mem::take(&mut self.cursor.glue_text);
        glue.clear();
        glue.extend(
            written
                .chars()
                .filter(|&character| !is_hard_line_break(character))
                .map(|character| if character == TAB { ' ' } else { character }),
        );

        // 2. No glue.
        if glue.is_empty() {
            self.cursor.glue_text = glue;
            return 0.0;
        }

        // 3. The glue measured, or remembered.
        let run = self.run_at(start);
        let width = match &self.cursor.glue {
            Some((last_run, last_text, width)) if *last_run == run && *last_text == glue => *width,
            _ => {
                let direction = if self.vertical {
                    Direction::TopToBottom
                } else {
                    Direction::LeftToRight
                };
                let width = self
                    .shape_apart(run, &glue, direction)
                    .map_or(0.0, |shaped| shaped.advance);
                self.cursor.glue = Some((run, glue.clone(), width));
                width
            }
        };
        self.cursor.glue_text = glue;

        // 4. The word spacing.
        let spacing = self.style(run).word_spacing;
        if spacing == 0.0 { width } else { (width + spacing).max(0.0) }
    }

    /// The hyphen a line that ends at a word draws: "-" in the style of the
    /// shaping run at `run` (the word's last segment's), left to right in
    /// the common script. It is one cache entry for each style, shared by
    /// every word that can take a hyphen.
    pub(super) fn hyphen(&mut self, run: usize) -> Option<Arc<Shaped>> {
        self.shape_apart(run, "-", Direction::LeftToRight)
    }
}
