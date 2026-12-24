//! What a line is given once it is shaped and its end is chosen.
//!
//! Shaping a text a part at a time parts what a face shapes together: letters
//! that join, and a form that depends on what stands beside it. What moves
//! letters without shaping them otherwise is therefore kept beside the shaped
//! text, counted as its lines are fitted, and given to the glyphs of each line
//! last of all, over the alignment that was worked out with it.

use std::ops::Range;

use crate::annotation::ruby::Base;
use crate::hyphen::{Hyphen, SOFT_HYPHEN};
use crate::tabs::{Tab, Tabbed, Tabs};
use crate::{Layout, Paragraph, Run};

/// The room a pair of letters is given, or loses when below zero.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Kern {
    /// The byte the letter to the left starts at, which the room is after.
    pub left: usize,
    /// The byte between the two: where the later of them starts.
    pub between: usize,
    pub by: f32,
}

/// The room a character or a box is given at either side of it, as the base of a
/// ruby is under an annotation wider than it is and a Han character beside a
/// letter, or loses when below zero.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Opening {
    /// The bytes of the character, its marks among them.
    pub at: Range<usize>,
    /// Its place among the boxes of the text, where it is one.
    pub object: Option<usize>,
    /// Room at the left of it moves it, and room at the right what follows it.
    pub left: f32,
    pub right: f32,
    /// The byte another starts at that must be on the line after what is before
    /// it, where the room is given only then.
    pub between: Option<usize>,
}

/// A full-width mark that may be another width at the edge of a line than it is
/// shaped at, for its blank half is given back there or taken out.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Half {
    /// The byte the mark starts at.
    pub at: usize,
    /// Whether it is so where a line starts with it, and otherwise where one ends
    /// with it.
    pub opens: bool,
    /// How much wider it is there, or narrower when below zero. Of one that
    /// starts a line, where that is the first of a paragraph and where it is not;
    /// of one that ends a line, where that has room for it so and where not.
    pub given: (f32, f32),
}

/// What one line is given that depends on where its text stands on it, or
/// loses when below zero, each by the byte it is given to: the marks at its two
/// edges, of their blank halves, and its tabs. And how much of it hangs past the
/// edges it is set between, where it starts and where it ends, how much of
/// the white space it ends with, which is no part of its width, and how far in it
/// starts for an initial letter.
#[derive(Clone, Debug, Default)]
pub(crate) struct Due {
    pub hung: (f32, f32),
    pub over: f32,
    pub inset: f32,
    pub start: Option<(usize, f32)>,
    pub end: Option<(usize, f32)>,
    pub tabs: Vec<Tabbed>,
}

impl Due {
    pub(crate) fn width(&self) -> f32 {
        let edges = self.start.iter().chain(&self.end).map(|(_, by)| by).sum::<f32>();
        edges + self.tabs.iter().map(|tab| tab.by).sum::<f32>()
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
    /// How wide the text before each of its clusters is, by the byte that
    /// starts at, and before its end, where it has a tab.
    widths: Vec<(usize, f64)>,
    /// Whether letters are set in another width than their face's, which is
    /// taken from them as the lines are read.
    scaled: bool,
    /// The room given wherever its character is, and that given only where two
    /// are on one line, by the byte that is between.
    openings: Vec<Opening>,
    overlaps: Vec<Opening>,
    /// What the rubies of the text stand on.
    bases: Vec<Base>,
}

impl Adjustments {
    pub(crate) fn new(mut kerns: Vec<Kern>, hyphens: Vec<Hyphen>, halves: Vec<Half>, tabs: Vec<Tab>, scaled: bool) -> Self {
        kerns.sort_by_key(|kern| kern.between);
        Self { kerns, hyphens, halves, tabs, scaled, ..Self::default() }
    }

    /// Gives the characters of the text room besides, for what stands on
    /// `bases`.
    pub(crate) fn stand_on(&mut self, bases: Vec<Base>, openings: Vec<Opening>) {
        self.bases = bases;
        self.open(openings);
    }

    /// Gives characters of the text room besides.
    pub(crate) fn open(&mut self, openings: Vec<Opening>) {
        let (overlaps, openings): (Vec<Opening>, Vec<Opening>) = openings.into_iter().partition(|opening| opening.between.is_some());
        self.openings.extend(openings);
        self.overlaps.extend(overlaps);
        self.openings.sort_by_key(|opening| opening.at.start);
        self.overlaps.sort_by_key(|opening| opening.between);
    }

    pub(crate) fn bases(&self) -> &[Base] {
        &self.bases
    }

    pub(crate) fn is_empty(&self) -> bool {
        self.is_for_breaks_alone() && self.hyphens.is_empty() && self.halves.is_empty()
    }

    pub(crate) fn is_scaled(&self) -> bool {
        self.scaled
    }

    /// Whether lines that end only where the text says so are given nothing.
    pub(crate) fn is_for_breaks_alone(&self) -> bool {
        !self.scaled
            && self.kerns.is_empty()
            && self.tabs.is_empty()
            && self.openings.is_empty()
            && self.overlaps.is_empty()
            && self.halves.iter().all(|half| half.given.0 >= 0.0)
    }

    /// The mark at a byte, where it is one that changes at a line's edge.
    pub(crate) fn half_at(&self, at: usize) -> Option<Half> {
        self.halves.binary_search_by_key(&at, |half| half.at).ok().map(|found| self.halves[found])
    }

    /// The tabs of the text, which is that of `paragraph`, and the stops they
    /// go on to.
    pub(crate) fn tabs<'a>(&'a self, paragraph: &'a Paragraph) -> Tabs<'a> {
        Tabs { tabs: &self.tabs, stops: &paragraph.tab_stops, text: &paragraph.text, widths: &self.widths }
    }

    /// Measures each tab, where `starts` are the bytes the clusters of the text
    /// start at, its end past the last, and `ahead` says how wide the text up
    /// to a byte is.
    pub(crate) fn measure_tabs(&mut self, starts: impl Iterator<Item = usize>, ahead: impl Fn(usize) -> f64) {
        if self.tabs.is_empty() {
            return;
        }
        self.widths = starts.map(|start| (start, ahead(start))).collect();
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

    /// The openings of a line, or of a piece of one, that holds the bytes in
    /// `text`.
    pub(crate) fn opened_within(&self, text: &Range<usize>) -> impl Iterator<Item = &Opening> {
        let from = self.openings.partition_point(|opening| opening.at.start < text.start);
        let to = self.openings.partition_point(|opening| opening.at.start < text.end);
        let after = self.overlaps.partition_point(|opening| opening.between <= Some(text.start));
        let before = self.overlaps.partition_point(|opening| opening.between < Some(text.end));
        self.openings[from..to.max(from)].iter().chain(&self.overlaps[after..before.max(after)])
    }

    /// Every opening, each by the byte what it counts with starts at or ends
    /// before.
    pub(crate) fn openings(&self) -> impl Iterator<Item = (usize, f32)> {
        let own = self.openings.iter().map(|opening| (opening.at.start + 1, opening));
        let overlaps = self.overlaps.iter().filter_map(|opening| Some((opening.between?, opening)));
        own.chain(overlaps).map(|(before, opening)| (before, opening.left + opening.right))
    }

    /// How much wider the pairs and the openings within the bytes in `text` make
    /// it.
    pub(crate) fn given_within(&self, text: &Range<usize>) -> f32 {
        self.kerned_within(text) + self.opened_within(text).map(|opening| opening.left + opening.right).sum::<f32>()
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
        rooms.extend(due.start.iter().chain(&due.end));
        rooms.extend(due.tabs.iter().map(|tab| (tab.at, tab.by)));
        layout.led.extend(due.tabs.iter().filter_map(|tab| tab.led.clone()));
        if !rooms.is_empty() {
            layout.widen(index, rooms);
        }
        if let Some((at, by)) = due.start {
            layout.move_mark(index, at, by);
        }
        let openings: Vec<&Opening> = self.opened_within(&text).collect();
        if !openings.is_empty() {
            layout.open(index, &openings);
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

    /// Gives characters and boxes of a line the room `openings` says at either
    /// side of them, and moves what is to the right of each out of its way.
    fn open(&mut self, line: usize, openings: &[&Opening]) {
        let first = self.runs.partition_point(|run| run.line < line);
        let last = self.runs.partition_point(|run| run.line <= line);
        let mut in_order: Vec<usize> = (0..openings.len()).collect();
        in_order.sort_by_key(|index| openings[*index].at.start);
        // The openings a byte has a part in.
        let of = |byte: usize| {
            let from = in_order.partition_point(|index| openings[*index].at.end <= byte);
            in_order[from..].iter().copied().take_while(move |index| openings[*index].at.start <= byte)
        };
        // 1. Where what each is for starts and ends, and the last of its glyphs
        //    that advances, which the room counts with as letter spacing does.
        let mut rooms = vec![(f32::INFINITY, f32::NEG_INFINITY); openings.len()];
        let mut closing: Vec<Option<(usize, usize)>> = vec![None; openings.len()];
        for (offset, run) in self.runs[first..last].iter().enumerate() {
            for (index, ((start, advance), byte)) in run.starts().iter().zip(&run.advances).zip(&run.text).enumerate() {
                for own in of(*byte) {
                    let (from, to) = &mut rooms[own];
                    if start + advance > *to || closing[own].is_none() && *advance > 0.0 {
                        closing[own] = Some((first + offset, index));
                    }
                    (*from, *to) = (from.min(*start), to.max(start + advance));
                }
            }
        }
        for placed in self.boxes.iter().filter(|placed| placed.line == line) {
            for (_, room) in openings.iter().zip(&mut rooms).filter(|(opening, _)| opening.object == Some(placed.index)) {
                *room = (placed.x, placed.x + placed.width);
            }
        }
        // 2. How far what stands at `x` moves: past the room of every one that
        //    ends there or before.
        let mut ends: Vec<(f32, f32)> = openings.iter().zip(&rooms).map(|(opening, (_, end))| (*end, opening.left + opening.right)).collect();
        ends.sort_by(|one, other| one.0.total_cmp(&other.0));
        let mut all = 0.0;
        for (_, by) in &mut ends {
            all += *by;
            *by = all;
        }
        let moved = |x: f32| ends.partition_point(|(end, _)| *end <= x + 0.01).checked_sub(1).map_or(0.0, |last| ends[last].1);
        // 3. A character with its marks moves as its start does, and its ink by
        //    the room at its left besides.
        for run in &mut self.runs[first..last] {
            let mut starts = run.starts().into_owned();
            for (index, start) in starts.iter_mut().enumerate() {
                let byte = run.text[index];
                let by = moved(of(byte).next().map_or(*start, |own| rooms[own].0));
                let left: f32 = of(byte).map(|own| openings[own].left).sum();
                *start += by;
                run.glyphs.glyphs[index].x += by;
                match &mut run.upright {
                    Some(offsets) => offsets[index].1 += left,
                    None => run.glyphs.glyphs[index].x += left,
                }
            }
            run.starts = Some(starts);
        }
        for (opening, closing) in openings.iter().zip(closing) {
            if let Some((run, index)) = closing {
                self.runs[run].advances[index] += opening.left + opening.right;
            }
        }
        for placed in self.boxes.iter_mut().filter(|placed| placed.line == line) {
            let own = openings.iter().filter(|opening| opening.object == Some(placed.index));
            placed.x += moved(placed.x) + own.map(|opening| opening.left).sum::<f32>();
        }
        self.lines[line].width += all;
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
