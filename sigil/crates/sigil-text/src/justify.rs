//! Text justified by the room between its characters, which reaches both
//! edges with no space in the line at all.
//!
//! Parley justifies a line by the spaces between its words alone. Here the
//! lines are set to one side, and those a justified text fills are opened
//! afterwards, evenly between those of its clusters and boxes that may part.

use std::collections::HashMap;
use std::ops::Range;

use parley::BreakReason;

use crate::bounds::{Gives, is_letter};
use crate::narrowing::drawn_at;
use crate::paragraph::Ink;
use crate::{Align, JustificationLimits, Layout, OBJECT, Paragraph, Run, unicode};

/// Where a justified line is opened to reach both edges. The names are
/// those of the CSS `text-justify` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextJustify {
    /// Between words, and on either side of a character that Chinese and
    /// Japanese are written in, as neither has spaces between its words.
    #[default]
    Auto,
    /// Nowhere: the line starts where it would were it not justified.
    None,
    InterWord,
    /// Between one character and the next, a space being one of them, but
    /// for two of a script whose letters join, such as Arabic.
    InterCharacter,
}

impl TextJustify {
    /// Whether room opens between two things that stand side by side on a
    /// line, each the first character of a cluster, or none for a box.
    pub(crate) fn opens_between(self, left: Option<char>, right: Option<char>) -> bool {
        match self {
            Self::None => false,
            Self::InterWord => left.is_some_and(is_separator),
            Self::Auto => {
                left.is_some_and(is_separator) || [left, right].into_iter().flatten().any(unicode::is_ideographic)
            }
            // Room between two letters that join would part them, and between
            // some letters of a word and not others would say they are two.
            Self::InterCharacter => ![left, right].iter().all(|beside| beside.is_some_and(unicode::is_cursive)),
        }
    }
}

/// Whether a character is a space that parts words, which is what widens
/// where a line is opened between them.
pub(crate) fn is_separator(character: char) -> bool {
    matches!(character, ' ' | '\u{a0}')
}

/// One thing on a line that room opens beside.
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
enum Place {
    Cluster(usize),
    Box(usize),
}

/// It with where it stands and what of it gives.
#[derive(Clone, Copy)]
struct Unit {
    at: f32,
    place: Place,
    /// The first character of a cluster.
    character: Option<char>,
    advance: f32,
    /// The size of its type.
    size: f32,
    /// Whether its letters stand in a column, whose width is across it.
    upright: bool,
}

impl Unit {
    fn is_space(&self) -> bool {
        self.character.is_some_and(is_separator)
    }

    fn is_letter(&self) -> bool {
        self.character.is_some_and(is_letter)
    }

    /// Whether it is as much wider as the letters of its line are.
    fn widens(&self) -> bool {
        !self.upright && self.character.is_some_and(|character| !unicode::is_white_space(character) && character != OBJECT)
    }
}

impl Paragraph {
    /// Whether the lines this text justifies are opened here, where Parley
    /// has nothing to open them between or would open them at the wrong places.
    pub(crate) fn opens_characters(&self) -> bool {
        self.bounds().is_some() || (self.align == Align::Justify || self.text_align_last == Some(Align::Justify))
            && match self.text_justify {
                TextJustify::Auto | TextJustify::InterWord if self.keeps_stops() => true,
                TextJustify::Auto => self.text.chars().any(unicode::is_ideographic),
                TextJustify::InterCharacter => true,
                TextJustify::None | TextJustify::InterWord => false,
            }
    }

    /// Whether what stands at a tab's stop is to stay there.
    pub(crate) fn keeps_stops(&self) -> bool {
        !self.tab_stops.is_empty() && self.text.contains('\t')
    }

    /// Opens the lines this text justifies between their characters. `set`
    /// is the text `layout` was read from, whose lines were each `given` that
    /// much width since.
    pub(crate) fn open_characters(&self, set: &parley::Layout<Ink>, given: &[f32], layout: &mut Layout) {
        for (index, line) in set.lines().enumerate().filter(|(_, line)| self.justifies(line)) {
            let metrics = line.metrics();
            let room = metrics.inline_max_coord - metrics.inline_min_coord - metrics.indent + given.get(index).unwrap_or(&0.0)
                - layout.lines[index].width;
            let bounds = self.bounds();
            if room.is_finite() && (room > 0.0 || room < 0.0 && bounds.is_some()) {
                let character = |byte: usize| self.text.get(byte..).and_then(|rest| rest.chars().next());
                layout.open_line(index, room, (set.is_rtl(), self.keeps_stops()), (self.text_justify, bounds), character);
            }
        }
    }

    /// Makes the lines that were justified between their words as wide as
    /// they were opened to: Parley's advance of a line is without that. Each
    /// was `given` that much width since, or none of them any.
    pub(crate) fn widen_opened(&self, set: &parley::Layout<Ink>, given: &[f32], layout: &mut Layout) {
        for (index, line) in set.lines().enumerate().filter(|(_, line)| self.justifies(line)) {
            let metrics = line.metrics();
            let width = metrics.inline_max_coord - metrics.inline_min_coord - metrics.indent + given.get(index).unwrap_or(&0.0);
            let own = &mut layout.lines[index];
            if width.is_finite() && width > own.width && opens_between_words(&self.text[line.text_range()], &line) {
                own.width = width;
                layout.width = layout.width.max(own.left + width);
            }
        }
    }

    /// Whether a line is one this text has reach both edges.
    fn justifies(&self, line: &parley::Line<'_, Ink>) -> bool {
        if ends_a_paragraph(line) { self.text_align_last == Some(Align::Justify) } else { self.align == Align::Justify }
    }
}

fn ends_a_paragraph(line: &parley::Line<'_, Ink>) -> bool {
    matches!(line.break_reason(), BreakReason::None | BreakReason::Explicit)
}

/// Whether a line that holds `text` has a space to open: one that neither
/// hangs past the line's end nor is the last thing on it.
fn opens_between_words(text: &str, line: &parley::Line<'_, Ink>) -> bool {
    // White space at the end of a paragraph hangs only where it does not fit.
    let set = if ends_a_paragraph(line) {
        text.trim_end_matches(['\n', '\r', '\u{2028}', '\u{2029}'])
    } else {
        text.trim_end()
    };
    let mut before_the_last = set.chars();
    before_the_last.next_back();
    before_the_last.any(is_separator)
}

/// How `room` is shared out between the `units` of a line, of which those
/// `within` may be parted from the one before: the room after each, and how much
/// wider every letter is as a ratio of its width. None where they cannot take it.
fn shared(units: &[Unit], room: f32, within: Range<usize>, (justify, bounds): (TextJustify, Option<JustificationLimits>)) -> Option<(Vec<f32>, f32)> {
    let mut after = vec![0.0; units.len()];
    let mut left = room;
    let mut wider = 0.0;
    // 1. Within its bounds, the spaces first, then the letters.
    if let Some(bounds) = bounds {
        let open = within.start.saturating_sub(1)..within.end.min(units.len());
        let parted = |index: &usize| within.contains(&(index + 1)) && units[*index].is_letter() && units[index + 1].is_letter();
        let mut gives = Gives::default();
        for index in open.clone() {
            gives.spaces += if units[index].is_space() { units[index].advance } else { 0.0 };
            gives.letters += if parted(&index) { units[index].size } else { 0.0 };
            gives.glyphs += if units[index].widens() { units[index].advance } else { 0.0 };
        }
        let spent = gives.spend(room, bounds);
        for index in open {
            after[index] += if units[index].is_space() { units[index].advance * spent.spaces } else { 0.0 };
            after[index] += if parted(&index) { units[index].size * spent.letters } else { 0.0 };
        }
        (left, wider) = (spent.left, spent.glyphs);
        if left < -0.01 {
            return None;
        }
    }
    // 2. The rest evenly, wherever the line opens.
    if left > if bounds.is_some() { 0.01 } else { 0.0 } {
        let opens = |index: &usize| justify.opens_between(units[index - 1].character, units[*index].character);
        let gaps: Vec<usize> = within.filter(opens).collect();
        let gap = left / gaps.len() as f32;
        gaps.first()?;
        for index in gaps {
            after[index - 1] += gap;
        }
    }
    Some((after, wider))
}

impl Layout {
    /// Shares `room` out between the characters and boxes of a line, wherever
    /// `justify` opens it between two of them and its bounds have it, which in
    /// a line of one is nowhere, or takes as much where it is less than zero.
    /// A line set to the right grows leftward, and one that keeps its stops opens
    /// past the last of its tabs alone. `character` is the one at a byte of the
    /// text.
    fn open_line(
        &mut self,
        line: usize,
        room: f32,
        (from_the_right, keeps_stops): (bool, bool),
        justify: (TextJustify, Option<JustificationLimits>),
        character: impl Fn(usize) -> Option<char>,
    ) {
        self.numbered();
        let Some(numbered) = self.units.asked() else {
            return;
        };
        // The clusters of the line's glyphs, one run after another.
        let glyphs = |runs: &[Run]| runs.iter().map(|run| run.text.len()).sum::<usize>();
        let first = self.runs.partition_point(|run| run.line < line);
        let clusters = &numbered.clusters[glyphs(&self.runs[..first])..];
        let mut from = 0;
        let (left, right) = (self.lines[line].left, self.lines[line].left + self.lines[line].width);
        let mut units: Vec<Unit> = Vec::new();
        for run in self.runs[first..].iter().take_while(|run| run.line == line) {
            let clusters = &clusters[from..from + run.text.len()];
            from += run.text.len();
            for (((start, advance), cluster), byte) in run.starts().iter().zip(&run.advances).zip(clusters).zip(&run.text) {
                // White space past the end of the line is not among them,
                // and neither is what takes no room.
                if *advance > 0.0 && *start >= left - 0.01 && *start < right - 0.01 {
                    units.push(Unit {
                        at: *start,
                        place: Place::Cluster(*cluster),
                        character: character(*byte),
                        advance: *advance,
                        size: run.glyphs.size,
                        upright: run.upright.is_some(),
                    });
                }
            }
        }
        let boxes = self.boxes.iter().filter(|placed| placed.line == line);
        units.extend(boxes.map(|placed| Unit {
            at: placed.x,
            place: Place::Box(placed.index),
            character: None,
            advance: placed.width,
            size: 0.0,
            upright: false,
        }));
        units.sort_by(|before, after| before.at.total_cmp(&after.at));
        units.dedup_by(|next, unit| {
            let same = next.place == unit.place;
            unit.advance += if same { next.advance } else { 0.0 };
            same
        });
        let is_tab = |unit: &Unit| keeps_stops && unit.character == Some('\t');
        let past_the_tabs = if from_the_right {
            1..units.iter().position(is_tab).unwrap_or(units.len())
        } else {
            units.iter().rposition(is_tab).map_or(1, |tab| tab + 2)..units.len()
        };
        let past_the_tabs = past_the_tabs.start..past_the_tabs.end.max(past_the_tabs.start);
        let Some((after, wider)) = shared(&units, room, past_the_tabs.clone(), justify) else {
            return;
        };
        let widens = |place: usize| place + 1 >= past_the_tabs.start && place < past_the_tabs.end && units[place].widens();
        // How far each moves: by all that is given to those before it.
        let mut moves = Vec::with_capacity(units.len());
        let mut moved = if from_the_right { -room } else { 0.0 };
        let start = moved;
        for (place, unit) in units.iter().enumerate() {
            moves.push(moved);
            moved += after[place] + if widens(place) { unit.advance * wider } else { 0.0 };
        }
        let places: HashMap<Place, usize> = units.iter().enumerate().map(|(place, unit)| (unit.place, place)).collect();
        // What stands at `x` and is no unit itself moves as the unit it is in
        // does, or past all of the one it is after.
        let with = |x: f32| {
            let place = units.partition_point(|unit| unit.at <= x + 0.001).saturating_sub(1);
            units.get(place).map_or(start, |unit| {
                let past = widens(place) && x > unit.at + unit.advance - 0.01;
                moves[place] + if past { unit.advance * wider } else { 0.0 }
            })
        };
        from = 0;
        for run in self.runs[first..].iter_mut().take_while(|run| run.line == line) {
            let clusters = &clusters[from..from + run.text.len()];
            from += run.text.len();
            let mut starts = run.starts().into_owned();
            for index in 0..starts.len() {
                // A mark goes with its letter, whichever side of the letter
                // its face has it start from.
                let own = places.get(&Place::Cluster(clusters[index])).copied();
                let by = own.map_or_else(|| with(starts[index]), |own| moves[own]);
                let (at, wider) = own.filter(|own| widens(*own)).map_or((0.0, 0.0), |own| (units[own].at, wider));
                // As letter spacing does, the room counts with the last
                // glyph that advances of the character it follows.
                let closes = (index + 1..starts.len())
                    .take_while(|next| clusters[*next] == clusters[index])
                    .all(|next| run.advances[next] <= 0.0);
                run.advances[index] *= 1.0 + wider;
                if closes && run.advances[index] > 0.0 {
                    run.advances[index] += own.map_or(0.0, |own| after[own]);
                }
                let glyph = &mut run.glyphs.glyphs[index].x;
                *glyph += by + (*glyph - at) * wider;
                starts[index] += by + (starts[index] - at) * wider;
            }
            run.starts = Some(starts);
            if wider != 0.0 && run.upright.is_none() {
                run.glyphs.glyph_transform = drawn_at(1.0 + wider, run.glyphs.glyph_transform.take());
            }
        }
        for placed in self.boxes.iter_mut().filter(|placed| placed.line == line) {
            placed.x += with(placed.x);
        }
        let line = &mut self.lines[line];
        line.left += start;
        line.width += room;
        self.width = self.width.max(line.left + line.width);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{InlineBox, LineHeight, Style, WritingMode};

    /// Letters are six wide and a space three.
    fn paragraph(text: &str, width: f32) -> Paragraph {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        Paragraph {
            width: Some(width),
            align: Align::Justify,
            text_justify: TextJustify::InterCharacter,
            ..Paragraph::new(text, style)
        }
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut crate::testing::fonts())
    }

    fn places(layout: &Layout) -> Vec<f32> {
        layout.glyphs().iter().map(|glyph| (glyph.x * 10.0).round() / 10.0).collect()
    }

    #[test]
    fn a_line_opens_between_its_characters_and_the_last_does_not() {
        // The first line is fifteen wide in nineteen, with two gaps.
        let layout = set(&paragraph("a b ccc", 19.0));
        assert_eq!(places(&layout)[..3], [0.0, 8.0, 13.0]);
        assert_eq!((layout.lines[0].left, layout.lines[0].width), (0.0, 19.0));
        assert_eq!(layout.width, 19.0);
        assert_eq!(places(&layout)[4..], [0.0, 6.0, 12.0]);
        assert_eq!(layout.lines[1].width, 18.0);
    }

    #[test]
    fn chinese_and_japanese_open_between_their_characters_unless_told_otherwise() {
        let own = |text: &str, text_justify| {
            let mut own = Paragraph { text_justify, ..paragraph(text, 46.0) };
            own.style.family = crate::testing::HAN_THEN_SANS.into();
            own.style.text_autospace = crate::TextAutospace::NONE;
            set(&own)
        };
        // Four of ten in forty-six leave two between each and the next.
        let layout = own("中中あ中中あ", TextJustify::Auto);
        assert_eq!(places(&layout), [0.0, 12.0, 24.0, 36.0, 0.0, 10.0]);
        assert_eq!((layout.lines[0].left, layout.lines[0].width, layout.width), (0.0, 46.0, 46.0));
        // A word among them keeps its letters together, and the space beside
        // one opens as it does between words.
        let mixed = own("中aa中あ中", TextJustify::Auto);
        assert_eq!(places(&mixed)[..5], [0.0, 11.3, 17.3, 24.7, 36.0]);
        let spaced = own("aa aa中 中中", TextJustify::Auto);
        assert_eq!(places(&spaced)[..6], [0.0, 6.0, 12.0, 19.5, 25.5, 36.0]);
        // The gaps between words are no others than Parley's.
        assert_eq!(places(&own("aa aa aa bb bb", TextJustify::Auto)), places(&own("aa aa aa bb bb", TextJustify::InterWord)));
        for none in [TextJustify::None, TextJustify::InterWord] {
            assert_eq!(places(&own("中中あ中中あ", none)), [0.0, 10.0, 20.0, 30.0, 0.0, 10.0], "{none:?}");
        }
        // Down a column it is as it is across.
        let column = Paragraph { text_justify: TextJustify::Auto, writing_mode: WritingMode::VerticalRl, ..paragraph("中中中中中", 46.0) };
        assert_eq!(set(&column).lines[0].bottom, 46.0);
    }

    #[test]
    fn a_last_line_of_one_word_reaches_both_edges_where_the_text_says() {
        let own = Paragraph { text_align_last: Some(Align::Justify), ..paragraph("abc", 30.0) };
        assert_eq!(places(&set(&own)), [0.0, 12.0, 24.0]);
        // Between words it has nowhere to open, and starts at the left.
        let words = Paragraph { text_justify: TextJustify::InterWord, ..own.clone() };
        assert_eq!(places(&set(&words)), [0.0, 6.0, 12.0]);
        let two = Paragraph { text: "a b".into(), ..words };
        assert_eq!(places(&set(&two)), [0.0, 6.0, 24.0]);
        assert_eq!(set(&two).lines[0].width, 30.0);
        // Down a column it opens as it does across.
        let column = Paragraph { writing_mode: WritingMode::VerticalRl, ..own };
        assert_eq!(set(&column).lines[0].bottom, 30.0);
    }

    #[test]
    fn a_last_line_is_aligned_apart_from_the_rest() {
        let own = Paragraph {
            align: Align::Start,
            text_align_last: Some(Align::End),
            text_justify: TextJustify::Auto,
            ..paragraph("aaa bb", 20.0)
        };
        let lefts: Vec<f32> = set(&own).lines.iter().map(|line| line.left).collect();
        assert_eq!(lefts, [0.0, 8.0]);
        let none = Paragraph { text_justify: TextJustify::None, ..paragraph("a b ccc", 19.0) };
        assert_eq!(places(&set(&none))[..3], [0.0, 6.0, 9.0]);
    }

    #[test]
    fn letter_spacing_follows_the_last_letter_of_a_line_too() {
        // Two letters of six, each with four after it, are twenty wide.
        for (align, first) in [(Align::Start, 0.0), (Align::Center, 10.0), (Align::End, 20.0)] {
            let mut own = Paragraph { align, text_justify: TextJustify::None, ..paragraph("aa", 40.0) };
            own.style.letter_spacing = 4.0;
            let layout = set(&own);
            assert_eq!(layout.lines[0].width, 20.0, "{align:?}");
            assert_eq!(places(&layout), [first, first + 10.0], "{align:?}");
        }
    }

    #[test]
    fn a_mark_goes_with_its_letter() {
        for family in [crate::testing::SANS, crate::testing::HAN_THEN_SANS] {
            let mut own = Paragraph { text_align_last: Some(Align::Justify), ..paragraph("x\u{301}yx\u{301}y", 80.0) };
            own.style.family = family.into();
            let rest = set(&Paragraph { text_justify: TextJustify::None, ..own.clone() });
            // How far each glyph is from the first of its letter.
            let offsets = |layout: &Layout| -> Vec<f32> {
                let glyphs = layout.glyphs();
                let first = |cluster| glyphs.iter().find(|glyph| glyph.cluster == cluster).map_or(0.0, |glyph| glyph.x);
                glyphs.iter().map(|glyph| glyph.x - first(glyph.cluster)).collect()
            };
            let layout = set(&own);
            for (opened, at_rest) in offsets(&layout).iter().zip(offsets(&rest)) {
                assert!((opened - at_rest).abs() < 0.01, "{family}: {opened} and {at_rest}");
            }
            assert_eq!(layout.lines[0].width, 80.0);
        }
    }

    #[test]
    fn letters_that_join_are_not_parted() {
        // Two words of Arabic letters, some of which join the next and some
        // not, and then a word of Latin ones.
        let text = "\u{645}\u{631}\u{62d}\u{628}\u{627} \u{628}\u{643}\u{645} abc";
        let own = Paragraph { text_align_last: Some(Align::Justify), ..paragraph(text, 200.0) };
        let rest = set(&Paragraph { text_justify: TextJustify::None, ..own.clone() });
        let layout = set(&own);
        assert_eq!((layout.lines.len(), layout.lines[0].width), (1, 200.0));
        assert!(rest.lines[0].width < 150.0);
        // How far each glyph is from the one before it of its word.
        let steps = |layout: &Layout, word: usize| -> Vec<f32> {
            let places: Vec<f32> = layout.glyphs().iter().filter(|glyph| glyph.word == word).map(|glyph| glyph.x).collect();
            places.windows(2).map(|pair| pair[1] - pair[0]).collect()
        };
        for word in [0, 1] {
            let (opened, at_rest) = (steps(&layout, word), steps(&rest, word));
            assert!(opened.len() > 2);
            // The space after a word is of the word, and may stand off it.
            let letters = |steps: &[f32]| steps.iter().rev().take(steps.len() - 1).copied().collect::<Vec<_>>();
            for (opened, at_rest) in letters(&opened).iter().zip(letters(&at_rest)) {
                assert!((opened - at_rest).abs() < 0.01, "{word}: {opened} and {at_rest}");
            }
        }
        assert!(steps(&layout, 2)[0] > steps(&rest, 2)[0] + 1.0);
        // One word that joins has nowhere to open, and starts at its side.
        let alone = Paragraph { text: "\u{628}\u{643}\u{645}".into(), ..own };
        let layout = set(&alone);
        let (left, width) = (layout.lines[0].left, layout.lines[0].width);
        assert!(width < 100.0 && (left + width - 200.0).abs() < 0.01, "{left} {width}");
    }

    #[test]
    fn a_line_that_reads_from_the_right_reaches_both_edges_and_says_where_its_letters_are() {
        for text_justify in [TextJustify::InterWord, TextJustify::InterCharacter] {
            let own = Paragraph { text_justify, ..paragraph("\u{200f}aa bb aa bb aa", 34.0) };
            let layout = set(&own);
            assert!(layout.lines.len() > 1);
            for (index, line) in layout.lines[..layout.lines.len() - 1].iter().enumerate() {
                let glyphs = layout.glyphs();
                let letters = || glyphs.iter().filter(|glyph| glyph.line == index && !own.text[glyph.text..].starts_with([' ', '\u{200f}']));
                let from = letters().map(|glyph| glyph.x).fold(f32::MAX, f32::min);
                let to = letters().map(|glyph| glyph.x + glyph.advance).fold(f32::MIN, f32::max);
                assert!(from.abs() < 0.01 && (to - 34.0).abs() < 0.01, "{text_justify:?} {from} to {to}");
                assert!(line.left.abs() < 0.01 && (line.width - 34.0).abs() < 0.01, "{line:?}");
            }
        }
    }

    #[test]
    fn letters_closer_than_their_face_has_them_make_no_line_wider() {
        for (align, left) in [(Align::Start, 0.0), (Align::Center, 36.0), (Align::End, 72.0)] {
            let mut own = Paragraph {
                align,
                text_justify: TextJustify::Auto,
                inline_boxes: vec![InlineBox { width: 8.0, height: 4.0, ..InlineBox::default() }],
                ..paragraph(&format!("ab{OBJECT}cd"), 99.0)
            };
            // Four letters of six and the box, with one less after each.
            own.style.letter_spacing = -1.0;
            let layout = set(&own);
            assert_eq!((layout.lines[0].left, layout.lines[0].width), (left, 27.0), "{align:?}");
            assert_eq!(layout.width, 27.0);
            own.text = format!("ab {OBJECT} cd {OBJECT}");
            own.inline_boxes.push(own.inline_boxes[0]);
            own.text_align_last = Some(Align::Justify);
            assert_eq!(set(&own).lines[0].width, 99.0);
        }
    }

    #[test]
    fn boxes_and_bars_open_with_the_characters() {
        let mut own = Paragraph {
            text_align_last: Some(Align::Justify),
            inline_boxes: vec![InlineBox { width: 8.0, height: 4.0, ..InlineBox::default() }],
            ..paragraph(&format!("a{OBJECT}b"), 30.0)
        };
        own.style.text_decoration_line = crate::TextDecorationLine::UNDERLINE;
        let layout = set(&own);
        assert_eq!(places(&layout), [0.0, 24.0]);
        assert_eq!(layout.boxes[0].x, 11.0);
        let bars: Vec<(f64, f64)> =
            layout.decorations.iter().map(|decoration| (decoration.rect.x0, decoration.rect.x1)).collect();
        assert_eq!(bars, [(0.0, 11.0), (24.0, 30.0)]);
    }
}
