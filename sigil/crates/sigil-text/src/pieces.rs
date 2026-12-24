//! The pieces of a text: what is between two places a line may break, each
//! measured as it is where the lines it is on come to stand.

use std::ops::Range;

use parley::BreakReason;

use crate::adjust::{Adjustments, Half};
use crate::bounds::{Gives, is_letter};
use crate::hanging::Outermost;
use crate::justify::is_separator;
use crate::narrowing::Widened;
use crate::paragraph::Ink;
use crate::{hanging, hyphen};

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
    /// How wide its marks are when it ends a line. Where it ends at a soft
    /// hyphen with text to come, that includes the hyphen Parley ends the
    /// line with.
    pub(crate) ending: f32,
    /// The mark it starts with and the one its marks end with, where either
    /// is another width at a line's edge. `ending` has the last one whole.
    pub(crate) start: Option<Half>,
    pub(crate) end_mark: Option<Half>,
    /// How much wider than Parley's the hyphen is that is shaped for it, of
    /// which `ending` includes all.
    pub(crate) hyphen: f32,
    /// How much wider than Parley's its letters are, where they are set in
    /// another width than their face's: with another piece after it on its
    /// line, and at the end of one.
    pub(crate) widened: (f32, f32),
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

/// Every piece of the shaped text, measured as it is inside a line and as
/// it is at a line's end.
///
/// Parley reshapes the edges of a line, so a piece set alone on a line can
/// measure otherwise than the same piece inside one: shaping across the
/// joint with the next piece is lost, and a piece that ends at a soft
/// hyphen gains the hyphen. Each piece is therefore measured twice. Both
/// count what the `adjustments` give a line that holds it.
pub(crate) fn pieces(set: &mut parley::Layout<Ink>, text: &str, adjustments: &mut Adjustments) -> Vec<Piece> {
    // 1. Set the text with no breaks chosen, so every piece is shaped
    //    joined to its neighbours, and note each cluster's first byte and
    //    advance.
    set.break_all_lines(None);
    let mut clusters: Vec<(usize, f32)> = Vec::new();
    let mut scaled: Vec<(usize, f32)> = Vec::new();
    let mut sizes: Vec<(usize, f32, bool)> = Vec::new();
    for line in set.lines() {
        for run in line.runs() {
            let (size, upright) = (run.font_size(), run.is_upright());
            sizes.extend(run.clusters().map(|cluster| (cluster.text_range().start, size, upright)));
            clusters.extend(run.clusters().map(|cluster| (cluster.text_range().start, cluster.advance())));
        }
        if adjustments.is_scaled() {
            scaled.extend(Widened::of(&line, text).clusters());
        }
    }
    clusters.sort_by_key(|(start, _)| *start);
    sizes.sort_by_key(|(start, ..)| *start);
    for ((_, advance), (_, by)) in clusters.iter_mut().zip(&scaled) {
        *advance += by;
    }
    let joined_wider = |bytes: &Range<usize>| -> f32 {
        let from = scaled.partition_point(|(start, _)| *start < bytes.start);
        scaled[from..].iter().take_while(|(start, _)| *start < bytes.end).map(|(_, by)| by).sum()
    };
    // What of a stretch gives, and the size of the last letter in it.
    let widths = clusters.clone();
    let gives = |bytes: Range<usize>| -> (Gives, f32) {
        let (mut gives, mut before) = (Gives::default(), 0.0);
        let from = widths.partition_point(|(start, _)| *start < bytes.start);
        for ((start, advance), (_, size, upright)) in widths[from..].iter().zip(&sizes[from..]) {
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
    set.break_all_lines(Some(0.0));
    set.lines()
        .map(|line| {
            let range = line.text_range();
            let metrics = line.metrics();
            let piece = text.get(range.clone()).unwrap_or_default();
            let last = matches!(line.break_reason(), BreakReason::None | BreakReason::Explicit);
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
            let widened = if adjustments.is_scaled() { Widened::of(&line, text) } else { Widened::default() };
            // A hyphen shaped for the piece stands in place of Parley's.
            let hyphen = adjustments.hyphen_after(&range).map_or(0.0, |hyphen| {
                let clusters = line.runs().flat_map(|run| run.clusters().collect::<Vec<_>>());
                let own = clusters.filter(|cluster| cluster.text_range().start == hyphen.at);
                hyphen.width - own.map(|cluster| cluster.advance()).sum::<f32>() - widened.at(hyphen.at)
            });
            let (gives, joint) = gives(range.clone());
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
                marks: joined(range.start..marks_end),
                space: joined(marks_end..range.end),
                ending: metrics.advance - metrics.hanging_advance
                    + widened.set
                    + adjustments.given_within(&range)
                    + hyphen
                    + back,
                start: half(first, range.start).filter(|mark| mark.halved),
                end_mark,
                hyphen,
                widened: (joined_wider(&range), widened.set),
                opens: edge(first, range.start, hanging::is_opening),
                closes: edge(end, end_start, hanging::is_closing) + if end.is_some_and(hanging::is_closing) { back } else { 0.0 },
                stops: edge(end, end_start, hanging::is_stop) + if end.is_some_and(hanging::is_stop) { back } else { 0.0 },
                broken,
                first: Outermost {
                    character: first,
                    width: first.map_or(0.0, |first| joined(range.start..range.start + first.len_utf8())),
                },
                final_mark,
                within: line.break_reason() == BreakReason::Emergency,
                last,
                gives,
                joint,
            }
        })
        .collect()
}

/// How wide a line of `pieces` is: every piece but the last as it is when
/// another follows it, and the last as it is when it ends the line, its
/// white space hanging. A mark at either end is whole.
pub(crate) fn length(pieces: &[Piece]) -> f32 {
    let Some((end, before)) = pieces.split_last() else {
        return 0.0;
    };
    // 1. Every piece but the last, joined to the one after it: its marks
    //    and the white space after them.
    let joined = before.iter().map(|piece| piece.marks + piece.space).sum::<f32>();
    // 2. The last piece as it ends the line: its marks, with the hyphen
    //    where a word breaks there, and no white space.
    let start = pieces[0].start.map_or(0.0, |mark| mark.by);
    start + joined + end.ending
}
