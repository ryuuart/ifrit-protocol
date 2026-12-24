//! Text that is set otherwise than its author wrote it: with characters left
//! out, as white space that collapses is, and others put in.
//!
//! The paragraph that is set holds the text as it is set, with the spans and
//! the boxes that go with it, and what the layout says of bytes, clusters and
//! words is said of the author's text.

use std::ops::Range;

use crate::units::Units;
use crate::{Layout, Paragraph, Span};

/// Text put together from an author's, stretch by stretch.
#[derive(Debug, Default)]
pub(crate) struct Written {
    text: String,
    /// Where each stretch of characters that follow one another in both texts
    /// starts in this one, and the bytes it has in the author's.
    kept: Vec<(usize, Range<usize>)>,
}

impl Written {
    /// Writes `character`, which stands for the author's from the byte `at`.
    pub(crate) fn keep(&mut self, character: char, at: usize) {
        let end = at + character.len_utf8();
        match self.kept.last_mut() {
            Some((start, own)) if own.end == at && *start + own.len() == self.text.len() => own.end = end,
            _ => self.kept.push((self.text.len(), at..end)),
        }
        self.text.push(character);
    }

    /// Writes `character`, which stands for nothing of the author's.
    pub(crate) fn put(&mut self, character: char) {
        self.text.push(character);
    }

    /// The author's text as it is.
    fn whole(text: &str) -> Self {
        Self { text: text.to_owned(), kept: vec![(0, 0..text.len())] }
    }

    /// The characters written so far, each with the byte of the author's text,
    /// which is `length` long, that it stands for.
    pub(crate) fn characters(&self, length: usize) -> impl Iterator<Item = (usize, char)> {
        self.text.char_indices().map(move |(at, character)| (self.authored(at, length), character))
    }

    /// The byte of the author's text that the byte `at` of this one stands
    /// for, where the author's is `length` long.
    fn authored(&self, at: usize, length: usize) -> usize {
        let next = self.kept.partition_point(|(start, _)| *start <= at);
        let following = self.kept.get(next).map_or(length, |(_, own)| own.start);
        match next.checked_sub(1).map(|index| &self.kept[index]) {
            Some((start, own)) if at < start + own.len() => own.start + (at - start),
            _ => following,
        }
    }

    /// Where the byte `at` of the author's text is, or what follows it where
    /// it is left out.
    fn written(&self, at: usize) -> usize {
        let index = self.kept.partition_point(|(_, own)| own.end <= at);
        self.kept.get(index).map_or(self.text.len(), |(start, own)| start + at.saturating_sub(own.start))
    }
}

/// A paragraph as it is set, for one that is set otherwise than it is written.
#[derive(Debug)]
pub(crate) struct Rewritten {
    pub paragraph: Paragraph,
    written: Written,
    /// The author's text.
    text: Box<str>,
}

impl Paragraph {
    /// This paragraph as it is set, where that is otherwise than it is
    /// written. What is set so is set as it is written.
    pub(crate) fn rewritten(&self) -> Option<Rewritten> {
        let mut written = self.collapsed();
        if self.has_selectors() {
            written = Some(self.with_selectors(written.unwrap_or_else(|| Written::whole(&self.text))));
        }
        let written = written?;
        if written.text == self.text {
            return None;
        }
        // Every span keeps its place among them, so a run still names the one
        // that coloured it.
        let spans = self
            .spans
            .iter()
            .map(|span| {
                let (from, to) = (span.range.start.min(self.text.len()), span.range.end.min(self.text.len()));
                let range = if self.text.is_char_boundary(from) && self.text.is_char_boundary(to) {
                    let start = written.written(from);
                    start..written.written(to).max(start)
                } else {
                    // It is applied to nothing, and is reported here since no
                    // byte of the text that is set says it was so.
                    sigil_core::report_once("text", crate::paragraph::SPLITS_A_CHARACTER);
                    written.text.len()..written.text.len()
                };
                Span { range, style: span.style.clone() }
            })
            .collect();
        let paragraph = Paragraph { text: written.text.clone(), spans, ..self.clone() };
        Some(Rewritten { paragraph, written, text: self.text.as_str().into() })
    }
}

impl Rewritten {
    /// `layout`, which is of the text as it is set, said of the author's.
    pub(crate) fn authored(&self, mut layout: Layout) -> Layout {
        let own = |at: usize| self.written.authored(at, self.text.len());
        for line in &mut layout.lines {
            // What is left out before the first character that is set is of
            // the line that starts with it.
            let start = if line.text.start == 0 { 0 } else { own(line.text.start) };
            line.text = start..own(line.text.end).max(start);
        }
        for byte in layout.runs.iter_mut().flat_map(|run| &mut run.text) {
            *byte = own(*byte);
        }
        layout.overflow = layout.overflow.map(own);
        if layout.units.asked().is_none() {
            layout.units = Units::of(&self.text);
        }
        layout
    }
}
