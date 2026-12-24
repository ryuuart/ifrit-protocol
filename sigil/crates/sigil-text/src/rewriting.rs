//! Text that is set otherwise than its author wrote it: with characters left
//! out, as white space that collapses is, with others put in, and with others
//! in the place of some, as capitals are of small letters.
//!
//! The paragraph that is set holds the text as it is set, with the spans and
//! the boxes that go with it, and what the layout says of bytes, clusters and
//! words is said of the author's text.

use std::ops::Range;

use crate::units::{Numbered, Units, words};
use crate::{Layout, Paragraph, Span};

/// Text put together from an author's, stretch by stretch.
#[derive(Debug, Default)]
pub(crate) struct Written {
    text: String,
    /// What stands for some of the author's text, in the order of both.
    kept: Vec<Stretch>,
}

/// A stretch of the text that is set, and what it stands for.
#[derive(Clone, Debug)]
struct Stretch {
    /// The bytes it has in this text.
    here: Range<usize>,
    /// The bytes of the author's text it stands for.
    own: Range<usize>,
    /// Whether each byte stands for the one as far into those, and not all of
    /// them for all of those.
    each: bool,
}

impl Written {
    /// Writes `character`, which stands for the author's from the byte `at`.
    pub(crate) fn keep(&mut self, character: char, at: usize) {
        self.stand(character.encode_utf8(&mut [0; 4]), at..at + character.len_utf8());
    }

    /// Writes `text`, which stands for the bytes of the author's in `own`.
    pub(crate) fn stand(&mut self, text: &str, own: Range<usize>) {
        let here = self.text.len()..self.text.len() + text.len();
        self.text.push_str(text);
        let each = here.len() == own.len() && text.chars().nth(1).is_none();
        self.add(Stretch { here, own, each });
    }

    fn add(&mut self, stretch: Stretch) {
        match self.kept.last_mut() {
            _ if stretch.here.is_empty() => {}
            Some(last)
                if last.each
                    && stretch.each
                    && (last.here.end, last.own.end) == (stretch.here.start, stretch.own.start) =>
            {
                (last.here.end, last.own.end) = (stretch.here.end, stretch.own.end);
            }
            _ => self.kept.push(stretch),
        }
    }

    /// Writes what `other` has in the bytes of `part`, for what it stands for
    /// there.
    fn append(&mut self, other: &Self, part: Range<usize>) {
        let start = self.text.len();
        self.text.push_str(&other.text[part.clone()]);
        let first = other.kept.partition_point(|stretch| stretch.here.end <= part.start);
        for stretch in other.kept[first..].iter().take_while(|stretch| stretch.here.start < part.end) {
            let (from, to) = (stretch.here.start.max(part.start), stretch.here.end.min(part.end));
            let into = stretch.own.start + (from - stretch.here.start);
            let own = if stretch.each { into..into + (to - from) } else { stretch.own.clone() };
            self.add(Stretch { here: from - part.start + start..to - part.start + start, own, each: stretch.each });
        }
    }

    /// The author's text as it is.
    fn whole(text: &str) -> Self {
        Self { text: text.to_owned(), kept: vec![Stretch { here: 0..text.len(), own: 0..text.len(), each: true }] }
    }

    pub(crate) fn text(&self) -> &str {
        &self.text
    }

    /// This text without the bytes in `parts`, which are in order.
    pub(crate) fn without(&self, parts: impl Iterator<Item = Range<usize>>) -> Self {
        let mut own = Self::default();
        let mut from = 0;
        for part in parts {
            own.append(self, from..part.start);
            from = part.end;
        }
        own.append(self, from..self.text.len());
        own
    }

    /// This text with one character more before each byte `at` names, in
    /// order, which stands for nothing of the author's.
    pub(crate) fn with(&self, at: &[(usize, char)]) -> Self {
        let mut own = Self::default();
        let mut from = 0;
        for (at, character) in at {
            own.append(self, from..*at);
            own.text.push(*character);
            from = *at;
        }
        own.append(self, from..self.text.len());
        own
    }

    /// The byte of the author's text that the byte `at` of this one stands
    /// for, where the author's is `length` long.
    pub(crate) fn authored(&self, at: usize, length: usize) -> usize {
        let next = self.kept.partition_point(|stretch| stretch.here.start <= at);
        match next.checked_sub(1).map(|index| &self.kept[index]) {
            Some(stretch) if at < stretch.here.end && stretch.each => stretch.own.start + (at - stretch.here.start),
            Some(stretch) if at < stretch.here.end => stretch.own.start,
            _ => self.kept.get(next).map_or(length, |stretch| stretch.own.start),
        }
    }

    /// How far into the author's text, which is `length` long, what is before
    /// the byte `at` of this one goes: to the end of a letter that is set as
    /// several of which only some are before it.
    fn authored_end(&self, at: usize, length: usize) -> usize {
        let index = self.kept.partition_point(|stretch| stretch.here.end <= at);
        match self.kept.get(index) {
            Some(stretch) if stretch.here.start < at && !stretch.each => stretch.own.end,
            _ => self.authored(at, length),
        }
    }

    /// Where the byte `at` of the author's text is, or what follows it where
    /// it is left out.
    fn written(&self, at: usize) -> usize {
        let index = self.kept.partition_point(|stretch| stretch.own.end <= at);
        self.kept.get(index).map_or(self.text.len(), |stretch| {
            stretch.here.start + if stretch.each { at.saturating_sub(stretch.own.start) } else { 0 }
        })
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
        // White space collapses first, so that a space made as wide as a
        // character stays, and what is put in for the font library is last.
        let mut written = self.collapsed();
        if self.transforms() {
            written = Some(self.transformed(&written.unwrap_or_else(|| Written::whole(&self.text))));
        }
        if self.limits_hyphens() {
            written = Some(self.with_fewer_hyphens(&written.unwrap_or_else(|| Written::whole(&self.text))));
        }
        if self.has_selectors() {
            written = Some(self.with_selectors(&written.unwrap_or_else(|| Written::whole(&self.text))));
        }
        let written = written?;
        (written.text != self.text).then(|| self.written_as(written))
    }

    /// This paragraph without the bytes in `parts`, which are in order.
    pub(crate) fn without(&self, parts: impl Iterator<Item = Range<usize>>) -> Rewritten {
        self.written_as(Written::whole(&self.text).without(parts))
    }

    fn written_as(&self, written: Written) -> Rewritten {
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
        let ruby = self.ruby_at(|range| match self.covered(range) {
            Some(own) => written.written(own.start)..written.written(own.end).max(written.written(own.start)),
            None => {
                sigil_core::report_once("text", crate::annotation::ruby::SPLITS_A_CHARACTER);
                0..0
            }
        });
        let paragraph = Paragraph { text: written.text.clone(), spans, ruby, ..self.clone() };
        Rewritten { paragraph, written, text: self.text.as_str().into() }
    }
}

impl Rewritten {
    /// `layout`, which is of the text as it is set, said of the author's.
    pub(crate) fn authored(&self, mut layout: Layout) -> Layout {
        let own = |at: usize| self.written.authored(at, self.text.len());
        let own_end = |at: usize| self.written.authored_end(at, self.text.len());
        layout.units = match layout.units.asked() {
            None => Units::of(&self.text),
            Some(numbered) => Units::numbered(&self.text, self.numbered(numbered, layout.overflow)),
        };
        for line in &mut layout.lines {
            // What is left out before the first character that is set is of
            // the line that starts with it.
            let start = if line.text.start == 0 { 0 } else { own(line.text.start) };
            line.text = start..own_end(line.text.end).max(start);
        }
        for byte in layout.runs.iter_mut().flat_map(|run| &mut run.text) {
            *byte = own(*byte);
        }
        for annotation in &mut layout.annotations {
            annotation.text = own(annotation.text.start)..own_end(annotation.text.end);
            for byte in annotation.runs.iter_mut().flat_map(|run| &mut run.text) {
                *byte = own(*byte);
            }
        }
        layout.overflow = layout.overflow.map(own);
        layout
    }

    /// What `numbered` says of the glyphs of the text as it is set, which ends
    /// at the byte `cut` where it has an ellipsis, said of the author's.
    fn numbered(&self, numbered: &Numbered, cut: Option<usize>) -> Numbered {
        let own = |at: usize| self.written.authored(at, self.text.len());
        let ellipsis = numbered.starts.partition_point(|start| *start < self.written.text.len());
        // 1. The clusters that stand for one of the author's are one.
        let mut starts: Vec<usize> = Vec::with_capacity(numbered.starts.len());
        let clusters: Vec<usize> = numbered
            .starts
            .iter()
            .enumerate()
            .map(|(index, start)| {
                let start = own(*start);
                if index >= ellipsis || starts.last() != Some(&start) {
                    starts.push(start);
                }
                starts.len() - 1
            })
            .collect();
        // 2. The words are the author's, and the first of an ellipsis goes on
        //    the last that is set.
        let (word_at, words) = words(&self.text);
        let last = cut.map_or(0, |cut| word_at[own(cut.saturating_sub(1))]);
        let glyphs = || numbered.clusters.iter().zip(&numbered.words);
        let first = glyphs().filter(|(cluster, _)| **cluster >= ellipsis).map(|(_, word)| *word).min();
        Numbered {
            clusters: numbered.clusters.iter().map(|cluster| clusters[*cluster]).collect(),
            words: glyphs()
                .map(|(cluster, word)| match first {
                    Some(first) if *cluster >= ellipsis => last + word - first,
                    _ => word_at[starts[clusters[*cluster]]],
                })
                .collect(),
            word_count: first.map_or(words.max(usize::from(!starts.is_empty())), |first| last + numbered.word_count - first),
            starts,
        }
    }
}
