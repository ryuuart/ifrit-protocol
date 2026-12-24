//! What a line is given once it is shaped and its end is chosen.
//!
//! Shaping a text a part at a time parts what a face shapes together: letters
//! that join, and a form that depends on what stands beside it. What moves
//! letters without shaping them otherwise is therefore kept beside the shaped
//! text, counted as its lines are fitted, and given to the glyphs of each line
//! last of all, over the alignment that was worked out with it.

use std::ops::Range;

use crate::hyphen::{Hyphen, SOFT_HYPHEN};
use crate::tabs::Tab;
use crate::{Layout, Run};

/// The room a pair of letters is given, or loses when below zero.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Kern {
    /// The byte the letter to the left starts at, which the room is after.
    pub left: usize,
    /// The byte between the two: where the later of them starts.
    pub between: usize,
    pub by: f32,
}

/// A full-width mark that is another width at the edge of a line than it is
/// shaped at, for a line may end and start where it stands.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Half {
    /// The byte the mark starts at.
    pub at: usize,
    /// How much of its width is its blank half.
    pub by: f32,
    /// Whether it was shaped without that half, for the mark beside it.
    pub halved: bool,
}

/// What one line is given that depends on where its text stands on it, or
/// loses when below zero, each by the byte it is given to: the marks at its two
/// edges, of their blank halves, and its tabs.
#[derive(Clone, Debug, Default)]
pub(crate) struct Due {
    pub start: Option<(usize, f32)>,
    pub end: Option<(usize, f32)>,
    pub tabs: Vec<(usize, f32)>,
}

impl Due {
    pub(crate) fn width(&self) -> f32 {
        self.start.iter().chain(&self.end).chain(&self.tabs).map(|(_, by)| by).sum()
    }
}

/// Everything the lines of one shaped text are given. Empty for most texts,
/// whose lines Parley then breaks and places by itself.
#[derive(Clone, Debug, Default)]
pub(crate) struct Adjustments {
    /// All in the order of the text.
    kerns: Vec<Kern>,
    hyphens: Vec<Hyphen>,
    halves: Vec<Half>,
    tabs: Vec<Tab>,
    /// Whether letters are set in another width than their face's, which is
    /// taken from them as the lines are read.
    scaled: bool,
}

impl Adjustments {
    pub(crate) fn new(mut kerns: Vec<Kern>, hyphens: Vec<Hyphen>, halves: Vec<Half>, tabs: Vec<Tab>, scaled: bool) -> Self {
        kerns.sort_by_key(|kern| kern.between);
        Self { kerns, hyphens, halves, tabs, scaled }
    }

    pub(crate) fn is_empty(&self) -> bool {
        !self.scaled && self.kerns.is_empty() && self.hyphens.is_empty() && self.halves.is_empty() && self.tabs.is_empty()
    }

    pub(crate) fn is_scaled(&self) -> bool {
        self.scaled
    }

    /// Whether lines that end only where the text says so are given nothing.
    pub(crate) fn is_for_breaks_alone(&self) -> bool {
        !self.scaled && self.kerns.is_empty() && self.tabs.is_empty()
    }

    /// The mark at a byte, where it is one that changes at a line's edge.
    pub(crate) fn half_at(&self, at: usize) -> Option<Half> {
        self.halves.binary_search_by_key(&at, |half| half.at).ok().map(|found| self.halves[found])
    }

    pub(crate) fn tabs(&self) -> &[Tab] {
        &self.tabs
    }

    /// Measures each tab, where `ahead` says how wide the text up to a byte is.
    pub(crate) fn measure_tabs(&mut self, ahead: impl Fn(usize) -> f64) {
        for tab in &mut self.tabs {
            tab.ahead = ahead(tab.at);
            tab.advance = (ahead(tab.at + 1) - tab.ahead) as f32;
        }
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

    /// How much wider the pairs within the bytes in `text` are for it.
    pub(crate) fn kerned_within(&self, text: &Range<usize>) -> f32 {
        self.kerns_within(text).iter().map(|kern| kern.by).sum()
    }

    /// The hyphen a line that holds the bytes in `text` ends in, where it is
    /// not one of Parley's.
    pub(crate) fn hyphen_after(&self, text: &Range<usize>) -> Option<&Hyphen> {
        let at = text.end.checked_sub(SOFT_HYPHEN.len_utf8())?;
        self.hyphens.binary_search_by_key(&at, |hyphen| hyphen.at).ok().map(|found| &self.hyphens[found])
    }

    /// Gives the line at `index` of `layout` what is due to the bytes it
    /// holds and to where they stand on it, and says how much wider that
    /// leaves it. The line grows to the right, so it is aligned as one that
    /// much narrower.
    pub(crate) fn give(&self, layout: &mut Layout, index: usize, due: &Due, right_to_left: bool) -> f32 {
        let (text, before) = (layout.lines[index].text.clone(), layout.lines[index].width);
        if let Some(hyphen) = self.hyphen_after(&text) {
            layout.end_in(index, hyphen, right_to_left);
        }
        let mut rooms: Vec<(usize, f32)> = self.kerns_within(&text).iter().map(|kern| (kern.left, kern.by)).collect();
        rooms.extend(due.start.iter().chain(&due.end).chain(&due.tabs));
        if !rooms.is_empty() {
            layout.widen(index, rooms);
        }
        if let Some((at, by)) = due.start {
            layout.move_mark(index, at, by);
        }
        layout.lines[index].width - before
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

    /// Moves the ink of the mark at byte `at` of a line along it, in the room
    /// it has.
    fn move_mark(&mut self, line: usize, at: usize, by: f32) {
        for run in self.runs.iter_mut().filter(|run| run.line == line) {
            let starts = run.starts().into_owned();
            for index in (0..run.text.len()).filter(|index| run.text[*index] == at) {
                match &mut run.upright {
                    Some(offsets) => offsets[index].1 += by,
                    None => {
                        run.glyphs.glyphs[index].x += by;
                        run.starts.get_or_insert_with(|| starts.clone());
                    }
                }
            }
        }
    }

    /// Ends a line in `hyphen`, in place of whatever its soft hyphen is
    /// shown as: at its right, or at its left where the text reads from the
    /// right.
    fn end_in(&mut self, line: usize, hyphen: &Hyphen, right_to_left: bool) {
        let first = self.runs.partition_point(|run| run.line < line);
        let mut end = self.runs.partition_point(|run| run.line <= line);
        // 1. Take out what stands for the soft hyphen, which is at that same
        //    end of the line.
        let mut taken = 0.0;
        for run in &mut self.runs[first..end] {
            for index in (0..run.text.len()).rev().filter(|index| run.text[*index] == hyphen.at).collect::<Vec<_>>() {
                taken += run.take(index);
            }
        }
        self.runs.retain(|run| run.line != line || !run.text.is_empty());
        end = self.runs.partition_point(|run| run.line <= line);
        // 2. Make room for it at the left, or find where the line ends.
        let given = hyphen.width - taken;
        let runs = &mut self.runs[first..end];
        let boxes = self.boxes.iter_mut().filter(|placed| placed.line == line);
        let at = if right_to_left {
            for run in runs {
                run.move_by(given);
            }
            boxes.for_each(|placed| placed.x += given);
            self.lines[line].left
        } else {
            let ends = runs.iter().flat_map(|run| run.starts().iter().zip(&run.advances).map(|(x, wide)| x + wide).collect::<Vec<_>>());
            ends.chain(boxes.map(|placed| placed.x + placed.width)).fold(self.lines[line].left, f32::max)
        };
        // 3. Put it there, first or last of the line's runs as it stands.
        let baseline = self.lines[line].baseline;
        let runs = hyphen.runs.iter().map(|run| {
            let mut run = run.clone();
            run.line = line;
            run.text.fill(hyphen.at);
            run.move_by(at);
            for glyph in &mut run.glyphs.glyphs {
                glyph.y += baseline;
            }
            run
        });
        let place = if right_to_left { first } else { end };
        self.runs.splice(place..place, runs);
        self.lines[line].width += given;
    }
}

impl Run {
    fn move_by(&mut self, by: f32) {
        for glyph in &mut self.glyphs.glyphs {
            glyph.x += by;
        }
        for start in self.starts.iter_mut().flatten() {
            *start += by;
        }
    }

    /// Takes a glyph out, and says how far it advanced.
    fn take(&mut self, index: usize) -> f32 {
        self.glyphs.glyphs.remove(index);
        self.text.remove(index);
        if let Some(starts) = &mut self.starts {
            starts.remove(index);
        }
        if let Some(offsets) = &mut self.upright {
            offsets.remove(index);
        }
        self.advances.remove(index)
    }
}
