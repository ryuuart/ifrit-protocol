//! The pieces of a text: what is between two places a line may break, each
//! measured as it is where the lines it is on come to stand.

use std::ops::Range;

use parley::BreakReason;

use crate::adjust::{Adjustments, Half};
use crate::bounds::{Gives, is_letter};
use crate::hanging::Outermost;
use crate::justify::is_separator;
use crate::narrowing::Widened;
use crate::paragraph::{Ink, kept_together};
use crate::{Paragraph, hanging, hyphen, unicode};

/// The text between two places a line may break.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Piece {
    /// The bytes it is between, and the one its marks end at, white space
    /// alone being past it.
    pub(crate) start_byte: usize,
    pub(crate) marks_end: usize,
    pub(crate) end: usize,
    /// How wide all the text before it is.
    pub(crate) ahead: f64,
    /// How many characters it holds, its trailing white space included.
    pub(crate) characters: u32,
    /// How wide its marks are when another piece follows on its line.
    pub(crate) marks: f32,
    /// How wide the white space after its marks is: room a line takes
    /// only when another piece follows on it.
    pub(crate) space: f32,
    /// How much of the white space that ends its paragraph is part of the line
    /// where there is room for it.
    pub(crate) trailing: f32,
    /// How wide it is with the white space after its marks when it starts a line
    /// that another piece follows on, how wide its marks are when it ends one
    /// that another is before it on, and how wide when it is a line alone. Where
    /// it ends at a soft hyphen with text to come, the last two include the
    /// hyphen Parley ends the line with.
    pub(crate) starting: Edge,
    pub(crate) ending: Edge,
    pub(crate) alone: Edge,
    /// The mark it starts with and the one its marks end with, where either
    /// is another width at a line's edge. `ending` and `alone` have the last one
    /// whole.
    pub(crate) start: Option<Half>,
    pub(crate) end_mark: Option<Half>,
    /// How much wider than Parley's the hyphen is that is shaped for it, of
    /// which `ending` and `alone` include all.
    pub(crate) hyphen: f32,
    /// How much wider than Parley's its letters are inside a line, where they
    /// are set in another width than their face's.
    pub(crate) widened: f32,
    /// How wide the bracket or quote it starts with is, and the bracket or
    /// quote, the stop or comma, its marks end with, each zero for none:
    /// what may hang past the edges of a line.
    pub(crate) opens: f32,
    pub(crate) closes: f32,
    pub(crate) stops: f32,
    /// Whether it ends where a word may break.
    pub(crate) broken: bool,
    /// Whether it ends within a word that is broken only where no line has
    /// room for it.
    pub(crate) within: bool,
    /// Its first character and its last, the space after it not among them. One
    /// that breaks a word ends in a hyphen, whatever is drawn for one.
    pub(crate) first: Outermost,
    pub(crate) final_mark: Outermost,
    /// Whether a line must end after it.
    pub(crate) last: bool,
    /// What of it gives where a line that holds it is justified: its spaces are
    /// what is between it and the next. And the size of its last letter, where
    /// nothing is between that and the next.
    pub(crate) gives: Gives,
    pub(crate) joint: f32,
}

/// A piece as it is measured at an edge of a line.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Edge {
    /// How wide it is, and how much of that is over what Parley has it, for
    /// letters set in another width than their face's.
    pub(crate) width: f32,
    pub(crate) widened: f32,
}

/// How far each cluster of some lines advances, by the byte it starts at, in the
/// order of the text, and how much of that is over what Parley has it.
struct Advances(Vec<(usize, f32, f32)>);

impl Advances {
    fn of<'a>(lines: impl Iterator<Item = parley::Line<'a, Ink>>, text: &str, scaled: bool) -> Self {
        let mut clusters = Vec::new();
        for line in lines {
            let widened = if scaled { Widened::of(&line, text) } else { Widened::default() };
            clusters.extend(line.runs().flat_map(|run| run.clusters().collect::<Vec<_>>()).map(|cluster| {
                let start = cluster.text_range().start;
                let by = widened.at(start);
                (start, cluster.advance() + by, by)
            }));
        }
        clusters.sort_by_key(|(start, ..)| *start);
        Self(clusters)
    }

    /// Those that start at the bytes in `bytes`.
    fn clusters(&self, bytes: &Range<usize>) -> &[(usize, f32, f32)] {
        let from = self.0.partition_point(|(start, ..)| *start < bytes.start);
        let to = self.0.partition_point(|(start, ..)| *start < bytes.end);
        &self.0[from..to.max(from)]
    }

    /// How far those advance together.
    fn within(&self, bytes: &Range<usize>) -> Edge {
        self.clusters(bytes).iter().fold(Edge::default(), |all, (_, advance, by)| Edge { width: all.width + advance, widened: all.widened + by })
    }
}

impl Piece {
    /// Whether it is no wider than nothing inside a line, so that a line does not
    /// end after it alone.
    pub(crate) fn is_weightless(&self) -> bool {
        !self.last && self.marks + self.space == 0.0
    }

    /// Whether it is another width where it starts a line than `inside` one, by
    /// how its clusters advance on a line of its own. What only its end is given
    /// or loses there is with its last, or with the letter before its hyphen.
    fn starts_otherwise(&self, inside: &Advances, alone: &Advances) -> bool {
        if self.is_weightless() {
            return false;
        }
        let (inside, alone) = (inside.clusters(&(self.start_byte..self.end)), alone.clusters(&(self.start_byte..self.end)));
        let end = if self.broken { 2 } else { 1 };
        let own = alone.len().saturating_sub(end).max(1);
        inside.iter().zip(alone).take(own).any(|((_, one, _), (_, other, _))| (one - other).abs() > 0.001)
    }
}

/// Every piece of the shaped text, measured as it is inside a line and as
/// it is at a line's edges.
///
/// Parley reshapes the edges of a line, so a piece set alone on a line can
/// measure otherwise than the same piece inside one: shaping across the
/// joints with the pieces beside it is lost, and a piece that ends at a soft
/// hyphen gains the hyphen. Each piece is therefore measured twice, and in a
/// text with one that starts a line otherwise than it stands inside one, twice
/// more, beside the piece after it and the one before. All count what the
/// `adjustments` give a line that holds it.
pub(crate) fn pieces(set: &mut parley::Layout<Ink>, paragraph: &Paragraph, adjustments: &mut Adjustments) -> Vec<Piece> {
    let text = paragraph.text.as_str();
    // 1. Set the text with no breaks chosen, so every piece is shaped
    //    joined to its neighbours, and note each cluster's first byte and
    //    advance.
    set.break_all_lines(None);
    let scaled = adjustments.is_scaled();
    let inside = Advances::of(set.lines(), text, scaled);
    // How much of the white space at the end of each paragraph hangs though
    // there is room for it.
    let always: Vec<f32> = set.lines().map(|line| line.metrics().hanging_advance).collect();
    let mut always = always.into_iter().peekable();
    let mut sizes: Vec<(usize, f32, bool)> = Vec::new();
    for line in set.lines() {
        for run in line.runs() {
            let (size, upright) = (run.font_size(), run.is_upright());
            sizes.extend(run.clusters().map(|cluster| (cluster.text_range().start, size, upright)));
        }
    }
    sizes.sort_by_key(|(start, ..)| *start);
    // What of a stretch gives, and the size of the last letter in it.
    let gives = |bytes: Range<usize>| -> (Gives, f32) {
        let (mut gives, mut before) = (Gives::default(), 0.0);
        let from = sizes.partition_point(|(start, ..)| *start < bytes.start);
        for ((start, advance, _), (_, size, upright)) in inside.0[from..].iter().zip(&sizes[from..]) {
            let Some(character) = text[*start..].chars().next().filter(|_| *start < bytes.end) else {
                break;
            };
            if *advance <= 0.0 {
                continue;
            }
            gives.spaces += if is_separator(character) { *advance } else { 0.0 };
            gives.glyphs += if !upright && is_letter(character) { *advance } else { 0.0 };
            gives.letters += if is_letter(character) { before } else { 0.0 };
            before = if is_letter(character) { *size } else { 0.0 };
        }
        (gives, before)
    };
    let mut clusters: Vec<(usize, f32)> = inside.0.iter().map(|(start, advance, _)| (*start, *advance)).collect();
    // The room of a pair is with the first of the two, so it counts where the
    // other is on the line as well.
    for kern in adjustments.kerns() {
        if let Some(first) = clusters.partition_point(|(start, _)| *start < kern.between).checked_sub(1) {
            clusters[first].1 += kern.by;
        }
    }
    for (before, by) in adjustments.openings() {
        if let Some(own) = clusters.partition_point(|(start, _)| *start < before).checked_sub(1) {
            clusters[own].1 += by;
        }
    }
    let joined = |bytes: std::ops::Range<usize>| -> f32 {
        let from = clusters.partition_point(|(start, _)| *start < bytes.start);
        let to = clusters.partition_point(|(start, _)| *start < bytes.end);
        clusters[from..to].iter().map(|(_, advance)| advance).sum()
    };
    // How wide everything before each cluster is, and the text whole.
    let mut widths = Vec::with_capacity(clusters.len() + 1);
    widths.push(0.0_f64);
    for (_, advance) in &clusters {
        widths.push(widths[widths.len() - 1] + f64::from(*advance));
    }
    let ahead = |byte: usize| widths[clusters.partition_point(|(start, _)| *start < byte)];
    adjustments.measure_tabs(clusters.iter().map(|(start, _)| *start).chain([text.len()]), ahead);
    let adjustments = &*adjustments;

    // 2. Break the text at every place a line may break, so every piece is
    //    a line of its own, ended as Parley ends a line there.
    let parts = parts(set, paragraph, &inside);
    let mut pieces: Vec<Piece> = set
        .lines()
        .zip(parts)
        .map(|(line, Part { range, within, last, hanging })| {
            let piece = text.get(range.clone()).unwrap_or_default();
            let marks = piece.trim_end();
            let marks_end = range.start + marks.len();
            let edge = |character: Option<char>, start: usize, hangs: fn(char) -> bool| match character {
                Some(character) if hangs(character) => joined(start..start + character.len_utf8()),
                _ => 0.0,
            };
            let (first, end) = (marks.chars().next(), marks.chars().next_back());
            let end_start = marks_end - end.map_or(0, char::len_utf8);
            let half = |character: Option<char>, start: usize| character.and_then(|_| adjustments.half_at(start));
            let end_mark = half(end, end_start);
            // A mark that met the one after it has its blank half back.
            let back = end_mark.filter(|mark| mark.halved).map_or(0.0, |mark| mark.by);
            let widened = if scaled { Widened::of(&line, text) } else { Widened::default() };
            // A hyphen shaped for the piece stands in place of Parley's.
            let hyphen = adjustments.hyphen_after(&range).map_or(0.0, |hyphen| {
                let clusters = line.runs().flat_map(|run| run.clusters().collect::<Vec<_>>());
                let own = clusters.filter(|cluster| cluster.text_range().start == hyphen.at);
                hyphen.width - own.map(|cluster| cluster.advance()).sum::<f32>() - widened.at(hyphen.at)
            });
            let (gives, joint) = gives(range.clone());
            let alone = Edge {
                width: line.metrics().advance - hanging + widened.set + adjustments.given_within(&range) + hyphen + back,
                widened: widened.set,
            };
            let (marks, space) = (joined(range.start..marks_end), joined(marks_end..range.end));
            let widened = inside.within(&range).widened;
            let trailing = match always.next_if(|_| last) {
                Some(always) if hanging > always => hanging - always + inside.within(&(marks_end..range.end)).widened,
                _ => 0.0,
            };
            let broken = !last && piece.ends_with(hyphen::SOFT_HYPHEN);
            let final_mark = if broken {
                let own = || line.runs().flat_map(|run| run.clusters().filter(|cluster| cluster.text_range().start == end_start).map(|cluster| cluster.advance()).collect::<Vec<_>>());
                let width = adjustments.hyphen_after(&range).map_or_else(|| own().sum::<f32>(), |hyphen| hyphen.width);
                Outermost { character: Some('-'), width }
            } else {
                Outermost { character: end, width: end.map_or(0.0, |end| joined(end_start..end_start + end.len_utf8())) + back }
            };
            // 3. Take the joined widths from the first setting by the
            //    piece's bytes, and the ending width from this one.
            Piece {
                start_byte: range.start,
                marks_end,
                end: range.end,
                ahead: ahead(range.start),
                characters: piece.chars().count() as u32,
                marks,
                space,
                trailing,
                starting: Edge { width: marks + space, widened },
                ending: alone,
                alone,
                start: half(first, range.start).filter(|mark| mark.halved),
                end_mark,
                hyphen,
                widened,
                opens: edge(first, range.start, hanging::is_opening),
                closes: edge(end, end_start, hanging::is_closing) + if end.is_some_and(hanging::is_closing) { back } else { 0.0 },
                stops: edge(end, end_start, hanging::is_stop) + if end.is_some_and(hanging::is_stop) { back } else { 0.0 },
                broken,
                first: Outermost {
                    character: first,
                    width: first.map_or(0.0, |first| joined(range.start..range.start + first.len_utf8())),
                },
                final_mark,
                within,
                last,
                gives,
                joint,
            }
        })
        .collect();
    // 4. Where shaping reaches over the start of a piece, set them two on a
    //    line, each with the one after it and then each with the one before. A
    //    word that is broken for want of room is mostly whole at an edge, and
    //    what its letters are together is not what they are two by two.
    let alone = Advances::of(set.lines(), text, scaled);
    if pieces.iter().any(|piece| piece.starts_otherwise(&inside, &alone)) {
        let parts = pieces.iter().any(|piece| piece.within);
        for (words, before) in [(false, 0), (false, 1), (true, 0), (true, 1)].into_iter().filter(|(words, _)| *words || parts) {
            measure_in_twos(set, text, &mut pieces, (words, before), &inside, &alone);
        }
    }
    pieces
}

/// What a piece is before it is measured: the bytes it holds, whether it ends
/// within a word broken for want of room, whether a line must end after it, and
/// how far the white space at its end hangs.
struct Part {
    range: Range<usize>,
    within: bool,
    last: bool,
    hanging: f32,
}

/// Breaks the text into lines of a piece each, at every place a line may break.
///
/// Where a word is broken for want of room Parley ends such a line before the
/// characters of no width that follow, such as a soft hyphen or a space with no
/// width, and has no break after them on the line they start. They are a piece of
/// their own where Unicode has a line break after them, so that a line may end
/// there or, where a hyphen has no room, before them.
fn parts(set: &mut parley::Layout<Ink>, paragraph: &Paragraph, inside: &Advances) -> Vec<Part> {
    let text = paragraph.text.as_str();
    set.break_all_lines(Some(0.0));
    let mut parts: Vec<Part> = Vec::new();
    let mut moved = false;
    let mut breaks = None;
    for line in set.lines() {
        let mut part = Part {
            range: line.text_range(),
            within: line.break_reason() == BreakReason::Emergency,
            last: matches!(line.break_reason(), BreakReason::None | BreakReason::Explicit),
            hanging: line.metrics().hanging_advance,
        };
        if let Some(before) = parts.last_mut().filter(|before| before.within) {
            let own = inside.clusters(&part.range);
            let is_white = |at: usize| text[at..].starts_with(char::is_whitespace);
            let start = own.iter().find(|(at, advance, _)| *advance != 0.0 || is_white(*at)).map_or(part.range.end, |(at, ..)| *at);
            if start > part.range.start {
                if text[start..part.range.end].trim_start().is_empty() {
                    moved = true;
                    before.range.end = part.range.end;
                    (before.within, before.last, before.hanging) = (part.within, part.last, part.hanging);
                    continue;
                }
                let breaks = breaks.get_or_insert_with(|| unicode::line_breaks(text).collect::<Vec<_>>());
                let beside = text[..start].chars().next_back().zip(text[start..].chars().next());
                if breaks.binary_search(&start).is_ok()
                    && beside.is_some_and(|(before, after)| !kept_together(&paragraph.kinsoku, before, after))
                {
                    moved = true;
                    let range = std::mem::replace(&mut part.range.start, start)..start;
                    parts.push(Part { range, within: false, last: false, hanging: 0.0 });
                }
            }
        }
        parts.push(part);
    }
    if moved {
        break_after(set, parts.iter().map(|part| text[part.range.clone()].chars().count() as u32));
    }
    parts
}

/// Breaks the text into lines that hold so many characters each.
fn break_after(set: &mut parley::Layout<Ink>, characters: impl Iterator<Item = u32>) {
    let mut breaker = set.break_lines();
    breaker.state_mut().set_layout_max_advance(f32::MAX);
    breaker.state_mut().set_line_max_advance(f32::MAX);
    for characters in characters {
        breaker.break_next_with_length(characters);
    }
    breaker.finish();
}

/// Measures how wide pieces are at the edges of a line that holds several, by
/// setting two on every line, or two whole `words`, the first line of a paragraph
/// holding `before` fewer.
fn measure_in_twos(
    set: &mut parley::Layout<Ink>,
    text: &str,
    pieces: &mut [Piece],
    (words, before): (bool, usize),
    inside: &Advances,
    alone: &Advances,
) {
    let scaled = inside.0.iter().any(|(.., by)| *by != 0.0);
    // 1. The pieces each line is of.
    let mut lines: Vec<Range<usize>> = Vec::new();
    let mut from = 0;
    let mut most = 2 - before;
    let mut held = 0;
    for (index, piece) in pieces.iter().enumerate() {
        held += usize::from(!words || !piece.within);
        if held == most || piece.last {
            lines.push(from..index + 1);
            (from, held) = (index + 1, 0);
            most = if piece.last { 2 - before } else { 2 };
        }
    }
    break_after(set, lines.iter().map(|line| pieces[line.clone()].iter().map(|piece| piece.characters).sum()));
    // 2. What each at an edge is given or loses there.
    let twos = Advances::of(set.lines(), text, scaled);
    for line in lines.iter().filter(|line| line.len() > 1) {
        let starting = &mut pieces[line.start];
        let bytes = starting.start_byte..starting.end;
        let (own, joined) = (twos.within(&bytes), inside.within(&bytes));
        starting.starting = Edge { width: starting.marks + starting.space + own.width - joined.width, widened: own.widened };
        let ending = &mut pieces[line.end - 1];
        let bytes = ending.start_byte..ending.end;
        let (own, other) = (twos.within(&bytes), alone.within(&bytes));
        ending.ending.width = ending.alone.width + own.width - other.width;
        ending.ending.widened = ending.alone.widened + own.widened - other.widened;
    }
}

/// How wide a line of `pieces` is: the first as it is when it starts the line,
/// those after it as they are between others, and the last as it is when it ends
/// the line, its white space hanging. A mark at either end is whole.
pub(crate) fn length(pieces: &[Piece]) -> f32 {
    let start = pieces.first().and_then(|piece| piece.start).map_or(0.0, |mark| mark.by);
    start
        + match pieces {
            [] => 0.0,
            [alone] => alone.alone.width,
            [first, between @ .., last] => {
                first.starting.width + between.iter().map(|piece| piece.marks + piece.space).sum::<f32>() + last.ending.width
            }
        }
}

/// How much of that is over what Parley has it, for letters set in another width
/// than their face's.
pub(crate) fn widened(pieces: &[Piece]) -> f32 {
    match pieces {
        [] => 0.0,
        [alone] => alone.alone.widened,
        [first, between @ .., last] => {
            first.starting.widened + between.iter().map(|piece| piece.widened).sum::<f32>() + last.ending.widened
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::{Fonts, HangingPunctuation, Layout, OverflowWrap, Paragraph, Style, Wrap};

    const EVERY: [Wrap; 3] = [Wrap::Wrap, Wrap::Balance, Wrap::Pretty];

    /// Letters are six wide and a space three, and each of `T`, of an `o`
    /// beside it and of the space before it half a unit less for the other.
    fn kerned(text: &str) -> Paragraph {
        Paragraph::new(text, Style { family: "Sigil Instrument Kerned".into(), size: 10.0, ..Style::default() })
    }

    fn fonts() -> Fonts {
        crate::testing::with_face("Kerned.ttf")
    }

    /// Where each line starts.
    fn starts(layout: &Layout) -> Vec<usize> {
        layout.lines.iter().map(|line| line.text.start).collect()
    }

    #[test]
    fn a_text_is_one_line_at_the_width_it_has_in_one_however_its_face_kerns() {
        let mut fonts = fonts();
        let first = HangingPunctuation { first: true, ..HangingPunctuation::default() };
        for text in ["To", "a To", "oTo ToT oT", "a To a\noToT a"] {
            for (overflow_wrap, wrap, hanging_punctuation, paragraph_spacing) in
                [OverflowWrap::Normal, OverflowWrap::BreakWord].into_iter().flat_map(|overflow| {
                    let ways = EVERY.into_iter().flat_map(|wrap| [HangingPunctuation::default(), first].map(|hangs| (wrap, hangs)));
                    ways.flat_map(move |(wrap, hangs)| [0.0, 3.0].map(|spacing| (overflow, wrap, hangs, spacing)))
                })
            {
                let mut own = Paragraph { wrap, hanging_punctuation, paragraph_spacing, ..kerned(text) };
                own.style.overflow_wrap = overflow_wrap;
                let whole = own.layout(&mut fonts);
                let expected = starts(&whole);
                assert_eq!(expected.len(), text.split('\n').count());
                for width in [whole.width, whole.width.ceil()] {
                    let set = Paragraph { width: Some(width), ..own.clone() }.layout(&mut fonts);
                    assert_eq!(starts(&set), expected, "{width}: {own:?}");
                    let wide = |layout: &Layout| layout.lines.iter().map(|line| line.width).collect::<Vec<_>>();
                    assert_eq!(wide(&set), wide(&whole), "{own:?}");
                }
            }
        }
    }

    #[test]
    fn a_line_chosen_from_pieces_holds_what_one_the_breaker_fills_does() {
        let mut fonts = fonts();
        for overflow_wrap in [OverflowWrap::Normal, OverflowWrap::BreakWord] {
            for text in ["a To oT Too aToToT a To", "ToToToToTo", "To\u{ad}To oT\u{ad}oa ToT"] {
                for tenths in 40..400 {
                    let width = Some(tenths as f32 / 10.0);
                    let mut own = Paragraph { width, ..kerned(text) };
                    own.style.overflow_wrap = overflow_wrap;
                    let hanging_punctuation = HangingPunctuation { first: true, ..HangingPunctuation::default() };
                    let chosen = Paragraph { hanging_punctuation, ..own.clone() };
                    assert_eq!(chosen.layout(&mut fonts).lines, own.layout(&mut fonts).lines, "{text:?} {width:?} {overflow_wrap:?}");
                }
            }
        }
    }
}
