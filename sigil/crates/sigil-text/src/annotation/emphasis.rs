//! Emphasis marks: a dot or another small sign beside each character of a
//! text, as Chinese and Japanese are stressed.
//!
//! A mark is a character set by itself in type half the size, once, and drawn
//! beside every character of the text that takes one. Marks take no room along
//! the line, so they are no part of what is shaped.

use sigil_picture::Glyph;

use super::ruby::Base;
use super::{Annotation, Beside, square};
use crate::decoration::Face;
use crate::vertical::RunFace;
use crate::{Fonts, Layout, OBJECT, Paragraph, Run, Style, TextCombineUpright, TextDecorationLine, TextOrientation, TextTransform, unicode};

/// The mark beside each character of a text. The names are those of the CSS
/// `text-emphasis-style` property.
#[derive(Clone, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextEmphasisStyle {
    #[default]
    None,
    /// One of the marks CSS names, `open` or filled. With no `mark` stated it is
    /// a circle beside a line across, and a sesame beside a column.
    Mark { mark: Option<EmphasisMark>, open: bool },
    /// The first character of a text of the author's own.
    Text(String),
}

/// The marks CSS has names for.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum EmphasisMark {
    Dot,
    Circle,
    DoubleCircle,
    Triangle,
    Sesame,
}

/// Which side of its text a mark is on, beside a line across and beside a
/// column: over the one and at the right of the other unless it is said
/// otherwise. The names are those of the CSS `text-emphasis-position` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextEmphasisPosition {
    pub under: bool,
    pub left: bool,
}

impl TextEmphasisStyle {
    /// The value CSS writes as `text`: none, one of filled and open, one of dot,
    /// circle, double-circle, triangle and sesame, both in either order, or a
    /// text in quotes.
    pub fn parse(text: &str) -> Option<Self> {
        let text = text.trim();
        for quote in ['"', '\''] {
            if let Some(quoted) = text.strip_prefix(quote) {
                let own = quoted.strip_suffix(quote)?;
                return (!own.contains(quote)).then(|| Self::Text(own.into()));
            }
        }
        if text == "none" {
            return Some(Self::None);
        }
        let (mut mark, mut open) = (None, None);
        for word in text.split_whitespace() {
            let named = match word {
                "dot" => EmphasisMark::Dot,
                "circle" => EmphasisMark::Circle,
                "double-circle" => EmphasisMark::DoubleCircle,
                "triangle" => EmphasisMark::Triangle,
                "sesame" => EmphasisMark::Sesame,
                "filled" | "open" if open.is_none() => {
                    open = Some(word == "open");
                    continue;
                }
                _ => return None,
            };
            if mark.replace(named).is_some() {
                return None;
            }
        }
        (mark.is_some() || open.is_some()).then(|| Self::Mark { mark, open: open.unwrap_or(false) })
    }

    /// The character that is set, beside a column or a line across, or `None`
    /// for none.
    fn character(&self, vertical: bool) -> Option<&str> {
        let (mark, open) = match self {
            Self::None => return None,
            Self::Text(text) => {
                let end = unicode::grapheme_boundaries(text).nth(1)?;
                return Some(&text[..end]);
            }
            Self::Mark { mark, open } => (*mark, *open),
        };
        let usual = if vertical { EmphasisMark::Sesame } else { EmphasisMark::Circle };
        Some(match (mark.unwrap_or(usual), open) {
            (EmphasisMark::Dot, false) => "\u{2022}",
            (EmphasisMark::Dot, true) => "\u{25E6}",
            (EmphasisMark::Circle, false) => "\u{25CF}",
            (EmphasisMark::Circle, true) => "\u{25CB}",
            (EmphasisMark::DoubleCircle, false) => "\u{25C9}",
            (EmphasisMark::DoubleCircle, true) => "\u{25CE}",
            (EmphasisMark::Triangle, false) => "\u{25B2}",
            (EmphasisMark::Triangle, true) => "\u{25B3}",
            (EmphasisMark::Sesame, false) => "\u{FE45}",
            (EmphasisMark::Sesame, true) => "\u{FE46}",
        })
    }
}

impl TextEmphasisPosition {
    /// The value CSS writes as `text`: over or under, and right or left in
    /// either order, or none of those two for right.
    pub fn parse(text: &str) -> Option<Self> {
        let (mut under, mut left) = (None, None);
        for word in text.split_whitespace() {
            let (stated, value) = match word {
                "over" | "under" => (&mut under, word == "under"),
                "right" | "left" => (&mut left, word == "left"),
                _ => return None,
            };
            if stated.replace(value).is_some() {
                return None;
            }
        }
        Some(Self { under: under?, left: left.unwrap_or(false) })
    }
}

/// The marks of a stretch of text that is in one style.
pub(crate) struct Emphasis {
    /// From the first character that is marked to the last.
    pub beside: Beside,
    /// The byte each that is marked starts at, in order.
    marked: Vec<usize>,
    /// The mark, and what it is set as.
    mark: (Paragraph, Layout),
    colored_by: Option<usize>,
    own_color: bool,
}

/// Where the ink of a cluster stands along its line.
struct Inked {
    byte: usize,
    line: usize,
    start: f32,
    end: f32,
    /// Whether it is one character whatever is in it, as one that stands
    /// upright in a column is.
    whole: bool,
}

impl Paragraph {
    pub(super) fn is_emphasized(&self) -> bool {
        let spans = self.spans.iter().filter_map(|span| span.style.text_emphasis_style.as_ref());
        spans.chain([&self.style.text_emphasis_style]).any(|style| *style != TextEmphasisStyle::None)
    }

    /// The marks of this text by the stretches in one style, with none for a
    /// character that one of the `rubies` is beside on the same side.
    pub(super) fn emphases(&self, rubies: &[Beside], boxes_are_marked: bool, fonts: &mut Fonts) -> Vec<Emphasis> {
        if !self.is_emphasized() {
            return Vec::new();
        }
        let vertical = self.writing_mode.is_vertical();
        let mut edges: Vec<usize> = self.spans.iter().filter_map(|span| self.covered(&span.range)).flat_map(|range| [range.start, range.end]).collect();
        edges.extend([0, self.text.len()]);
        edges.sort_unstable();
        edges.dedup();
        let characters: Vec<usize> = unicode::grapheme_boundaries(&self.text).collect();
        let mut emphases = Vec::new();
        for stretch in edges.windows(2).map(|edges| edges[0]..edges[1]) {
            let (style, colored_by) = self.style_of(&stretch, self.spans.len());
            let Some(mark) = style.text_emphasis_style.character(vertical) else {
                continue;
            };
            let TextEmphasisPosition { under, left } = style.text_emphasis_position;
            let over = !if vertical { left } else { under };
            let own = characters.partition_point(|at| *at < stretch.start)..characters.partition_point(|at| *at < stretch.end);
            let marked = characters[own].iter().copied().filter(|at| {
                let character = self.text[*at..].chars().next();
                let shows = |character| {
                    if character == OBJECT { boxes_are_marked } else { unicode::is_emphasized(character) && !unicode::is_ignorable(character) }
                };
                character.is_some_and(shows) && !rubies.iter().any(|ruby| ruby.over == over && ruby.range.contains(at))
            });
            let marked: Vec<usize> = marked.collect();
            let (Some(first), Some(last)) = (marked.first(), marked.last()) else {
                continue;
            };
            let range = *first..last + 1;
            let raise = self.raise_of(&stretch, self.spans.len(), &mut fonts.context, &mut fonts.scratch).by;
            let (above, below) = if self.stands() {
                (style.size / 2.0, style.size / 2.0)
            } else {
                let face = Face::of(&style, fonts);
                square(face.ascent, face.descent, style.size)
            };
            let (above, below) = (above + raise, below - raise);
            let own_color = style.text_emphasis_color.is_some();
            let mark = Paragraph {
                writing_mode: self.writing_mode,
                ..Paragraph::new(mark, mark_style(&style))
            };
            let set = mark.layout(fonts);
            emphases.push(Emphasis {
                beside: Beside { range, level: 0, over, above, below, near: if over { above } else { below }, thick: mark.style.size },
                marked,
                mark: (mark, set),
                colored_by: colored_by.filter(|_| !own_color),
                own_color,
            });
        }
        emphases
    }

    /// The marks of `emphasis` beside each line of `layout` that has any,
    /// whose rubies stand on `bases`.
    pub(super) fn marks_beside(&self, emphasis: &Emphasis, layout: &Layout, bases: &[Base]) -> Vec<Annotation> {
        let mut annotations = Vec::new();
        let (mark, set) = (&emphasis.mark.0, &emphasis.mark.1);
        let Some(own) = set.lines.first() else {
            return annotations;
        };
        let (from, length) = if set.vertical { (own.top, own.bottom - own.top) } else { (own.left, own.width) };
        let middles = self.middles(emphasis, layout, bases);
        for places in middles.chunk_by(|one, other| one.1 == other.1) {
            let index = places[0].1;
            let line = &layout.lines[index];
            // The mark once on its line, at the start of it, and then at every
            // place from there.
            let mut stood = set.clone();
            self.stand_beside(&mut stood, (mark, own), &emphasis.beside, line, -from - length / 2.0);
            let mut runs = stood.runs;
            for run in &mut runs {
                let (glyphs, starts, advances) = (std::mem::take(&mut run.glyphs.glyphs), run.starts().into_owned(), std::mem::take(&mut run.advances));
                run.line = index;
                run.colored_by = emphasis.colored_by;
                run.text.clear();
                for (byte, _, middle) in places {
                    let (across, down) = if layout.vertical { (0.0, *middle) } else { (*middle, 0.0) };
                    run.glyphs.glyphs.extend(glyphs.iter().map(|glyph| Glyph { x: glyph.x + across, y: glyph.y + down, ..*glyph }));
                    run.text.extend(glyphs.iter().map(|_| *byte));
                    run.advances.extend(&advances);
                }
                run.starts = Some(places.iter().flat_map(|(.., middle)| starts.iter().map(move |start| start + middle)).collect());
            }
            let ends = places.iter().map(|(.., middle)| *middle);
            let along = ends.clone().fold(f32::INFINITY, f32::min) - length / 2.0..ends.fold(f32::NEG_INFINITY, f32::max) + length / 2.0;
            let (first, last) = (places[0].0, places[places.len() - 1].0);
            let last = last + unicode::grapheme_boundaries(&self.text[last..]).nth(1).unwrap_or(0);
            annotations.push(Annotation {
                line: index,
                text: first..last,
                rect: self.room_beside(&emphasis.beside, line, along),
                runs,
                decorations: Vec::new(),
                own_color: emphasis.own_color,
            });
        }
        annotations
    }

    /// The byte of each character of `layout` that is marked, its line, and
    /// where the middle of it stands along that, in the order of the text.
    fn middles(&self, emphasis: &Emphasis, layout: &Layout, bases: &[Base]) -> Vec<(usize, usize, f32)> {
        // 1. Where the glyphs of each cluster stand, by the advances of their
        //    faces: no spacing after a letter moves its mark.
        let mut clusters: Vec<Inked> = Vec::new();
        for run in &layout.runs {
            let upright = layout.vertical && !lies(run);
            let face = (!upright).then(|| RunFace::of(run));
            for (index, byte) in run.text.iter().enumerate() {
                // An ellipsis is no part of the text it is set in place of.
                let ellipsis = self.ellipsis.is_some() && layout.overflow == Some(*byte);
                if ellipsis {
                    continue;
                }
                let (start, length) = match &face {
                    Some(face) => {
                        let glyph = &run.glyphs.glyphs[index];
                        (if layout.vertical { glyph.y } else { glyph.x }, face.advance(glyph.id).unwrap_or(0.0))
                    }
                    None => {
                        let lead = bases.iter().find(|base| base.left.0 == *byte).map_or(0.0, |base| base.lead);
                        (run.starts()[index] + lead, run.glyphs.size)
                    }
                };
                if length > 0.0 {
                    clusters.push(Inked { byte: *byte, line: run.line, start, end: start + length, whole: upright });
                }
            }
        }
        clusters.sort_by_key(|cluster| cluster.byte);
        clusters.dedup_by(|next, kept| {
            let same = next.byte == kept.byte;
            if same {
                (kept.start, kept.end) = (kept.start.min(next.start), kept.end.max(next.end));
            }
            same
        });
        // 2. The characters in each: several where a face draws them as one
        //    letter, which has a mark for each.
        let shows = |at: &usize| self.text[*at..].chars().next().is_some_and(|character| {
            character != OBJECT && !character.is_control() && !unicode::is_white_space(character) && !unicode::is_ignorable(character)
        });
        let characters: Vec<usize> = unicode::grapheme_boundaries(&self.text).filter(shows).collect();
        let mut middles = Vec::with_capacity(emphasis.marked.len());
        for (index, cluster) in clusters.iter().enumerate() {
            let line_end = layout.lines[cluster.line].text.end.min(layout.overflow.unwrap_or(usize::MAX));
            let to = clusters.get(index + 1).map_or(line_end, |next| next.byte.min(line_end));
            let own = characters.partition_point(|at| *at < cluster.byte)..characters.partition_point(|at| *at < to);
            let own = if cluster.whole { own.start..own.end.min(own.start + 1) } else { own };
            let each = (cluster.end - cluster.start) / own.len().max(1) as f32;
            for (place, byte) in characters[own.start..own.end.max(own.start)].iter().enumerate() {
                if emphasis.marked.binary_search(byte).is_ok() {
                    middles.push((*byte, cluster.line, cluster.start + each * (place as f32 + 0.5)));
                }
            }
        }
        middles
    }
}

/// What a mark beside text in `style` is set in: upright beside a column,
/// as the text beside it may not be.
fn mark_style(style: &Style) -> Style {
    Style {
        size: style.size / 2.0,
        color: style.text_emphasis_color.unwrap_or(style.color),
        horizontal_scale: 1.0,
        letter_spacing: 0.0,
        word_spacing: 0.0,
        text_orientation: TextOrientation::Upright,
        text_combine_upright: TextCombineUpright::None,
        text_transform: TextTransform::NONE,
        text_decoration_line: TextDecorationLine::NONE,
        text_emphasis_style: TextEmphasisStyle::None,
        ..style.clone()
    }
}

/// Whether a run in a column lies on its side.
fn lies(run: &Run) -> bool {
    run.glyphs.glyph_transform.as_ref().is_some_and(|drawn| drawn.as_coeffs()[1] != 0.0)
}

#[cfg(test)]
mod tests;
