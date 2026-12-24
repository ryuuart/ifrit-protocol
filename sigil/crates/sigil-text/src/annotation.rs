//! What is set small beside a text, over it or under it, and at the right of a
//! column or at its left: the annotation of a ruby, and the marks of emphasis.
//!
//! What stands beside a text is a text of its own, and no part of the line it
//! is beside. Along the line it goes by the room its base came to have, or by
//! where each character stands, once the line is broken, aligned and justified. Across the line it stands on the
//! square of the type it is beside, and the line is opened for it where the
//! height of the line has no room.

use std::ops::Range;

use sigil_core::Color;
use sigil_picture::Paint;
use sigil_picture::kurbo::{Rect, Vec2};

use crate::decoration::Face;
use crate::{Decoration, Fonts, Layout, Line, LineHeight, OBJECT, Paragraph, Run, Style, WritingMode};

pub(crate) mod emphasis;
pub(crate) mod ruby;

use ruby::Base;

/// A text set small beside a line of a layout.
#[derive(Clone, Debug, PartialEq)]
pub struct Annotation {
    /// The line of the layout it is beside.
    pub line: usize,
    /// The bytes of the paragraph's text it is set against.
    pub text: Range<usize>,
    /// The room it takes, in the layout's coordinates: its text from end to
    /// end, and the height its line has.
    pub rect: Rect,
    /// Its glyphs, positioned in the layout's coordinates. Each says of its
    /// text the first byte of what it is set against.
    pub runs: Vec<Run>,
    /// The lines it asks for under its own text, over it and through it.
    pub decorations: Vec<Decoration>,
    /// Whether its colour was stated for itself. It then keeps that where the
    /// text is given a paint, as text that a span coloured does, and
    /// where the span its base is in is given another colour.
    pub own_color: bool,
}

/// Which side of its line what stands beside a text is on, and how much room
/// it takes there, as lengths across the line that grow away from what is
/// under a line of text: up, or to the right in a column. They are from the
/// baseline, or from the middle of a column whose characters stand in it.
#[derive(Clone, Debug)]
pub(crate) struct Beside {
    /// The bytes it is set against.
    pub range: Range<usize>,
    /// How many are between it and the text, one past another.
    pub level: usize,
    pub over: bool,
    /// Where the square of the type it is beside ends over the line and under
    /// it.
    pub above: f32,
    pub below: f32,
    /// Where its own room starts, on the side it is, and how thick that is.
    pub near: f32,
    pub thick: f32,
}

impl Beside {
    fn is_beside(&self, text: &Range<usize>) -> bool {
        self.range.start < text.end && text.start < self.range.end
    }

    /// How far it and what it is beside reach over the line and under it.
    fn reach(&self) -> (f32, f32) {
        let far = self.near + self.thick;
        if self.over { (self.above.max(far), self.below) } else { (self.above, self.below.max(far)) }
    }
}

/// How much a line that holds the bytes in `text` is opened over it and under
/// it for what is `besides` it, where its box reaches as far as `line` says
/// over it and under it.
///
/// Nothing is opened while the box is as tall as the text with all that is
/// beside it, though that stand out of the box at one side: the lines before
/// and after keep the same room, so the three do not overlap. A box that is
/// lower grows on the side it is too short at until it is as tall.
pub(crate) fn opened(besides: &[Beside], text: &Range<usize>, line: (f32, f32)) -> (f32, f32) {
    let reach = besides.iter().filter(|beside| beside.is_beside(text)).map(Beside::reach);
    let Some((over, under)) = reach.reduce(|one, other| (one.0.max(other.0), one.1.max(other.1))) else {
        return (0.0, 0.0);
    };
    let (over, under) = (over - line.0, under - line.1);
    match over + under {
        short if short <= 0.01 => (0.0, 0.0),
        _ if over > 0.0 && under > 0.0 => (over, under),
        short if over > under => (short, 0.0),
        short => (0.0, short),
    }
}

/// How far a face that reaches `ascent` above the baseline and `descent` below
/// it does so once the two together are as tall as its type, which is the
/// square Han characters are drawn in.
pub(crate) fn square(ascent: f32, descent: f32, size: f32) -> (f32, f32) {
    let whole = ascent + descent;
    if whole > 0.0 { (ascent * size / whole, descent * size / whole) } else { (size * 0.8, size * 0.2) }
}

impl Paragraph {
    /// The square of the type that the bytes in `range` are in, over the baseline
    /// and under it, or on each side of the middle of a column whose characters
    /// stand in it, where they are not raised.
    pub(crate) fn square_at(&self, range: &Range<usize>, fonts: &mut Fonts) -> (f32, f32) {
        let (style, _) = self.style_of(range, self.spans.len());
        if self.stands() {
            return (style.size / 2.0, style.size / 2.0);
        }
        let face = Face::of(&style, fonts);
        square(face.ascent, face.descent, style.size)
    }

    /// Whether anything stands beside the lines of this text.
    pub(crate) fn is_annotated(&self) -> bool {
        !self.ruby.is_empty() || self.is_emphasized()
    }

    /// Where the rubies that stand on `bases` do.
    fn beside_bases(&self, bases: &[Base]) -> Vec<Beside> {
        let mut besides: Vec<Beside> = Vec::with_capacity(bases.len());
        for base in bases {
            let beside = self.beside(base, &besides);
            besides.push(beside);
        }
        besides
    }

    /// All that stands beside the lines of this text, whose rubies stand on
    /// `bases`. Where this is the text a column is broken from, a box in it may
    /// be a character that is marked.
    pub(crate) fn besides(&self, bases: &[Base], boxes_are_marked: bool, fonts: &mut Fonts) -> Vec<Beside> {
        let mut besides = self.beside_bases(bases);
        let emphases = self.emphases(&besides, boxes_are_marked, fonts);
        besides.extend(emphases.into_iter().map(|emphasis| emphasis.beside));
        besides
    }

    /// Opens the lines of `layout` that are too low for what stands beside
    /// them, and moves those after each out of its way. Lines set into a
    /// flow were given that room as they were set.
    pub(crate) fn open_lines(&self, layout: &mut Layout, fonts: &mut Fonts) {
        if layout.lines.iter().any(|line| line.kept != (0.0, 0.0)) {
            // What is over a column is at its right, which is where the next
            // one is where they stack from the left.
            let turned = layout.vertical && self.writing_mode == WritingMode::VerticalLr;
            for line in &mut layout.lines {
                let (over, under) = std::mem::take(&mut line.kept);
                line.grow(if turned { (under, over) } else { (over, under) }, layout.vertical);
            }
            return;
        }
        if !self.is_annotated() {
            return;
        }
        let besides = self.besides(&layout.bases, false, fonts);
        let reach = |line: &Line| {
            let zero = self.zero(line);
            if layout.vertical { (line.left + line.width - zero, zero - line.left) } else { (zero - line.top, line.bottom - zero) }
        };
        let opened: Vec<(f32, f32)> = layout.lines.iter().map(|line| opened(&besides, &line.text, reach(line))).collect();
        self.open_by(layout, &opened);
    }

    /// Makes each line of `layout` as much higher as `opened` says, over it and
    /// under it, and moves those after it out of its way.
    pub(crate) fn open_by(&self, layout: &mut Layout, opened: &[(f32, f32)]) {
        let all: f32 = opened.iter().map(|(over, under)| over + under).sum();
        if all <= 0.0 {
            return;
        }
        // How far each line moves: past what is opened between it and the edge
        // of the layout everything is measured from.
        let mut before = 0.0;
        let mut moved = vec![0.0; opened.len()];
        let mut move_line = |index: usize| {
            let (over, under) = opened[index];
            moved[index] = before + if layout.vertical { under } else { over };
            before += over + under;
        };
        if !layout.vertical || self.writing_mode == WritingMode::VerticalLr {
            (0..opened.len()).for_each(&mut move_line);
        } else {
            (0..opened.len()).rev().for_each(&mut move_line);
        }
        layout.move_lines(&moved);
        *(if layout.vertical { &mut layout.width } else { &mut layout.height }) += all;
        for (line, opened) in layout.lines.iter_mut().zip(opened) {
            line.grow(*opened, layout.vertical);
        }
    }

    /// The room to keep clear before a line and after it for what is `besides`
    /// it, where it holds the bytes in `text` and is `height` high. How much of
    /// that is over its baseline is known once the whole text is set, and is
    /// taken here for that of a line of one face and size.
    pub(crate) fn opened_before(&self, besides: &[Beside], text: &Range<usize>, height: f32) -> (f32, f32) {
        let Some(first) = besides.iter().find(|beside| beside.is_beside(text)) else {
            return (0.0, 0.0);
        };
        let off = if self.stands() { 0.0 } else { (first.above - first.below) / 2.0 };
        let (over, under) = opened(besides, text, (height / 2.0 + off, height / 2.0 - off));
        if self.writing_mode == WritingMode::VerticalLr { (under, over) } else { (over, under) }
    }

    /// Sets what stands beside the lines of `layout`, which are where they
    /// stay.
    pub(crate) fn annotate(&self, layout: &mut Layout, fonts: &mut Fonts) {
        if !self.is_annotated() {
            return;
        }
        let bases = std::mem::take(&mut layout.bases);
        let besides = self.beside_bases(&bases);
        let starts = layout.starts(&self.text);
        for (base, beside) in bases.iter().zip(&besides) {
            layout.annotations.extend(self.reading_beside(base, beside, layout, &starts, fonts));
        }
        for emphasis in self.emphases(&besides, false, fonts) {
            layout.annotations.extend(self.marks_beside(&emphasis, layout, &bases));
        }
        layout.bases = bases;
        layout.annotations.sort_by_key(|annotation| (annotation.line, annotation.text.start));
    }

    /// Moves `set`, the text of `annotation` in its line `own`, to where it is
    /// `beside` a line of this text, and `along` that line. It stands in the
    /// middle of its room there, on the square of the type it is beside.
    fn stand_beside(
        &self,
        set: &mut Layout,
        (annotation, own): (&Paragraph, &Line),
        beside: &Beside,
        line: &Line,
        along: f32,
    ) {
        let (above, below) = square(own.ascent, own.descent, annotation.style.size);
        let middle = beside.near + beside.thick / 2.0;
        let height = above + below;
        let up = match (beside.over, annotation.stands()) {
            (true, true) => middle,
            (false, true) => -middle,
            (true, false) => middle - height / 2.0 + below,
            (false, false) => -(middle - height / 2.0 + above),
        };
        let own_zero = if annotation.stands() { own.middle } else { own.baseline };
        let zero = self.zero(line);
        let (across, down) = if set.vertical { (zero + up - own_zero, along) } else { (along, zero - up - own_zero) };
        set.move_runs(across, down);
    }

    /// The room of what is `beside` a line and takes `along` of it.
    fn room_beside(&self, beside: &Beside, line: &Line, along: Range<f32>) -> Rect {
        let far = beside.near + beside.thick;
        let (low, high) = if beside.over { (beside.near, far) } else { (-far, -beside.near) };
        let (start, end) = (f64::from(along.start), f64::from(along.end));
        let (zero, low, high) = (f64::from(self.zero(line)), f64::from(low), f64::from(high));
        if self.writing_mode.is_vertical() {
            Rect::new(zero + low, start, zero + high, end)
        } else {
            Rect::new(start, zero - high, end, zero - low)
        }
    }

    /// What everything beside a line is measured from across it.
    fn zero(&self, line: &Line) -> f32 {
        if self.stands() { line.middle } else { line.baseline }
    }

    /// How much of the line a height that is stated for `style` leaves over or
    /// under its type.
    pub(crate) fn thickness(style: &Style, stated: bool) -> f32 {
        match style.line_height {
            LineHeight::Multiple(multiple) if stated => style.size * multiple,
            LineHeight::Length(length) if stated => length,
            _ => style.size,
        }
    }
}

impl Line {
    /// Takes in so much more over it and under it, which is at the right of a
    /// column and at its left.
    fn grow(&mut self, (over, under): (f32, f32), vertical: bool) {
        if vertical {
            self.left -= under;
            self.width += over + under;
        } else {
            self.top -= over;
            self.bottom += under;
        }
    }
}

/// Where what is of one byte of the text stands on its line.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Start {
    pub byte: usize,
    pub line: usize,
    /// Where its room starts, along the line.
    pub at: f32,
}

impl Layout {
    /// Where the glyphs of each byte of `text` that has any start, and the box
    /// of each that has one, in the order of the text.
    pub(crate) fn starts(&self, text: &str) -> Vec<Start> {
        let mut starts: Vec<Start> = Vec::new();
        for run in &self.runs {
            starts.extend(run.text.iter().zip(run.starts().iter()).map(|(byte, at)| Start { byte: *byte, line: run.line, at: *at }));
        }
        if !self.boxes.is_empty() {
            let objects: Vec<usize> = text.match_indices(OBJECT).map(|(byte, _)| byte).collect();
            starts.extend(self.boxes.iter().filter_map(|placed| {
                let at = if self.vertical { placed.y } else { placed.x };
                Some(Start { byte: *objects.get(placed.index)?, line: placed.line, at })
            }));
        }
        starts.sort_by(|one, other| one.byte.cmp(&other.byte).then(one.at.total_cmp(&other.at)));
        starts.dedup_by_key(|start| start.byte);
        starts
    }

    /// Moves the glyphs of its text and the lines drawn with them, for ones that
    /// are to stand in another layout.
    pub(crate) fn move_runs(&mut self, across: f32, down: f32) {
        let along = if self.vertical { down } else { across };
        for run in &mut self.runs {
            run.starts = Some(run.starts().iter().map(|start| start + along).collect());
            for glyph in &mut run.glyphs.glyphs {
                glyph.x += across;
                glyph.y += down;
            }
        }
        let shift = Vec2::new(across.into(), down.into());
        for decoration in &mut self.decorations {
            decoration.rect = decoration.rect + shift;
            decoration.bars.iter_mut().for_each(|bar| *bar = *bar + shift);
        }
    }

    /// Moves each line as far as `by` says of it, down or in a column to the
    /// right.
    fn move_lines(&mut self, by: &[f32]) {
        let (across, down) = if self.vertical { (1.0, 0.0) } else { (0.0, 1.0) };
        for (line, by) in self.lines.iter_mut().zip(by) {
            line.baseline += by;
            line.middle += by * across;
            line.left += by * across;
            line.top += by * down;
            line.bottom += by * down;
        }
        for run in &mut self.runs {
            for glyph in &mut run.glyphs.glyphs {
                glyph.x += by[run.line] * across;
                glyph.y += by[run.line] * down;
            }
        }
        for placed in &mut self.boxes {
            placed.x += by[placed.line] * across;
            placed.y += by[placed.line] * down;
        }
    }
}

impl Annotation {
    /// Gives it `color`, unless it has one of its own.
    pub(crate) fn recolor(&mut self, color: impl Fn(Option<usize>) -> Option<Color>) {
        if self.own_color {
            return;
        }
        for run in &mut self.runs {
            if let Some(color) = color(run.colored_by) {
                run.glyphs.paint = Paint::Solid(color);
            }
        }
        for decoration in self.decorations.iter_mut().filter(|decoration| !decoration.own_color) {
            decoration.color = color(decoration.colored_by).unwrap_or(decoration.color);
        }
    }
}
