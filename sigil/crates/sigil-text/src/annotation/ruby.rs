//! Ruby: a base, which is some of a text, and its annotation, a short text set
//! small beside it that says how it is read or what it means.
//!
//! The two are one pair however wide either is. An annotation wider than its
//! base opens the base, which is room its line gives it once it is shaped, and
//! may stand over what is beside the base; one that is narrower is opened
//! instead, in the room the base has once its line is set. No line breaks
//! within a base.

use std::hash::Hash;
use std::ops::Range;
use std::sync::Arc;

use super::{Annotation, Beside, Start, square};
use crate::adjust::{Adjustments, Opening};
use crate::narrowing::Widened;
use crate::paragraph::Ink;
use crate::shaped::{SHARE, exact_look, exact_style};
use crate::{
    Align, Fonts, Layout, OBJECT, Paragraph, Partial, TextCombineUpright, TextDecorationLine, TextEmphasisStyle,
    TextJustify,    WhiteSpaceCollapse, unicode,
};

/// One pair of a ruby, as HTML writes `<ruby>` round a base and an `<rt>`: some
/// bytes of a paragraph's text and what is set beside them.
///
/// A word whose characters each have a reading is as many pairs side by side,
/// between which a line may break as it does between the characters, and one
/// that is read as a whole is one pair. Two pairs over the same bytes are two
/// annotations of one base.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Ruby {
    /// The bytes of the base.
    pub range: Range<usize>,
    /// The annotation, which is one line whatever white space it holds.
    pub text: String,
    /// What the annotation is set in besides what its base is, in type
    /// [`Ruby::SIZE`] times the size of the base's unless this states the `size`. With a
    /// `line_height` it has that much room, and stands in the middle of it.
    /// The lines under, over and through the base are not the annotation's, which
    /// has those this states. `vertical_align` has no say, and nothing stands
    /// beside an annotation: no emphasis marks.
    pub style: Partial,
}

impl Ruby {
    /// How large the type of an annotation is that states no size, as a ratio
    /// of that of its base.
    pub const SIZE: f32 = 0.5;
}

/// Which side of its base an annotation is on. The names are those of the CSS
/// `ruby-position` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum RubyPosition {
    /// Over the base, and where another is there already, under it, a third
    /// over both.
    #[default]
    Alternate,
    /// Over the base, or at the right of a column.
    Over,
    /// Under the base, or at the left of a column.
    Under,
}

/// How the narrower of a base and its annotation stands in the room of the
/// wider. The names are those of the CSS `ruby-align` property. Room opens
/// between two characters where a justified line has it open: beside those
/// Chinese and Japanese are written in, and after a space.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum RubyAlign {
    /// Where it starts.
    Start,
    Center,
    /// From end to end, with all the room between its characters. One with
    /// nowhere to open is centred.
    SpaceBetween,
    /// With as much room between its characters as at both its ends together,
    /// and at neither more than the size of its type. One with nowhere to
    /// open is centred.
    #[default]
    SpaceAround,
}

/// Whether an annotation wider than its base stands over what is beside the
/// base. The names are those of the CSS `ruby-overhang` property. It never
/// stands over another ruby, nor out of its line, and at either end over no more
/// than half the size of its type.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum RubyOverhang {
    /// Over kana, over the marks of Chinese and Japanese, and over white space.
    #[default]
    Auto,
    /// Over white space alone.
    Spaces,
    /// Over nothing.
    None,
}

impl RubyOverhang {
    fn over(self, character: char) -> bool {
        let space = unicode::is_white_space(character) && !unicode::is_hard_line_break(character);
        match self {
            Self::Auto => space || unicode::is_kana(character) || (unicode::is_ideographic(character) && unicode::is_punctuation(character)),
            Self::Spaces => space,
            Self::None => false,
        }
    }
}

impl RubyAlign {
    /// The room before what has `room` to spare and as many places to open as
    /// `gaps`, in type of this `size`, and the room in each.
    fn spread(self, room: f32, gaps: usize, size: f32) -> (f32, f32) {
        let places = gaps as f32;
        match self {
            _ if room < 0.0 => (room / 2.0, 0.0),
            Self::Start => (0.0, 0.0),
            Self::SpaceBetween if gaps > 0 => (0.0, room / places),
            Self::SpaceAround if gaps > 0 => {
                let gap = room / (places + 1.0);
                if gap / 2.0 > size { (size, (room - 2.0 * size) / places) } else { (gap / 2.0, gap) }
            }
            Self::Center | Self::SpaceBetween | Self::SpaceAround => (room / 2.0, 0.0),
        }
    }
}

/// Whether room opens between two characters that stand side by side.
fn opens(left: Option<char>, right: Option<char>) -> bool {
    TextJustify::Auto.opens_between(left, right)
}

/// A pair as shaping reads it.
#[derive(Clone, Debug)]
pub(crate) struct Reading {
    /// Its place among the paragraph's.
    index: usize,
    range: Range<usize>,
    /// The annotation, set by itself.
    annotation: Paragraph,
    /// How its base stands under it, and how it stands over its base.
    base_align: RubyAlign,
    align: RubyAlign,
    overhang: RubyOverhang,
    /// The size of the type of the base.
    size: f32,
}

impl Reading {
    /// What it weighs in the store, its annotation being a text set as any
    /// other.
    pub(crate) fn weight(&self) -> usize {
        self.annotation.text.len() + SHARE
    }

    /// All of it as a value that hashes and compares exactly.
    pub(crate) fn exact(&self) -> impl Hash + Eq + '_ {
        (
            (self.index, self.range.start, self.range.end, self.annotation.text.as_str(), self.size.to_bits()),
            (self.base_align, self.align, self.overhang, self.annotation.writing_mode.is_vertical()),
            (exact_style(&self.annotation.style), exact_look(&self.annotation.style)),
        )
    }
}

/// What of a text one ruby stands on, once the text is shaped.
#[derive(Clone, Debug)]
pub(crate) struct Base {
    /// Its place among the paragraph's.
    pub index: usize,
    pub range: Range<usize>,
    /// The bytes of the glyph or the box at its left end and at its right, or in a
    /// column at its top and at its foot, and how far its room starts and ends
    /// from where the room of each starts.
    pub left: (usize, f32),
    right: (usize, f32),
    /// Whether it reads from the right.
    right_to_left: bool,
    /// How far the farthest of the squares of its characters and of its boxes
    /// reaches above the baseline and below it, or to the right of the middle of a column whose
    /// characters stand in it and to the left.
    reach: (f32, f32),
    /// How far into its room what is at the left end stands, where that is not
    /// a box.
    pub lead: f32,
    /// The annotation and what it is set as.
    annotation: Arc<(Paragraph, Layout)>,
    align: RubyAlign,
}

impl Base {
    /// This base with its bytes said of another text.
    pub(crate) fn said_of(mut self, own: impl Fn(usize) -> usize) -> Self {
        self.range = own(self.range.start)..own(self.range.end);
        self.left.0 = own(self.left.0);
        self.right.0 = own(self.right.0);
        self
    }
}

/// One character of the shaped text, with its marks.
#[derive(Clone, Debug)]
struct Unit {
    bytes: Range<usize>,
    character: Option<char>,
    /// Its place among the boxes, where it is one.
    object: Option<usize>,
    advance: f32,
    right_to_left: bool,
    /// How many before it are drawn with it, in one glyph that is the first's.
    joined: usize,
    /// The room it is given at its left and at its right.
    left: f32,
    right: f32,
    /// How much of it an annotation of what is before it stands over, and one
    /// of what is after it.
    covered: (f32, f32),
}

/// What draws a character: a glyph of its own, or one that it has with those
/// beside it.
struct Drawn {
    /// Of all it draws.
    bytes: Range<usize>,
    /// The room given at its left and at its right.
    left: f32,
    right: f32,
    /// How much of it is left of the character.
    before: f32,
}

impl Drawn {
    /// What draws the one of `units` at `index`.
    fn of(units: &[Unit], index: usize) -> Self {
        let first = index - units[index].joined;
        let end = first + 1 + units[first + 1..].iter().take_while(|unit| unit.joined > 0).count();
        let (all, unit) = (&units[first..end], &units[index]);
        let before = if unit.right_to_left { &units[index + 1..end] } else { &units[first..index] };
        Self {
            bytes: all[0].bytes.start..all[all.len() - 1].bytes.end,
            left: all.iter().map(|unit| unit.left).sum(),
            right: all.iter().map(|unit| unit.right).sum(),
            before: before.iter().map(|unit| unit.advance).sum(),
        }
    }
}

/// What is reported of a ruby whose bytes are not those of whole characters.
pub(crate) const SPLITS_A_CHARACTER: &str = "a ruby whose base starts or ends inside a character is not set";

impl Paragraph {
    /// The rubies of this text that are set, by their places and the bytes of
    /// their bases, one within another before it.
    fn pairs(&self) -> Vec<(usize, Range<usize>)> {
        let mut pairs: Vec<(usize, Range<usize>)> = Vec::with_capacity(self.ruby.len());
        for (index, ruby) in self.ruby.iter().enumerate() {
            let Some(range) = self.covered(&ruby.range) else {
                sigil_core::report_once("text", SPLITS_A_CHARACTER);
                continue;
            };
            if range.is_empty() || ruby.text.trim().is_empty() {
                continue;
            }
            if self.text[range.clone()].chars().any(unicode::is_hard_line_break) {
                sigil_core::report_once("text", "a ruby whose base holds a line break is not set");
                continue;
            }
            pairs.push((index, range));
        }
        pairs.sort_by_key(|(_, range)| range.len());
        pairs
    }

    /// The bytes no line ends within, each up to the last character of a base.
    pub(crate) fn unbroken_bases(&self) -> Vec<Range<usize>> {
        let pairs = self.pairs().into_iter();
        pairs.filter_map(|(_, range)| {
            let last = unicode::grapheme_boundaries(&self.text[range.clone()]).filter(|at| *at < range.len()).last()?;
            (last > 0).then(|| range.start..range.start + last)
        })
        .collect()
    }

    /// Whether the text may be cut at a byte, which is nowhere within a base.
    pub(crate) fn parts_no_base(&self, at: usize) -> bool {
        !self.ruby.iter().any(|ruby| ruby.range.start < at && at < ruby.range.end)
    }

    /// This paragraph's rubies with their bases where `own` has the bytes one
    /// starts and ends at, in a text that is another. Each keeps its place.
    pub(crate) fn ruby_at(&self, own: impl Fn(&Range<usize>) -> Range<usize>) -> Vec<Ruby> {
        self.ruby.iter().map(|ruby| Ruby { range: own(&ruby.range), ..ruby.clone() }).collect()
    }

    /// What shaping reads of the rubies.
    pub(crate) fn readings(&self) -> Vec<Reading> {
        let read = |(index, range): (usize, Range<usize>)| {
            let (base, _) = self.style_of(&range, self.spans.len());
            let ruby = &self.ruby[index];
            let mut style = base.clone();
            style.size = base.size * Ruby::SIZE;
            style.text_decoration_line = TextDecorationLine::NONE;
            style.text_combine_upright = TextCombineUpright::None;
            let mut style = style.with(&ruby.style);
            style.white_space_collapse = WhiteSpaceCollapse::Collapse;
            style.text_emphasis_style = TextEmphasisStyle::None;
            Reading {
                index,
                range,
                base_align: base.ruby_align,
                align: style.ruby_align,
                overhang: style.ruby_overhang,
                size: base.size,
                annotation: Paragraph {
                    writing_mode: self.writing_mode,
                    direction: self.direction,
                    align: Align::Left,
                    ..Paragraph::new(ruby.text.trim(), style)
                },
            }
        };
        self.pairs().into_iter().map(read).collect()
    }

    /// Sets the annotations of `readings` and gives each base in `set`, this
    /// text shaped, the room it needs under its own.
    pub(crate) fn stand_on(
        &self,
        readings: &[Reading],
        set: &mut parley::Layout<Ink>,
        adjustments: &mut Adjustments,
        fonts: &mut Fonts,
    ) {
        // 1. Every character of the text as it stands with none of them broken
        //    off, and how far the faces of each reach.
        let (mut units, reaches) = self.units(set, adjustments, fonts);
        let within = |units: &[Unit], range: &Range<usize>| {
            units.partition_point(|unit| unit.bytes.end <= range.start)..units.partition_point(|unit| unit.bytes.start < range.end)
        };
        let annotated = |byte: usize| readings.iter().any(|reading| reading.range.contains(&byte));
        let mut bases = Vec::with_capacity(readings.len());
        // What each base was given when it was its turn, which one round it
        // may have been given more besides.
        let mut given = Vec::with_capacity(readings.len());
        // What stands over what is beside it: the byte it is counted with, what
        // is at the left of the two, and how far.
        let mut overlaps: Vec<(usize, usize, f32)> = Vec::new();
        for reading in readings {
            let annotation = reading.annotation.layout(fonts);
            let own = within(&units, &reading.range);
            let (Some(first), Some(last)) = (units.get(own.start), own.end.checked_sub(1)) else {
                continue;
            };
            if own.is_empty() {
                continue;
            }
            let right_to_left = first.right_to_left;
            let long = if annotation.vertical { annotation.height } else { annotation.width };
            let kerned = adjustments.given_within(&reading.range);
            let base = units[own.clone()].iter().map(|unit| unit.left + unit.advance + unit.right).sum::<f32>() + kerned;
            let (start, end) = (own.start, last);
            let (leftmost, rightmost) = if right_to_left { (end, start) } else { (start, end) };
            // 2. A base narrower than its annotation is opened to its width.
            let room = long - base;
            let mut blank = (0.0, 0.0);
            if room > 0.0 {
                let opens_after = |index: usize| opens(units[index].character, units[index + 1].character);
                let places: Vec<usize> = (start..end).filter(|index| opens_after(*index)).collect();
                let (lead, gap) = reading.base_align.spread(room, places.len(), reading.size);
                for place in &places {
                    // The room between two is with the one at the left.
                    units[if right_to_left { place + 1 } else { *place }].right += gap;
                }
                let tail = room - lead - gap * places.len() as f32;
                blank = (lead, tail);
                let (left, right) = if right_to_left { (tail, lead) } else { (lead, tail) };
                units[leftmost].left += left;
                units[rightmost].right += right;
            }
            // 3. What is blank at either end of it may stand over what is
            //    beside the base.
            let half = reading.annotation.style.size / 2.0;
            let first_byte = units[start].bytes.start;
            let mut overlap = |units: &mut [Unit], beside: usize, between: usize, left: usize, blank: f32| {
                let unit = &mut units[beside];
                let over = unit.character.is_some_and(|character| reading.overhang.over(character));
                let (own, other) = if beside < start { (unit.covered.1, unit.covered.0) } else { unit.covered };
                let by = blank.min(half).min(unit.advance - other);
                if over && !annotated(unit.bytes.start) && by > 0.0 {
                    *(if beside < start { &mut unit.covered.1 } else { &mut unit.covered.0 }) = own.max(by);
                    overlaps.push((between, left, by));
                }
            };
            if let Some(before) = start.checked_sub(1) {
                overlap(&mut units, before, first_byte, if right_to_left { start } else { before }, blank.0);
            }
            let after = (end + 1 < units.len()).then_some(end + 1);
            // White space hangs where nothing comes after it on the line.
            let text = |index: &usize| units[*index].character.is_none_or(|character| !unicode::is_white_space(character));
            let next = after.and_then(|after| (after..units.len()).find(text)).map(|index| units[index].bytes.start);
            let broken = |from: usize, to: usize| self.text[from..to].chars().any(unicode::is_hard_line_break);
            let next = next.filter(|next| !broken(units[end].bytes.end, *next));
            if let (Some(after), Some(next)) = (after, next) {
                overlap(&mut units, after, next, if right_to_left { after } else { end }, blank.1);
            }

            // 4. Where its room starts and ends.
            let reach = reaches[own.clone()].iter().copied().reduce(|one, other| (one.0.max(other.0), one.1.max(other.1)));
            given.push((leftmost, units[leftmost].left, rightmost, units[rightmost].right));
            bases.push(Base {
                index: reading.index,
                range: reading.range.clone(),
                left: (units[leftmost].bytes.start, 0.0),
                right: (units[rightmost].bytes.start, 0.0),
                right_to_left,
                reach: reach.unwrap_or_default(),
                lead: 0.0,
                annotation: Arc::new((reading.annotation.clone(), annotation)),
                align: reading.align,
            });
        }
        for (base, (leftmost, left, rightmost, right)) in bases.iter_mut().zip(given) {
            let (first, last) = (Drawn::of(&units, leftmost), Drawn::of(&units, rightmost));
            // A box starts after the room at its left, and a character's own
            // room takes that in.
            let start = |glyph: &Drawn, unit: &Unit| if unit.object.is_some() { 0.0 } else { glyph.left };
            base.lead = start(&first, &units[leftmost]);
            base.left = (first.bytes.start, base.lead + first.before - left);
            base.right = (last.bytes.start, start(&last, &units[rightmost]) + last.before + units[rightmost].advance + right);
        }
        // 5. Two pairs that end at one place stand over what is beside it by the
        //    farther of the two.
        overlaps.sort_by(|one, other| (one.0, one.1).cmp(&(other.0, other.1)).then(other.2.total_cmp(&one.2)));
        overlaps.dedup_by_key(|(between, left, _)| (*between, *left));
        let opening = |index: usize, glyph: Drawn, between: Option<usize>| Opening {
            at: glyph.bytes,
            object: units[index].object,
            left: glyph.left,
            right: glyph.right,
            between,
        };
        let firsts = (0..units.len()).filter(|index| units[*index].joined == 0).map(|index| (index, Drawn::of(&units, index)));
        let openings = firsts.filter(|(_, glyph)| glyph.left != 0.0 || glyph.right != 0.0);
        let openings = openings.map(|(index, glyph)| opening(index, glyph, None));
        let overlaps = overlaps.iter().map(|(between, left, by)| {
            opening(*left, Drawn { left: 0.0, right: -by, ..Drawn::of(&units, *left) }, Some(*between))
        });
        adjustments.stand_on(bases, openings.chain(overlaps).collect());
    }

    /// Every character of `set`, this text shaped, and how far the square of
    /// each reaches, by what [`Base::reach`] says it from, wherever it is
    /// raised. A box reaches as far as it does, or as the type it is among.
    fn units(&self, set: &mut parley::Layout<Ink>, adjustments: &Adjustments, fonts: &mut Fonts) -> (Vec<Unit>, Vec<(f32, f32)>) {
        let raises = self.raises(&mut fonts.context, &mut fonts.scratch);
        let boxes = self.raised_boxes(&raises, &mut fonts.context, &mut fonts.scratch);
        let raised = |byte: usize, fonts: &mut Fonts| {
            let raise = raises.within(&(byte..byte + 1)).next();
            raise.map_or(0.0, |raise| self.above_the_baseline(raise, &mut fonts.context, &mut fonts.scratch))
        };
        set.break_all_lines(None);
        let mut clusters = Vec::new();
        let mut widened: Vec<(usize, f32)> = Vec::new();
        for line in set.lines() {
            for run in line.runs() {
                let face = run.font_metrics();
                let size = run.font_size();
                let reach = if self.stands() { (size / 2.0, size / 2.0) } else { square(face.ascent, face.descent, size) };
                clusters.extend(run.clusters().map(|cluster| (cluster.text_range(), cluster.advance(), cluster.is_rtl(), cluster.is_ligature_continuation(), reach)));
            }
            if adjustments.is_scaled() {
                widened.extend(Widened::of(&line, &self.text).clusters());
            }
        }
        clusters.sort_by_key(|(bytes, ..)| bytes.start);
        let objects: Vec<usize> = self.text.match_indices(OBJECT).map(|(at, _)| at).collect();
        // The clusters of a character with its marks are one.
        let edges: Vec<usize> = unicode::grapheme_boundaries(&self.text).collect();
        let mut units: Vec<Unit> = Vec::with_capacity(clusters.len());
        let mut reaches: Vec<(f32, f32)> = Vec::with_capacity(clusters.len());
        for (bytes, advance, right_to_left, continues, reach) in clusters {
            let by = widened.binary_search_by_key(&bytes.start, |(at, _)| *at).map_or(0.0, |found| widened[found].1);
            let advance = advance + by;
            if let Some(last) = units.last_mut()
                && (edges.binary_search(&bytes.start).is_err() || advance == 0.0 && !self.shows(&bytes))
            {
                last.bytes.end = bytes.end;
                last.advance += advance;
                continue;
            }
            let object = objects.binary_search(&bytes.start).ok();
            let by = raised(bytes.start, fonts);
            let square = if object.is_some() { self.square_at(&bytes, fonts) } else { reach };
            let mut reach = (square.0 + by, square.1 - by);
            if let Some(object) = object.and_then(|object| boxes.get(object)) {
                let own = self.box_reach((object, bytes.start), by, &mut fonts.context, &mut fonts.scratch);
                reach = (reach.0.max(own.0), reach.1.max(own.1));
            }
            reaches.push(reach);
            let character = self.text[bytes.clone()].chars().next().filter(|_| object.is_none());
            let joined = units.last().filter(|_| continues).map_or(0, |last| last.joined + 1);
            units.push(Unit { bytes, character, object, advance, right_to_left, joined, left: 0.0, right: 0.0, covered: (0.0, 0.0) });
        }
        // Letters drawn as one have equal shares of it, however wide it is made.
        for joined in units.chunk_by_mut(|_, next| next.joined > 0).filter(|joined| joined.len() > 1) {
            let share = joined.iter().map(|unit| unit.advance).sum::<f32>() / joined.len() as f32;
            joined.iter_mut().for_each(|unit| unit.advance = share);
        }
        (units, reaches)
    }

    /// Whether anything of the bytes shows, or parts a line.
    fn shows(&self, bytes: &Range<usize>) -> bool {
        self.text[bytes.clone()].chars().any(|character| !unicode::is_ignorable(character))
    }

    /// Where the annotation of `base` stands, with those `inside` it set
    /// already.
    pub(super) fn beside(&self, base: &Base, inside: &[Beside]) -> Beside {
        let (style, _) = self.style_of(&base.range, self.spans.len());
        let (above, below) = base.reach;
        let inside: Vec<&Beside> = inside.iter().filter(|other| other.is_beside(&base.range)).collect();
        let level = inside.iter().map(|other| other.level + 1).max().unwrap_or(0);
        let own = &self.ruby[base.index].style;
        let over = match own.ruby_position.unwrap_or(style.ruby_position) {
            RubyPosition::Alternate => level % 2 == 0,
            RubyPosition::Over => true,
            RubyPosition::Under => false,
        };
        let edge = if over { above } else { below };
        let near = inside.iter().filter(|other| other.over == over).map(|other| other.near + other.thick).fold(edge, f32::max);
        let thick = Self::thickness(&base.annotation.0.style, own.line_height.is_some());
        Beside { range: base.range.clone(), level, over, above, below, near, thick }
    }

    /// The annotation of `base` in its place in `layout`, whose glyphs start
    /// where `starts` says, or `None` where its base is not set.
    pub(super) fn reading_beside(
        &self,
        base: &Base,
        beside: &Beside,
        layout: &Layout,
        starts: &[Start],
        fonts: &mut Fonts,
    ) -> Option<Annotation> {
        let at = |byte: usize| starts.binary_search_by_key(&byte, |start| start.byte).ok().map(|found| starts[found]);
        let (left, right) = (at(base.left.0)?, at(base.right.0)?);
        if left.line != right.line {
            return None;
        }
        let line = &layout.lines[left.line];
        let (from, to) = (left.at + base.left.1, right.at + base.right.1);
        // 1. Its own line, opened in the room its base has.
        let (annotation, whole) = (&base.annotation.0, &base.annotation.1);
        let mut set = whole.clone();
        let own = whole.lines.first()?;
        let long = if set.vertical { own.bottom - own.top } else { own.width };
        let long = set.opened_to(to - from - long, long, base.align, base.right_to_left, annotation);
        annotation.decorate(&mut set, fonts);
        // 2. That line on the square of the type it is beside.
        let own_color = self.ruby[base.index].style.color.is_some();
        let colored_by = self.style_of(&base.range, self.spans.len()).1.filter(|_| !own_color);
        let from = from + long.0 - if set.vertical { own.top } else { own.left };
        self.stand_beside(&mut set, (annotation, own), beside, line, from);
        let (mut runs, mut decorations) = (set.runs, set.decorations);
        for run in &mut runs {
            run.line = left.line;
            run.text.fill(base.range.start);
            run.colored_by = colored_by;
        }
        for decoration in &mut decorations {
            decoration.line = left.line;
            decoration.colored_by = colored_by;
        }
        let start = from + if layout.vertical { own.top } else { own.left };
        let rect = self.room_beside(beside, line, start..start + long.1);
        Some(Annotation { line: left.line, text: base.range.clone(), rect, runs, decorations, own_color })
    }
}

impl Layout {
    /// Opens the one line of this layout, `long` long, into `room` more, and
    /// says how far from the start of all of it the line then starts and how
    /// long it is.
    fn opened_to(&mut self, room: f32, long: f32, align: RubyAlign, right_to_left: bool, own: &Paragraph) -> (f32, f32) {
        // 1. Its characters as they stand, and how many places open before
        //    each.
        let mut units: Vec<(f32, usize)> = self
            .runs
            .iter()
            .flat_map(|run| run.starts().iter().zip(&run.advances).zip(&run.text).map(|((start, advance), byte)| (*start, *advance, *byte)).collect::<Vec<_>>())
            .filter(|(_, advance, _)| *advance > 0.0)
            .map(|(start, _, byte)| (start, byte))
            .collect();
        units.sort_by(|one, other| one.0.total_cmp(&other.0));
        units.dedup_by_key(|(_, byte)| *byte);
        let character = |byte: usize| own.text[byte..].chars().next();
        let mut opened = Vec::with_capacity(units.len());
        let mut gaps = 0;
        for (index, (_, byte)) in units.iter().enumerate() {
            gaps += usize::from(index > 0 && opens(character(units[index - 1].1), character(*byte)));
            opened.push(gaps);
        }
        let (lead, gap) = align.spread(room, gaps, own.style.size);
        let opened_all = gap * gaps as f32;
        let lead = if right_to_left { room - lead - opened_all } else { lead };
        // 2. Every glyph past them.
        if gap > 0.0 {
            for run in &mut self.runs {
                let mut starts = run.starts().into_owned();
                for index in 0..starts.len() {
                    let place = units.partition_point(|(start, _)| *start <= starts[index] + 0.001).saturating_sub(1);
                    let by = gap * opened[place] as f32;
                    let closes = run.text.get(index + 1) != Some(&run.text[index]);
                    if closes && opened.get(place + 1).is_some_and(|next| *next > opened[place]) {
                        run.advances[index] += gap;
                    }
                    starts[index] += by;
                    let glyph = &mut run.glyphs.glyphs[index];
                    *(if self.vertical { &mut glyph.y } else { &mut glyph.x }) += by;
                }
                run.starts = Some(starts);
            }
        }
        (lead, long + opened_all)
    }
}

#[cfg(test)]
mod tests;
