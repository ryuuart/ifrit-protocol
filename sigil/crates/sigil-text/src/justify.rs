//! Text justified by the room between its characters, which reaches both
//! edges with no space in the line at all.
//!
//! Parley justifies a line by the spaces between its words alone. Here the
//! lines are set to one side, and those a justified text fills are opened
//! afterwards, evenly between those of its clusters and boxes that may part.

use std::collections::HashMap;

use parley::BreakReason;

use crate::paragraph::Ink;
use crate::{Align, Layout, Paragraph, Run, unicode};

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
fn is_separator(character: char) -> bool {
    matches!(character, ' ' | '\u{a0}')
}

/// One thing on a line that room opens beside.
#[derive(Clone, Copy, PartialEq, Eq, Hash)]
enum Unit {
    Cluster(usize),
    Box(usize),
}

impl Paragraph {
    /// Whether the lines this text justifies are opened here, where Parley
    /// has nothing to open them between or would open them at the wrong places.
    pub(crate) fn opens_characters(&self) -> bool {
        (self.align == Align::Justify || self.text_align_last == Some(Align::Justify))
            && match self.text_justify {
                TextJustify::Auto | TextJustify::InterWord if self.keeps_stops() => true,
                TextJustify::Auto => self.text.chars().any(unicode::is_ideographic),
                TextJustify::InterCharacter => true,
                TextJustify::None | TextJustify::InterWord => false,
            }
    }

    /// Whether what stands at a tab's stop is to stay there.
    fn keeps_stops(&self) -> bool {
        !self.tab_stops.is_empty() && self.text.contains('\t')
    }

    /// Opens the lines this text justifies between their characters. `set`
    /// is the text `layout` was read from, whose lines were each `given` that
    /// much width since.
    pub(crate) fn open_characters(&self, set: &parley::Layout<Ink>, given: &[f32], layout: &mut Layout) {
        for (index, line) in set.lines().enumerate().filter(|(_, line)| self.justifies(line)) {
            let metrics = line.metrics();
            let room = metrics.inline_max_coord - metrics.inline_min_coord - metrics.indent + given[index]
                - layout.lines[index].width;
            if room > 0.0 && room.is_finite() {
                let character = |byte: usize| self.text.get(byte..).and_then(|rest| rest.chars().next());
                layout.open_line(index, room, (set.is_rtl(), self.keeps_stops()), self.text_justify, character);
            }
        }
    }

    /// Makes the lines that were justified between their words as wide as
    /// they were opened to: Parley's advance of a line is without that. Each
    /// was `given` that much width since.
    pub(crate) fn widen_opened(&self, set: &parley::Layout<Ink>, given: &[f32], layout: &mut Layout) {
        for (index, line) in set.lines().enumerate().filter(|(_, line)| self.justifies(line)) {
            let metrics = line.metrics();
            let width = metrics.inline_max_coord - metrics.inline_min_coord - metrics.indent + given[index];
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

impl Layout {
    /// Shares `room` out between the characters and boxes of a line, wherever
    /// `justify` opens it between two of them, which in a line of one is
    /// nowhere. A line set to the right grows leftward, and one that keeps its
    /// stops opens past the last of its tabs alone. `character` is the one at a
    /// byte of the text.
    fn open_line(
        &mut self,
        line: usize,
        room: f32,
        (from_the_right, keeps_stops): (bool, bool),
        justify: TextJustify,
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
        let mut units: Vec<(f32, Unit, Option<char>)> = Vec::new();
        for run in self.runs[first..].iter().take_while(|run| run.line == line) {
            let clusters = &clusters[from..from + run.text.len()];
            from += run.text.len();
            for (((start, advance), cluster), byte) in run.starts().iter().zip(&run.advances).zip(clusters).zip(&run.text) {
                // White space past the end of the line is not among them,
                // and neither is what takes no room.
                if *advance > 0.0 && *start >= left - 0.01 && *start < right - 0.01 {
                    units.push((*start, Unit::Cluster(*cluster), character(*byte)));
                }
            }
        }
        let boxes = self.boxes.iter().filter(|placed| placed.line == line);
        units.extend(boxes.map(|placed| (placed.x, Unit::Box(placed.index), None)));
        units.sort_by(|before, after| before.0.total_cmp(&after.0));
        units.dedup_by_key(|(_, unit, _)| *unit);
        // How many of the places that open are before each, and in all.
        let mut opened = Vec::with_capacity(units.len());
        let mut gaps = 0_usize;
        let is_tab = |(.., character): &(f32, Unit, Option<char>)| keeps_stops && *character == Some('\t');
        let past_the_tabs = if from_the_right {
            1..units.iter().position(is_tab).unwrap_or(units.len())
        } else {
            units.iter().rposition(is_tab).map_or(1, |tab| tab + 2)..units.len()
        };
        for (index, (_, _, character)) in units.iter().enumerate() {
            gaps += usize::from(past_the_tabs.contains(&index) && justify.opens_between(units[index - 1].2, *character));
            opened.push(gaps);
        }
        if gaps == 0 {
            return;
        }
        let gap = room / gaps as f32;
        let start = if from_the_right { -room } else { 0.0 };
        let places: HashMap<Unit, usize> = units.iter().enumerate().map(|(place, (_, unit, _))| (*unit, place)).collect();
        // How far what stands at `x` and is no unit itself moves: as the unit
        // it is in or after does.
        let moved = |x: f32| {
            let before = units.partition_point(|(from, ..)| *from <= x + 0.001).saturating_sub(1);
            start + gap * opened[before] as f32
        };
        from = 0;
        for run in self.runs[first..].iter_mut().take_while(|run| run.line == line) {
            let clusters = &clusters[from..from + run.text.len()];
            from += run.text.len();
            let mut starts = run.starts().into_owned();
            for index in 0..starts.len() {
                // A mark goes with its letter, whichever side of the letter
                // its face has it start from.
                let place = places.get(&Unit::Cluster(clusters[index])).copied();
                let by = place.map_or_else(|| moved(starts[index]), |place| start + gap * opened[place] as f32);
                // As letter spacing does, the room counts with the last
                // glyph that advances of the character it follows.
                let closes = (index + 1..starts.len())
                    .take_while(|next| clusters[*next] == clusters[index])
                    .all(|next| run.advances[next] <= 0.0);
                let widens = place.is_some_and(|place| opened.get(place + 1).is_some_and(|next| *next > opened[place]));
                if closes && run.advances[index] > 0.0 && widens {
                    run.advances[index] += gap;
                }
                run.glyphs.glyphs[index].x += by;
                starts[index] += by;
            }
            run.starts = Some(starts);
        }
        for placed in self.boxes.iter_mut().filter(|placed| placed.line == line) {
            placed.x += moved(placed.x);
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
    use crate::{InlineBox, LineHeight, OBJECT, Style, WritingMode};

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
