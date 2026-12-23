//! Text justified by the room between its characters, which reaches both
//! edges with no space in the line at all.
//!
//! Parley justifies a line by the spaces between its words alone. Here the
//! lines are set to one side, and those a justified text fills are opened
//! afterwards, evenly between one cluster or box and the next.

use parley::BreakReason;

use crate::over_parley::paragraph::Ink;
use crate::over_parley::{Align, Layout, Paragraph};

/// Where a justified line is opened to reach both edges. The names are
/// those of the CSS `text-justify` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextJustify {
    /// Between words, as `InterWord` is.
    #[default]
    Auto,
    /// Nowhere: the line starts where it would were it not justified.
    None,
    InterWord,
    /// Between one character and the next, a space being one of them.
    InterCharacter,
}

/// One thing on a line that room opens beside.
#[derive(Clone, Copy, PartialEq)]
enum Unit {
    Cluster(usize),
    Box(usize),
}

impl Paragraph {
    /// Opens the lines this text justifies between their characters. `set`
    /// is the text `layout` was read from.
    pub(crate) fn open_characters(&self, set: &parley::Layout<Ink>, layout: &mut Layout) {
        let last_is_justified = self.text_align_last == Some(Align::Justify);
        for (index, line) in set.lines().enumerate() {
            let is_last = matches!(line.break_reason(), BreakReason::None | BreakReason::Explicit);
            if !(if is_last { last_is_justified } else { self.align == Align::Justify }) {
                continue;
            }
            let metrics = line.metrics();
            let room = metrics.inline_max_coord - metrics.inline_min_coord - metrics.indent - layout.lines[index].width;
            if room > 0.0 && room.is_finite() {
                layout.open_line(index, room, set.is_rtl());
            }
        }
    }
}

impl Layout {
    /// Shares `room` out between the characters and boxes of a line, which
    /// a line of one has nowhere to put. A line set to the right grows
    /// leftward.
    fn open_line(&mut self, line: usize, room: f32, from_the_right: bool) {
        let (left, right) = (self.lines[line].left, self.lines[line].left + self.lines[line].width);
        let mut units: Vec<(f32, Unit)> = Vec::new();
        for run in self.runs.iter().filter(|run| run.line == line) {
            for ((glyph, advance), cluster) in run.glyphs.glyphs.iter().zip(&run.advances).zip(&run.clusters) {
                // White space past the end of the line is not among them,
                // and neither is what takes no room.
                if *advance > 0.0 && glyph.x >= left - 0.01 && glyph.x < right - 0.01 {
                    units.push((glyph.x, Unit::Cluster(*cluster)));
                }
            }
        }
        units.extend(self.boxes.iter().filter(|placed| placed.line == line).map(|placed| (placed.x, Unit::Box(placed.index))));
        units.sort_by(|a, b| a.0.total_cmp(&b.0));
        units.dedup_by_key(|(_, unit)| *unit);
        let Some(gaps) = units.len().checked_sub(1).filter(|gaps| *gaps > 0) else {
            return;
        };
        let gap = room / gaps as f32;
        let start = if from_the_right { -room } else { 0.0 };
        // How far what stands at `x` moves: a gap for each unit before the
        // one it is in.
        let moved = |x: f32| {
            let before = units.partition_point(|(from, _)| *from <= x + 0.001).saturating_sub(1);
            start + gap * before as f32
        };
        for run in self.runs.iter_mut().filter(|run| run.line == line) {
            let end = run.glyphs.glyphs.iter().zip(&run.advances).map(|(glyph, advance)| glyph.x + advance);
            let end = end.fold(f32::MIN, f32::max);
            let before_end = units.partition_point(|(from, _)| *from < end - 0.001).saturating_sub(1);
            for (bar, _) in &mut run.decorations {
                bar.x0 += f64::from(moved(bar.x0 as f32));
                bar.x1 += f64::from(start + gap * (before_end + 1).min(gaps) as f32);
            }
            for (index, glyph) in run.glyphs.glyphs.iter_mut().enumerate() {
                let by = moved(glyph.x);
                // As letter spacing does, the room counts with the last
                // glyph of the character it follows.
                let closes = run.clusters.get(index + 1) != Some(&run.clusters[index]);
                if closes && run.advances[index] > 0.0 && by < start + room - gap / 2.0 {
                    run.advances[index] += gap;
                }
                glyph.x += by;
            }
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
    use crate::over_parley::{InlineBox, LineHeight, OBJECT, Style, WritingMode};

    /// Letters are six wide and a space three.
    fn paragraph(text: &str, width: f32) -> Paragraph {
        let style = Style {
            family: crate::over_parley::testing::SANS.into(),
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
        paragraph.layout(&mut crate::over_parley::testing::fonts())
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
    fn boxes_and_bars_open_with_the_characters() {
        let mut own = Paragraph {
            text_align_last: Some(Align::Justify),
            inline_boxes: vec![InlineBox { width: 8.0, height: 4.0, ..InlineBox::default() }],
            ..paragraph(&format!("a{OBJECT}b"), 30.0)
        };
        own.style.underline = true;
        let layout = set(&own);
        assert_eq!(places(&layout), [0.0, 24.0]);
        assert_eq!(layout.boxes[0].x, 11.0);
        let bars: Vec<(f64, f64)> =
            layout.runs.iter().flat_map(|run| &run.decorations).map(|(bar, _)| (bar.x0, bar.x1)).collect();
        assert_eq!(bars, [(0.0, 11.0), (24.0, 30.0)]);
    }
}
