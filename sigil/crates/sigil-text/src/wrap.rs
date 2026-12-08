//! Line breaks chosen over a whole paragraph.
//!
//! Parley breaks a line at the last place that fits and never looks back.
//! The two other ways here look at the paragraph whole: they measure every
//! piece of text between two places a line may break, choose the breaks
//! from those measures, and hand Parley the lines to make.

use parley::BreakReason;
use sigil_core::Color;

use crate::{Layout, Paragraph, hyphen};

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
struct Piece {
    /// How many characters it holds, its trailing white space included.
    characters: u32,
    /// How wide its marks are.
    marks: f32,
    /// How wide the white space after them is: room a line takes only
    /// when another piece follows on it.
    space: f32,
    /// The hyphen's advance, when the piece ends where a word may break.
    hyphen: Option<f32>,
    /// Whether a line must end after it.
    last: bool,
}

/// Every piece of the shaped text, found by breaking it at every place a
/// line may break.
fn pieces(set: &mut parley::Layout<Color>, text: &str) -> Vec<Piece> {
    set.break_all_lines(Some(0.0));
    set.lines()
        .map(|line| {
            let range = line.text_range();
            let metrics = line.metrics();
            let soft = text.get(..range.end).is_some_and(|before| before.ends_with(hyphen::SOFT_HYPHEN));
            let hyphen = soft
                .then(|| {
                    let run = line.runs().last()?;
                    let coords: Vec<i16> = run.normalized_coords().iter().map(|coord| coord.to_bits()).collect();
                    hyphen::mark(run.font(), run.font_size(), &coords).map(|(_, advance)| advance)
                })
                .flatten();
            Piece {
                characters: text.get(range).map_or(0, |piece| piece.chars().count() as u32),
                marks: metrics.advance - metrics.hanging_advance,
                space: metrics.hanging_advance,
                hyphen,
                last: line.break_reason() != BreakReason::Regular,
            }
        })
        .collect()
}

/// How wide a line of `pieces` is: the white space after its last piece
/// hangs, and a word broken at its end shows its hyphen.
fn length(pieces: &[Piece]) -> f32 {
    let Some((end, before)) = pieces.split_last() else {
        return 0.0;
    };
    let ended = if end.last { 0.0 } else { end.hyphen.unwrap_or(0.0) };
    before.iter().map(|piece| piece.marks + piece.space).sum::<f32>() + end.marks + ended
}

/// How far lines start in from the edge: the first of a paragraph, or
/// every other.
#[derive(Clone, Copy)]
struct Indent {
    amount: f32,
    hanging: bool,
}

impl Indent {
    /// The indent of a line that is, or is not, its paragraph's first.
    fn of(self, first: bool) -> f32 {
        if first != self.hanging { self.amount } else { 0.0 }
    }
}

/// The lines of one paragraph when each takes all that fits in `width`,
/// as how many pieces each holds.
fn greedy(pieces: &[Piece], width: f32, indent: Indent) -> Vec<usize> {
    let mut lines = Vec::new();
    let mut from = 0;
    while from < pieces.len() {
        let mut to = from + 1;
        let room = width - indent.of(from == 0);
        while to < pieces.len() && length(&pieces[from..=to]) <= room + 0.01 {
            to += 1;
        }
        lines.push(to - from);
        from = to;
    }
    lines
}

/// The narrowest width that still sets the paragraph in as few lines as
/// `width` does, found to within a hundredth of a unit.
fn balanced(pieces: &[Piece], width: f32, indent: Indent) -> Vec<usize> {
    let lines = greedy(pieces, width, indent);
    let (mut narrow, mut wide) = (0.0_f32, width);
    let mut best = lines.clone();
    while wide - narrow > 0.01 {
        let middle = (narrow + wide) / 2.0;
        let tried = greedy(pieces, middle, indent);
        // A width so narrow that a piece overflows it sets as few lines
        // as any, so the lines must also fit.
        let fits = tried.len() <= lines.len() && spans(&tried).all(|(from, to)| {
            let long = length(&pieces[from..to]) + indent.of(from == 0);
            to - from == 1 && long > width || long <= middle + 0.01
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
fn pretty(pieces: &[Piece], width: f32, em: f32, indent: Indent) -> Vec<usize> {
    let count = pieces.len();
    // best[to] is the least the lines of pieces[..to] can cost, and
    // from[to] where the last of those lines starts.
    let mut best = vec![f32::INFINITY; count + 1];
    let mut from = vec![0_usize; count + 1];
    best[0] = 0.0;
    for to in 1..=count {
        for start in (0..to).rev() {
            let line = &pieces[start..to];
            let room = width - indent.of(start == 0) - length(line);
            if room < -0.01 && line.len() > 1 {
                break;
            }
            let cost = if to == count {
                if line.len() == 1 && start > 0 { width * width } else { 0.0 }
            } else {
                room.max(0.0).powi(2) + if pieces[to - 1].hyphen.is_some() { em * em } else { 0.0 }
            };
            if best[start] + cost < best[to] {
                best[to] = best[start] + cost;
                from[to] = start;
            }
        }
    }
    let mut lines = Vec::new();
    let mut to = count;
    while to > 0 {
        lines.push(to - from[to]);
        to = from[to];
    }
    lines.reverse();
    lines
}

impl Paragraph {
    /// Sets the text in lines `width` wide with breaks chosen over each
    /// paragraph whole, as [`Paragraph::wrap`] asks.
    pub(crate) fn layout_chosen(&self, set: &mut parley::Layout<Color>, width: f32) -> Layout {
        let pieces = pieces(set, &self.text);
        let mut breaker = set.break_lines();
        breaker.state_mut().set_layout_max_advance(width);
        for paragraph in pieces.split_inclusive(|piece| piece.last) {
            let indent = Indent {
                amount: self.indent,
                hanging: self.hanging,
            };
            let lines = match self.wrap {
                Wrap::Wrap => greedy(paragraph, width, indent),
                Wrap::Balance => balanced(paragraph, width, indent),
                Wrap::Pretty => pretty(paragraph, width, self.style.size, indent),
            };
            for (from, to) in spans(&lines) {
                let line = &paragraph[from..to];
                // A line that ends in a hyphen is aligned within what the
                // hyphen leaves.
                let hyphen = line.last().filter(|piece| !piece.last).and_then(|piece| piece.hyphen);
                let state = breaker.state_mut();
                state.set_line_x(0.0);
                state.set_line_max_advance(width - hyphen.unwrap_or(0.0));
                let characters = line.iter().map(|piece| piece.characters).sum::<u32>();
                if characters == 0 || breaker.break_next_with_length(characters).is_none() {
                    break;
                }
            }
            let below = breaker.state().line_y() + f64::from(self.paragraph_spacing);
            breaker.state_mut().set_line_y(below);
        }
        breaker.finish();
        let mut layout = Layout::read(set, &self.text);
        layout.width = width;
        layout.height = layout.lines.iter().map(|line| line.bottom).fold(0.0, f32::max);
        layout
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Align, Fonts, Style};

    /// One face whose letters advance 0.6 em, whose space 0.3 em and whose
    /// hyphen 0.4 em.
    fn fonts() -> Fonts {
        let mut fonts = Fonts::new();
        let names = fonts
            .register(include_bytes!("../../../assets/fonts/Sans.ttf").to_vec())
            .unwrap();
        fonts.set_default(&names[0]).unwrap();
        fonts
    }

    fn paragraph(text: &str, width: f32, wrap: Wrap) -> Paragraph {
        let style = Style {
            size: 10.0,
            line_height: Some(1.0),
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
            for text in ["aaa bbb ccc ddd eee", "aaa bbb\nccc ddd eee fff", "aaa|aaa|aaa bbb", "a"] {
                for (indent, hanging) in [(0.0, false), (7.0, false), (7.0, true)] {
                    let own = Paragraph {
                        align,
                        indent,
                        hanging,
                        ..paragraph(text, 50.0, Wrap::Wrap)
                    };
                    let mut set = own.shape(&mut fonts());
                    let chosen = own.layout_chosen(&mut set, 50.0);
                    let plain = own.layout(&mut fonts());
                    assert_eq!(chosen.lines, plain.lines, "{text:?} {align:?} {indent} {hanging}");
                    assert_eq!(chosen.glyphs(), plain.glyphs(), "{text:?} {align:?} {indent} {hanging}");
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
