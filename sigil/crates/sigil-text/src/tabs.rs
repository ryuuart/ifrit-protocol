//! Tab stops: a tab takes a line on to the next of a row of places as far
//! apart as `tab_size` says.
//!
//! How wide a tab is depends on where along its line it stands, which is known
//! only once the line is broken, so the room of each is given to it afterwards,
//! and what fits on a line is counted with it.

use std::collections::HashMap;
use std::ops::Range;

use parley::{FontContext, LayoutContext};

use crate::paragraph::Ink;
use crate::settings::stretches;
use crate::{Layout, Paragraph, Partial, Span, TextWrapMode, WhiteSpaceCollapse};

/// How far apart the places are that a tab goes on to, from the edge its line
/// starts at. The names are those of the values of the CSS `tab-size` property.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum TabSize {
    /// This many spaces, each with the spacing the style adds to one.
    Spaces(f32),
    Length(f32),
}

impl Default for TabSize {
    fn default() -> Self {
        Self::Spaces(8.0)
    }
}

/// A tab of the text.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Tab {
    pub at: usize,
    /// How far apart its stops are, and the least it takes: a stop nearer than
    /// that is passed over.
    pub every: f32,
    pub least: f32,
    /// Whether it hangs off the end of a line.
    pub hangs: bool,
    /// How wide everything before it in the text is, and how wide its face has
    /// it.
    pub ahead: f64,
    pub advance: f32,
}

impl Tab {
    /// How much wider than its face has it the tab is, `along` its line.
    pub(crate) fn given(&self, along: f32) -> f32 {
        if self.every <= 0.0 {
            return -self.advance;
        }
        let left = self.every - along.rem_euclid(self.every);
        left + if left < self.least { self.every } else { 0.0 } - self.advance
    }
}

/// What of a style says how wide a tab is and whether it hangs.
#[derive(Clone, Copy)]
struct Stated {
    size: TabSize,
    collapse: WhiteSpaceCollapse,
    wrap: TextWrapMode,
}

impl Paragraph {
    /// The tabs of the text, in its order.
    pub(crate) fn tabs(&self, context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> Vec<Tab> {
        if !self.text.contains('\t') {
            return Vec::new();
        }
        let whole = Stated {
            size: self.style.tab_size,
            collapse: self.style.white_space_collapse,
            wrap: self.style.text_wrap_mode,
        };
        let stated = stretches(
            &self.spans,
            self.text.len(),
            whole,
            |partial| {
                partial.tab_size.is_some() || partial.white_space_collapse.is_some() || partial.text_wrap_mode.is_some()
            },
            |stated, _, partial: &Partial| {
                stated.size = partial.tab_size.unwrap_or(stated.size);
                stated.collapse = partial.white_space_collapse.unwrap_or(stated.collapse);
                stated.wrap = partial.text_wrap_mode.unwrap_or(stated.wrap);
            },
        );
        // One space for all that are in one style.
        let mut spaces: HashMap<Vec<bool>, f32> = HashMap::new();
        self.text
            .match_indices('\t')
            .map(|(at, _)| {
                let within = |range: &Range<usize>| range.contains(&at);
                let over: Vec<bool> = self.spans.iter().map(|span| within(&span.range)).collect();
                let stated = stated.iter().find(|(range, _)| within(range)).map_or(whole, |(_, stated)| *stated);
                let space = *spaces.entry(over).or_insert_with_key(|over| self.space(over, context, scratch));
                let every = match stated.size {
                    TabSize::Spaces(spaces) => spaces * space,
                    TabSize::Length(length) => length,
                };
                let hangs = match stated.collapse {
                    WhiteSpaceCollapse::BreakSpaces => false,
                    WhiteSpaceCollapse::Preserve => stated.wrap == TextWrapMode::Wrap,
                    WhiteSpaceCollapse::Collapse | WhiteSpaceCollapse::PreserveBreaks => true,
                };
                Tab { at, every, least: space / 2.0, hangs, ahead: 0.0, advance: 0.0 }
            })
            .collect()
    }

    /// How far a space goes in the style of the text with the spans it is
    /// `over`.
    fn space(&self, over: &[bool], context: &mut FontContext, scratch: &mut LayoutContext<Ink>) -> f32 {
        let spans = self.spans.iter().zip(over).filter(|(_, over)| **over);
        let own = Paragraph {
            spans: spans.map(|(span, _)| Span { range: 0..1, style: span.style.clone() }).collect(),
            ..Paragraph::new(" ", self.style.clone())
        };
        let (mut set, _) = own.shape(context, scratch);
        set.break_all_lines(None);
        Layout::read(&set, " ").runs.iter().flat_map(|run| &run.advances).sum()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN, SANS, fonts};
    use crate::{Align, Block, ShapedParagraph, Style, TextIndent, Wrap, WritingMode};

    /// Letters are six wide, a space three and a Han character ten.
    fn paragraph(text: &str, tab_size: TabSize) -> Paragraph {
        let family = format!("'{SANS}', '{HAN}'");
        Paragraph::new(text, Style { family, size: 10.0, tab_size, ..Style::default() })
    }

    /// The line each letter is on and where on it.
    fn letters(layout: &Layout, text: &str) -> Vec<(char, usize, f32)> {
        let glyphs = layout.glyphs().into_iter();
        let letters = glyphs.map(|glyph| (text[glyph.text..].chars().next().unwrap(), glyph.line, glyph.x));
        letters.filter(|(character, ..)| !character.is_whitespace()).collect()
    }

    fn set(paragraph: &Paragraph) -> Vec<(char, usize, f32)> {
        letters(&paragraph.layout(&mut fonts()), &paragraph.text)
    }

    #[test]
    fn a_tab_goes_on_to_the_next_stop_of_its_line() {
        // Stops are eight spaces apart unless it is said otherwise.
        assert_eq!(set(&paragraph("a\tb\nab\tc\td", TabSize::default()))[1], ('b', 0, 24.0));
        let own = paragraph("a\tb\nab\tc\td", TabSize::Spaces(4.0));
        assert_eq!(set(&own), [('a', 0, 0.0), ('b', 0, 12.0), ('a', 1, 0.0), ('b', 1, 6.0), ('c', 1, 24.0), ('d', 1, 36.0)]);
        // From a stop it goes to the one after, and past one nearer than half
        // a space.
        assert_eq!(set(&paragraph("aa\tb", TabSize::Length(12.0)))[2].2, 24.0);
        assert_eq!(set(&paragraph("aa\tb", TabSize::Length(13.0)))[2].2, 26.0);
        assert_eq!(set(&paragraph("aa\tb", TabSize::Length(14.0)))[2].2, 14.0);
        assert_eq!(set(&paragraph("a\t\tb", TabSize::Length(20.0)))[1].2, 40.0);
        assert_eq!(set(&paragraph("a\tb", TabSize::Length(0.0)))[1].2, 6.0);
        // The layout is as wide as what it holds.
        let layout = paragraph("a\tb", TabSize::Length(20.0)).layout(&mut fonts());
        assert_eq!((layout.width, layout.lines[0].width), (26.0, 26.0));
    }

    #[test]
    fn a_space_is_that_of_the_style_the_tab_is_in() {
        let mut own = paragraph("a\tb", TabSize::Spaces(4.0));
        own.style.letter_spacing = 1.0;
        own.style.word_spacing = 2.0;
        assert_eq!(set(&own)[1].2, 24.0);
        let span = |style: Partial| Paragraph { spans: vec![Span { range: 1..2, style }], ..paragraph("a\tb", TabSize::Spaces(4.0)) };
        assert_eq!(set(&span(Partial { size: Some(20.0), ..Partial::default() }))[1].2, 24.0);
        assert_eq!(set(&span(Partial { tab_size: Some(TabSize::Length(50.0)), ..Partial::default() }))[1].2, 50.0);
    }

    #[test]
    fn what_fits_on_a_line_is_counted_with_its_tabs() {
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let at = |width| Paragraph { width: Some(width), wrap, ..paragraph("a\tb\tc", TabSize::Length(20.0)) };
            assert_eq!(set(&at(46.0)), [('a', 0, 0.0), ('b', 0, 20.0), ('c', 0, 40.0)]);
            // A tab with nothing after it on its line hangs past it.
            // The more even breaks leave no letter alone on the last.
            let last = if wrap == Wrap::Wrap { 0.0 } else { 20.0 };
            assert_eq!(set(&at(45.0)).last(), Some(&('c', 1, last)), "{wrap:?}");
            assert_eq!(set(&at(25.0))[1], ('b', 1, 0.0));
        }
        let own = paragraph("a\tb\tc", TabSize::Length(20.0));
        let flowed = own.layout_in(&mut fonts(), &mut Block { width: 45.0, height: None });
        assert_eq!(letters(&flowed, &own.text), [('a', 0, 0.0), ('b', 0, 20.0), ('c', 1, 0.0)]);
        // A line it hangs off is as wide as its letters.
        let narrow = Paragraph { width: Some(26.0), ..own.clone() }.layout(&mut fonts());
        assert_eq!(narrow.lines.iter().map(|line| line.width).collect::<Vec<_>>(), [26.0, 6.0]);
        let mut held = ShapedParagraph::new(own);
        for width in [None, Some(45.0), Some(46.0)] {
            let own = Paragraph { width, ..held.paragraph().clone() };
            assert_eq!(letters(&held.layout(width, &mut fonts()), &own.text), set(&own), "{width:?}");
        }
        assert_eq!(held.least_size(&mut fonts()).0, 6.0);
    }

    #[test]
    fn a_tab_that_does_not_hang_takes_its_room_at_the_end_too() {
        let mut own = paragraph("a\t", TabSize::Length(20.0));
        own.style.text_wrap_mode = TextWrapMode::Nowrap;
        assert_eq!(own.layout(&mut fonts()).lines[0].width, 20.0);
    }

    #[test]
    fn stops_are_from_the_edge_the_line_starts_at() {
        let own = |align, indent| Paragraph {
            width: Some(66.0),
            align,
            text_indent: TextIndent { length: indent, ..TextIndent::default() },
            ..paragraph("a\tb", TabSize::Length(20.0))
        };
        assert_eq!(set(&own(Align::Left, 5.0)), [('a', 0, 5.0), ('b', 0, 20.0)]);
        // The line is twenty-six wide, and goes to its place as a whole.
        assert_eq!(set(&own(Align::Center, 0.0)), [('a', 0, 20.0), ('b', 0, 40.0)]);
        assert_eq!(set(&own(Align::Right, 0.0)), [('a', 0, 40.0), ('b', 0, 60.0)]);
    }

    #[test]
    fn a_line_read_from_the_right_goes_on_to_the_left() {
        // The first letter is at the right edge, and the second ends twenty
        // to the left of it. The family of the test has neither letter.
        let own = Paragraph { width: Some(100.0), ..paragraph("\u{5D0}\t\u{5D1}", TabSize::Length(40.0)) };
        let layout = own.layout(&mut fonts());
        let glyphs = layout.glyphs();
        let edge = |byte: usize| {
            let glyph = glyphs.iter().find(|glyph| glyph.text == byte).unwrap();
            glyph.x + glyph.advance
        };
        assert!((edge(0) - 100.0).abs() < 0.01 && (edge(3) - 60.0).abs() < 0.01, "{} {}", edge(0), edge(3));
    }

    #[test]
    fn a_tab_goes_down_a_column() {
        let own = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("中\t中", TabSize::Length(25.0)) };
        let layout = own.layout(&mut fonts());
        assert_eq!(layout.rooms().first().zip(layout.rooms().last()), Some((&(0.0, 10.0), &(25.0, 35.0))));
    }
}
