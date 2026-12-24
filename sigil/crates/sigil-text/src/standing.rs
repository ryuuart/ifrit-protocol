//! Text that stands in a column otherwise than Unicode has it: several
//! characters set across the column in the room of one, letters that stand
//! upright, and characters that lie on their side.
//!
//! Parley settles which way a character is shaped in a column from the
//! character alone. A character its style stands the other way, and a group
//! set across, are each a cell here: a box in the column takes the cell's
//! room while the lines are broken, the cell is shaped across, and its
//! glyphs are put in the room the box came to have. What the layout says
//! of bytes, clusters and words is of the text the author wrote.

use std::ops::Range;

use sigil_picture::kurbo::Affine;

use crate::{Flow, Fonts, InlineBox, Kerning, Layout, LineBreak, OBJECT, Paragraph, Partial, PlacedBox, Run, Span, WordBreak, synthesis};
use crate::raising::Raises;
use crate::shaped::Hand;
use crate::units::Units;
use crate::unicode::{self, Orientation};

/// How the characters of a column stand. The names are those of the CSS
/// `text-orientation` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextOrientation {
    /// Each as Unicode says: Han characters and kana upright, Latin
    /// letters on their side.
    #[default]
    Mixed,
    /// Every character upright, one below another.
    Upright,
    /// Every character on its side, as a line stood on end.
    Sideways,
}

/// Which characters of a column are set across it together, upright, in the
/// room of one. The names are those of the CSS `text-combine-upright`
/// property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextCombineUpright {
    #[default]
    None,
    /// All the text the style is stated for.
    All,
    /// Each number written in this many ASCII digits or fewer.
    Digits(u8),
}

impl TextCombineUpright {
    /// The value CSS writes as `text`: none, all, digits, or digits and a
    /// number from 2 to 4.
    pub fn parse(text: &str) -> Option<Self> {
        let mut words = text.split_whitespace();
        let value = match (words.next()?, words.next()) {
            ("none", None) => Self::None,
            ("all", None) => Self::All,
            ("digits", None) => Self::Digits(2),
            ("digits", Some("2")) => Self::Digits(2),
            ("digits", Some("3")) => Self::Digits(3),
            ("digits", Some("4")) => Self::Digits(4),
            _ => return None,
        };
        words.next().is_none().then_some(value)
    }
}

/// How a cell's glyphs stand in its room.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Stands {
    /// Side by side across the column.
    Combined,
    Upright,
    Lying,
}

/// A part of the text shaped by itself and put in the column by hand.
#[derive(Clone, Debug, PartialEq)]
struct Cell {
    range: Range<usize>,
    stands: Stands,
    /// The size of its type.
    em: f32,
}

/// What of a style says how its text stands.
#[derive(Clone, Copy)]
struct Stated {
    orientation: TextOrientation,
    combine: TextCombineUpright,
    /// The span that said what is combined.
    combined_by: Option<usize>,
    size: f32,
}

impl Stated {
    fn is_changed_by(partial: &Partial) -> bool {
        partial.text_orientation.is_some()
            || partial.text_combine_upright.is_some()
            || partial.size.is_some()
    }

    fn lay(&mut self, index: usize, partial: &Partial) {
        self.orientation = partial.text_orientation.unwrap_or(self.orientation);
        self.size = partial.size.unwrap_or(self.size);
        if let Some(combine) = partial.text_combine_upright {
            (self.combine, self.combined_by) = (combine, Some(index));
        }
    }
}

/// What a stretch of the text the lines are broken from stands for.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Part {
    /// The same bytes of the author's text.
    Kept,
    /// The object a cell's box stands at.
    Cell,
    /// A word joiner, where the author's text may not break and the
    /// objects in its place would let it.
    Joiner,
}

/// The text the lines are broken from, stretch by stretch: what each is,
/// its bytes there and its bytes in the author's text.
#[derive(Default)]
struct Parts(Vec<(Part, Range<usize>, Range<usize>)>);

impl Parts {
    /// The byte of the author's text that byte `at` stands for.
    fn authored(&self, at: usize) -> usize {
        match self.0.get(self.0.partition_point(|(_, there, _)| there.end <= at)) {
            Some((Part::Kept, there, own)) => own.start + (at - there.start),
            Some((_, _, own)) => own.start,
            None => self.0.last().map_or(0, |(_, _, own)| own.end),
        }
    }

    /// Where byte `at` of the author's text is, that a span starts at, or
    /// that one ends at when `ends`.
    fn standing(&self, at: usize, ends: bool) -> usize {
        match self.0.get(self.0.partition_point(|(_, _, own)| own.end <= at)) {
            Some((Part::Kept, there, own)) => there.start + (at - own.start),
            Some((_, there, own)) => if ends && at > own.start { there.end } else { there.start },
            None => self.0.last().map_or(0, |(_, there, _)| there.end),
        }
    }

    fn is_joiner(&self, at: usize) -> bool {
        let found = self.0.get(self.0.partition_point(|(_, there, _)| there.end <= at));
        matches!(found, Some((Part::Joiner, ..)))
    }
}

/// What an object of the text the lines are broken from holds the place of.
#[derive(Clone, Copy)]
enum Object {
    /// The author's own box, by its place among them.
    Box(usize),
    Cell(usize),
}

impl Paragraph {
    /// Whether the text's upright characters are shaped to stand in a
    /// column. Text that lies on its side from end to end is a line stood on
    /// end, and is shaped as one.
    pub(crate) fn stands(&self) -> bool {
        let lies = |orientation: TextOrientation| orientation == TextOrientation::Sideways;
        self.writing_mode.is_vertical()
            && (!lies(self.style.text_orientation)
                || self.spans.iter().any(|span| span.style.text_orientation.is_some_and(|stated| !lies(stated))))
    }

    /// The stretches of a column's text whose every character stands upright.
    pub(crate) fn upright_in_column(&self) -> Vec<Range<usize>> {
        if !self.writing_mode.is_vertical() {
            return Vec::new();
        }
        let stretches = self.stretches().into_iter();
        stretches.filter(|(_, stated)| stated.orientation == TextOrientation::Upright).map(|(range, _)| range).collect()
    }

    /// The parts of the text that stand in a column otherwise than shaping
    /// it for one stands them, in order.
    fn cells(&self) -> Vec<Cell> {
        let stated = |orientation: TextOrientation, combine: TextCombineUpright| {
            orientation != TextOrientation::Mixed || combine != TextCombineUpright::None
        };
        if !stated(self.style.text_orientation, self.style.text_combine_upright)
            && !self.spans.iter().any(|span| {
                let style = &span.style;
                stated(style.text_orientation.unwrap_or_default(), style.text_combine_upright.unwrap_or_default())
            })
        {
            return Vec::new();
        }
        let stretches = self.stretches();
        let mut cells = self.combined(&stretches);
        let combined: Vec<Range<usize>> = cells.iter().map(|cell| cell.range.clone()).collect();
        let shaped_to_stand = self.stands();
        for (range, stated) in &stretches {
            let text = &self.text[range.clone()];
            let mut edges = unicode::grapheme_boundaries(text).map(|at| at + range.start);
            let Some(mut start) = edges.next() else {
                continue;
            };
            for end in edges {
                let cluster = start..end;
                start = end;
                let Some(character) = self.text[cluster.clone()].chars().next() else {
                    continue;
                };
                let after = combined.partition_point(|range| range.end <= cluster.start);
                if is_unseen(character) || combined.get(after).is_some_and(|range| range.start <= cluster.start) {
                    continue;
                }
                let upright = unicode::orientation(character) == Orientation::Upright;
                let wanted = match stated.orientation {
                    TextOrientation::Mixed => upright,
                    TextOrientation::Upright => true,
                    TextOrientation::Sideways => false,
                };
                if wanted != (upright && shaped_to_stand) {
                    cells.push(Cell {
                        range: cluster,
                        stands: if wanted { Stands::Upright } else { Stands::Lying },
                        em: stated.size,
                    });
                }
            }
        }
        cells.sort_by_key(|cell| cell.range.start);
        cells
    }

    /// The text cut wherever a span that says how it stands starts or ends,
    /// each stretch with what the spans over it come to.
    fn stretches(&self) -> Vec<(Range<usize>, Stated)> {
        let length = self.text.len();
        let within = |at: usize| at <= length && self.text.is_char_boundary(at);
        let spans: Vec<(usize, &Span)> = self
            .spans
            .iter()
            .enumerate()
            .filter(|(_, span)| Stated::is_changed_by(&span.style) && within(span.range.start) && within(span.range.end))
            .collect();
        let mut edges: Vec<usize> = spans.iter().flat_map(|(_, span)| [span.range.start, span.range.end]).collect();
        edges.extend([0, length]);
        edges.sort_unstable();
        edges.dedup();
        edges
            .windows(2)
            .map(|edge| {
                let mut stated = Stated {
                    orientation: self.style.text_orientation,
                    combine: self.style.text_combine_upright,
                    combined_by: None,
                    size: self.style.size,
                };
                for (index, span) in &spans {
                    if span.range.start <= edge[0] && edge[1] <= span.range.end {
                        stated.lay(*index, &span.style);
                    }
                }
                (edge[0]..edge[1], stated)
            })
            .collect()
    }

    /// The groups set across the column.
    fn combined(&self, stretches: &[(Range<usize>, Stated)]) -> Vec<Cell> {
        // Neighbouring stretches one statement combines are one group.
        let mut groups: Vec<(Range<usize>, Stated)> = Vec::new();
        for (range, stated) in stretches {
            match groups.last_mut() {
                Some((group, last))
                    if last.combine == stated.combine
                        && last.combined_by == stated.combined_by
                        && stated.combine != TextCombineUpright::None =>
                {
                    group.end = range.end;
                }
                _ => groups.push((range.clone(), *stated)),
            }
        }
        let mut cells = Vec::new();
        for (group, stated) in groups {
            let mut add = |range: Range<usize>| {
                cells.push(Cell { range, stands: Stands::Combined, em: stated.size });
            };
            let text = &self.text[group.clone()];
            match stated.combine {
                TextCombineUpright::None => {}
                TextCombineUpright::All => {
                    let mut from = group.start;
                    for part in text.split(|character| unicode::is_hard_line_break(character) || character == OBJECT) {
                        if !part.trim().is_empty() {
                            add(from..from + part.len());
                        }
                        let after = from + part.len();
                        from = after + self.text[after..].chars().next().map_or(0, char::len_utf8);
                    }
                }
                TextCombineUpright::Digits(most) => {
                    let bytes = self.text.as_bytes();
                    let mut at = group.start;
                    while at < group.end {
                        let digits = bytes[at..].iter().take_while(|byte| byte.is_ascii_digit()).count();
                        let opens = at == 0 || !bytes[at - 1].is_ascii_digit();
                        if (1..=usize::from(most)).contains(&digits) && opens && at + digits <= group.end {
                            add(at..at + digits);
                        }
                        at += digits.max(1);
                    }
                }
            }
        }
        cells
    }

    /// The text in `hand` set in columns, into `flow` where there is one, with
    /// whatever its styles stand otherwise than Unicode does standing so.
    pub(crate) fn columns(&self, hand: &mut Hand, fonts: &mut Fonts, flow: Option<&mut dyn Flow>) -> Layout {
        let across = flow.as_ref().and_then(|flow| flow.height());
        let cells = self.cells();
        if cells.is_empty() {
            return self.clamped(hand, fonts, flow).upend(self, across, fonts);
        }
        let apart = self.across(&cells).set(&mut Hand::default(), fonts);
        // 1. The cells' rooms down the column, in a text that has an object
        //    in place of each and spaces it as it does a letter.
        let rooms: Vec<f32> = cells
            .iter()
            .zip(&apart.lines)
            .map(|(cell, line)| if cell.stands == Stands::Lying { line.width } else { cell.em })
            .collect();
        let (standing, parts, objects) = self.with_objects(&cells, &rooms);
        let mut layout = standing.clamped(&mut hand.beside_the_same(), fonts, flow).upend(&standing, across, fonts);
        // 2. What it says of its text is said of the author's.
        for line in &mut layout.lines {
            line.text = parts.authored(line.text.start)..parts.authored(line.text.end);
        }
        layout.overflow = layout.overflow.map(|at| parts.authored(at));
        let bases = std::mem::take(&mut layout.bases);
        layout.bases = bases.into_iter().map(|base| base.said_of(|at| parts.authored(at))).collect();
        for run in &mut layout.runs {
            leave_joiners_out(run, &parts);
            for byte in &mut run.text {
                *byte = parts.authored(*byte);
            }
        }
        layout.runs.retain(|run| !run.text.is_empty());
        // 3. The cells' glyphs in the rooms the lines gave them, raised as
        //    the text they are of is.
        let raises = if self.stands() { self.raises(&mut fonts.context, &mut fonts.scratch) } else { Raises::default() };
        let mut own_runs: Vec<Vec<&Run>> = vec![Vec::new(); cells.len()];
        for run in &apart.runs {
            if let Some(runs) = own_runs.get_mut(run.line) {
                runs.push(run);
            }
        }
        // Where whatever is on each column starts down it, which is where the
        // room of what is before that ends.
        let mut starts: Vec<(usize, f32)> = layout.boxes.iter().map(|placed| (placed.line, placed.y)).collect();
        for run in &layout.runs {
            starts.extend(run.starts().iter().map(|start| (run.line, *start)));
        }
        starts.sort_by(|before, after| before.0.cmp(&after.0).then(before.1.total_cmp(&after.1)));
        let next = |line: usize, top: f32| {
            let after = starts.partition_point(|(on, start)| (*on, *start) <= (line, top + 0.01));
            starts.get(after).filter(|(on, _)| *on == line).map(|(_, start)| *start)
        };
        let mut boxes = Vec::new();
        for placed in std::mem::take(&mut layout.boxes) {
            match objects.get(placed.index) {
                Some(Object::Cell(index)) => {
                    let (cell, own) = (&cells[*index], &apart.lines[*index]);
                    let line = &mut layout.lines[placed.line];
                    line.ascent = line.ascent.max(own.ascent);
                    line.descent = line.descent.max(own.descent);
                    let end = next(placed.line, placed.y).unwrap_or(line.bottom);
                    let room = Room { cell, own, line, placed, end, raise: raises.at(cell.range.start) };
                    layout.runs.extend(own_runs[*index].iter().map(|run| room.stood(run)));
                }
                Some(Object::Box(index)) if *index < self.inline_boxes.len() => {
                    boxes.push(PlacedBox { index: *index, ..placed });
                }
                _ => {}
            }
        }
        layout.boxes = boxes;
        layout.runs.sort_by_key(|run| (run.line, run.text.iter().copied().min()));
        layout.units = Units::of(&self.text);
        layout
    }

    /// The cells as they are shaped: each a line of its own, across.
    fn across(&self, cells: &[Cell]) -> Paragraph {
        let mut text = String::new();
        let mut starts = Vec::with_capacity(cells.len());
        for cell in cells {
            if !text.is_empty() {
                text.push('\n');
            }
            starts.push(text.len());
            text.push_str(&self.text[cell.range.clone()]);
        }
        let from = |at: usize| {
            let next = cells.partition_point(|cell| cell.range.end <= at);
            cells.get(next).map_or(text.len(), |cell| starts[next] + at.saturating_sub(cell.range.start))
        };
        let to = |at: usize| {
            let last = cells.partition_point(|cell| cell.range.start < at);
            last.checked_sub(1).map_or(0, |last| {
                let range = &cells[last].range;
                starts[last] + at.min(range.end) - range.start
            })
        };
        // Every span keeps its place among them, so a run still names the
        // one that coloured it.
        let spans = self
            .spans
            .iter()
            .map(|span| {
                let start = from(span.range.start);
                Span {
                    range: start..to(span.range.end).max(start),
                    style: Partial { letter_spacing: None, vertical_align: None, ..span.style.clone() },
                }
            })
            .collect();
        let mut style = self.style.clone();
        style.letter_spacing = 0.0;
        Paragraph { spans, ..Paragraph::new(text, style) }
    }

    /// This paragraph with an object in place of each cell, as thin as the
    /// middle of the column and as long as its room, which says of each
    /// stretch of its text and of each of its objects what it stands for.
    fn with_objects(&self, cells: &[Cell], rooms: &[f32]) -> (Paragraph, Parts, Vec<Object>) {
        let mut text = String::with_capacity(self.text.len());
        let mut parts = Parts::default();
        let mut objects = Vec::new();
        let mut inline_boxes = Vec::new();
        let mut boxes = 0;
        let mut joiners = Vec::new();
        let keep = |text: &mut String, parts: &mut Parts, range: Range<usize>| {
            if !range.is_empty() {
                let there = text.len()..text.len() + range.len();
                text.push_str(&self.text[range.clone()]);
                parts.0.push((Part::Kept, there, range));
            }
        };
        let mut take_boxes = |range: Range<usize>, objects: &mut Vec<Object>, inline_boxes: &mut Vec<InlineBox>| {
            for _ in self.text[range].matches(OBJECT) {
                objects.push(Object::Box(boxes));
                inline_boxes.push(self.inline_boxes.get(boxes).copied().unwrap_or_default());
                boxes += 1;
            }
        };
        let joined = self.joined(cells);
        let mut join = |text: &mut String, parts: &mut Parts, at: usize| {
            if joined.binary_search(&at).is_ok() {
                let there = text.len()..text.len() + JOINER.len_utf8();
                text.push(JOINER);
                joiners.push(there.clone());
                parts.0.push((Part::Joiner, there, at..at));
            }
        };
        let mut from = 0;
        for (index, cell) in cells.iter().enumerate() {
            if cell.range.start > from {
                keep(&mut text, &mut parts, from..cell.range.start);
                take_boxes(from..cell.range.start, &mut objects, &mut inline_boxes);
                join(&mut text, &mut parts, cell.range.start);
            }
            parts.0.push((Part::Cell, text.len()..text.len() + OBJECT.len_utf8(), cell.range.clone()));
            text.push(OBJECT);
            objects.push(Object::Cell(index));
            inline_boxes.push(InlineBox { width: 0.0, height: rooms[index], ..InlineBox::default() });
            from = cell.range.end;
            join(&mut text, &mut parts, from);
        }
        keep(&mut text, &mut parts, from..self.text.len());
        take_boxes(from..self.text.len(), &mut objects, &mut inline_boxes);

        let mut spans: Vec<Span> = self
            .spans
            .iter()
            .map(|span| {
                let start = parts.standing(span.range.start, false);
                Span { range: start..parts.standing(span.range.end, true).max(start), style: span.style.clone() }
            })
            .collect();
        // A joiner has no room of its own.
        spans.extend(joiners.into_iter().map(|range| Span {
            range,
            style: Partial {
                letter_spacing: Some(0.0),
                font_kerning: Some(Kerning::Auto),
                ..Partial::default()
            },
        }));
        let ruby = self.ruby_at(|range| {
            let start = parts.standing(range.start, false);
            start..parts.standing(range.end, true).max(start)
        });
        (Paragraph { text, spans, ruby, inline_boxes, ..self.clone() }, parts, objects)
    }

    /// Where no line may break beside a cell. A character that is a cell by
    /// itself breaks as it does in the author's text, and a group set
    /// across as one object does.
    fn joined(&self, cells: &[Cell]) -> Vec<usize> {
        if self.style.line_break == LineBreak::Anywhere {
            return Vec::new();
        }
        // The author's text with one object for each group, and for every
        // cell where it starts and ends there.
        let mut text = String::with_capacity(self.text.len());
        let mut edges = Vec::with_capacity(cells.len() * 2);
        let mut from = 0;
        for cell in cells {
            text.push_str(&self.text[from..cell.range.start]);
            edges.push((cell.range.start, text.len()));
            match cell.stands {
                Stands::Combined => text.push(OBJECT),
                Stands::Upright | Stands::Lying => text.push_str(&self.text[cell.range.clone()]),
            }
            edges.push((cell.range.end, text.len()));
            from = cell.range.end;
        }
        text.push_str(&self.text[from..]);
        let breaks: Vec<usize> = unicode::line_breaks(&text).collect();
        let mut joined: Vec<usize> = edges
            .into_iter()
            .filter(|(_, there)| {
                let (before, after) = (text[..*there].chars().next_back(), text[*there..].chars().next());
                let (Some(before), Some(after)) = (before, after) else {
                    return false;
                };
                let letters = before.is_alphanumeric() && after.is_alphanumeric();
                let may = match self.style.word_break {
                    WordBreak::BreakAll if letters => true,
                    WordBreak::KeepAll if letters => false,
                    _ => breaks.binary_search(there).is_ok(),
                };
                let kept_together = !may
                    || self.kinsoku.forbids_start(after)
                    || self.kinsoku.forbids_end(before);
                kept_together && !before.is_whitespace() && !after.is_whitespace()
            })
            .map(|(at, _)| at)
            .collect();
        joined.dedup();
        joined
    }
}

/// The character that keeps a line from breaking on either side of it.
pub(crate) const JOINER: char = '\u{2060}';

/// Whether `character` shows nothing of its own, and stands as it is.
fn is_unseen(character: char) -> bool {
    unicode::is_white_space(character)
        || character.is_control()
        || character == OBJECT
        || unicode::is_ignorable(character)
}

/// Takes the glyphs of joiners out of a run. They have no advance, which
/// tells them from the glyphs of an ellipsis set in place of the text there.
fn leave_joiners_out(run: &mut Run, parts: &Parts) {
    if !run.text.iter().any(|byte| parts.is_joiner(*byte)) {
        return;
    }
    let shown: Vec<bool> =
        run.text.iter().zip(&run.advances).map(|(byte, advance)| *advance != 0.0 || !parts.is_joiner(*byte)).collect();
    fn keep<T>(values: &mut Vec<T>, shown: &[bool]) {
        let mut shown = shown.iter();
        values.retain(|_| *shown.next().unwrap_or(&true));
    }
    let mut starts = run.starts().into_owned();
    keep(&mut starts, &shown);
    run.starts = Some(starts);
    keep(&mut run.glyphs.glyphs, &shown);
    keep(&mut run.text, &shown);
    keep(&mut run.advances, &shown);
}

/// The room a cell came to have in a column.
struct Room<'a> {
    cell: &'a Cell,
    /// The line the cell is when it is set across.
    own: &'a crate::Line,
    /// The column it stands in.
    line: &'a crate::Line,
    placed: PlacedBox,
    /// Where the room ends down the column, what spacing and justifying
    /// leave after the cell included.
    end: f32,
    /// How far to the right its text is raised.
    raise: f32,
}

impl Room<'_> {
    /// A run of the cell in its place in the column.
    fn stood(&self, run: &Run) -> Run {
        let Self { cell, own, line, placed, end, raise } = self;
        let mut stood = run.clone();
        stood.line = placed.line;
        stood.text = vec![cell.range.start; run.text.len()];
        let (top, foot) = (placed.y, placed.y + placed.height);
        let turn = if cell.stands == Stands::Lying {
            // As the letters of a line stood on end.
            for glyph in &mut stood.glyphs.glyphs {
                (glyph.x, glyph.y) = (line.baseline + raise - (glyph.y - own.baseline), top + glyph.x - own.left);
            }
            stood.starts = Some(run.starts().iter().map(|start| start + (top - own.left)).collect());
            if let Some(last) = stood.advances.last_mut() {
                *last += end - foot;
            }
            Affine::new([0.0, 1.0, -1.0, 0.0, 0.0, 0.0])
        } else {
            // Across the middle of the column, narrowed to the room of one
            // character where wider, with the face's reach above and below
            // the baseline centred down the room.
            let narrowed = if cell.stands == Stands::Combined { (cell.em / own.width).min(1.0) } else { 1.0 };
            let middle = line.middle + raise;
            let baseline = top + (cell.em + own.ascent - own.descent) / 2.0;
            let slanted = synthesis::leaning_about(run, (own.ascent - own.descent) / 2.0);
            for glyph in &mut stood.glyphs.glyphs {
                glyph.x = middle + narrowed * (glyph.x + slanted - own.left - own.width / 2.0);
                glyph.y += baseline - own.baseline;
            }
            stood.advances.fill(end - top);
            stood.starts = Some(vec![top; run.text.len()]);
            Affine::scale_non_uniform(f64::from(narrowed), 1.0)
        };
        if turn != Affine::IDENTITY {
            stood.glyphs.glyph_transform = Some(run.glyphs.glyph_transform.as_ref().map_or(turn, |slant| turn * **slant).into());
        }
        stood
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Align, LineHeight, Style, WritingMode};

    /// Latin letters and digits advance 0.6 em and a Han character a whole
    /// one, in columns twenty thick.
    fn style() -> Style {
        Style {
            family: crate::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(2.0),
            ..Style::default()
        }
    }

    fn paragraph(text: &str, style: Style) -> Paragraph {
        Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new(text, style) }
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut crate::testing::fonts())
    }

    fn digits(most: u8) -> Style {
        Style { text_combine_upright: TextCombineUpright::Digits(most), ..style() }
    }

    fn near(given: f32, expected: f32) -> bool {
        (given - expected).abs() < 0.01
    }

    #[test]
    fn a_number_of_two_digits_takes_the_room_of_one_character_and_a_longer_one_lies() {
        let layout = set(&paragraph("中12中", digits(2)));
        assert_eq!((layout.width, layout.height), (20.0, 30.0));
        let glyphs = layout.glyphs();
        assert_eq!(glyphs.iter().map(|glyph| glyph.text).collect::<Vec<_>>(), [0, 3, 3, 5]);
        assert_eq!((layout.clusters(), layout.words()), (3, 1));
        // Side by side, on one baseline in the room of one character.
        assert!(glyphs[1].x < 10.0 && glyphs[2].x > 9.0, "{glyphs:?}");
        assert_eq!(glyphs[1].y, glyphs[2].y);
        assert!(glyphs[1].y > 10.0 && glyphs[1].y < 20.0);

        let long = set(&paragraph("中123中", digits(2)));
        assert_eq!(long.glyphs(), set(&paragraph("中123中", style())).glyphs());
        assert_eq!(set(&paragraph("中123中", digits(3))).height, 30.0);
        // One digit stands as well, which it does not of itself.
        assert_eq!(set(&paragraph("中1中", digits(2))).height, 30.0);
        assert!(set(&paragraph("中1中", style())).height < 29.0);
    }

    #[test]
    fn a_span_set_across_is_one_group_in_the_colour_its_span_states() {
        let stated = Partial {
            text_combine_upright: Some(TextCombineUpright::All),
            color: Some(sigil_core::Color::WHITE),
            ..Partial::default()
        };
        let text = "中abあ";
        let own = Paragraph { spans: vec![Span { range: 3..5, style: stated }], ..paragraph(text, style()) };
        let layout = set(&own);
        assert_eq!(layout.height, 30.0);
        let colored: Vec<Option<usize>> = layout.runs.iter().map(|run| run.colored_by).collect();
        assert_eq!(colored, [None, Some(0), None]);
        assert_eq!(layout.lines[0].text, 0..text.len());
        // Two of six are twelve wide, narrowed to the ten of one character
        // and centred in the column.
        let glyphs = layout.glyphs();
        assert!(near(glyphs[1].x, 5.0) && near(glyphs[2].x, 10.0), "{glyphs:?}");
        let narrowed = layout.runs[1].glyphs.glyph_transform.as_ref().unwrap().as_coeffs();
        assert!((narrowed[0] - 10.0 / 12.0).abs() < 1e-6 && narrowed[3] == 1.0);
    }

    #[test]
    fn a_group_set_across_keeps_a_mark_that_starts_no_line() {
        let own = Paragraph { width: Some(20.0), ..paragraph("中12」中", digits(2)) };
        let starts: Vec<usize> = set(&own).lines.iter().map(|line| line.text.start).collect();
        assert_eq!(starts, [0, 3, 8]);
    }

    #[test]
    fn letters_that_stand_upright_are_one_below_another_and_keep_their_words_whole() {
        let upright = Style { text_orientation: TextOrientation::Upright, ..style() };
        let own = Paragraph { width: Some(45.0), ..paragraph("abc abc", upright.clone()) };
        let layout = set(&own);
        // Three of ten and a space fit in forty-five, and four of ten would.
        assert_eq!(layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), [0..4, 4..7]);
        let glyphs: Vec<_> = layout.glyphs().into_iter().filter(|glyph| glyph.line == 1).collect();
        assert_eq!(glyphs.len(), 3);
        assert_eq!(layout.words(), 2);
        assert!(near(glyphs[1].y - glyphs[0].y, 10.0) && near(glyphs[2].y - glyphs[1].y, 10.0));
        assert!(glyphs.iter().all(|glyph| near(glyph.x, 7.0)));
        assert!(layout.runs.iter().filter(|run| run.line == 1).all(|run| run.glyphs.glyph_transform.is_none()));
        // Letter spacing is room after each, and none for what joins them.
        let spaced = set(&paragraph("abc", Style { letter_spacing: 2.0, ..upright }));
        assert!(near(spaced.height, 36.0), "{}", spaced.height);
    }

    #[test]
    fn the_room_of_each_glyph_ends_where_what_follows_it_starts() {
        let upright = Style { text_orientation: TextOrientation::Upright, letter_spacing: 4.0, ..style() };
        let rooms = |own: &Paragraph| -> Vec<(f32, f32)> {
            let mut rooms = set(own).rooms();
            rooms.dedup();
            rooms
        };
        assert_eq!(rooms(&paragraph("ab中", upright)), [(0.0, 14.0), (14.0, 28.0), (28.0, 42.0)]);
        let combined = Style { letter_spacing: 4.0, ..digits(2) };
        assert_eq!(rooms(&paragraph("12中", combined)), [(0.0, 14.0), (14.0, 28.0)]);
        // Three of ten in seventy leave twenty after each but the last, and
        // so do two of them and a box.
        let justified = |text: &str| Paragraph {
            width: Some(70.0),
            align: Align::Justify,
            text_align_last: Some(Align::Justify),
            text_justify: crate::TextJustify::InterCharacter,
            inline_boxes: vec![InlineBox { width: 5.0, height: 10.0, ..InlineBox::default() }],
            ..paragraph(text, Style { text_orientation: TextOrientation::Upright, ..style() })
        };
        assert_eq!(rooms(&justified("abc")), [(0.0, 30.0), (30.0, 60.0), (60.0, 70.0)]);
        assert_eq!(rooms(&justified("a\u{FFFC}中")), [(0.0, 30.0), (60.0, 70.0)]);
    }

    #[test]
    fn text_on_its_side_is_a_line_stood_on_end() {
        let text = "中あab";
        let own = paragraph(text, Style { text_orientation: TextOrientation::Sideways, ..style() });
        let layout = set(&own);
        let line = set(&Paragraph { writing_mode: WritingMode::HorizontalTb, ..own.clone() });
        assert_eq!((layout.width, layout.height), (line.height, line.width));
        for (down, across) in layout.glyphs().iter().zip(line.glyphs()) {
            assert_eq!((down.y, down.x), (across.x, layout.lines[0].baseline));
        }
        // One character of a text that otherwise stands is laid down alone.
        let laid = Partial { text_orientation: Some(TextOrientation::Sideways), ..Partial::default() };
        let one = set(&Paragraph { spans: vec![Span { range: 3..6, style: laid }], ..paragraph(text, style()) });
        let turned: Vec<bool> = one.runs.iter().map(|run| run.glyphs.glyph_transform.is_some()).collect();
        assert_eq!(turned, [false, true, true]);
        assert_eq!(one.height, 32.0);
    }

    #[test]
    fn a_box_the_author_draws_keeps_its_number_beside_a_cell() {
        let boxes = vec![InlineBox { width: 4.0, height: 6.0, ..InlineBox::default() }];
        let own = Paragraph { inline_boxes: boxes, ..paragraph("12\u{FFFC}中", digits(2)) };
        let layout = set(&own);
        let placed: Vec<(usize, f32)> = layout.boxes.iter().map(|placed| (placed.index, placed.y)).collect();
        assert_eq!(placed, [(0, 10.0)]);
        assert_eq!(layout.height, 26.0);
    }

    #[test]
    fn text_cut_short_says_which_byte_of_the_authors_it_stops_at() {
        let own = Paragraph {
            width: Some(20.0),
            max_lines: Some(1),
            ..paragraph("中12中12", digits(2))
        };
        assert_eq!(set(&own).overflow, Some(5));
        let ended = Paragraph { ellipsis: Some("あ".into()), ..own };
        let layout = set(&ended);
        assert_eq!((layout.lines.len(), layout.height), (1, 20.0));
        assert_eq!(layout.runs.iter().map(|run| run.glyphs.glyphs.len()).sum::<usize>(), 2);
    }

    #[test]
    fn what_is_set_across_is_read_as_css_writes_it() {
        let read = TextCombineUpright::parse;
        assert_eq!(read("none"), Some(TextCombineUpright::None));
        assert_eq!(read("all"), Some(TextCombineUpright::All));
        assert_eq!(read("digits"), Some(TextCombineUpright::Digits(2)));
        assert_eq!(read("digits 4"), Some(TextCombineUpright::Digits(4)));
        for text in ["", "digits 5", "digits 1", "all 2", "digits 2 2"] {
            assert_eq!(read(text), None, "{text:?}");
        }
    }
}
