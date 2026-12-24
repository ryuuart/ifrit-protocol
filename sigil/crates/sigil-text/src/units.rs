//! Which cluster and which word each glyph of a layout belongs to.
//!
//! Both are numbered from the text and not from where the glyphs landed, so
//! a word keeps its number however the lines break and whichever way its
//! script reads.

use std::sync::OnceLock;

use crate::{Layout, Run};

/// For every byte of `text`, and one past the last, the number of the word
/// it lies in, and how many words there are.
///
/// A word is a stretch of characters with no white space in it. White space
/// counts with the word before it, and with the first word when it leads
/// the text. Text with no spaces between its words, as Chinese and Japanese
/// are written, is one word a stretch.
pub(crate) fn words(text: &str) -> (Vec<usize>, usize) {
    let mut at = Vec::with_capacity(text.len() + 1);
    let mut count = 0;
    let mut current = 0;
    let mut inside = false;
    for character in text.chars() {
        if character.is_whitespace() {
            inside = false;
        } else if !inside {
            inside = true;
            current = count;
            count += 1;
        }
        at.extend(std::iter::repeat_n(current, character.len_utf8()));
    }
    at.push(current);
    (at, count)
}

/// The clusters and the words of a layout, numbered the first time someone
/// asks for them: most layouts are painted, and nobody asks.
///
/// They follow from the text and from the byte each glyph came from, so
/// whoever takes glyphs out of a layout, or says otherwise what a byte of it
/// is, asks for them first where they are to stay as they were. What is
/// numbered stays so for as long as the layout lives.
#[derive(Clone, Debug, Default)]
pub(crate) struct Units {
    text: Box<str>,
    numbered: OnceLock<Numbered>,
}

/// Which cluster and which word each glyph belongs to, in the order
/// [`Layout::glyphs`] has them, and how many of each there are.
#[derive(Clone, Debug, Default, PartialEq)]
pub(crate) struct Numbered {
    pub(crate) clusters: Vec<usize>,
    pub(crate) words: Vec<usize>,
    /// The byte each cluster starts at, in order. Those of an ellipsis, which is
    /// no part of the text, start past its end.
    pub(crate) starts: Vec<usize>,
    pub(crate) word_count: usize,
}

impl Units {
    /// Those of a layout whose glyphs say which byte of `text` they are of.
    pub(crate) fn of(text: &str) -> Self {
        Self { text: text.into(), numbered: OnceLock::new() }
    }

    /// Those of a layout whose glyphs are `numbered` in the order it has them.
    pub(crate) fn numbered(text: &str, numbered: Numbered) -> Self {
        Self { text: text.into(), numbered: numbered.into() }
    }

    /// What [`Layout::numbered`] answered, where it has been asked.
    pub(crate) fn asked(&self) -> Option<&Numbered> {
        self.numbered.get()
    }
}

impl Numbered {
    fn read(runs: &[Run], text: &str) -> Self {
        let bytes = || runs.iter().flat_map(|run| run.text.iter().copied());
        let mut starts: Vec<usize> = bytes().collect();
        starts.sort_unstable();
        starts.dedup();
        let (word_at, words) = words(text);
        Self {
            clusters: bytes().map(|byte| starts.binary_search(&byte).unwrap_or_default()).collect(),
            words: bytes().map(|byte| word_at.get(byte).copied().unwrap_or_default()).collect(),
            // White space alone is of the first word, which it is all there is of.
            word_count: words.max(usize::from(!starts.is_empty())),
            starts,
        }
    }
}

impl Layout {
    /// The clusters and the words of the layout, numbered now if they have
    /// not been.
    pub(crate) fn numbered(&self) -> &Numbered {
        self.units.numbered.get_or_init(|| Numbered::read(&self.runs, &self.units.text))
    }

    /// Puts the `runs` of an initial at the head of `line`, whose glyphs are of
    /// `text` but none among the clusters numbered so far.
    pub(crate) fn insert_initial(&mut self, line: usize, runs: Vec<Run>, text: &str) {
        let at = self.runs.partition_point(|run| run.line < line);
        if let Some(numbered) = self.units.numbered.get_mut() {
            let first = self.runs[..at].iter().map(|run| run.text.len()).sum::<usize>();
            let own = Numbered::read(&runs, text);
            let before = numbered.clusters[..first].iter().max().map_or(0, |last| last + 1);
            for cluster in &mut numbered.clusters[first..] {
                *cluster += own.starts.len();
            }
            numbered.clusters.splice(first..first, own.clusters.iter().map(|cluster| before + cluster));
            numbered.words.splice(first..first, own.words);
            numbered.starts.splice(before..before, own.starts);
        }
        self.runs.splice(at..at, runs);
    }

    /// Numbers the glyphs as those of the text that is set, which past the byte
    /// `end` is an ellipsis and no part of the paragraph's, `length` long.
    pub(crate) fn number_with_ellipsis(&mut self, end: usize, length: usize) {
        self.numbered();
        if let Some(numbered) = self.units.numbered.get_mut() {
            let first = numbered.starts.partition_point(|start| *start < end);
            numbered.starts[first..].iter_mut().for_each(|start| *start += length - end);
        }
    }

    /// Leaves out the runs from line `most` on, whose glyphs are the last.
    /// The clusters and words that stay are numbered as they were among all.
    pub(crate) fn drop_runs_from(&mut self, most: usize) {
        self.numbered();
        self.runs.retain(|run| run.line < most);
        let left = self.runs.iter().map(|run| run.text.len()).sum();
        if let Some(numbered) = self.units.numbered.get_mut() {
            numbered.clusters.truncate(left);
            numbered.words.truncate(left);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn white_space_alone_is_the_one_word_its_glyphs_are_of() {
        use crate::{Paragraph, testing};
        for (text, count) in [("", 0), (" ", 1), ("\t", 1), (" \n ", 1), (" a", 1)] {
            let layout = Paragraph::new(text, crate::Style::default()).layout(&mut testing::fonts());
            assert_eq!(layout.words(), count, "{text:?}");
            assert!(layout.glyphs().iter().all(|glyph| glyph.word < count), "{text:?}");
        }
    }

    /// What `layout` answers is the cluster and the word each byte is of in
    /// `text`, whoever asks and whenever.
    #[test]
    fn units_asked_for_late_are_those_numbered_at_once() {
        use crate::{
            Align, Block, Flow, Paragraph, Partial, Span, Style, TextBoxTrim, TextCombineUpright, TextJustify, Wrap, WritingMode,
            testing,
        };
        let style = || Style { family: testing::HAN_THEN_SANS.into(), size: 10.0, ..Style::default() };
        let base = Paragraph { width: Some(40.0), ..Paragraph::new("ab ffi cd\n\u{4e2d}\u{3042} 12 e\u{301}f gh", style()) };
        let combined = Span {
            range: 17..19,
            style: Partial { text_combine_upright: Some(TextCombineUpright::All), ..Partial::default() },
        };
        let own = [
            base.clone(),
            Paragraph { max_lines: Some(2), ..base.clone() },
            Paragraph { max_lines: Some(2), ellipsis: Some("..".into()), ..base.clone() },
            Paragraph { text_box_trim: TextBoxTrim::TrimBoth, ..base.clone() },
            Paragraph { wrap: Wrap::Pretty, ..base.clone() },
            Paragraph { align: Align::Justify, text_justify: TextJustify::InterCharacter, ..base.clone() },
            Paragraph { writing_mode: WritingMode::VerticalRl, ..base.clone() },
            Paragraph { writing_mode: WritingMode::VerticalRl, max_lines: Some(2), ..base.clone() },
            Paragraph { writing_mode: WritingMode::VerticalRl, spans: vec![combined], ..base.clone() },
        ];
        let mut fonts = testing::fonts();
        for paragraph in own {
            // The bytes of the whole text's glyphs, which the clusters are
            // numbered over whether or not all of them are set. With an
            // ellipsis it is the text it ends that is numbered.
            let whole = Paragraph { max_lines: None, ellipsis: None, ..paragraph.clone() }.layout(&mut fonts);
            let mut starts: Vec<usize> = whole.runs.iter().flat_map(|run| run.text.clone()).collect();
            starts.sort_unstable();
            starts.dedup();
            let (word_at, count) = words(&paragraph.text);
            let check = |layout: &Layout| {
                let glyphs = layout.glyphs();
                assert!(!glyphs.is_empty());
                assert_eq!(glyphs.len(), layout.runs.iter().map(|run| run.glyphs.glyphs.len()).sum::<usize>());
                let cut = layout.overflow.filter(|_| paragraph.ellipsis.is_some());
                for glyph in &glyphs {
                    assert_eq!(glyph.text, layout.runs[glyph.run].text[glyph.index]);
                    if cut.is_none_or(|cut| glyph.text < cut) {
                        assert_eq!(starts[glyph.cluster], glyph.text, "{paragraph:?}");
                        assert_eq!(glyph.word, word_at[glyph.text], "{paragraph:?}");
                    }
                }
                if cut.is_none() {
                    assert_eq!((layout.clusters(), layout.words()), (starts.len(), count), "{paragraph:?}");
                }
            };
            let layout = paragraph.layout(&mut fonts);
            // Of a copy recoloured before anybody asks, as of the layout.
            check(&layout.with_span_colors(&[]));
            check(&layout);
            if !layout.vertical && paragraph.max_lines.is_none() {
                let flow: &mut dyn Flow = &mut Block { width: 60.0, height: None };
                check(&paragraph.layout_in(&mut fonts, flow));
            }
        }
    }

    #[test]
    fn words_are_what_white_space_parts() {
        let table = [
            ("", vec![0], 0),
            ("ab", vec![0, 0, 0], 1),
            ("a b", vec![0, 0, 1, 1], 2),
            (" a", vec![0, 0, 0], 1),
            ("a\n\tb ", vec![0, 0, 0, 1, 1, 1], 2),
            ("é x", vec![0, 0, 0, 1, 1], 2),
        ];
        for (text, at, count) in table {
            assert_eq!(words(text), (at, count), "{text:?}");
        }
    }
}
