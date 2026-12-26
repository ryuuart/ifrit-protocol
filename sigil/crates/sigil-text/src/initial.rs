//! Initial letters: the first of a paragraph set several lines tall, with the
//! lines beside it made shorter for it.
//!
//! An initial is no part of the text whose lines are broken. It is taken out
//! of it and set as a text of its own, the lines are broken round the room it
//! takes, and it is put back once they are where they stay, by the first of
//! them. What a layout says of bytes, clusters and words is said of the text
//! with its initials in it.

use std::ops::Range;
use std::sync::Arc;

use parley::PositionedLayoutItem;
use sigil_picture::kurbo::Rect;

use crate::annotation::square;
use crate::decoration::extent_within;
use crate::rewriting::Rewritten;
use crate::shaped::Hand;
use crate::{
    DecorationLine, Fonts, Layout, Line, LineHeight, OBJECT, Paragraph, Partial, Span, Style, TextBoxEdge, TextBoxTrim,
    TextDecorationThickness, TextEmphasisStyle, TextOrientation, TextUnderlineOffset, WritingMode, direction, unicode,
};

/// How tall an initial is and how far down it stands, which is a span's own to
/// say. It is heeded where the span starts the text or a paragraph of it, and
/// the span covers all the initial has in it: a letter, or a letter with the
/// quote before it. The names are those of the parts of the CSS
/// `initial-letter` property.
///
/// The span says all else that its initial looks like, but for the size of its
/// type, which is worked out.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct InitialLetter {
    /// How many lines tall it is, one at the least: from the top of the
    /// capitals of one line to the baseline of another.
    pub size: f32,
    pub sink: InitialLetterSink,
}

impl InitialLetter {
    /// An initial `size` lines tall whose top is that of the first line.
    pub fn new(size: f32) -> Self {
        Self { size, sink: InitialLetterSink::Drop }
    }

    /// The value CSS writes as `text`: a number of lines, and with it `drop`,
    /// `raise` or how many lines it sinks to.
    pub fn parse(text: &str) -> Option<Self> {
        let words: Vec<&str> = text.split_whitespace().collect();
        let (size, sink) = match words[..] {
            [size] | [size, "drop"] | ["drop", size] => (size, InitialLetterSink::Drop),
            [size, "raise"] | ["raise", size] => (size, InitialLetterSink::Raise),
            [size, lines] => (size, InitialLetterSink::Lines(lines.parse().ok().filter(|lines| *lines >= 1)?)),
            _ => return None,
        };
        let size = size.parse().ok().filter(|size: &f32| *size >= 1.0 && size.is_finite())?;
        Some(Self { size, sink })
    }

    /// The line it stands on, counted from one.
    fn stands_on(self) -> f32 {
        match self.sink {
            InitialLetterSink::Drop => self.size.floor(),
            InitialLetterSink::Raise => 1.0,
            InitialLetterSink::Lines(lines) => lines.max(1) as f32,
        }
    }
}

/// Which line an initial stands on.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum InitialLetterSink {
    /// As many lines down as it is tall, so that its top is that of the first.
    #[default]
    Drop,
    /// The first, all the rest of it standing over the text.
    Raise,
    /// This many lines down, the first line being one.
    Lines(u32),
}

/// Whether the lines beside an initial go by the shape of its letter. The names
/// are those of the CSS `initial-letter-wrap` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum InitialLetterWrap {
    /// None does: all of them start where its room ends.
    #[default]
    None,
    /// The first does, as is wanted of an A, whose top leans away from it.
    First,
    /// All of them do.
    All,
}

/// How far on either side of what a line is measured from its letters reach,
/// first the side the lines before it are on.
type Reach = (f32, f32);

/// An initial, set, and the room it takes.
#[derive(Debug)]
pub(crate) struct Initial {
    /// Which paragraph of the text it starts.
    pub paragraph: usize,
    /// The bytes it has of the text.
    range: Range<usize>,
    set: Layout,
    /// How far each line beside it is moved off the edge it starts at.
    pub insets: Vec<f32>,
    /// How much of its line it takes.
    pub advance: f32,
    /// The room kept before its first line for what of it is over that.
    pub over: f32,
    /// How far it is from one baseline to the next.
    pub pitch: f32,
    /// From the first line to the one it stands on.
    pub down: f32,
    /// How far its letters reach, and those of the lines beside it.
    reach: (Reach, Reach),
    /// Whether its characters stand in the middle of its line, and are
    /// measured from there.
    centered: bool,
}

impl Initial {
    /// How far down from the top of its first line the lines beside it go.
    pub(crate) fn depth(&self) -> f32 {
        self.down + self.pitch
    }

    /// Where its room starts along a line that starts at `start`, is `length`
    /// long and holds it after an `indent`.
    pub(crate) fn along(&self, start: f32, length: f32, indent: f32, from_the_right: bool) -> f32 {
        if from_the_right { start + length - indent - self.advance } else { start + indent }
    }
}

/// Where an initial stands once the lines are broken.
#[derive(Clone, Copy, Debug)]
pub(crate) struct Stood {
    /// Its place among the initials.
    pub initial: usize,
    /// The first line beside it.
    pub line: usize,
    /// Where its room starts along that.
    pub along: f32,
    /// What its letters are measured from, across it.
    pub zero: f32,
}

/// The initials beside the lines of a text whose lines are all as high, as its
/// paragraphs are broken one after another.
pub(crate) struct Sinking<'a> {
    initials: &'a [Initial],
    /// How far in the first line of a paragraph starts besides, and of the
    /// first of the text.
    indents: (f32, f32),
    spacing: f32,
    paragraph: usize,
    /// The one beside the lines, and how far down from its first line they are.
    beside: Option<(usize, f32)>,
}

/// What a paragraph makes room for before its lines are broken.
#[derive(Default)]
pub(crate) struct Opening {
    /// The one it starts with.
    pub initial: Option<usize>,
    /// The room kept before it.
    pub before: f32,
    /// How far in each of its first lines starts.
    pub insets: Vec<f32>,
}

impl<'a> Sinking<'a> {
    pub(crate) fn new(paragraph: &Paragraph, initials: &'a [Initial]) -> Self {
        let indent = paragraph.text_indent;
        Self {
            initials,
            indents: (indent.of(true, false), indent.of(true, true)),
            spacing: paragraph.paragraph_spacing,
            paragraph: 0,
            beside: None,
        }
    }

    fn indent_of(&self, initial: usize) -> f32 {
        if self.initials[initial].paragraph == 0 { self.indents.1 } else { self.indents.0 }
    }

    /// What the next paragraph makes room for.
    pub(crate) fn opening(&mut self) -> Opening {
        let mut opening = Opening::default();
        let own = self.initials.iter().position(|initial| initial.paragraph == self.paragraph);
        if let Some(own) = own {
            // One stands below the foot of the one before it.
            if let Some((before, from)) = self.beside.take() {
                opening.before = (self.initials[before].depth() - from).max(0.0);
            }
            opening.before += self.initials[own].over;
            opening.initial = Some(own);
            self.beside = Some((own, 0.0));
        }
        let Some((index, from)) = self.beside else {
            return opening;
        };
        let initial = &self.initials[index];
        let past = (from / initial.pitch).round() as usize;
        opening.insets = initial.insets.iter().skip(past).map(|inset| inset + self.indent_of(index)).collect();
        // Its own first line has the indent already.
        if let (Some(_), Some(first)) = (own, opening.insets.first_mut()) {
            *first = initial.insets[0];
        }
        opening
    }

    /// That paragraph is broken into so many `lines`.
    pub(crate) fn broken(&mut self, lines: usize) {
        self.paragraph += 1;
        let spacing = self.spacing;
        self.beside = self.beside.and_then(|(index, from)| {
            let initial = &self.initials[index];
            let from = from + lines as f32 * initial.pitch + spacing;
            (from < initial.depth() - initial.pitch * 0.05).then_some((index, from))
        });
    }
}

/// What is reported of a span that states an initial and is given none.
const STARTS_NOTHING: &str =
    "an initial letter is of one line or more, holds no box and starts the text or a paragraph of it, and is set as the text round it where it is not";

impl Paragraph {
    /// Sets this text as `set` does one that has no initials, and puts those
    /// it has where its lines left room for them.
    pub(crate) fn round_initials(
        &self,
        hand: &mut Hand,
        fonts: &mut Fonts,
        set: impl FnOnce(&Paragraph, &mut Hand, &mut Fonts) -> Layout,
    ) -> Layout {
        let Some((rest, initials)) = self.parted(fonts) else {
            return set(self, hand, fonts);
        };
        hand.make_room_for(initials.clone());
        let layout = set(&rest.paragraph, hand, fonts);
        self.joined_by(&initials, rest.authored(layout))
    }

    pub(crate) fn has_initials(&self) -> bool {
        self.spans.iter().any(|span| span.style.initial_letter.is_some())
    }

    /// The initials of this text and the text without them, for one that has
    /// any.
    fn parted(&self, fonts: &mut Fonts) -> Option<(Rewritten, Arc<[Initial]>)> {
        if !self.has_initials() {
            return None;
        }
        let mut initials: Vec<Initial> = Vec::new();
        for (paragraph, start) in paragraph_starts(&self.text).enumerate() {
            // Of two that start there the later lies over the earlier.
            let stated = self.spans.iter().rev().find_map(|span| {
                let own = self.covered(&span.range).filter(|own| own.start == start)?;
                let text = &self.text[own.clone()];
                let end = own.start + text.find(unicode::is_hard_line_break).unwrap_or(text.len());
                span.style.initial_letter.map(|letter| (own.start..end, letter))
            });
            let heeded = stated.filter(|(range, letter)| {
                letter.size >= 1.0 && letter.size.is_finite() && !range.is_empty() && !self.text[range.clone()].contains(OBJECT)
            });
            if let Some((range, letter)) = heeded {
                initials.push(self.initial(paragraph, range, letter, fonts));
            }
        }
        let heeded = |span: &Span| initials.iter().any(|initial| initial.range.start == span.range.start);
        if self.spans.iter().any(|span| span.style.initial_letter.is_some() && !span.range.is_empty() && !heeded(span)) {
            sigil_core::report_once("text", STARTS_NOTHING);
        }
        if initials.is_empty() {
            return None;
        }
        let mut rest = self.without(initials.iter().map(|initial| initial.range.clone()));
        // What is over an initial and what follows it is not over that alone.
        for (ruby, stated) in rest.paragraph.ruby.iter_mut().zip(&self.ruby) {
            let holds = |own: Range<usize>| !own.is_empty() && initials.iter().any(|initial| own.start < initial.range.end && initial.range.start < own.end);
            if self.covered(&stated.range).is_some_and(holds) {
                sigil_core::report_once("text", "a ruby whose base holds an initial letter is not set");
                ruby.range = 0..0;
            }
        }
        // The letters taken out say which way the text reads too.
        rest.paragraph.direction = self.direction.or_else(|| direction::first_stated(&self.text));
        Some((rest, initials.into()))
    }

    /// The initial `letter` says the bytes in `range` are, set for lines that
    /// run as those of this text do.
    fn initial(&self, paragraph: usize, range: Range<usize>, letter: InitialLetter, fonts: &mut Fonts) -> Initial {
        let pitch = self.pitch(fonts);
        let (lines, down) = ((letter.size - 1.0) * pitch, (letter.stands_on() - 1.0) * pitch);
        // 1. The size of its type. A Han character is as tall as its square
        //    and stands in that of the lines, and a letter as its capitals.
        let style = self.style_of(&range, self.spans.len()).0;
        let text = &self.text[range.clone()];
        let first = text.chars().find(|character| !unicode::is_punctuation(*character)).or(text.chars().next());
        let mode = self.writing_mode;
        let stands = mode.is_vertical() && self.stands();
        let squared = first.is_some_and(unicode::is_ideographic)
            || stands && style.text_orientation == TextOrientation::Upright;
        let beside = capitals("H", &self.style, fonts);
        let size = if squared {
            lines + self.style.size
        } else {
            // A face with an axis for its size has another ratio at another.
            let sized = |size: f32, fonts: &mut Fonts| {
                let own = capitals(text, &Style { size, ..style.clone() }, fonts);
                if own > 0.0 { size * (lines + beside) / own } else { lines + self.style.size }
            };
            let near = sized(self.style.size, fonts);
            sized(near, fonts)
        };
        // 2. The letters, with everything their spans state but what says how
        //    tall they are and where they stand.
        let clipped = |own: Range<usize>| {
            let start = own.start.clamp(range.start, range.end);
            start - range.start..own.end.clamp(start, range.end) - range.start
        };
        let spans = self.spans.iter().map(|span| Span {
            range: self.covered(&span.range).map_or(0..0, clipped),
            style: Partial {
                size: None,
                line_height: None,
                vertical_align: None,
                initial_letter: None,
                text_emphasis_style: None,
                ..span.style.clone()
            },
        });
        // A line under the whole text is as thick under its initial, and as
        // far from the baseline.
        let (place, thickness) = self.place(DecorationLine::Underline, &self.style, fonts);
        let offset = match self.style.text_underline_offset {
            TextUnderlineOffset::Auto if !self.writing_mode.is_vertical() && !self.style.text_underline_position.under => {
                TextUnderlineOffset::Length(place.from)
            }
            stated => stated,
        };
        let own = Paragraph {
            spans: spans.collect(),
            direction: self.direction,
            writing_mode: mode,
            ..Paragraph::new(
                text,
                Style {
                    size,
                    line_height: LineHeight::Multiple(1.0),
                    text_decoration_thickness: TextDecorationThickness::Length(thickness),
                    text_underline_offset: offset,
                    text_emphasis_style: TextEmphasisStyle::None,
                    ..self.style.clone()
                },
            )
        };
        let set = own.layout_held(&mut Hand::default(), fonts);
        let line = set.lines.first();
        // 3. How far the letters reach, from their baseline or the middle of
        //    the column.
        let centered = stands && squared;
        let reach = |size: f32, capitals: f32, centered: bool| match (centered, squared) {
            (true, true) => (size / 2.0, size / 2.0),
            (true, false) => (capitals / 2.0, capitals / 2.0),
            (false, true) => line.map_or((size, 0.0), |line| square(line.ascent, line.descent, size)),
            (false, false) => (capitals, 0.0),
        };
        // A letter on its side in a column whose characters stand is measured
        // from its baseline, and they from their middle.
        let own_reach = reach(size, lines + beside, centered);
        let beside = reach(self.style.size, beside, stands);
        let turned = |(over, under): Reach| if mode == WritingMode::VerticalLr { (under, over) } else { (over, under) };
        let mut initial = Initial {
            paragraph,
            advance: if set.vertical { set.height } else { set.width },
            range,
            insets: Vec::new(),
            over: ((letter.size - letter.stands_on()) * pitch).max(0.0),
            pitch,
            down,
            reach: (turned(own_reach), turned(beside)),
            centered,
            set,
        };
        // 4. Its box is as tall as it reaches, where its face reaches further
        //    and under the foot of it, behind the line after.
        let (zero, over, under) = (f64::from(initial.zero()), f64::from(own_reach.0), f64::from(own_reach.1));
        for ground in initial.set.decorations.iter_mut().filter(|line| line.kind == DecorationLine::Background) {
            ground.rect = if initial.set.vertical {
                Rect { x0: zero - under, x1: zero + over, ..ground.rect }
            } else {
                Rect { y0: zero - over, y1: zero + under, ..ground.rect }
            };
            ground.bars = vec![ground.rect];
            ground.thickness = own_reach.0 + own_reach.1;
        }
        let count = letter.stands_on() as usize;
        initial.insets = match style.initial_letter_wrap {
            InitialLetterWrap::None => vec![initial.advance; count],
            wrap => {
                let tucked = if wrap == InitialLetterWrap::First { 1 } else { count };
                let from_the_right = self.direction.or_else(|| direction::first_stated(&self.text)) == Some(crate::Direction::Rtl);
                let beside = initial.beside_its_ink(mode, from_the_right);
                (0..count).map(|line| if line < tucked { beside(line) } else { initial.advance }).collect()
            }
        };
        initial
    }

    /// Has every initial beside `layout`, whose lines are where they stay, stand
    /// by the first line beside it, and the layout hold it.
    pub(crate) fn stand_initials(&self, layout: &mut Layout, initials: &[Initial], fonts: &mut Fonts) {
        let mut stood = std::mem::take(&mut layout.initials);
        stood.retain(|own| own.line < layout.lines.len());
        if stood.is_empty() {
            return;
        }
        let mode = self.writing_mode;
        let stands = layout.vertical && self.stands();
        let trims = !matches!(self.text_box_trim, TextBoxTrim::None | TextBoxTrim::TrimStart);
        let trimmed = if trims { self.edges(fonts) } else { None };
        // 1. As far as the line it stands on would go, though the text ends
        //    before that.
        let foot = |line: &Line| match (mode, trimmed) {
            (WritingMode::VerticalRl, Some((_, under))) => under,
            (WritingMode::VerticalLr, Some((over, _))) => over,
            (WritingMode::HorizontalTb, Some((_, under))) => under,
            (WritingMode::VerticalRl, None) => line.baseline - line.left,
            (WritingMode::VerticalLr, None) => line.left + line.width - line.baseline,
            (WritingMode::HorizontalTb, None) => line.bottom - line.baseline,
        };
        let far = stood.iter().map(|own| {
            let (line, down) = (&layout.lines[own.line], initials[own.initial].down);
            if mode == WritingMode::VerticalRl { line.baseline - down - foot(line) } else { line.baseline + down + foot(line) }
        });
        match mode {
            WritingMode::HorizontalTb => layout.height = far.fold(layout.height, f32::max),
            WritingMode::VerticalLr => layout.width = far.fold(layout.width, f32::max),
            WritingMode::VerticalRl => {
                let short = far.fold(0.0, f32::min);
                if short < 0.0 {
                    layout.shift(-short, 0.0);
                    layout.width -= short;
                }
            }
        }
        // 2. Its foot on that of the line it stands on.
        for own in &mut stood {
            let (line, initial) = (&layout.lines[own.line], &initials[own.initial]);
            let zero = if stands { line.middle } else { line.baseline };
            let off = initial.reach.1.1 + initial.down - initial.reach.0.1;
            own.zero = if mode == WritingMode::VerticalRl { zero - off } else { zero + off };
        }
        layout.initials = stood;
    }

    /// `layout`, which says all it does of this text, with those of the
    /// `initials` that stand beside its lines in it.
    fn joined_by(&self, initials: &[Initial], mut layout: Layout) -> Layout {
        let mut stood = std::mem::take(&mut layout.initials);
        stood.sort_by_key(|own| own.line);
        for own in &stood {
            let initial = &initials[own.initial];
            let mut set = initial.set.clone();
            let zero = initial.zero();
            let (across, down) = if set.vertical { (own.zero - zero, own.along) } else { (own.along, own.zero - zero) };
            set.move_runs(across, down);
            for run in &mut set.runs {
                run.line = own.line;
                run.text.iter_mut().for_each(|byte| *byte += initial.range.start);
            }
            for decoration in &mut set.decorations {
                decoration.line = own.line;
            }
            // What is of its byte and of the one after it is of the line it
            // is on.
            layout.lines[own.line].text.start = initial.range.start;
            layout.lines[own.line].text.end = layout.lines[own.line].text.end.max(initial.range.end);
            if let Some(before) = own.line.checked_sub(1) {
                layout.lines[before].text.end = initial.range.start;
            }
            layout.insert_initial(own.line, set.runs, &self.text);
            layout.decorations.extend(set.decorations);
        }
        // A text that is not set from an initial on is not from its first byte.
        let unset = initials.iter().enumerate().filter(|(index, _)| !stood.iter().any(|own| own.initial == *index));
        for (_, initial) in unset {
            if layout.overflow == Some(initial.range.end) {
                layout.overflow = Some(initial.range.start);
            }
            for line in &mut layout.lines {
                if line.text.end == initial.range.end {
                    line.text.end = initial.range.start;
                }
            }
        }
        layout
    }
}

impl Initial {
    /// What its letters are measured from, across its line.
    fn zero(&self) -> f32 {
        self.set.lines.first().map_or(0.0, |line| if self.centered { line.middle } else { line.baseline })
    }

    /// How far in a line beside it starts, by its place among them, that goes
    /// by the ink of the letters as high as those of the line are, and as far
    /// off it as the room after them is.
    fn beside_its_ink(&self, mode: WritingMode, from_the_right: bool) -> impl Fn(usize) -> f32 + '_ {
        let outline = self.set.outline();
        let whole = extent_within(&outline, self.set.vertical, (f64::NEG_INFINITY, f64::INFINITY));
        let zero = self.zero();
        let (own, beside) = self.reach;
        move |line| {
            let top = line as f32 * self.pitch - self.down - beside.0 - beside.1 + own.1;
            let bottom = top + beside.0 + beside.1;
            let across = if mode == WritingMode::VerticalRl { (zero - bottom, zero - top) } else { (zero + top, zero + bottom) };
            let met = extent_within(&outline, self.set.vertical, (across.0.into(), across.1.into()));
            let (Some(whole), Some(met)) = (whole, met) else {
                return self.advance;
            };
            let short = if from_the_right { met.0 - whole.0 } else { whole.1 - met.1 };
            self.advance - short as f32
        }
    }
}

/// The byte each paragraph of `text` starts at.
fn paragraph_starts(text: &str) -> impl Iterator<Item = usize> + '_ {
    let ends = text.char_indices().filter(|(_, character)| unicode::is_hard_line_break(*character));
    let ends = ends.map(|(at, character)| at + character.len_utf8());
    // A carriage return and the line feed after it are one break.
    std::iter::once(0).chain(ends.filter(|end| !text[..*end].ends_with('\r') || !text[*end..].starts_with('\n')))
}

/// How tall the capitals are of the face `style` sets `text` in, as the face
/// says, or as the letter H is where it says nothing.
fn capitals(text: &str, style: &Style, fonts: &mut Fonts) -> f32 {
    let set = Paragraph::new(text, style.clone());
    let stated = fonts.shaped(&set, |shaped| {
        shaped.lines(&set).lines().flat_map(|line| line.items()).find_map(|item| match item {
            PositionedLayoutItem::GlyphRun(run) => run.run().font_metrics().cap_height,
            PositionedLayoutItem::InlineBox(_) => None,
        })
    });
    if let Some(stated) = stated.filter(|height| *height > 0.0) {
        return stated;
    }
    let edge = TextBoxEdge { over: crate::OverEdge::Cap, under: crate::UnderEdge::Alphabetic };
    let own = Paragraph { text_box_edge: edge, ..Paragraph::new("", style.clone()) };
    own.edges(fonts).map_or(style.size * 0.7, |edges| edges.0)
}

#[cfg(test)]
mod tests;
