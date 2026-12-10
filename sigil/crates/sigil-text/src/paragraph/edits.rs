//! Edits: what changes a paragraph's text, spans, placeholders and
//! settings, and what each leaves to be done again.
//!
//! An edit that can change the words (the text, a style that can move a
//! glyph, a placeholder's size, the settings) forgets them and moves the
//! words revision; the next analysis cuts the whole text again and shaping
//! finds every unchanged word in the collection's cache. An edit of paint
//! alone leaves the words and every shaped word as they are.

use std::ops::Range;
use std::sync::OnceLock;

use crate::paragraph::span::{Span, normalise, shaping_runs};
use crate::paragraph::{Paragraph, Placeholder, Settings, TextEdit};
use crate::style::{PaintStyle, Partial, Style};
use crate::unicode::OBJECT_REPLACEMENT;

impl Paragraph {
    /// Appends `text` set in `style`.
    pub fn push(&mut self, text: &str, style: Style) {
        if text.is_empty() {
            return;
        }
        let start = self.text.len();
        self.text.push_str(text);
        self.append_span(start..self.text.len(), style);
        self.text_edited(TextEdit {
            start,
            removed: 0,
            inserted: text.len(),
        });
    }

    /// Appends an inline slot: its record, and one object replacement
    /// character set in `style`, which the glue around it is measured in.
    pub fn push_placeholder(&mut self, placeholder: Placeholder, style: Style) {
        self.placeholders.push(placeholder);
        let mut character = [0; 4];
        self.push(OBJECT_REPLACEMENT.encode_utf8(&mut character), style);
    }

    /// Changes the size of the inline slot at `index`.
    ///
    /// # Panics
    ///
    /// When there is no slot at `index`.
    pub fn set_placeholder(&mut self, index: usize, placeholder: Placeholder) {
        if self.placeholders[index] != placeholder {
            self.placeholders[index] = placeholder;
            self.mark_stale();
        }
    }

    /// Replaces the text in `range` with `text`.
    ///
    /// The range is clamped to the text. What is inserted takes the style
    /// of the text at the edit's start (at the end of the text, the last
    /// span's). A span boundary at the edit's start stays before what is
    /// inserted when it ends a span, and moves after it when it starts
    /// one, so the inserted text belongs to the span it was typed into.
    ///
    /// Slots are matched to their records by order, so an edit that adds
    /// or removes an object replacement character shifts which record each
    /// later slot takes.
    ///
    /// # Panics
    ///
    /// When an end of the clamped range is not on a character boundary.
    pub fn replace(&mut self, range: Range<usize>, text: &str) {
        let length = self.text.len();
        let start = range.start.min(length);
        let end = range.end.clamp(start, length);
        if start == end && text.is_empty() {
            return;
        }
        let style = self
            .spans
            .iter()
            .find(|span| span.range.start <= start && (start < span.range.end || span.range.end == length))
            .map_or_else(|| self.base.clone(), |span| span.style.clone());
        self.text.replace_range(start..end, text);

        let (removed, inserted) = (end - start, text.len());
        let remap = |position: usize, ends_a_span: bool| {
            // Remove `start..end`, then open a gap of what was inserted.
            let mut position = if position > start {
                if position >= end { position - removed } else { start }
            } else {
                position
            };
            if position > start || (position == start && !ends_a_span) {
                position += inserted;
            }
            position
        };
        for span in &mut self.spans {
            span.range = remap(span.range.start, false)..remap(span.range.end, true);
        }
        if inserted > 0 {
            self.spans.push(Span {
                range: start..start + inserted,
                style,
            });
        }
        self.renormalise();
        self.text_edited(TextEdit {
            start,
            removed,
            inserted,
        });
    }

    /// Sets the text in `range`, clamped to the text, in `style`.
    pub fn set_style(&mut self, range: Range<usize>, style: Style) {
        if self.restyle(range, |_| style.clone()) {
            self.mark_stale();
        }
    }

    /// Paints the text in `range`, clamped to the text, with `paint`.
    ///
    /// Paint moves no glyph, so the words, every shaped word and the words
    /// revision stay as they are, and nothing is shaped again.
    pub fn set_paint(&mut self, range: Range<usize>, paint: PaintStyle) {
        self.restyle(range, |style| Style {
            shaping: style.shaping.clone(),
            paint: paint.clone(),
        });
    }

    /// Lays `partial` over the style of each span the text in `range`
    /// covers, keeping whatever it does not state.
    ///
    /// A partial that states a field the shaper reads leaves the words to
    /// be found again; one that states only paint leaves them standing, as
    /// [`set_paint`](Paragraph::set_paint) does.
    pub fn apply(&mut self, range: Range<usize>, partial: &Partial) {
        if partial.is_empty() {
            return;
        }
        if self.restyle(range, |style| style.with(partial)) && partial.reshapes() {
            self.mark_stale();
        }
    }

    /// Replaces the settings. The words are found again only if something
    /// in them differs.
    pub fn set_settings(&mut self, settings: Settings) {
        if settings != self.settings {
            self.settings = settings;
            self.mark_stale();
        }
    }

    /// Removes the text, its spans and its slots. Settings stay, and text
    /// pushed or inserted afterwards with no style of its own is set in the
    /// style the text began with.
    pub fn clear(&mut self) {
        if let Some(first) = self.spans.first() {
            self.base = first.style.clone();
        }
        self.spans.clear();
        self.runs.clear();
        self.placeholders.clear();
        if !self.text.is_empty() {
            let removed = self.text.len();
            self.text.clear();
            self.text_edited(TextEdit {
                start: 0,
                removed,
                inserted: 0,
            });
        } else {
            self.mark_stale();
        }
    }

    /// Restyles the text in `range` with what `style` makes of each covered
    /// span's style, and normalises. Whether the range covered any text.
    fn restyle(&mut self, range: Range<usize>, style: impl Fn(&Style) -> Style) -> bool {
        let length = self.text.len();
        let start = range.start.min(length);
        let end = range.end.clamp(start, length);
        if start == end {
            return false;
        }
        let mut spans = Vec::with_capacity(self.spans.len() + 2);
        for span in self.spans.drain(..) {
            let (from, to) = (span.range.start, span.range.end);
            if to <= start || from >= end {
                spans.push(span);
                continue;
            }
            if from < start {
                spans.push(Span {
                    range: from..start,
                    style: span.style.clone(),
                });
            }
            spans.push(Span {
                range: from.max(start)..to.min(end),
                style: style(&span.style),
            });
            if to > end {
                spans.push(Span {
                    range: end..to,
                    style: span.style,
                });
            }
        }
        self.spans = spans;
        self.renormalise();
        true
    }

    /// Normalises the spans and finds the shaping runs again. A text left
    /// empty keeps the style it began with as the one it would be set in.
    fn renormalise(&mut self) {
        if self.text.is_empty()
            && let Some(first) = self.spans.first()
        {
            self.base = first.style.clone();
        }
        normalise(&mut self.spans, self.text.len(), &self.base);
        self.runs = shaping_runs(&self.spans);
    }

    /// Records an edit of the text: the log, the sentences, the words.
    fn text_edited(&mut self, edit: TextEdit) {
        self.log.record(edit);
        self.sentences = OnceLock::new();
        self.mark_stale();
    }
}
