//! Line breaks chosen over a whole paragraph.
//!
//! Parley breaks a line at the last place that fits and never looks back.
//! The two other ways here look at the paragraph whole: they measure every
//! piece of text between two places a line may break, choose the breaks
//! from those measures, and hand Parley the lines to make.

use std::ops::Range;

use parley::BreakReason;

use crate::adjust::{Adjustments, Due, Half};
use crate::bounds::{Gives, is_letter};
use crate::hanging::Outermost;
use crate::initial::{Initial, Opening, Sinking, Stood};
use crate::justify::is_separator;
use crate::narrowing::Widened;
use crate::paragraph::Ink;
use crate::shaped::Shaped;
use crate::tabs::{Tabbed, Tabs};
use crate::{HangingEnd, HangingMarks, HangingPunctuation, HyphenateLimitZone, JustificationLimits, Layout, Paragraph, TextIndent, hanging, hyphen};

/// How a paragraph's line breaks are chosen. The names are those of the
/// CSS `text-wrap` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Wrap {
    /// Each line takes all that fits.
    #[default]
    Wrap,
    /// As few lines as that, as near one length as they can be: for a
    /// heading or a caption.
    Balance,
    /// The breaks that leave the least ragged edge, the last line left
    /// out, with no word alone on the last line where that can be helped:
    /// for running text.
    Pretty,
}

/// The text between two places a line may break.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Piece {
    /// The bytes it is between, and the one its marks end at, white space
    /// alone being past it.
    start_byte: usize,
    marks_end: usize,
    end: usize,
    /// How wide all the text before it is.
    ahead: f64,
    /// How many characters it holds, its trailing white space included.
    characters: u32,
    /// How wide its marks are when another piece follows on its line.
    marks: f32,
    /// How wide the white space after its marks is: room a line takes
    /// only when another piece follows on it.
    space: f32,
    /// How wide its marks are when it ends a line. Where it ends at a soft
    /// hyphen with text to come, that includes the hyphen Parley ends the
    /// line with.
    ending: f32,
    /// The mark it starts with and the one its marks end with, where either
    /// is another width at a line's edge. `ending` has the last one whole.
    start: Option<Half>,
    end_mark: Option<Half>,
    /// How much wider than Parley's the hyphen is that is shaped for it, of
    /// which `ending` includes all.
    hyphen: f32,
    /// How much wider than Parley's its letters are, where they are set in
    /// another width than their face's: with another piece after it on its
    /// line, and at the end of one.
    widened: (f32, f32),
    /// How wide the bracket or quote it starts with is, and the bracket or
    /// quote, the stop or comma, its marks end with, each zero for none:
    /// what may hang past the edges of a line.
    opens: f32,
    closes: f32,
    stops: f32,
    /// Whether it ends where a word may break.
    broken: bool,
    /// Whether it ends within a word that is broken only where no line has
    /// room for it.
    within: bool,
    /// Its first character and its last, the space after it not among them. One
    /// that breaks a word ends in a hyphen, whatever is drawn for one.
    first: Outermost,
    final_mark: Outermost,
    /// Whether a line must end after it.
    last: bool,
    /// What of it gives where a line that holds it is justified: its spaces are
    /// what is between it and the next. And the size of its last letter, where
    /// nothing is between that and the next.
    gives: Gives,
    joint: f32,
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
fn length(pieces: &[Piece]) -> f32 {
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

/// What stands at the edges of the lines of one paragraph: the room its
/// indent takes, and the marks that take none because they hang.
#[derive(Clone, Copy)]
struct Edges<'a> {
    /// Which lines start in from the edge, and how far in the last of the
    /// paragraph does besides.
    indent: TextIndent,
    last_indent: f32,
    punctuation: HangingPunctuation,
    marks: &'a HangingMarks,
    /// Whether the paragraph is the text's first, and its last.
    opens_text: bool,
    ends_text: bool,
    /// How far in each of its first lines starts for an initial letter.
    insets: &'a [f32],
    /// The tabs of the text.
    tabs: Tabs<'a>,
    /// The most lines one after another that end where a word breaks, and how
    /// much may be left empty rather than break one.
    broken_lines: usize,
    zone: f32,
    /// How far a line may be drawn together to hold more than it has room for,
    /// and whether the last of the paragraph may and those before it.
    drawn: Option<(JustificationLimits, bool, bool)>,
}

impl Edges<'_> {
    /// How much of `width` the line at `line` has.
    fn room(self, width: f32, line: usize) -> f32 {
        width - self.insets.get(line).unwrap_or(&0.0)
    }

    /// How much of the line of `pieces` from `from` up to `to` hangs before
    /// it and after it, when lines are `width` wide.
    fn hung(self, pieces: &[Piece], from: usize, to: usize, width: f32) -> (f32, f32) {
        let marks = self.punctuation;
        let before = if marks.first && self.opens_text && from == 0 { pieces[from].opens } else { 0.0 };
        let last = if marks.last && self.ends_text && to == pieces.len() { pieces[to - 1].closes } else { 0.0 };
        let after = match marks.end {
            HangingEnd::Never => 0.0,
            HangingEnd::Force => pieces[to - 1].stops,
            HangingEnd::Allow => {
                let whole = self.length(pieces, from, to) - before - last;
                if whole > width + 0.01 { pieces[to - 1].stops } else { 0.0 }
            }
        };
        // No character is both a stop and a bracket, so one of them is zero. One
        // that hangs whole does not hang by its share too.
        let share = |whole: f32, share: f32| if whole > 0.0 { whole } else { share };
        (share(before, self.marks.before(pieces[from].first)), share(last + after, self.marks.after(pieces[to - 1].final_mark)))
    }

    /// How long that line is, its indent and what its tabs take on to their
    /// stops included.
    fn length(self, pieces: &[Piece], from: usize, to: usize) -> f32 {
        let tabs = self.tabs_of(pieces, from, to).map(|tab| tab.by).sum::<f32>();
        length(&pieces[from..to]) + self.indent_of(pieces, from, to) + tabs
    }

    /// The tabs of that line, but those that hang off its end.
    fn tabs_of(self, pieces: &[Piece], from: usize, to: usize) -> impl Iterator<Item = Tabbed> {
        let (first, last) = (pieces[from], pieces[to - 1]);
        let along = self.indent_of(pieces, from, to) + first.start.map_or(0.0, |mark| mark.by);
        let ends = (last.marks_end, last.ahead + f64::from(last.ending));
        self.tabs.on_line(first.start_byte..last.end, ends, first.ahead, along)
    }

    /// How much more than its room that line may hold, for being drawn together.
    fn drawn(self, pieces: &[Piece], from: usize, to: usize) -> f32 {
        let Some((limits, last, others)) = self.drawn else {
            return 0.0;
        };
        if !(if to == pieces.len() { last } else { others }) {
            return 0.0;
        }
        let mut gives = Gives::default();
        for piece in &pieces[from..to] {
            gives.spaces += piece.gives.spaces;
            gives.letters += piece.gives.letters;
            gives.glyphs += piece.gives.glyphs;
        }
        gives.letters += pieces[from..to - 1].iter().map(|piece| piece.joint).sum::<f32>();
        // The spaces after the last of its pieces hang.
        let hanging = pieces[to - 1];
        gives.spaces -= if hanging.marks_end < hanging.end { hanging.gives.spaces.min(hanging.space) } else { 0.0 };
        gives.least(limits)
    }

    /// Whether that line may end where it does, with so many `broken` lines
    /// right before it: it may not break a word where that is one line too many
    /// or what the line has without the word is long enough.
    fn may_break(self, pieces: &[Piece], from: usize, to: usize, width: f32, broken: usize) -> bool {
        if !pieces[to - 1].broken || self.broken_lines == usize::MAX && self.zone <= 0.0 {
            return true;
        }
        // A word that is all there is on the line breaks for want of room.
        let Some(whole) = whole_word_before(pieces, from, to) else {
            return true;
        };
        broken < self.broken_lines && (self.zone <= 0.0 || width - self.taken(pieces, from, whole, width) > self.zone + 0.01)
    }

    /// The indent of that line.
    fn indent_of(self, pieces: &[Piece], from: usize, to: usize) -> f32 {
        let last = if to == pieces.len() { self.last_indent } else { 0.0 };
        self.indent.of(from == 0, self.opens_text) + last
    }

    /// The room that line takes between the edges.
    fn taken(self, pieces: &[Piece], from: usize, to: usize, width: f32) -> f32 {
        self.whole(pieces, from, to, width) - self.given_up(pieces, from, to, width)
    }

    /// The room it would take with the mark at its end whole.
    fn whole(self, pieces: &[Piece], from: usize, to: usize, width: f32) -> f32 {
        let (before, after) = self.hung(pieces, from, to, width);
        self.length(pieces, from, to) - before - after
    }

    /// What the mark at the end of that line gives up of its blank half, which
    /// is nothing where it hangs or has room.
    fn given_up(self, pieces: &[Piece], from: usize, to: usize, width: f32) -> f32 {
        let hangs = self.hung(pieces, from, to, width).1 > 0.0;
        let blank = pieces[to - 1].end_mark.filter(|_| !hangs).map_or(0.0, |mark| mark.by);
        if blank > 0.0 && self.whole(pieces, from, to, width) > width + 0.01 { blank } else { 0.0 }
    }

    /// What the marks at the edges of that line are given over what they
    /// were shaped at, and its tabs over what their face has them.
    fn due(self, pieces: &[Piece], from: usize, to: usize, width: f32) -> Due {
        let up = self.given_up(pieces, from, to, width);
        let end = pieces[to - 1].end_mark.map(|mark| (mark.at, if mark.halved { mark.by - up } else { -up }));
        Due {
            hung: self.hung(pieces, from, to, width),
            start: pieces[from].start.map(|mark| (mark.at, mark.by)),
            end: end.filter(|(_, by)| *by != 0.0),
            tabs: self.tabs_of(pieces, from, to).collect(),
        }
    }
}

/// The lines of one paragraph when each takes all that fits in `width`,
/// as how many pieces each holds.
fn greedy(pieces: &[Piece], width: f32, edges: Edges<'_>) -> Vec<usize> {
    let mut lines = Vec::new();
    let mut from = 0;
    let mut broken = 0;
    while from < pieces.len() {
        let to = fitted(pieces, from, edges.room(width, lines.len()), edges, broken);
        broken = if pieces[to - 1].broken { broken + 1 } else { 0 };
        lines.push(to - from);
        from = to;
    }
    lines
}

/// One past the last piece before `to`, of a line that starts with the one at
/// `from`, that ends with a word and not where one breaks.
fn whole_word_before(pieces: &[Piece], from: usize, to: usize) -> Option<usize> {
    (from + 1..to).rev().find(|end| !pieces[end - 1].broken && !pieces[end - 1].within)
}

/// One past the last piece of the line that starts with the one at `from`
/// and takes all that fits in `width`, one piece at the least, after so many
/// `broken` lines.
fn fitted(pieces: &[Piece], from: usize, width: f32, edges: Edges<'_>, broken: usize) -> usize {
    let mut to = from + 1;
    while to < pieces.len() && edges.taken(pieces, from, to + 1, width) <= width + 0.01 {
        to += 1;
    }
    // One more is drawn in where the line is nearer its own width with it than
    // without.
    if edges.drawn.is_some() && to < pieces.len() && !pieces[to].within {
        let (short, over) = (width - edges.taken(pieces, from, to, width), edges.taken(pieces, from, to + 1, width) - width);
        if over < short && over <= edges.drawn(pieces, from, to + 1) {
            to += 1;
        }
    }
    // A word is broken where no line has room for it, and goes to a line of
    // its own first.
    if pieces.get(to - 1).is_some_and(|piece| piece.within)
        && let Some(whole) = (from + 1..to).rev().find(|end| !pieces[end - 1].within)
    {
        return whole;
    }
    if !edges.may_break(pieces, from, to, width, broken) {
        return whole_word_before(pieces, from, to).unwrap_or(to);
    }
    to
}

/// The narrowest width that still sets the paragraph in as few lines as
/// `width` does, found to within a hundredth of a unit.
fn balanced(pieces: &[Piece], width: f32, edges: Edges<'_>) -> Vec<usize> {
    let lines = greedy(pieces, width, edges);
    let (mut narrow, mut wide) = (0.0_f32, width);
    let mut best = lines.clone();
    // Where words are broken for want of room, which is where the full width
    // breaks them: no narrower one breaks a word elsewhere.
    let broken = |lines: &[usize]| -> Vec<usize> {
        spans(lines).map(|(_, to)| to).filter(|to| pieces[to - 1].within).collect()
    };
    let words_broken = broken(&lines);
    while wide - narrow > 0.01 {
        let middle = (narrow + wide) / 2.0;
        let tried = greedy(pieces, middle, edges);
        // A width so narrow that a piece overflows it sets as few lines
        // as any, so the lines must also fit.
        let fits = tried.len() <= lines.len()
            && broken(&tried) == words_broken
            && spans(&tried).enumerate().all(|(line, (from, to))| {
                let room = edges.room(middle, line);
                let long = edges.taken(pieces, from, to, room);
                to - from == 1 && long > edges.room(width, line) || long <= room + 0.01
            });
        if fits {
            wide = middle;
            best = tried;
        } else {
            narrow = middle;
        }
    }
    best
}

/// The first and one past the last piece of each line.
fn spans(lines: &[usize]) -> impl Iterator<Item = (usize, usize)> + '_ {
    lines.iter().scan(0, |from, count| {
        let span = (*from, *from + count);
        *from += count;
        Some(span)
    })
}

/// The lines of one paragraph that leave the least room unfilled, taking
/// the room each line but the last leaves, squared, as what a line costs.
/// A word broken at a line's end costs as much as a line left `em` short,
/// and a word alone on the last line as much as a line left empty.
fn pretty(pieces: &[Piece], width: f32, em: f32, edges: Edges<'_>) -> Vec<usize> {
    let count = pieces.len();
    // Lines beside an initial have less room than those after them, so what
    // some pieces cost goes by how many lines they are in, up to the first
    // that has all of it.
    let beside = edges.insets.len();
    // And with a most of broken lines, by how many of them come right before
    // it, up to that most.
    let runs = if edges.broken_lines < count { edges.broken_lines } else { 0 };
    let places = (beside + 1) * (runs + 1);
    let place = |lines: usize, run: usize, to: usize| (lines * (runs + 1) + run) * (count + 1) + to;
    // best is the least the lines of pieces[..to] can cost, so many of them and
    // so many broken at their end, and from where the last of those lines starts
    // and which of these is before it.
    let mut best = vec![f32::INFINITY; places * (count + 1)];
    let mut from = vec![(0_usize, 0_usize); places * (count + 1)];
    best[place(0, 0, 0)] = 0.0;
    let states = (1..=count).flat_map(|to| (0..=beside).flat_map(move |lines| (0..=runs).map(move |run| (to, lines, run))));
    for (to, lines, run) in states {
        let width = edges.room(width, lines);
        for start in (0..to).rev() {
            let line = &pieces[start..to];
            let room = width - edges.taken(pieces, start, to, width);
            if room < -0.01 && line.len() > 1 && -room > edges.drawn(pieces, start, to) {
                break;
            }
            let before = place(lines, run, start);
            if best[before] == f32::INFINITY {
                continue;
            }
            // A line ends within a word only where it holds nothing but
            // part of that word, and as much of it as fits.
            if pieces[to - 1].within
                && (line.iter().any(|piece| !piece.within)
                    || edges.taken(pieces, start, to + 1, width) <= width + 0.01)
            {
                continue;
            }
            if !edges.may_break(pieces, start, to, width, run) {
                continue;
            }
            // A line costs the room it leaves unfilled, squared, and an
            // em's worth more when it ends where a word broke. The last
            // line costs nothing unless it holds one piece alone, which
            // costs as much as a line left empty.
            let breaks = pieces[to - 1].broken;
            let cost = if to == count {
                let alone = line[..line.len() - 1].iter().all(|piece| piece.within);
                if alone && start > 0 { width * width } else { 0.0 }
            } else {
                if edges.drawn.is_some() { room } else { room.max(0.0) }.powi(2) + if breaks { em * em } else { 0.0 }
            };
            let run = if breaks { (run + 1).min(runs) } else { 0 };
            let (cost, after) = (best[before] + cost, place((lines + 1).min(beside), run, to));
            if cost < best[after] {
                best[after] = cost;
                from[after] = (before, start);
            }
        }
    }
    let mut lines = Vec::new();
    let ends = (0..places).map(|state| state * (count + 1) + count);
    let mut end = ends.min_by(|one, other| best[*one].total_cmp(&best[*other])).unwrap_or_default();
    while end > 0 && end % (count + 1) > 0 {
        let (before, start) = from[end];
        lines.push(end % (count + 1) - start);
        end = before;
    }
    lines.reverse();
    lines
}

/// How much of a line of `pieces` that holds the bytes in `text` it is given
/// once it is broken, besides what the marks at its edges are, so that Parley
/// aligns it as one without.
fn given(pieces: &[Piece], text: &Range<usize>, adjustments: &Adjustments) -> f32 {
    let Some((last, before)) = pieces.split_last() else {
        return 0.0;
    };
    let widened = before.iter().map(|piece| piece.widened.0).sum::<f32>() + last.widened.1;
    adjustments.given_within(text) + last.hyphen + widened
}

/// The pieces of a text shaped, handed out a line at a time to whoever finds
/// out how wide each line may be only as it gets there.
#[derive(Clone, Copy)]
pub(crate) struct Pieces<'a> {
    pieces: &'a [Piece],
    adjustments: &'a Adjustments,
    edges: Edges<'a>,
    zone: HyphenateLimitZone,
    /// How many lines right before the next one end where a word breaks.
    broken: usize,
    /// The first piece of the paragraph the next line is of, and that of
    /// the line.
    paragraph: usize,
    next: usize,
    /// How many paragraphs are before that one.
    before: usize,
    /// Whether the lines read from the right.
    pub right_to_left: bool,
}

/// One line of [`Pieces`].
pub(crate) struct Taken {
    /// The bytes it holds.
    pub text: Range<usize>,
    pub characters: u32,
    /// How wide it is between the edges, its indent included, and how much of
    /// that it is given once it is broken.
    pub width: f32,
    pub given: f32,
    /// What of that depends on where its text stands on it.
    pub due: Due,
    /// Whether it ends its paragraph.
    pub last: bool,
}

impl<'a> Pieces<'a> {
    pub(crate) fn new(
        pieces: &'a [Piece],
        paragraph: &'a Paragraph,
        adjustments: &'a Adjustments,
        right_to_left: bool,
    ) -> Self {
        let edges = Edges {
            indent: paragraph.text_indent,
            last_indent: paragraph.last_line_indent,
            punctuation: paragraph.hanging_punctuation,
            marks: &paragraph.hanging_marks,
            opens_text: true,
            ends_text: true,
            insets: &[],
            tabs: adjustments.tabs(paragraph),
            broken_lines: paragraph.hyphenate_limit_lines.unwrap_or(usize::MAX),
            zone: 0.0,
            drawn: paragraph.drawn_together(),
        };
        Self { pieces, adjustments, edges, zone: paragraph.hyphenate_limit_zone, broken: 0, paragraph: 0, next: 0, before: 0, right_to_left }
    }

    pub(crate) fn is_done(&self) -> bool {
        self.next >= self.pieces.len()
    }

    /// Which paragraph of the text the next line starts, where it starts one.
    pub(crate) fn opens(&self) -> Option<usize> {
        (self.next == self.paragraph && !self.is_done()).then_some(self.before)
    }

    /// Takes the pieces a line `width` wide holds, one at the least.
    pub(crate) fn line(&mut self, width: f32) -> Option<Taken> {
        let paragraph = self.pieces.get(self.paragraph..).filter(|rest| !rest.is_empty())?;
        let count = paragraph.iter().position(|piece| piece.last).map_or(paragraph.len(), |last| last + 1);
        let (paragraph, from) = (&paragraph[..count], self.next - self.paragraph);
        let edges = Edges {
            opens_text: self.paragraph == 0,
            ends_text: self.paragraph + count == self.pieces.len(),
            zone: self.zone.of(width),
            ..self.edges
        };
        let to = fitted(paragraph, from, width, edges, self.broken);
        let line = paragraph.get(from..to)?;
        self.broken = if line.last()?.broken { self.broken + 1 } else { 0 };
        let text = self.next.checked_sub(1).map_or(0, |before| self.pieces[before].end)..line.last()?.end;
        self.next += line.len();
        if to == count {
            self.before += 1;
            self.paragraph = self.next;
        }
        let due = edges.due(paragraph, from, to, width);
        let taken = edges.taken(paragraph, from, to, width);
        Some(Taken {
            characters: line.iter().map(|piece| piece.characters).sum(),
            // One that is drawn together takes no more than it has.
            width: if taken - width <= edges.drawn(paragraph, from, to) { taken.min(width) } else { taken },
            given: given(line, &text, self.adjustments) + due.width(),
            text,
            due,
            last: to == count,
        })
    }
}

impl Paragraph {
    /// Sets the shaped text in lines `width` wide with breaks chosen over
    /// each paragraph whole, as [`Paragraph::wrap`] asks, round the `initials`
    /// they start with.
    pub(crate) fn layout_chosen(&self, shaped: &mut Shaped, width: f32, initials: &[Initial]) -> Layout {
        let (set, pieces, adjustments) = shaped.measured(&self.text);
        self.arrange(set);
        let right_to_left = set.is_rtl();
        let mut breaker = set.break_lines();
        breaker.state_mut().set_layout_max_advance(width);
        // How far in each line starts for an initial.
        let mut inset_by = Vec::new();
        let mut sinking = Sinking::new(self, initials);
        let mut stood = Vec::new();
        // What is due to each by where its text stands on it.
        let mut dues = Vec::new();
        let mut before = 0;
        let mut from_byte = 0;
        for paragraph in pieces.split_inclusive(|piece| piece.last) {
            let Opening { initial, before: opened, insets } = sinking.opening();
            if let Some(initial) = initial {
                let indent = self.text_indent.of(true, before == 0);
                let along = initials[initial].along(0.0, width, indent, right_to_left);
                stood.push(Stood { initial, line: dues.len(), along, zero: 0.0 });
                let top = breaker.state().line_y() + f64::from(opened);
                breaker.state_mut().set_line_y(top);
            }
            let edges = Edges {
                indent: self.text_indent,
                last_indent: self.last_line_indent,
                punctuation: self.hanging_punctuation,
                marks: &self.hanging_marks,
                opens_text: before == 0,
                ends_text: before + paragraph.len() == pieces.len(),
                insets: &insets,
                tabs: adjustments.tabs(self),
                broken_lines: self.hyphenate_limit_lines.unwrap_or(usize::MAX),
                zone: self.hyphenate_limit_zone.of(width),
                drawn: self.drawn_together(),
            };
            before += paragraph.len();
            let lines = match self.wrap {
                Wrap::Wrap => greedy(paragraph, width, edges),
                Wrap::Balance => balanced(paragraph, width, edges),
                Wrap::Pretty => pretty(paragraph, width, self.style.size, edges),
            };
            sinking.broken(lines.len());
            for (index, (from, to)) in spans(&lines).enumerate() {
                let line = &paragraph[from..to];
                let width = edges.room(width, index);
                let inset = insets.get(index).copied().unwrap_or(0.0);
                let text = from_byte..line.last().map_or(from_byte, |piece| piece.end);
                from_byte = text.end;
                let state = breaker.state_mut();
                // A line is aligned between edges as far out as its marks
                // hang, so what is between the text's own is its letters. What
                // it is given afterwards is room it is aligned without.
                let due = edges.due(paragraph, from, to, width);
                let (start, end) = due.hung;
                let last_indent = if to == paragraph.len() { self.last_line_indent } else { 0.0 };
                state.set_line_x(if right_to_left { -end } else { inset + last_indent - start });
                let room = width + start + end - last_indent - given(line, &text, adjustments) - due.width();
                dues.push(due);
                let top = state.line_y() + f64::from(self.line_margin.0);
                state.set_line_y(top);
                inset_by.push(inset);
                let characters = line.iter().map(|piece| piece.characters).sum::<u32>();
                breaker.state_mut().set_line_max_advance(room);
                if breaker.break_next_with_length(characters).is_none() {
                    break;
                }
                let below = breaker.state().line_y() + f64::from(self.line_margin.1);
                breaker.state_mut().set_line_y(below);
            }
            let below = breaker.state().line_y() + f64::from(self.paragraph_spacing);
            breaker.state_mut().set_line_y(below);
        }
        breaker.finish();
        let mut layout = self.read_adjusted(set, adjustments, &dues);
        for (line, inset) in layout.lines.iter_mut().zip(inset_by) {
            line.inset = inset;
        }
        layout.initials = stood;
        layout.width = width;
        layout.height = layout.lines.iter().map(|line| line.bottom).fold(0.0, f32::max);
        layout
    }

    /// Sets a shaped text whose lines are given what Parley does not count
    /// as Parley sets any other: each line takes all that fits, and the layout
    /// is as wide as the widest.
    pub(crate) fn layout_adjusted(&self, shaped: &mut Shaped, initials: &[Initial]) -> Layout {
        let natural = self.width.is_none().then(|| self.natural_width(shaped, initials));
        let mut layout = match (natural, self.hangs()) {
            // Nothing hangs past an edge that is where the text ends.
            (Some(width), true) => self.hanging_none().layout_chosen(shaped, width, initials),
            (Some(width), false) => self.layout_chosen(shaped, width, initials),
            (None, _) => self.layout_chosen(shaped, self.width.unwrap_or(f32::MAX), initials),
        };
        layout.width =
            layout.lines.iter().map(|line| line.inset + line.width + self.indent_at(&line.text).max(0.0)).fold(0.0, f32::max);
        layout
    }

    /// How wide the widest line of the shaped text is where none is broken.
    /// No limit at all where Parley finds that out for itself.
    pub(crate) fn natural_width(&self, shaped: &mut Shaped, initials: &[Initial]) -> f32 {
        if initials.is_empty() && self.last_line_indent == 0.0 && !shaped.is_adjusted(None) {
            return f32::MAX;
        }
        let (set, pieces, adjustments) = shaped.measured(&self.text);
        let own = self.hanging_none();
        let mut pieces = Pieces::new(pieces, &own, adjustments, set.is_rtl());
        // Each paragraph is a line.
        let mut sinking = Sinking::new(self, initials);
        let insets = std::iter::from_fn(|| {
            let opening = sinking.opening();
            sinking.broken(1);
            Some(opening.insets.first().copied().unwrap_or(0.0))
        });
        std::iter::from_fn(|| pieces.line(f32::MAX)).zip(insets).map(|(line, inset)| line.width + inset).fold(0.0, f32::max)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Align, Fonts, LineHeight, Style};

    /// One face whose letters advance 0.6 em, whose space 0.3 em and whose
    /// hyphen 0.4 em.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn paragraph(text: &str, width: f32, wrap: Wrap) -> Paragraph {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        Paragraph {
            width: Some(width),
            wrap,
            ..Paragraph::new(text.replace('|', "\u{ad}"), style)
        }
    }

    fn starts(layout: &Layout) -> Vec<usize> {
        layout.lines.iter().map(|line| line.text.start).collect()
    }

    #[test]
    fn lines_handed_to_the_breaker_are_the_lines_it_makes_itself() {
        for align in [Align::Start, Align::End, Align::Justify] {
            for text in ["aaa bbb ccc ddd eee", "aaa bbb\nccc ddd eee fff", "aaa bbb ccc\n", "\n\naaa\n\n", "", "aaa|aaa|aaa bbb", "a"] {
                for (indent, hanging) in [(0.0, false), (7.0, false), (7.0, true)] {
                    let own = Paragraph {
                        align,
                        text_indent: TextIndent { length: indent, hanging, each_line: true },
                        ..paragraph(text, 50.0, Wrap::Wrap)
                    };
                    let chosen = fonts().shaped(&own, |shaped| own.layout_chosen(shaped, 50.0, &[]));
                    let plain = own.layout(&mut fonts());
                    assert_eq!(chosen.lines, plain.lines, "{text:?} {align:?} {indent} {hanging}");
                    assert_eq!(chosen.glyphs(), plain.glyphs(), "{text:?} {align:?} {indent} {hanging}");
                }
            }
        }
    }

    #[test]
    fn the_table_measures_each_line_as_the_breaker_makes_it() {
        let english = crate::hyphenate(
            "Anfractuous extensive typography considers hyphenation carefully, distributing \
             syllables across consecutive lines.",
            "en-us",
        )
        .unwrap();
        for text in [english.as_str(), "aaa|aaa|aaa bbb|bbb ccc|ccc", "aaa bbb\nccc|ccc ddd"] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                for width in [30.0, 45.0, 61.0, 83.0, 120.0] {
                    let own = paragraph(text, width, wrap);
                    let (table, layout) = fonts().shaped(&own, |shaped| {
                        let table = shaped.measured(&own.text).1.to_vec();
                        (table, own.layout_chosen(shaped, width, &[]))
                    });
                    // Each line is the pieces whose bytes it holds.
                    let mut ends = Vec::new();
                    let mut after = own.text.char_indices().map(|(at, _)| at).skip(1).chain([own.text.len()]);
                    for piece in &table {
                        ends.push(after.nth(piece.characters as usize - 1).unwrap());
                    }
                    let mut from = 0;
                    for line in &layout.lines {
                        let to = from + ends[from..].iter().take_while(|end| **end <= line.text.end).count();
                        let predicted = length(&table[from..to]);
                        assert!(
                            (predicted - line.width).abs() < 0.01,
                            "{text:?} {wrap:?} {width}: line {:?} predicted {predicted}, made {}",
                            line.text,
                            line.width
                        );
                        from = to;
                    }
                    assert_eq!(from, table.len(), "{text:?} {wrap:?} {width}");
                }
            }
        }
    }

    /// What is on each line, with a bar where a word may break.
    fn lines(layout: &Layout, own: &Paragraph) -> Vec<String> {
        layout.lines.iter().map(|line| own.text[line.text.clone()].replace('\u{ad}', "|").trim_end().to_owned()).collect()
    }

    #[test]
    fn no_more_lines_in_a_row_break_a_word_than_may() {
        let set = |text: &str, change: &dyn Fn(&mut Paragraph)| {
            let mut own = paragraph(text, 50.0, Wrap::Wrap);
            change(&mut own);
            let layout = own.layout(&mut fonts());
            let flowed = own.layout_in(&mut fonts(), &mut crate::Block { width: 50.0, height: None });
            assert_eq!(flowed.lines, layout.lines);
            lines(&layout, &own)
        };
        let text = "aa bbb|bbb ccc|ccc ddd|ddd";
        let most = |most| set(text, &|own| own.hyphenate_limit_lines = most);
        assert_eq!(most(None), ["aa bbb|", "bbb ccc|", "ccc ddd|", "ddd"]);
        assert_eq!(most(Some(2)), ["aa bbb|", "bbb ccc|", "ccc", "ddd|ddd"]);
        assert_eq!(most(Some(1)), ["aa bbb|", "bbb", "ccc|ccc", "ddd|ddd"]);
        assert_eq!(most(Some(0)), ["aa", "bbb|bbb", "ccc|ccc", "ddd|ddd"]);
        // A word no line has room for breaks whatever the most is.
        assert_eq!(set("aaaaa|aaaaa|aaaaa b", &|own| own.hyphenate_limit_lines = Some(0)), ["aaaaa|", "aaaaa|", "aaaaa b"]);
    }

    #[test]
    fn a_word_is_broken_only_to_fill_more_than_may_be_left() {
        // Thirty-eight are left after the first word and thirty-two after what
        // is left of the second.
        let zone = |hyphenate_limit_zone| {
            let own = Paragraph { hyphenate_limit_zone, ..paragraph("aa bbb|bbb ccc|ccc ddd|ddd", 50.0, Wrap::Wrap) };
            lines(&own.layout(&mut fonts()), &own)
        };
        for stated in [HyphenateLimitZone::Length(35.0), HyphenateLimitZone::Percentage(70.0)] {
            assert_eq!(zone(stated), ["aa bbb|", "bbb", "ccc|ccc", "ddd|ddd"], "{stated:?}");
        }
        assert_eq!(zone(HyphenateLimitZone::Length(38.0)), ["aa", "bbb|bbb", "ccc|ccc", "ddd|ddd"]);
        assert_eq!(zone(HyphenateLimitZone::default()).len(), 4);
        assert_eq!(zone(HyphenateLimitZone::default())[1], "bbb ccc|");
    }

    #[test]
    fn the_limits_hold_however_the_lines_are_chosen() {
        let english = crate::hyphenate(
            "Anfractuous extensive typography considers hyphenation carefully, distributing \
             syllables across consecutive lines of a paragraph whatever its measure.",
            "en-us",
        )
        .unwrap();
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            for most in [0, 1, 2] {
                for width in [75.0, 90.0, 110.0, 140.0] {
                    let own = Paragraph { hyphenate_limit_lines: Some(most), ..paragraph(&english, width, wrap) };
                    let set = lines(&own.layout(&mut fonts()), &own);
                    let mut broken = 0;
                    for line in &set {
                        broken = if line.ends_with('|') { broken + 1 } else { 0 };
                        assert!(broken <= most || !line.contains(' '), "{wrap:?} {most} {width}: {set:?}");
                    }
                    assert_eq!(set.concat().replace(' ', ""), own.text.replace('\u{ad}', "|").replace(' ', ""));
                }
            }
        }
    }

    #[test]
    fn balance_keeps_the_line_count_and_evens_the_lines() {
        // Words are eighteen wide and a space three. Four fit in a line
        // of eighty-one and the fifth stands alone; balanced, three and
        // two.
        let text = "aaa bbb ccc ddd eee";
        assert_eq!(starts(&paragraph(text, 81.0, Wrap::Wrap).layout(&mut fonts())), [0, 16]);
        let balanced = paragraph(text, 81.0, Wrap::Balance).layout(&mut fonts());
        assert_eq!(starts(&balanced), [0, 12]);
        assert_eq!(balanced.width, 81.0);
    }

    #[test]
    fn pretty_leaves_no_word_alone_and_the_least_ragged_edge() {
        // First fit sets 4 + 4 + 1 words. With no word alone, 4 + 3 + 2
        // leaves one line short where 3 + 3 + 3 leaves two.
        let text = "aaa bbb ccc ddd eee fff ggg hhh iii";
        assert_eq!(starts(&paragraph(text, 81.0, Wrap::Wrap).layout(&mut fonts())), [0, 16, 32]);
        assert_eq!(starts(&paragraph(text, 81.0, Wrap::Pretty).layout(&mut fonts())), [0, 16, 28]);
        // Seven words set 4 + 3 either way; six set 4 + 2, and evener as
        // 3 + 3 only when balanced.
        let six = "aaa bbb ccc ddd eee fff";
        assert_eq!(starts(&paragraph(six, 81.0, Wrap::Pretty).layout(&mut fonts())), [0, 16]);
        assert_eq!(starts(&paragraph(six, 81.0, Wrap::Balance).layout(&mut fonts())), [0, 12]);
        // Each paragraph of a text is chosen for by itself.
        let two = "aaa bbb ccc ddd eee\naaa bbb ccc ddd eee";
        assert_eq!(starts(&paragraph(two, 81.0, Wrap::Pretty).layout(&mut fonts())), [0, 12, 20, 32]);
        // A word wider than the width is a line of its own either way.
        assert_eq!(starts(&paragraph("aaaaaaaaaaaaaaaa b", 30.0, Wrap::Pretty).layout(&mut fonts())), [0, 17]);
    }
}
