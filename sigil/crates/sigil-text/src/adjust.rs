//! What a line is given once it is shaped and its end is chosen.
//!
//! Shaping a text a part at a time parts what a face shapes together: letters
//! that join, and a form that depends on what stands beside it. What moves
//! letters without shaping them otherwise is therefore kept beside the shaped
//! text, counted as its lines are fitted, and given to the glyphs of each line
//! last of all, over the alignment that was worked out with it.

use std::ops::Range;

use crate::Layout;

/// The room a pair of letters is given, or loses when below zero.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Kern {
    /// The byte the letter to the left starts at, which the room is after.
    pub left: usize,
    /// The byte between the two: where the later of them starts.
    pub between: usize,
    pub by: f32,
}

/// Everything the lines of one shaped text are given. Empty for most texts,
/// whose lines Parley then breaks and places by itself.
#[derive(Clone, Debug, Default)]
pub(crate) struct Adjustments {
    /// In the order of the text.
    kerns: Vec<Kern>,
}

impl Adjustments {
    pub(crate) fn new(mut kerns: Vec<Kern>) -> Self {
        kerns.sort_by_key(|kern| kern.between);
        Self { kerns }
    }

    pub(crate) fn is_empty(&self) -> bool {
        self.kerns.is_empty()
    }

    pub(crate) fn kerns(&self) -> &[Kern] {
        &self.kerns
    }

    /// The pairs that stand together on a line, or in a piece of one, that
    /// holds the bytes in `text`.
    pub(crate) fn kerns_within(&self, text: &Range<usize>) -> &[Kern] {
        let from = self.kerns.partition_point(|kern| kern.between <= text.start);
        let to = self.kerns.partition_point(|kern| kern.between < text.end);
        &self.kerns[from..to.max(from)]
    }

    /// How much wider a line that holds the bytes in `text` is for it.
    pub(crate) fn width_within(&self, text: &Range<usize>) -> f32 {
        self.kerns_within(text).iter().map(|kern| kern.by).sum()
    }

    /// Gives the line at `index` of `layout` what is due to the bytes it
    /// holds, and makes it as wide as that leaves it. The line grows to the
    /// right, so it was aligned as one that much narrower.
    pub(crate) fn give(&self, layout: &mut Layout, index: usize) {
        let kerns = self.kerns_within(&layout.lines[index].text);
        if !kerns.is_empty() {
            layout.widen(index, kerns.iter().map(|kern| (kern.left, kern.by)).collect());
        }
    }
}

impl Layout {
    /// Makes room after the clusters of a line that start at the bytes in
    /// `after`, each as much as is said of it, and moves what is to the right
    /// of them out of its way.
    fn widen(&mut self, line: usize, mut after: Vec<(usize, f32)>) {
        after.sort_by_key(|(byte, _)| *byte);
        let given = |byte: usize| after.binary_search_by_key(&byte, |(at, _)| *at).ok().map(|at| after[at].1);
        let first = self.runs.partition_point(|run| run.line < line);
        // Where each cluster that is given room ended, and how far what is
        // past it moves.
        let mut ends: Vec<(f32, f32)> = Vec::new();
        let mut moved = 0.0;
        for run in self.runs[first..].iter_mut().take_while(|run| run.line == line) {
            let mut starts = run.starts.take();
            let mut from = 0;
            while from < run.text.len() {
                let to = from + run.text[from..].iter().take_while(|byte| **byte == run.text[from]).count();
                let was = |index: usize| starts.as_ref().map_or(run.glyphs.glyphs[index].x, |starts| starts[index]);
                let end = was(to - 1) + run.advances[to - 1];
                for index in from..to {
                    run.glyphs.glyphs[index].x += moved;
                    if let Some(starts) = &mut starts {
                        starts[index] += moved;
                    }
                }
                if let Some(by) = given(run.text[from]) {
                    // It counts with the last glyph that advances, as letter
                    // spacing does.
                    let last = (from..to).rev().find(|index| run.advances[*index] > 0.0).unwrap_or(to - 1);
                    run.advances[last] += by;
                    moved += by;
                    ends.push((end, moved));
                }
                from = to;
            }
            run.starts = starts;
        }
        for placed in self.boxes.iter_mut().filter(|placed| placed.line == line) {
            let before = ends.partition_point(|(end, _)| *end <= placed.x + 0.01);
            placed.x += before.checked_sub(1).map_or(0.0, |last| ends[last].1);
        }
        self.lines[line].width += moved;
    }
}
