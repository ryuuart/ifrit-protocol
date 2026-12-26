//! Text shaped once and kept, so that setting it again shapes nothing.
//!
//! Shaping reads only a paragraph's text, its style, its spans, the
//! characters kept from a line's edges, the table of the room between kinds of
//! characters, the boxes in its lines, its rubies, which way it reads and
//! whether it is set in columns; those name a shaped text. Everything else a
//! paragraph says (its width, how it wraps, its flow, its alignment and
//! indent, its limits) is applied when the shaped text is broken into
//! lines, which is done again whenever it is set in other lines than last.
//!
//! A shaped text is in somebody's hand, a [`ShapedParagraph`]'s, or it lies
//! idle in the store of the [`Fonts`] it was shaped in, where whoever asks
//! for the same text finds it. Only those that lie idle weigh against what
//! the store may keep: a text that is held is there to be set again anyway.

use std::collections::{BTreeMap, HashMap};
use std::fmt;
use std::hash::{DefaultHasher, Hash, Hasher};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, PoisonError};

use parley::{Alignment, AlignmentOptions, IndentOptions};
use sigil_core::Color;

use crate::{Kinsoku, Mojikumi};
use crate::adjust::Adjustments;
use crate::annotation::ruby::{Base, Reading};
use crate::initial::Initial;
use crate::paragraph::Ink;
use crate::pieces::{Piece, pieces};
use crate::rewriting::Rewritten;
use crate::{Align, Direction, Flow, FontStyle, Fonts, InlineBox, Layout, LineHeight, Paragraph, Partial, Span, Style, TabSize, TextDecorationThickness, TextJustify, TextUnderlineOffset, VerticalAlign};

/// How much the texts that lie idle in one [`Fonts`] may weigh together, in
/// the units a kept text is weighed in. A behavioural constant: it bounds
/// the memory kept, and the texts past it are shaped again when next set.
const BUDGET: usize = 200_000;

/// What a kept text weighs besides its text's bytes: its share of what
/// every kept text holds whatever its length. A behavioural constant: it
/// makes many short texts weigh more than their bytes alone.
pub(crate) const SHARE: usize = 64;

/// A text shaped, with the lines it was last broken into, and the table of
/// its pieces once something has asked for it.
///
/// It is shared by every paragraph that shapes as it does, whatever their
/// widths and alignments, so whoever breaks its lines reads them before
/// letting go of it. The lines Parley broke are known by all that breaking
/// and placing them reads, and found as they are by whoever asks for the
/// same ones next; lines broken any other way are known by nothing.
pub(crate) struct Shaped {
    layout: parley::Layout<Ink>,
    /// What the lines are given once they are broken, which Parley knows
    /// nothing of.
    adjustments: Adjustments,
    broken: Option<Broken>,
    pieces: Option<Vec<Piece>>,
    /// How many times the text was broken by its width alone.
    #[cfg(test)]
    breakings: usize,
}

/// All that Parley reads of a paragraph as it breaks shaped text into lines
/// and places them, numbers by their bits.
#[derive(Clone, Copy, PartialEq, Eq)]
struct Broken {
    width: Option<u32>,
    align: Align,
    last: Option<Align>,
    justify: TextJustify,
    indent: (u32, bool, bool),
}

impl Broken {
    fn of(paragraph: &Paragraph) -> Self {
        Self {
            width: paragraph.width.map(f32::to_bits),
            align: paragraph.align,
            last: paragraph.text_align_last,
            justify: paragraph.text_justify,
            indent: (paragraph.text_indent.length.to_bits(), paragraph.text_indent.hanging, paragraph.text_indent.each_line),
        }
    }
}

impl Shaped {
    fn new(layout: parley::Layout<Ink>, adjustments: Adjustments) -> Self {
        Self {
            layout,
            adjustments,
            broken: None,
            pieces: None,
            #[cfg(test)]
            breakings: 0,
        }
    }

    /// What the rubies of the text stand on.
    pub(crate) fn bases(&self) -> &[Base] {
        self.adjustments.bases()
    }

    /// Whether its lines are given anything Parley does not count as it
    /// breaks them to a `width`, so that only [`Shaped::measured`] says what
    /// fits.
    pub(crate) fn is_adjusted(&self, width: Option<f32>) -> bool {
        !(self.adjustments.is_empty() || width.is_none() && self.adjustments.is_for_breaks_alone())
    }

    /// The text in the lines Parley breaks it into at the width of
    /// `paragraph`, aligned and indented as it says.
    pub(crate) fn lines(&mut self, paragraph: &Paragraph) -> &parley::Layout<Ink> {
        let asked = Broken::of(paragraph);
        if self.broken != Some(asked) {
            self.unbroken(paragraph).break_all_lines(paragraph.width);
            self.broken = Some(asked);
            #[cfg(test)]
            {
                self.breakings += 1;
            }
        }
        &self.layout
    }

    /// The text with the alignment and the indent of `paragraph` set on it,
    /// for the caller to break into lines of its own.
    pub(crate) fn unbroken(&mut self, paragraph: &Paragraph) -> &mut parley::Layout<Ink> {
        self.broken = None;
        paragraph.arrange(&mut self.layout);
        &mut self.layout
    }

    /// The text of `paragraph` shaped, the table of its pieces, measured now if
    /// it has not been yet, and what its lines are given.
    ///
    /// The table is measured with no alignment and no indent set, so it is
    /// the same whatever the paragraph that asks says of either: the line
    /// choosers add the indent themselves. Neither need be set on the layout
    /// afterwards, so the caller sets them before breaking lines.
    pub(crate) fn measured(&mut self, paragraph: &Paragraph) -> (&mut parley::Layout<Ink>, &[Piece], &Adjustments) {
        let Self { layout, adjustments, broken, pieces: table, .. } = self;
        *broken = None;
        let table = table.get_or_insert_with(|| {
            layout.set_alignment(Alignment::Start, AlignmentOptions::default());
            layout.set_text_indent(0.0, IndentOptions::default());
            pieces(layout, paragraph, adjustments)
        });
        (layout, table, adjustments)
    }
}

/// What shaping reads of a paragraph, owned, so a kept text can be
/// confirmed to be the one asked for.
struct Name {
    text: String,
    style: Style,
    spans: Vec<Span>,
    kinsoku: Kinsoku,
    mojikumi: Mojikumi,
    inline_boxes: Vec<InlineBox>,
    vertical: bool,
    direction: Option<Direction>,
    readings: Vec<Reading>,
}

impl Name {
    fn of(paragraph: &Paragraph, readings: Vec<Reading>) -> Self {
        Self {
            text: paragraph.text.clone(),
            style: paragraph.style.clone(),
            spans: paragraph.spans.clone(),
            kinsoku: paragraph.kinsoku.clone(),
            mojikumi: paragraph.mojikumi.clone(),
            inline_boxes: paragraph.inline_boxes.clone(),
            vertical: paragraph.writing_mode.is_vertical(),
            direction: paragraph.direction,
            readings,
        }
    }

    /// Whether `paragraph`, whose rubies are read as `readings`, shapes as this
    /// name says: every input equal, numbers by their bits.
    fn is(&self, paragraph: &Paragraph, readings: &[Reading]) -> bool {
        self.text == paragraph.text
            && self.kinsoku == paragraph.kinsoku
            && self.mojikumi.exact().eq(paragraph.mojikumi.exact())
            && self.inline_boxes == paragraph.inline_boxes
            && self.vertical == paragraph.writing_mode.is_vertical()
            && self.direction == paragraph.direction
            && exact_style(&self.style) == exact_style(&paragraph.style)
            && self.spans.len() == paragraph.spans.len()
            && self.spans.iter().zip(&paragraph.spans).all(|(kept, asked)| exact_span(kept) == exact_span(asked))
            && self.readings.len() == readings.len()
            && self.readings.iter().zip(readings).all(|(kept, asked)| kept.exact() == asked.exact())
    }

    fn weight(&self) -> usize {
        self.readings.iter().map(Reading::weight).sum::<usize>() + self.text.len() + SHARE
    }
}

/// A hash of what shaping reads of `paragraph`, whose rubies are read as
/// `readings`, numbers by their bits.
fn hash_of(paragraph: &Paragraph, readings: &[Reading]) -> u64 {
    let mut hasher = DefaultHasher::new();
    paragraph.text.hash(&mut hasher);
    paragraph.kinsoku.hash(&mut hasher);
    for pair in paragraph.mojikumi.exact() {
        pair.hash(&mut hasher);
    }
    for object in &paragraph.inline_boxes {
        (object.width.to_bits(), object.height.to_bits()).hash(&mut hasher);
    }
    (paragraph.writing_mode.is_vertical(), paragraph.direction).hash(&mut hasher);
    exact_style(&paragraph.style).hash(&mut hasher);
    paragraph.spans.len().hash(&mut hasher);
    for span in &paragraph.spans {
        exact_span(span).hash(&mut hasher);
    }
    for reading in readings {
        reading.exact().hash(&mut hasher);
    }
    hasher.finish()
}

/// Every property of a style as a value that hashes and compares exactly.
/// Naming every field means a property added to [`Style`] is not
/// forgotten here.
pub(crate) fn exact_style(style: &Style) -> impl Hash + Eq + '_ {
    let Style {
        family,
        size,
        weight,
        font_style,
        font_synthesis,
        stretch,
        horizontal_scale,
        line_height,
        letter_spacing,
        word_spacing,
        variations,
        font_optical_sizing,
        font_kerning,
        features,
        text_spacing_trim,
        text_autospace,
        text_autospace_size,
        font_variant_position,
        font_variant_caps,
        font_variant_numeric,
        font_variant_ligatures,
        font_variant_east_asian,
        // All three are written into the text that is shaped.
        hyphenate_limit_chars: _,
        font_variant_emoji: _,
        text_transform: _,
        lang,
        line_break,
        word_break,
        overflow_wrap,
        hyphenate_character,
        text_wrap_mode,
        white_space_collapse,
        tab_size,
        text_orientation,
        // What is set across a column is shaped apart, and the text it is
        // left out of is another text.
        text_combine_upright: _,
        font_smooth,
        color,
        // Lines are drawn under, over and through text that is set already.
        text_decoration_line: _,
        text_decoration_color: _,
        text_decoration_style: _,
        text_decoration_thickness: _,
        text_underline_offset: _,
        text_underline_position: _,
        text_decoration_skip_ink: _,
        // What shaping reads of them is read with each ruby, and which side an
        // annotation is on is not.
        ruby_position: _,
        ruby_align: _,
        ruby_overhang: _,
        text_emphasis_style: _,
        text_emphasis_color: _,
        text_emphasis_position: _,
        // An initial is another text, set beside this one.
        initial_letter_wrap: _,
    } = style;
    (
        (family.as_str(), size.to_bits(), weight.to_bits(), exact_font_style(*font_style), *font_synthesis, stretch.to_bits()),
        horizontal_scale.to_bits(),
        (exact_line_height(*line_height), letter_spacing.to_bits(), word_spacing.to_bits()),
        (variations.as_str(), *font_optical_sizing, *font_kerning, features.as_str(), *text_spacing_trim),
        (*text_autospace, text_autospace_size.to_bits(), hyphenate_character),
        (*word_break, *overflow_wrap, *text_wrap_mode, *white_space_collapse, exact_tab_size(*tab_size)),
        (*font_variant_caps, *font_variant_numeric, *font_variant_ligatures, *font_variant_east_asian),
        (*font_variant_position, lang.as_str(), *line_break, *text_orientation, *font_smooth, exact_color(*color)),
    )
}

/// What of a style is written into a text before it is shaped, or drawn on it
/// afterwards, as a value that hashes and compares exactly: what
/// [`exact_style`] leaves out, but for what is said of rubies.
pub(crate) fn exact_look(style: &Style) -> impl Hash + Eq + '_ {
    let thickness = match style.text_decoration_thickness {
        TextDecorationThickness::Auto => (0, 0),
        TextDecorationThickness::Length(length) => (1, length.to_bits()),
        TextDecorationThickness::Percentage(percentage) => (2, percentage.to_bits()),
    };
    let offset = match style.text_underline_offset {
        TextUnderlineOffset::Auto => (0, 0),
        TextUnderlineOffset::Length(length) => (1, length.to_bits()),
        TextUnderlineOffset::Percentage(percentage) => (2, percentage.to_bits()),
    };
    (
        (style.font_variant_emoji, style.text_transform, style.text_combine_upright, style.hyphenate_limit_chars),
        (style.text_decoration_line, style.text_decoration_color.map(exact_color), style.text_decoration_style),
        (thickness, offset, style.text_underline_position, style.text_decoration_skip_ink),
        style.initial_letter_wrap,
    )
}

/// Every property of a span as a value that hashes and compares exactly.
fn exact_span(span: &Span) -> impl Hash + Eq + '_ {
    let Partial {
        family,
        size,
        weight,
        font_style,
        font_synthesis,
        stretch,
        horizontal_scale,
        line_height,
        letter_spacing,
        word_spacing,
        variations,
        font_optical_sizing,
        font_kerning,
        features,
        text_spacing_trim,
        text_autospace,
        text_autospace_size,
        font_variant_position,
        font_variant_caps,
        font_variant_numeric,
        font_variant_ligatures,
        font_variant_east_asian,
        // All three are written into the text that is shaped.
        hyphenate_limit_chars: _,
        font_variant_emoji: _,
        text_transform: _,
        lang,
        line_break,
        word_break,
        overflow_wrap,
        hyphenate_character,
        text_wrap_mode,
        white_space_collapse,
        tab_size,
        text_orientation,
        // What is set across a column is shaped apart, and the text it is
        // left out of is another text.
        text_combine_upright: _,
        font_smooth,
        color,
        // Lines are drawn under, over and through text that is set already.
        text_decoration_line: _,
        text_decoration_color: _,
        text_decoration_style: _,
        text_decoration_thickness: _,
        text_underline_offset: _,
        text_underline_position: _,
        text_decoration_skip_ink: _,
        // What shaping reads of them is read with each ruby, and which side an
        // annotation is on is not.
        ruby_position: _,
        ruby_align: _,
        ruby_overhang: _,
        text_emphasis_style: _,
        text_emphasis_color: _,
        text_emphasis_position: _,
        // An initial is another text, set beside this one.
        initial_letter_wrap: _,
        initial_letter: _,
        // It is painted under text that is set already.
        background: _,
        vertical_align,
    } = &span.style;
    (
        (span.range.start, span.range.end),
        (family.as_deref(), size.map(f32::to_bits), weight.map(f32::to_bits), font_style.map(exact_font_style), *font_synthesis, stretch.map(f32::to_bits)),
        horizontal_scale.map(f32::to_bits),
        (line_height.map(exact_line_height), letter_spacing.map(f32::to_bits), word_spacing.map(f32::to_bits)),
        (variations.as_deref(), *font_optical_sizing, *font_kerning, features.as_deref()),
        (*text_autospace, text_autospace_size.map(f32::to_bits), hyphenate_character),
        (*text_spacing_trim, lang.as_deref(), *line_break, *text_orientation, *font_smooth),
        (*word_break, *overflow_wrap, *text_wrap_mode, *white_space_collapse, tab_size.map(exact_tab_size)),
        (*font_variant_caps, *font_variant_numeric, *font_variant_ligatures, *font_variant_east_asian),
        (color.map(exact_color), *font_variant_position, vertical_align.map(exact_vertical_align)),
    )
}

fn exact_font_style(style: FontStyle) -> (u8, u32) {
    match style {
        FontStyle::Normal => (0, 0),
        FontStyle::Italic => (1, 0),
        FontStyle::Oblique(degrees) => (2, degrees.to_bits()),
    }
}

fn exact_tab_size(size: TabSize) -> (u8, u32) {
    match size {
        TabSize::Spaces(spaces) => (0, spaces.to_bits()),
        TabSize::Length(length) => (1, length.to_bits()),
    }
}

fn exact_line_height(height: LineHeight) -> (u8, u32) {
    match height {
        LineHeight::Normal => (0, 0),
        LineHeight::Multiple(multiple) => (1, multiple.to_bits()),
        LineHeight::Length(length) => (2, length.to_bits()),
    }
}

fn exact_vertical_align(align: VerticalAlign) -> (u8, u32) {
    match align {
        VerticalAlign::Raised(distance) => (0, distance.to_bits()),
        VerticalAlign::Percentage(percentage) => (1, percentage.to_bits()),
        VerticalAlign::Sub => (2, 0),
        VerticalAlign::Super => (3, 0),
        VerticalAlign::TextTop => (4, 0),
        VerticalAlign::TextBottom => (5, 0),
        VerticalAlign::Middle => (6, 0),
        VerticalAlign::Top => (7, 0),
        VerticalAlign::Bottom => (8, 0),
    }
}

fn exact_color(color: Color) -> [u32; 4] {
    [color.r.to_bits(), color.g.to_bits(), color.b.to_bits(), color.a.to_bits()]
}

/// A shaped text under its name, with how many hold it.
struct Kept {
    hash: u64,
    name: Name,
    shaped: Mutex<Shaped>,
    holders: AtomicUsize,
}

/// The texts nobody holds any more, for their store to take note of. Whoever
/// lets go of one last leaves it here, from whatever thread.
type LetGo = Mutex<Vec<Arc<Kept>>>;

/// A shaped text in somebody's hand. The store lets go of none that is held.
struct Held {
    kept: Arc<Kept>,
    /// Of the store the text is in, which it goes back to.
    let_go: Arc<LetGo>,
}

impl Held {
    fn new(kept: &Arc<Kept>, let_go: &Arc<LetGo>) -> Self {
        kept.holders.fetch_add(1, Ordering::Relaxed);
        Self { kept: Arc::clone(kept), let_go: Arc::clone(let_go) }
    }
}

impl Drop for Held {
    fn drop(&mut self) {
        if self.kept.holders.fetch_sub(1, Ordering::AcqRel) == 1 {
            self.let_go.lock().unwrap_or_else(PoisonError::into_inner).push(Arc::clone(&self.kept));
        }
    }
}

/// A text in the store, and when it was last let go of, or `None` while it
/// is held.
struct Entry {
    kept: Arc<Kept>,
    idle: Option<u64>,
}

/// The shaped texts of one [`Fonts`].
///
/// What identifies one is its [`Name`], and a font that is registered makes
/// all of them stale, so the `Fonts` they are of then starts a store anew. One
/// installed on the machine later is not seen by it. A text lives for as long
/// as it is held, and once nobody holds it until texts let go of since weigh
/// more than the budget. Those go, the one let go of longest ago first, only
/// as another text is shaped: a page that changes to texts it showed a
/// moment before lets go of as many as it finds, and shapes none.
#[derive(Default)]
pub(crate) struct Store {
    kept: HashMap<u64, Vec<Entry>>,
    /// The hash every idle text is under, by when it was let go of. Its
    /// first entry is the one let go of longest ago, so letting that go
    /// reads one entry however many texts are kept.
    order: BTreeMap<u64, u64>,
    /// What the idle texts weigh together.
    weight: usize,
    /// Counts every letting go, so a later one has a larger `idle`.
    clock: u64,
    let_go: Arc<LetGo>,
    /// How many texts the store has shaped.
    #[cfg(test)]
    pub(crate) built: usize,
}

impl Store {
    /// The text `paragraph` names, held for the caller, or `None` where the
    /// store has none.
    fn find(&mut self, hash: u64, paragraph: &Paragraph, readings: &[Reading]) -> Option<Held> {
        // 1. Of the texts whose name hashes alike, the one whose name is
        //    exactly the paragraph's.
        let entry = self.kept.get_mut(&hash)?.iter_mut().find(|entry| entry.kept.name.is(paragraph, readings))?;
        // 2. Held, it weighs nothing.
        if let Some(idle) = entry.idle.take() {
            self.order.remove(&idle);
            self.weight -= entry.kept.name.weight();
        }
        Some(Held::new(&entry.kept, &self.let_go))
    }

    /// Keeps a text shaped just now, held for the caller, and lets those let
    /// go of longest ago go until the rest are within the budget.
    fn keep(&mut self, hash: u64, name: Name, shaped: Shaped) -> Held {
        #[cfg(test)]
        {
            self.built += 1;
        }
        let kept = Arc::new(Kept { hash, name, shaped: Mutex::new(shaped), holders: AtomicUsize::new(0) });
        let held = Held::new(&kept, &self.let_go);
        self.kept.entry(hash).or_default().push(Entry { kept, idle: None });
        while self.weight > BUDGET {
            let Some((idle, hash)) = self.order.pop_first() else {
                break;
            };
            if let Some(gone) = self.remove(hash, |entry| entry.idle == Some(idle)) {
                self.weight -= gone.kept.name.weight();
            }
        }
        held
    }

    /// Takes note of the texts let go of since it was last asked.
    fn note(&mut self) {
        let let_go = std::mem::take(&mut *self.let_go.lock().unwrap_or_else(PoisonError::into_inner));
        for kept in let_go {
            // One let go of as another thread asked for it is held again,
            // and is left here anew once it is not.
            if kept.holders.load(Ordering::Acquire) > 0 {
                continue;
            }
            let (hash, weight) = (kept.hash, kept.name.weight());
            // 1. A text heavier than the whole budget would push out
            //    everything and still not fit: it is not kept.
            if weight > BUDGET {
                self.remove(hash, |entry| Arc::ptr_eq(&entry.kept, &kept));
                continue;
            }
            // 2. Any other lies idle, the newest of all.
            let Some(entry) =
                self.kept.get_mut(&hash).and_then(|bucket| bucket.iter_mut().find(|entry| Arc::ptr_eq(&entry.kept, &kept)))
            else {
                continue;
            };
            if entry.idle.is_some() {
                continue;
            }
            self.clock += 1;
            entry.idle = Some(self.clock);
            self.order.insert(self.clock, hash);
            self.weight += weight;
        }
    }

    /// Takes the text `is` says yes to out of those whose name hashes to
    /// `hash`.
    fn remove(&mut self, hash: u64, is: impl FnMut(&Entry) -> bool) -> Option<Entry> {
        let bucket = self.kept.get_mut(&hash)?;
        let at = bucket.iter().position(is)?;
        let gone = bucket.swap_remove(at);
        if bucket.is_empty() {
            self.kept.remove(&hash);
        }
        Some(gone)
    }
}

/// Where whoever sets a paragraph holds its text shaped: nothing until it is
/// first set, and from then on the store is not asked for it.
///
/// One is only ever used with one paragraph, whose shaping does not change.
#[derive(Default)]
pub(crate) struct Hand {
    held: Option<Held>,
    /// The initial letters that stand beside the lines of its text.
    initials: Arc<[Initial]>,
}

impl Hand {
    /// Hands `work` the text of `paragraph` shaped, whose lines are as
    /// whoever read it last left them.
    ///
    /// The text is found in `fonts`, or shaped and kept there, unless the
    /// hand holds it from there already.
    pub(crate) fn shaped<R>(
        &mut self,
        paragraph: &Paragraph,
        fonts: &mut Fonts,
        work: impl FnOnce(&mut Shaped) -> R,
    ) -> R {
        let held = match self.held.take() {
            Some(held) if Arc::ptr_eq(&held.let_go, &fonts.kept.let_go) => held,
            _ => fonts.hold(paragraph),
        };
        let held = self.held.insert(held);
        // A text whose setting panicked has no lines known, and is broken
        // into lines again as any other is.
        work(&mut held.kept.shaped.lock().unwrap_or_else(PoisonError::into_inner))
    }

    pub(crate) fn make_room_for(&mut self, initials: Arc<[Initial]>) {
        self.initials = initials;
    }

    pub(crate) fn initials(&self) -> Arc<[Initial]> {
        self.initials.clone()
    }

    /// One for another text that is set beside the same initials.
    pub(crate) fn beside_the_same(&self) -> Self {
        Self { held: None, initials: self.initials() }
    }
}

impl Fonts {
    /// The text of `paragraph` shaped, as it is kept or as it is shaped now.
    fn hold(&mut self, paragraph: &Paragraph) -> Held {
        self.kept.note();
        let readings = paragraph.readings();
        let hash = hash_of(paragraph, &readings);
        if let Some(held) = self.kept.find(hash, paragraph, &readings) {
            return held;
        }
        let (mut set, mut adjustments) = paragraph.shape(&mut self.context, &mut self.scratch);
        if !readings.is_empty() {
            paragraph.stand_on(&readings, &mut set, &mut adjustments, self);
        }
        self.kept.keep(hash, Name::of(paragraph, readings), Shaped::new(set, adjustments))
    }

    /// Hands `work` the text of `paragraph` shaped, for one that is set once.
    pub(crate) fn shaped<R>(&mut self, paragraph: &Paragraph, work: impl FnOnce(&mut Shaped) -> R) -> R {
        Hand::default().shaped(paragraph, self, work)
    }
}

/// A paragraph that is set at one width after another, with its text shaped
/// in hand.
///
/// The text is asked for in the [`Fonts`] it is first set in, and held for
/// as long as this lives, however many other texts are shaped meanwhile, so
/// no further width shapes anything. The lines it was last broken into are
/// held with it, and are read as they are when they are asked for next: text
/// that was measured at a width is not broken again to be set at it. What it
/// holds is shared with every paragraph whose text and styles are the same.
/// Set in other fonts it holds its text shaped in those instead.
pub struct ShapedParagraph {
    paragraph: Paragraph,
    /// The paragraph as it is set, where that is otherwise than it is written.
    rewritten: Option<Rewritten>,
    hand: Hand,
}

impl ShapedParagraph {
    /// `paragraph`, with nothing shaped until it is first set or measured.
    pub fn new(paragraph: Paragraph) -> Self {
        Self { rewritten: paragraph.rewritten(), paragraph, hand: Hand::default() }
    }

    /// The paragraph, whose `width` is the one it was last set or measured
    /// at.
    pub fn paragraph(&self) -> &Paragraph {
        &self.paragraph
    }

    /// The paragraph set in lines `width` wide, as [`Paragraph::layout`]
    /// sets one of that width.
    pub fn layout(&mut self, width: Option<f32>, fonts: &mut Fonts) -> Layout {
        self.paragraph.width = width;
        match &mut self.rewritten {
            None => self.paragraph.layout_held(&mut self.hand, fonts),
            Some(own) => {
                own.paragraph.width = width;
                let set = own.paragraph.layout_held(&mut self.hand, fonts);
                own.authored(set)
            }
        }
    }

    /// The paragraph set into `flow`, as [`Paragraph::layout_in`] sets it.
    pub fn layout_in(&mut self, fonts: &mut Fonts, flow: &mut dyn Flow) -> Layout {
        match &self.rewritten {
            None => self.paragraph.layout_in_held(&mut self.hand, fonts, flow),
            Some(own) => own.authored(own.paragraph.layout_in_held(&mut self.hand, fonts, flow)),
        }
    }

    /// The width and the height [`ShapedParagraph::layout`] would answer at
    /// `width`, with no glyph read, or `None` where only the layout itself
    /// says them.
    ///
    /// The lines are broken as they are to be set, so the size is the
    /// layout's to the bit. What moves a glyph or a line once its lines are
    /// broken decides the size too, and is not guessed at: text that is
    /// justified, wrapped by breaks chosen over the whole of it, with marks
    /// that hang, with room between its lines or paragraphs, cut back to its
    /// letters, in columns, with an initial letter, of more lines than it may have, with an
    /// ellipsis and a line past the edge, with letters
    /// kerned by their outlines or narrowed, or with hyphens or full-width marks that are
    /// not at the end of a line what its face shapes there.
    pub fn measure(&mut self, width: Option<f32>, fonts: &mut Fonts) -> Option<(f32, f32)> {
        self.paragraph.width = width;
        match &mut self.rewritten {
            None => self.paragraph.measure_held(&mut self.hand, fonts),
            Some(own) => {
                own.paragraph.width = width;
                own.paragraph.measure_held(&mut self.hand, fonts)
            }
        }
    }

    /// The size of the paragraph made as narrow as it goes, and along a column
    /// as short: as wide as the widest part of it that no line breaks within.
    ///
    /// A word that is broken only for want of room is such a part, unless
    /// [`OverflowWrap::Anywhere`](crate::OverflowWrap::Anywhere) has it broken: under
    /// [`OverflowWrap::BreakWord`](crate::OverflowWrap::BreakWord) it counts whole.
    pub fn least_size(&mut self, fonts: &mut Fonts) -> (f32, f32) {
        let least = match self.paragraph.with_words_whole().map(Self::new) {
            Some(mut whole) => whole.widest_part(fonts),
            // Lines of no width say it themselves, where no word is broken in them.
            None => match self.measure(Some(0.0), fonts) {
                Some((width, _)) => width,
                None => self.widest_part(fonts),
            },
        };
        let (width, height) = self.measure(Some(least), fonts).unwrap_or_else(|| {
            let set = self.layout(Some(least), fonts);
            (set.width, set.height)
        });
        // The widest part may be one past the last line that is set.
        if self.paragraph.writing_mode.is_vertical() { (width, height.max(least)) } else { (width.max(least), height) }
    }

    /// How long the longest line is, its indent included, with a line for
    /// every part that is not broken, those past the last it may have too.
    fn widest_part(&mut self, fonts: &mut Fonts) -> f32 {
        let own = self.rewritten.as_ref().map_or(&self.paragraph, |own| &own.paragraph);
        let own = Paragraph { width: Some(0.0), max_lines: None, ellipsis: None, ..own.clone() };
        let set = own.layout_held(&mut self.hand, fonts);
        let inset = set.lines.iter().map(|line| line.inset).fold(0.0, f32::max);
        let long = |line: &crate::Line| {
            let length = if set.vertical { line.bottom - line.top } else { line.width - line.hung };
            length + own.indent_at(&line.text).max(0.0)
        };
        // Any of them may come to stand beside an initial.
        inset + set.lines.iter().map(long).fold(0.0, f32::max)
    }
}

impl fmt::Debug for ShapedParagraph {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("ShapedParagraph").field("paragraph", &self.paragraph).finish_non_exhaustive()
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use super::{BUDGET, Kinsoku, Mojikumi, ShapedParagraph};
    use crate::testing::{self, same_faces};
    use crate::{
        Align, Block, CharacterClass, Exclusions, FontStyle, Fonts, HangingPunctuation, Layout, LineHeight, Paragraph, Partial, Ruby, Span, Style,
        TextBoxTrim, TextIndent, TextJustify, Wrap, WritingMode,
    };

    /// A face of Latin letters, and one of a Han character and a kana, with
    /// the Latin face the default.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn style() -> Style {
        Style {
            family: crate::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.2),
            ..Style::default()
        }
    }

    fn indent(length: f32, hanging: bool) -> TextIndent {
        TextIndent { length, hanging, each_line: true }
    }

    /// A table of the room between a Han character and a letter after it.
    fn between(room: f32) -> Mojikumi {
        Mojikumi::new([(CharacterClass::Ideographs, CharacterClass::Letters, room)])
    }

    /// Where a setting puts its lines.
    #[derive(Clone, Copy, Debug)]
    enum Into {
        Width,
        Block(f32),
        Exclusions,
    }

    fn set(paragraph: &Paragraph, into: Into, fonts: &mut Fonts) -> Layout {
        match into {
            Into::Width => paragraph.layout(fonts),
            Into::Block(height) => paragraph.layout_in(
                fonts,
                &mut Block {
                    width: paragraph.width.unwrap_or(100.0),
                    height: Some(height),
                },
            ),
            Into::Exclusions => {
                let mut flow = Exclusions::new(paragraph.width.unwrap_or(100.0), None);
                flow.exclude(&Rect::new(30.0, 6.0, 55.0, 40.0).to_path(0.1), 2.0);
                paragraph.layout_in(fonts, &mut flow)
            }
        }
    }

    /// Settings of a few texts, each after one that could leave behind what
    /// it must not see: justification, an indent, a hanging indent, a table
    /// of pieces measured under another indent, a flow's line positions, a
    /// limit, the shortened texts an ellipsis is tried with.
    fn settings() -> Vec<(Paragraph, Into)> {
        let hyphenated = crate::hyphenate(
            "Anfractuous extensive typography considers hyphenation carefully, distributing \
             syllables across consecutive lines.\nA second paragraph follows it here.",
            "en-us",
        )
        .unwrap();
        let plain = hyphenated.replace(crate::SOFT_HYPHEN, "");
        let base = Paragraph {
            width: Some(90.0),
            ..Paragraph::new(hyphenated.as_str(), style())
        };
        let red = Span {
            range: 3..30,
            style: Partial {
                color: Some(sigil_core::Color::rgb(1.0, 0.0, 0.0)),
                weight: Some(700.0),
                ..Partial::default()
            },
        };
        let ruby = vec![Ruby { range: 0..4, text: "a long annotation".into(), style: Partial::default() }];
        let with = |change: &dyn Fn(&mut Paragraph)| {
            let mut paragraph = base.clone();
            change(&mut paragraph);
            paragraph
        };
        vec![
            (with(&|p| p.align = Align::Justify), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.width = Some(140.0)), Into::Width),
            (with(&|p| (p.wrap, p.text_indent) = (Wrap::Pretty, indent(-40.0, true))), Into::Width),
            (with(&|p| (p.wrap, p.text_indent) = (Wrap::Pretty, indent(12.0, false))), Into::Width),
            (with(&|p| (p.wrap, p.align) = (Wrap::Pretty, Align::Center)), Into::Width),
            (with(&|p| (p.wrap, p.text_indent, p.align) = (Wrap::Balance, indent(12.0, true), Align::End)), Into::Width),
            (with(&|p| p.text_indent = indent(12.0, true)), Into::Width),
            (with(&|p| p.wrap = Wrap::Pretty), Into::Width),
            (with(&|p| (p.wrap, p.align) = (Wrap::Pretty, Align::Justify)), Into::Width),
            (with(&|p| p.wrap = Wrap::Balance), Into::Width),
            (with(&|p| p.align = Align::Justify), Into::Exclusions),
            (base.clone(), Into::Exclusions),
            (base.clone(), Into::Width),
            (with(&|p| p.ellipsis = Some("…".into())), Into::Block(40.0)),
            (base.clone(), Into::Block(40.0)),
            (with(&|p| (p.max_lines, p.ellipsis) = (Some(3), Some("...".into()))), Into::Width),
            (with(&|p| p.max_lines = Some(3)), Into::Width),
            (with(&|p| (p.wrap, p.max_lines, p.ellipsis) = (Wrap::Pretty, Some(2), Some("...".into()))), Into::Width),
            (with(&|p| p.paragraph_spacing = 5.0), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.width = None), Into::Width),
            (with(&|p| p.writing_mode = WritingMode::VerticalRl), Into::Width),
            (with(&|p| p.writing_mode = WritingMode::VerticalLr), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.spans = vec![red.clone()]), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| (p.text, p.wrap) = (plain.clone(), Wrap::Pretty)), Into::Width),
            (with(&|p| p.wrap = Wrap::Pretty), Into::Width),
            (with(&|p| (p.text, p.writing_mode, p.width) = ("中あ中 ab中あ".into(), WritingMode::VerticalRl, Some(25.0))), Into::Width),
            (with(&|p| (p.text, p.width) = ("中あ中 ab中あ".into(), Some(25.0))), Into::Width),
            (with(&|p| (p.text, p.width) = ("中a中 1中あ".into(), Some(25.0))), Into::Width),
            (with(&|p| (p.text, p.width, p.style.text_autospace) = ("中a中 1中あ".into(), Some(25.0), crate::TextAutospace::NONE)), Into::Width),
            (with(&|p| (p.text, p.width, p.mojikumi) = ("中a中 1中あ".into(), Some(25.0), between(0.25))), Into::Width),
            (with(&|p| (p.text, p.width, p.mojikumi) = ("中a中 1中あ".into(), Some(25.0), between(-0.25))), Into::Width),
            (with(&|p| (p.text, p.width) = ("中a中 1中あ".into(), Some(25.0))), Into::Width),
            (with(&|p| p.align = Align::Justify), Into::Width),
            (with(&|p| p.ruby = ruby.clone()), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| (p.ruby, p.wrap, p.align) = (ruby.clone(), Wrap::Pretty, Align::Justify)), Into::Width),
            (with(&|p| p.ruby = ruby.clone()), Into::Exclusions),
            (with(&|p| p.ruby = ruby.clone()), Into::Block(40.0)),
            (with(&|p| (p.ruby, p.writing_mode) = (ruby.clone(), WritingMode::VerticalRl)), Into::Width),
            (with(&|p| (p.ruby, p.max_lines, p.ellipsis) = (ruby.clone(), Some(2), Some("...".into()))), Into::Width),
            (with(&|p| p.ruby = ruby.clone()), Into::Width),
        ]
    }

    #[test]
    fn a_kept_text_sets_as_a_text_shaped_afresh() {
        let mut kept = fonts();
        for (index, (paragraph, into)) in settings().iter().enumerate() {
            let again = set(paragraph, *into, &mut kept);
            let fresh = set(paragraph, *into, &mut fonts());
            assert!(!fresh.lines.is_empty(), "setting {index} sets nothing");
            assert_eq!(same_faces(again, &fresh), fresh, "setting {index}: {into:?}");
        }
    }

    #[test]
    fn a_text_measures_as_large_as_it_is_set() {
        let texts = [
            "Signal steady, and level",
            "\u{5e9}\u{5dc}\u{5d5}\u{5dd} \u{5e2}\u{5d5}\u{5dc}\u{5dd} abc 12",
            "\u{627}\u{644}\u{633}\u{644}\u{627}\u{645} \u{639}\u{644}\u{64a}\u{643}\u{645}",
            "\u{4e2d}\u{6587}\u{6392}\u{7248}\u{3002}\u{4e2d}\u{3042}\u{4e2d}",
            "\u{e2a}\u{e27}\u{e31}\u{e2a}\u{e14}\u{e35}\u{e0a}\u{e32}\u{e27}\u{e42}\u{e25}\u{e01}",
            "two lines\nand a break at the end \n",
            "trailing   ",
            "",
        ];
        let aligned = [Align::Start, Align::Center, Align::End, Align::Left, Align::Right].into_iter().flat_map(|align| {
            texts.map(|text| Paragraph { align, text_indent: indent(4.0, false), ..Paragraph::new(text, style()) })
        });
        let mut kept = fonts();
        let mut unread = 0;
        for paragraph in settings().into_iter().map(|(paragraph, _)| paragraph).chain(aligned) {
            for width in [Some(0.0), Some(33.3), Some(90.0), None] {
                let paragraph = Paragraph { width, ..paragraph.clone() };
                let measured = ShapedParagraph::new(paragraph.clone()).measure(width, &mut kept);
                let set = paragraph.layout(&mut fonts());
                if let Some((width, height)) = measured {
                    assert_eq!(
                        (width.to_bits(), height.to_bits()),
                        (set.width.to_bits(), set.height.to_bits()),
                        "{paragraph:?}"
                    );
                    unread += 1;
                }
            }
        }
        // Every one of the plain texts and more is answered with no glyph
        // read, and what only the setting knows is not answered.
        assert!(unread >= 5 * texts.len() * 4, "{unread}");
        let base = Paragraph { width: Some(40.0), ..Paragraph::new("aaa bbb ccc ddd", style()) };
        let mut measured = |paragraph: &Paragraph| ShapedParagraph::new(paragraph.clone()).measure(paragraph.width, &mut kept);
        assert!(measured(&base).is_some());
        assert!(measured(&Paragraph { max_lines: Some(2), ..base.clone() }).is_some());
        for paragraph in [
            Paragraph { align: Align::Justify, ..base.clone() },
            Paragraph { text_align_last: Some(Align::Justify), ..base.clone() },
            Paragraph { max_lines: Some(1), ..base.clone() },
            Paragraph { text_box_trim: TextBoxTrim::TrimEnd, ..base.clone() },
            Paragraph { wrap: Wrap::Pretty, ..base.clone() },
            Paragraph { hanging_punctuation: HangingPunctuation { last: true, ..HangingPunctuation::default() }, ..base.clone() },
            Paragraph { paragraph_spacing: 3.0, ..base.clone() },
            Paragraph { line_margin: (1.0, 0.0), ..base.clone() },
            Paragraph { writing_mode: WritingMode::VerticalRl, ..base },
        ] {
            assert_eq!(measured(&paragraph), None, "{paragraph:?}");
        }
    }

    #[test]
    fn a_text_is_shaped_again_only_when_what_shaping_reads_changes() {
        let mut fonts = fonts();
        let base = Paragraph::new("aaa bbb ccc ddd eee", style());
        let built = |paragraph: Paragraph, fonts: &mut Fonts| {
            paragraph.layout(fonts);
            fonts.kept.built
        };
        // The same text at three widths, wrapped every way, aligned and
        // indented every way, is shaped once.
        assert_eq!(built(Paragraph { width: Some(40.0), ..base.clone() }, &mut fonts), 1);
        assert_eq!(built(Paragraph { width: Some(80.0), ..base.clone() }, &mut fonts), 1);
        assert_eq!(built(Paragraph { width: Some(120.0), wrap: Wrap::Pretty, ..base.clone() }, &mut fonts), 1);
        let arranged = Paragraph {
            width: Some(60.0),
            wrap: Wrap::Balance,
            align: Align::Justify,
            text_indent: indent(5.0, true),
            ..base.clone()
        };
        assert_eq!(built(arranged, &mut fonts), 1);
        // Another text, style, span or writing mode is shaped again.
        assert_eq!(built(Paragraph { text: "aaa bbb ccc ddd eeE".into(), ..base.clone() }, &mut fonts), 2);
        let mut bigger = base.clone();
        bigger.style.size = 11.0;
        assert_eq!(built(bigger, &mut fonts), 3);
        let mut recoloured = base.clone();
        recoloured.style.color = sigil_core::Color::rgb(0.0, 0.0, 1.0);
        assert_eq!(built(recoloured, &mut fonts), 4);
        let spanned = Paragraph {
            spans: vec![Span {
                range: 0..3,
                style: Partial {
                    font_style: Some(FontStyle::Italic),
                    ..Partial::default()
                },
            }],
            ..base.clone()
        };
        assert_eq!(built(spanned, &mut fonts), 5);
        let upright = Paragraph {
            writing_mode: WritingMode::VerticalRl,
            ..base.clone()
        };
        assert_eq!(built(upright.clone(), &mut fonts), 6);
        // Columns that stack the other way shape as columns do.
        assert_eq!(built(Paragraph { writing_mode: WritingMode::VerticalLr, ..upright }, &mut fonts), 6);
        assert_eq!(built(base.clone(), &mut fonts), 6);
        // Characters kept from a line's start take breaks away.
        let kept = Paragraph {
            kinsoku: Kinsoku::new("b".chars(), "".chars()),
            ..base.clone()
        };
        assert_eq!(built(kept, &mut fonts), 7);
        // Room between two characters is between them however lines break.
        for (room, shaped) in [(0.25, 8), (0.5, 9), (0.25, 9)] {
            assert_eq!(built(Paragraph { mojikumi: between(room), ..base.clone() }, &mut fonts), shaped, "{room}");
        }
        // Lines under the text, over it and through it shape nothing of it,
        // and once between them the space of the face that says where they
        // stand.
        let mut lined = base;
        lined.style.text_decoration_line = crate::TextDecorationLine { underline: true, overline: true, line_through: true };
        assert_eq!(lined.layout(&mut fonts).decorations.len(), 3);
        assert_eq!(fonts.kept.built, 10);
    }

    /// A text that weighs a quarter of the budget.
    fn quarter(letter: char) -> Paragraph {
        let mut text = String::new();
        while text.len() + super::SHARE + 4 <= BUDGET / 4 {
            text.push_str(&format!("{letter}{letter}{letter} "));
        }
        while text.len() + super::SHARE < BUDGET / 4 {
            text.push(letter);
        }
        Paragraph::new(text, style())
    }

    /// How many texts `fonts` has shaped, and what those nobody holds weigh.
    fn kept(fonts: &mut Fonts) -> (usize, usize) {
        fonts.kept.note();
        (fonts.kept.built, fonts.kept.weight)
    }

    #[test]
    fn the_store_keeps_within_its_budget_and_lets_the_least_recently_used_go() {
        let mut fonts = fonts();
        let (a, b, c, d, e, f) =
            (quarter('a'), quarter('b'), quarter('c'), quarter('d'), quarter('e'), quarter('f'));
        let built = |paragraph: &Paragraph, fonts: &mut Fonts| {
            paragraph.layout(fonts);
            kept(fonts)
        };
        for paragraph in [&a, &b, &c, &d] {
            built(paragraph, &mut fonts);
        }
        assert_eq!(built(&a, &mut fonts), (4, BUDGET));
        // A fifth is one too many, and the next to be shaped pushes out the
        // one used longest ago, which is `b`.
        assert_eq!(built(&e, &mut fonts), (5, BUDGET / 4 * 5));
        for paragraph in [&a, &c, &d, &e] {
            assert_eq!(built(paragraph, &mut fonts).0, 5);
        }
        assert_eq!(built(&f, &mut fonts), (6, BUDGET / 4 * 5));
        for paragraph in [&a, &c, &d, &e, &f] {
            assert_eq!(built(paragraph, &mut fonts).0, 6);
        }
        assert_eq!(built(&b, &mut fonts).0, 7);
        // A text heavier than the whole budget is shaped every time and
        // weighs nothing.
        let heavy = Paragraph::new("f".repeat(BUDGET), style());
        assert_eq!(built(&heavy, &mut fonts), (8, BUDGET));
        assert_eq!(built(&heavy, &mut fonts), (9, BUDGET));
        assert_eq!(built(&b, &mut fonts), (9, BUDGET));
    }

    #[test]
    fn a_text_that_is_held_is_shaped_once_however_many_others_are() {
        let mut fonts = fonts();
        let mut held = ShapedParagraph::new(Paragraph::new("aaa bbb ccc ddd eee", style()));
        for width in 0..40 {
            held.measure(Some(width as f32 * 3.0), &mut fonts);
            held.layout(Some(width as f32 * 5.0), &mut fonts);
        }
        assert_eq!(kept(&mut fonts), (1, 0));
        // Eight others weigh twice the budget between them.
        for letter in 'a'..='h' {
            quarter(letter).layout(&mut fonts);
        }
        assert_eq!(held.layout(Some(47.0), &mut fonts), Paragraph { width: Some(47.0), ..held.paragraph().clone() }.layout(&mut fonts));
        assert_eq!(fonts.kept.built, 9);
        // Nor does one that lives beside it and says the same.
        let mut again = ShapedParagraph::new(held.paragraph().clone());
        again.layout(None, &mut fonts);
        drop(held);
        again.layout(Some(9.0), &mut fonts);
        assert_eq!(fonts.kept.built, 9);
        // Let go of by both, on whatever thread, it weighs as any other
        // does, once.
        let before = kept(&mut fonts).1;
        let weight = again.paragraph().text.len() + super::SHARE;
        std::thread::spawn(move || drop(again)).join().unwrap();
        assert_eq!(kept(&mut fonts), (9, before + weight));
        assert_eq!(kept(&mut fonts), (9, before + weight));
    }

    #[test]
    fn a_page_that_goes_back_to_the_texts_it_showed_before_shapes_none() {
        let mut fonts = fonts();
        // Two pages, each of texts that weigh most of the budget.
        let page = |letter: char| -> Vec<Paragraph> {
            (0..BUDGET * 9 / 10 / (super::SHARE + 8)).map(|index| Paragraph::new(format!("{letter} {index:06}"), style())).collect()
        };
        let pages = [page('a'), page('b')];
        let mut shown: Vec<ShapedParagraph> = Vec::new();
        for turn in 0..6 {
            shown = pages[turn % 2].iter().cloned().map(ShapedParagraph::new).collect();
            for text in &mut shown {
                text.measure(None, &mut fonts);
            }
        }
        assert_eq!(fonts.kept.built, pages[0].len() + pages[1].len());
        drop(shown);
        // The next that is shaped pushes out what does not fit.
        quarter('c').layout(&mut fonts);
        assert!(fonts.kept.weight <= BUDGET, "{}", fonts.kept.weight);
    }

    #[test]
    fn texts_that_share_what_is_shaped_keep_their_own_lines() {
        let base = Paragraph::new("aaa bbb ccc\nddd eee", style());
        let own = [
            (base.clone(), Some(40.0)),
            (Paragraph { align: Align::End, ..base.clone() }, Some(40.0)),
            (Paragraph { align: Align::End, ..base.clone() }, Some(60.0)),
            (Paragraph { text_indent: indent(6.0, false), ..base.clone() }, Some(40.0)),
            (Paragraph { text_indent: indent(6.0, true), ..base.clone() }, Some(40.0)),
            (Paragraph { align: Align::Justify, ..base.clone() }, Some(40.0)),
            (Paragraph { align: Align::Justify, text_align_last: Some(Align::End), ..base.clone() }, Some(40.0)),
            (Paragraph { align: Align::Justify, text_justify: TextJustify::InterCharacter, ..base.clone() }, Some(40.0)),
            (Paragraph { wrap: Wrap::Balance, ..base.clone() }, Some(40.0)),
            (base, None),
        ];
        let mut fonts = fonts();
        let mut held: Vec<ShapedParagraph> =
            own.iter().map(|(paragraph, _)| ShapedParagraph::new(paragraph.clone())).collect();
        // Each is measured and set after every other in turn.
        for step in 1..own.len() {
            for turn in 0..own.len() {
                let at = turn * step % own.len();
                let (paragraph, width) = &own[at];
                let fresh = Paragraph { width: *width, ..paragraph.clone() }.layout(&mut testing::fonts());
                let size = held[at].measure(*width, &mut fonts);
                assert!(size.is_none_or(|size| size == (fresh.width, fresh.height)), "{paragraph:?}");
                assert_eq!(same_faces(held[at].layout(*width, &mut fonts), &fresh), fresh);
                let mut flow = Block { width: 50.0, height: Some(20.0) };
                let into = held[at].layout_in(&mut fonts, &mut flow);
                assert_eq!(into, paragraph.layout_in(&mut fonts, &mut flow));
                assert_eq!(same_faces(held[at].layout(*width, &mut fonts), &fresh), fresh);
            }
        }
        assert_eq!(fonts.kept.built, 1);
    }

    #[test]
    fn lines_broken_once_are_read_again_until_others_are_asked_for() {
        let base = Paragraph::new("aaa bbb ccc ddd eee", style());
        let mut fonts = fonts();
        let [mut held, mut beside] = [(); 2].map(|()| ShapedParagraph::new(base.clone()));
        let breakings = |fonts: &Fonts| {
            let kept: Vec<_> = fonts.kept.kept.values().flatten().collect();
            assert_eq!(kept.len(), 1);
            kept[0].kept.shaped.lock().unwrap().breakings
        };
        // Measured at a width, a text is set at it in the lines it was measured in.
        assert!(held.measure(Some(40.0), &mut fonts).is_some());
        assert_eq!(breakings(&fonts), 1);
        held.layout(Some(40.0), &mut fonts);
        held.layout(Some(40.0), &mut fonts);
        assert_eq!(breakings(&fonts), 1);
        // So is another paragraph that says the same.
        beside.measure(Some(40.0), &mut fonts);
        beside.layout(Some(40.0), &mut fonts);
        assert_eq!(breakings(&fonts), 1);
        // Other lines are broken anew, and those before them when they are asked for again.
        held.layout(Some(60.0), &mut fonts);
        assert_eq!(breakings(&fonts), 2);
        beside.layout(Some(40.0), &mut fonts);
        assert_eq!(breakings(&fonts), 3);
        for (count, change) in [
            Paragraph { align: Align::End, ..base.clone() },
            Paragraph { text_indent: indent(6.0, false), ..base.clone() },
            Paragraph { text_indent: indent(6.0, true), ..base.clone() },
        ]
        .into_iter()
        .enumerate()
        {
            Paragraph { width: Some(40.0), ..change }.layout(&mut fonts);
            assert_eq!(breakings(&fonts), 4 + count);
        }
        // A flow breaks lines of its own, and leaves none to be read again.
        held.layout(Some(40.0), &mut fonts);
        held.layout_in(&mut fonts, &mut Block { width: 40.0, height: None });
        held.layout(Some(40.0), &mut fonts);
        assert_eq!(breakings(&fonts), 8);
    }

    #[test]
    fn a_text_is_set_in_the_fonts_it_is_given_whichever_held_it_before() {
        let (mut one, mut other) = (fonts(), fonts());
        let mut held = ShapedParagraph::new(Paragraph::new("aaa bbb", style()));
        let first = held.layout(None, &mut one);
        let second = held.layout(None, &mut other);
        assert_eq!((one.kept.built, other.kept.built), (1, 1));
        assert_eq!(same_faces(second, &first), first);
        drop((one, other));
        // What it holds outlives the fonts it is from.
        drop(held);
    }
}
