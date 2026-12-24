//! Tab stops: a tab takes a line on to the next of the places its paragraph
//! has set, or of a row of them as far apart as `tab_size` says, and what comes
//! after it starts there, ends there, or has its middle or its decimal point
//! there.
//!
//! How wide a tab is depends on where along its line it stands, which is known
//! only once the line is broken, so the room of each is given to it afterwards,
//! and what fits on a line is counted with it.

use std::collections::HashMap;
use std::ops::Range;

use parley::{FontContext, LayoutContext};
use skrifa::{FontRef, MetadataProvider};

use crate::paragraph::{Ink, units};
use crate::settings::stretches;
use crate::shaped::Hand;
use crate::units::Units;
use crate::{Fonts, Layout, Paragraph, Partial, Run, Span, TextWrapMode, WhiteSpaceCollapse};

/// How far apart the places are that a tab goes on to, from the edge its line
/// starts at. The names are those of the values of the CSS `tab-size` property.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum TabSize {
    /// This many spaces, each with the spacing the style adds to one.
    Spaces(f32),
    Length(f32),
}

impl TabSize {
    /// The value CSS writes as `text`: a number of spaces, or a length in the
    /// layout's units with `px` after it, neither below zero. `None` for
    /// anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        let amount = units(text).filter(|amount| *amount >= 0.0)?;
        Some(if text.ends_with("px") { Self::Length(amount) } else { Self::Spaces(amount) })
    }
}

impl Default for TabSize {
    fn default() -> Self {
        Self::Spaces(8.0)
    }
}

/// A place along the lines of a paragraph that a tab goes on to, what of the
/// text after the tab stands there, and what fills the gap the tab leaves.
///
/// In a text that reads from the right it is as far from the right edge, and
/// what is said of left and right is the other way round.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct TabStop {
    /// How far it is from the edge the line starts at, whatever the line's
    /// indent is and whatever room an initial letter takes beside it.
    pub position: f32,
    pub align: TabAlign,
    /// Set over and over in the gap, in the style of the tab, and nothing where
    /// it is empty. The copies are counted from the stop, so that those of one
    /// line stand under those of another, and only whole ones are set.
    pub leader: String,
}

/// What of the text after a tab, up to the next tab or the end of the line,
/// stands at the tab's stop. Text that has no room before the stop starts where
/// the tab does.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TabAlign {
    /// Its start.
    #[default]
    Left,
    Center,
    /// Its end.
    Right,
    /// The first of this character in it, which is a full stop or a comma for
    /// most figures, or its end where it has none.
    Decimal(char),
}

impl TabAlign {
    /// The name of one: `left`, `center`, `right` or `decimal`, which is at the
    /// first full stop, or at the first of the one character written after it,
    /// as in `decimal ,`. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let mut words = text.split_whitespace();
        let align = match (words.next()?, words.next()) {
            ("left", None) => Self::Left,
            ("center", None) => Self::Center,
            ("right", None) => Self::Right,
            ("decimal", None) => Self::Decimal('.'),
            ("decimal", Some(mark)) => {
                let mut characters = mark.chars();
                let mark = characters.next()?;
                characters.next().is_none().then_some(Self::Decimal(mark))?
            }
            _ => return None,
        };
        words.next().is_none().then_some(align)
    }
}

/// A gap before a tab's stop that a leader fills.
#[derive(Clone, Debug, PartialEq)]
pub(crate) struct Led {
    /// The byte of the tab.
    pub at: usize,
    /// The place of the stop among the paragraph's.
    stop: usize,
    /// How much of the text after the tab is before the stop.
    before: f32,
}

/// What a line gives one of its tabs.
#[derive(Clone, Debug)]
pub(crate) struct Tabbed {
    /// The byte of the tab.
    pub at: usize,
    /// How much wider than its face has it it is.
    pub by: f32,
    pub led: Option<Led>,
}

/// The tabs of a text and the stops they go on to.
#[derive(Clone, Copy)]
pub(crate) struct Tabs<'a> {
    pub tabs: &'a [Tab],
    pub stops: &'a [TabStop],
    pub text: &'a str,
    /// How wide the text before each of its clusters is, and before its end.
    pub widths: &'a [(usize, f64)],
}

impl<'a> Tabs<'a> {
    /// What each tab is given on a line that holds the `bytes`, whose first is
    /// `along` the line and has text `ahead` of it that wide. `ends` are the
    /// byte its marks end at and how wide the text is up to there.
    pub(crate) fn on_line(
        self,
        bytes: Range<usize>,
        ends: (usize, f64),
        ahead: f64,
        mut along: f32,
    ) -> impl Iterator<Item = Tabbed> {
        let start = self.tabs.partition_point(|tab| tab.at < bytes.start);
        let after = move |index: usize| self.tabs.get(index).filter(|tab| tab.at < bytes.end);
        (start..self.tabs.len())
            .map_while(move |index| Some((after(index)?, after(index + 1))))
            .filter(move |(tab, _)| tab.at < ends.0 || !tab.hangs)
            .map(move |(tab, next)| {
                let end = next.map_or(ends, |next| (next.at, next.ahead));
                let (by, led) = self.given(tab, along + (tab.ahead - ahead) as f32, end);
                along += by;
                Tabbed { at: tab.at, by, led }
            })
    }

    /// How much wider than its face has it a tab `along` its line is, and what
    /// it leaves for a leader to fill, where the text after it goes on to the
    /// byte `end` names, with text that wide before that.
    fn given(self, tab: &Tab, along: f32, end: (usize, f64)) -> (f32, Option<Led>) {
        let ahead = self.stops.iter().enumerate().filter(|(_, stop)| stop.position > along + 0.01 && stop.position.is_finite());
        let Some((index, stop)) = ahead.min_by(|one, other| one.1.position.total_cmp(&other.1.position)) else {
            return (tab.given(along), None);
        };
        let start = tab.ahead + f64::from(tab.advance);
        let whole = (end.1 - start).max(0.0) as f32;
        let before = match stop.align {
            TabAlign::Left => 0.0,
            TabAlign::Center => whole / 2.0,
            TabAlign::Right => whole,
            TabAlign::Decimal(point) => {
                let text = self.text.get(tab.at + 1..end.0).and_then(|text| text.find(point));
                text.map_or(whole, |at| (self.ahead(tab.at + 1 + at) - start) as f32)
            }
        };
        let gap = (stop.position - along - before).max(0.0);
        let led = (!stop.leader.is_empty() && gap > 0.0).then_some(Led { at: tab.at, stop: index, before });
        (gap - tab.advance, led)
    }

    /// How wide the text before a byte is.
    fn ahead(self, byte: usize) -> f64 {
        let next = self.widths.partition_point(|(start, _)| *start < byte);
        self.widths.get(next).or(self.widths.last()).map_or(0.0, |(_, width)| *width)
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
    fn given(&self, along: f32) -> f32 {
        if self.every <= 0.0 {
            return -self.advance;
        }
        let left = self.every - along.rem_euclid(self.every);
        left + if left < self.least { self.every } else { 0.0 } - self.advance
    }
}

/// Gives each tab its face has no glyph for the glyph of the face's space, since
/// the one a face draws for what it lacks is a box, and a tab is blank.
pub(crate) fn blank(glyphs: &mut [parley::Glyph], at: &[usize], text: &[u8], font: &parley::FontData) {
    let mut lacking = glyphs.iter_mut().zip(at).filter(|(glyph, at)| glyph.id == 0 && text.get(**at) == Some(&b'\t')).peekable();
    if lacking.peek().is_none() {
        return;
    }
    let face = FontRef::from_index(font.data.as_ref(), font.index).ok();
    let Some(space) = face.and_then(|face| face.charmap().map(' ')) else {
        return;
    };
    lacking.for_each(|(glyph, _)| glyph.id = space.to_u32());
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

    /// Fills the gaps of `layout`, whose lines lie across, with the leaders of
    /// the stops they are before.
    pub(crate) fn fill_with_leaders(&self, layout: &mut Layout, fonts: &mut Fonts) {
        let led = std::mem::take(&mut layout.led);
        let mut filled = false;
        for Led { at, stop, before } in led {
            let holds = |run: &Run| run.text.iter().position(|byte| *byte == at);
            let found = layout.runs.iter().enumerate().find_map(|(run, own)| Some((run, holds(own)?)));
            let Some((place, index)) = found else {
                continue;
            };
            // 1. One leader, in the style of the tab.
            let (style, colored_by) = self.style_of(&(at..at + 1), self.spans.len());
            let leader = Paragraph {
                writing_mode: self.writing_mode,
                direction: self.direction,
                ..Paragraph::new(self.tab_stops[stop].leader.as_str(), style)
            };
            let mut set = leader.set(&mut Hand::default(), fonts);
            set.runs.retain(|run| run.line == 0);
            let baseline = set.lines.first().map_or(0.0, |line| line.baseline);
            let starts = set.runs.iter().flat_map(|run| run.starts().into_owned());
            let own_start = starts.fold(f32::INFINITY, f32::min);
            let long: f32 = set.runs.iter().flat_map(|run| &run.advances).sum();
            if long <= 0.01 {
                continue;
            }
            // 2. As many as fit between the text and the stop, counted from
            //    the stop.
            let run = &mut layout.runs[place];
            let (start, room, tab) = (run.starts()[index], run.advances[index], run.glyphs.glyphs[index]);
            let anchor = if layout.right_to_left { start - before } else { start + room + before };
            let lead = Some((anchor - start).rem_euclid(long)).filter(|lead| long - lead > 0.01).unwrap_or(0.0);
            let count = ((room - lead + 0.01) / long).floor().max(0.0) as usize;
            if count == 0 {
                continue;
            }
            let mut copies: Vec<Run> = Vec::with_capacity(set.runs.len());
            for copy in 0..count {
                let across = start + lead + copy as f32 * long - own_start;
                for own in &set.runs {
                    let mut own = own.clone();
                    (own.line, own.colored_by) = (run.line, colored_by);
                    own.text.fill(at);
                    own.starts = Some(own.starts().iter().map(|start| start + across).collect());
                    for glyph in &mut own.glyphs.glyphs {
                        (glyph.x, glyph.y) = (glyph.x + across, glyph.y - baseline + tab.y);
                    }
                    match copies.last_mut().filter(|_| set.runs.len() == 1) {
                        Some(last) => last.append(own),
                        None => copies.push(own),
                    }
                }
            }
            // 3. They stand after the tab, which keeps what is blank before
            //    them, and what is blank after them counts with the last.
            if let Some(last) = copies.last_mut().and_then(|run| run.advances.last_mut()) {
                *last += room - lead - count as f32 * long;
            }
            run.advances[index] = lead;
            let rest = run.split_off(index + 1);
            copies.extend((!rest.text.is_empty()).then_some(rest));
            layout.runs.splice(place + 1..place + 1, copies);
            filled = true;
        }
        if filled {
            layout.units = Units::of(&self.text);
        }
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
    fn a_tab_size_is_read_as_css_writes_it() {
        assert_eq!(TabSize::parse("4"), Some(TabSize::Spaces(4.0)));
        assert_eq!(TabSize::parse(" 32px "), Some(TabSize::Length(32.0)));
        for wrong in ["", "wide", "-1", "-1px", "inf", "10%"] {
            assert_eq!(TabSize::parse(wrong), None, "{wrong:?}");
        }
    }

    #[test]
    fn what_stands_at_a_stop_is_read_by_name() {
        let named = [
            ("left", Some(TabAlign::Left)),
            (" center ", Some(TabAlign::Center)),
            ("right", Some(TabAlign::Right)),
            ("decimal", Some(TabAlign::Decimal('.'))),
            ("decimal ,", Some(TabAlign::Decimal(','))),
            ("", None),
            ("middle", None),
            ("left right", None),
            ("decimal ,.", None),
            ("decimal , .", None),
        ];
        for (text, align) in named {
            assert_eq!(TabAlign::parse(text), align, "{text}");
        }
    }

    #[test]
    fn a_tab_its_face_has_no_glyph_for_is_blank() {
        let layout = paragraph("a\tb", TabSize::default()).layout(&mut fonts());
        let tab = layout.glyphs()[1];
        let glyphs = &layout.runs[tab.run].glyphs;
        assert_ne!(glyphs.glyphs[tab.index].id, 0);
        assert!(layout.glyph_outline(tab.run, tab.index, &[]).is_none_or(|outline| outline.elements().is_empty()));
        assert_eq!(layout.glyphs()[2].x, 24.0);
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

    fn stop(position: f32, align: TabAlign) -> TabStop {
        TabStop { position, align, leader: String::new() }
    }

    fn with_stops(text: &str, tab_stops: Vec<TabStop>) -> Paragraph {
        Paragraph { tab_stops, ..paragraph(text, TabSize::Length(100.0)) }
    }

    /// Where the letter `character` is each time it is set.
    fn at(paragraph: &Paragraph, character: char) -> Vec<f32> {
        set(paragraph).into_iter().filter(|(own, ..)| *own == character).map(|(.., x)| (x * 100.0).round() / 100.0).collect()
    }

    #[test]
    fn what_comes_after_a_tab_stands_at_the_stop_as_it_is_aligned() {
        let set = |align| at(&with_stops("a\tbb\naa\tbbb", vec![stop(60.0, align)]), 'b');
        assert_eq!(set(TabAlign::Left), [60.0, 66.0, 60.0, 66.0, 72.0]);
        assert_eq!(set(TabAlign::Right), [48.0, 54.0, 42.0, 48.0, 54.0]);
        assert_eq!(set(TabAlign::Center), [54.0, 60.0, 51.0, 57.0, 63.0]);
        // Only what is before the next tab is at the stop.
        let cells = with_stops("a\tbb\tc", vec![stop(60.0, TabAlign::Right), stop(80.0, TabAlign::Right)]);
        assert_eq!((at(&cells, 'b'), at(&cells, 'c')), (vec![48.0, 54.0], vec![74.0]));
    }

    #[test]
    fn figures_line_up_by_their_decimal_point() {
        let figures = "\t1.5\n\t123.25\n\t40\n\t.5";
        let own = with_stops(figures, vec![stop(50.0, TabAlign::Decimal('.'))]);
        assert_eq!(at(&own, '.'), [50.0, 50.0, 50.0]);
        // A figure with none ends there.
        let layout = own.layout(&mut fonts());
        assert!((layout.lines[2].left + layout.lines[2].width - 50.0).abs() < 0.01, "{:?}", layout.lines[2]);
        let comma = with_stops("\t1.234,5\n\t7,25", vec![stop(50.0, TabAlign::Decimal(','))]);
        assert_eq!(at(&comma, ','), [50.0, 50.0]);
    }

    #[test]
    fn a_tab_goes_to_the_next_of_its_stops_and_then_by_its_size() {
        // The stops are heeded in the order of their places.
        let stops = vec![stop(70.0, TabAlign::Left), stop(30.0, TabAlign::Left)];
        assert_eq!(at(&with_stops("a\tb\tb\tb\tb", stops.clone()), 'b'), [30.0, 70.0, 100.0, 200.0]);
        // One the text has come to already is passed over.
        assert_eq!(at(&with_stops("aaaaa\tb", stops), 'b'), [70.0]);
        // Text too long to end at the stop starts where the tab does.
        assert_eq!(at(&with_stops("aaa\tbbb", vec![stop(30.0, TabAlign::Right)]), 'b'), [18.0, 24.0, 30.0]);
        // The indent is before them.
        let own = Paragraph {
            text_indent: TextIndent { length: 7.0, ..TextIndent::default() },
            ..with_stops("a\tb", vec![stop(30.0, TabAlign::Left)])
        };
        assert_eq!(at(&own, 'b'), [30.0]);
    }

    #[test]
    fn a_line_breaks_where_the_text_at_a_stop_has_no_room() {
        for wrap in [Wrap::Wrap, Wrap::Pretty, Wrap::Balance] {
            let lines = |align, width| {
                let own = Paragraph { width: Some(width), wrap, ..with_stops("a\tbb c", vec![stop(60.0, align)]) };
                own.layout(&mut fonts()).lines.len()
            };
            assert_eq!((lines(TabAlign::Left, 81.0), lines(TabAlign::Left, 80.0)), (1, 2), "{wrap:?}");
            assert_eq!((lines(TabAlign::Right, 60.0), lines(TabAlign::Right, 59.0)), (1, 2), "{wrap:?}");
        }
        let own = with_stops("a\tbb c", vec![stop(60.0, TabAlign::Right)]);
        let flowed = own.layout_in(&mut fonts(), &mut Block { width: 60.0, height: None });
        assert_eq!(flowed.lines.len(), 1);
        assert_eq!(letters(&flowed, &own.text).last(), Some(&('c', 0, 54.0)));
    }

    #[test]
    fn a_leader_fills_the_gap_and_its_copies_stand_under_one_another() {
        // A full stop is four wide.
        let led = |align| vec![TabStop { position: 60.0, align, leader: ".".into() }];
        let own = with_stops("a\tb\naaa\tbb", led(TabAlign::Right));
        let layout = own.layout(&mut fonts());
        let dots = |line: usize| -> Vec<f32> {
            let glyphs = layout.glyphs().into_iter();
            let own = glyphs.filter(|glyph| glyph.line == line && own.text[glyph.text..].starts_with('\t'));
            // The first is the tab's own.
            own.skip(1).map(|glyph| (glyph.x * 100.0).round() / 100.0).collect()
        };
        // From twelve wide text to the stop at sixty, less what ends there.
        assert_eq!(dots(0), (2..13).map(|copy| copy as f32 * 4.0).collect::<Vec<_>>());
        assert_eq!(dots(1), (5..12).map(|copy| copy as f32 * 4.0).collect::<Vec<_>>());
        // They are of the tab, and fill its room to the end.
        assert_eq!((layout.clusters(), layout.words()), (9, 4));
        let rooms = layout.rooms();
        assert!(rooms.windows(2).all(|pair| pair[1].0 < 0.01 || (pair[0].1 - pair[1].0).abs() < 0.01), "{rooms:?}");
        assert_eq!(letters(&layout, &own.text), letters(&with_stops(&own.text, vec![stop(60.0, TabAlign::Right)]).layout(&mut fonts()), &own.text));
        // The gap past the last stop has none, and nor has one with no room.
        assert_eq!(with_stops("a\tb\tb", led(TabAlign::Left)).layout(&mut fonts()).glyphs().len(), 5 + 13);
        assert_eq!(with_stops("aaaaaaaaa\tbb", led(TabAlign::Right)).layout(&mut fonts()).glyphs().len(), 12);
    }

    #[test]
    fn a_leader_is_in_the_colour_of_its_tab_and_goes_with_its_line() {
        let blue = sigil_core::Color::rgb(0.0, 0.0, 1.0);
        let own = Paragraph {
            spans: vec![Span { range: 1..2, style: Partial { color: Some(blue), ..Partial::default() } }],
            width: Some(100.0),
            align: Align::Right,
            ..with_stops("a\tb", vec![TabStop { position: 40.0, align: TabAlign::Left, leader: ". ".into() }])
        };
        let layout = own.layout(&mut fonts());
        let colored: Vec<(Option<usize>, usize)> = layout.runs.iter().map(|run| (run.colored_by, run.text.len())).collect();
        // Four copies of a stop and a space, seven wide, after the tab.
        assert_eq!(colored, [(None, 1), (Some(0), 1), (Some(0), 8), (None, 1)]);
        assert_eq!(at(&own, 'b'), [94.0]);
        assert!((layout.runs[2].glyphs.glyphs[0].x - 66.0).abs() < 0.01);
    }

    #[test]
    fn stops_are_counted_from_the_right_where_the_text_reads_from_there() {
        let own = Paragraph {
            direction: Some(crate::Direction::Rtl),
            width: Some(100.0),
            ..with_stops("a\tb\naa\tbb", vec![TabStop { position: 40.0, align: TabAlign::Left, leader: ".".into() }])
        };
        // The text after the tab ends forty to the left of the right edge.
        let layout = own.layout(&mut fonts());
        let x = |byte: usize| layout.glyphs().iter().find(|glyph| glyph.text == byte).unwrap().x;
        assert!((x(0) - 94.0).abs() < 0.01 && (x(2) - 54.0).abs() < 0.01, "{} {}", x(0), x(2));
        assert!((x(8) - 54.0).abs() < 0.01, "{}", x(8));
        let dots = |line: usize| {
            let run = layout.runs.iter().find(|run| run.line == line && run.text.len() > 5).unwrap();
            run.glyphs.glyphs[0].x
        };
        assert!((dots(0) - 62.0).abs() < 2.1 && (dots(0) - dots(1)).abs() < 0.01, "{} {}", dots(0), dots(1));
    }

    #[test]
    fn stops_and_leaders_go_down_a_column() {
        let stops = vec![TabStop { position: 50.0, align: TabAlign::Right, leader: "中".into() }];
        let own = Paragraph { writing_mode: WritingMode::VerticalRl, ..with_stops("中\t中", stops) };
        let layout = own.layout(&mut fonts());
        let rooms = layout.rooms();
        assert_eq!(rooms, [(0.0, 10.0), (10.0, 10.0), (10.0, 20.0), (20.0, 30.0), (30.0, 40.0), (40.0, 50.0)]);
        // Each stands across the column where the characters of the text do.
        let glyphs = layout.glyphs();
        assert_eq!((glyphs[3].x, glyphs[3].y - glyphs[2].y), (glyphs[0].x, 10.0));
    }

    #[test]
    fn a_text_held_takes_its_own_stops() {
        let mut fonts = fonts();
        let own = with_stops("a\tb", vec![stop(60.0, TabAlign::Left)]);
        let mut held = ShapedParagraph::new(own.clone());
        assert_eq!(held.measure(None, &mut fonts), None);
        assert_eq!(held.layout(None, &mut fonts).width, 66.0);
        // One that shapes alike and goes on to others.
        let other = Paragraph { tab_stops: vec![stop(30.0, TabAlign::Left)], ..own };
        assert_eq!(other.layout(&mut fonts).width, 36.0);
        assert_eq!(held.layout(None, &mut fonts).width, 66.0);
    }

    #[test]
    fn a_justified_line_opens_past_its_stops_alone() {
        let own = Paragraph {
            width: Some(100.0),
            align: Align::Justify,
            ..with_stops("a a\tb b b aaaaaaa", vec![TabStop { position: 40.0, align: TabAlign::Left, leader: ".".into() }])
        };
        assert_eq!((at(&own, 'a')[..2].to_vec(), at(&own, 'b')), (vec![0.0, 9.0], vec![40.0, 67.0, 94.0]));
        assert_eq!(own.layout(&mut fonts()).lines[0].width, 100.0);
        let from_the_right = Paragraph { direction: Some(crate::Direction::Rtl), ..own.clone() };
        assert_eq!(at(&from_the_right, 'b'), [0.0, 27.0, 54.0]);
        // Stops as far apart as a size says move with their line.
        let plain = Paragraph { tab_stops: Vec::new(), ..own };
        assert!(at(&plain, 'a')[1] > 9.0);
    }

    #[test]
    fn a_tab_with_nothing_after_it_is_a_rule_where_it_does_not_hang() {
        let stops = vec![TabStop { position: 60.0, align: TabAlign::Right, leader: ".".into() }];
        for (text_wrap_mode, glyphs) in [(TextWrapMode::Nowrap, 15), (TextWrapMode::Wrap, 2)] {
            let mut own = with_stops("a\t", stops.clone());
            own.style.text_wrap_mode = text_wrap_mode;
            assert_eq!(own.layout(&mut fonts()).glyphs().len(), glyphs, "{text_wrap_mode:?}");
        }
    }
}
