//! Shaping: each word cut into segments of one style, script, direction,
//! face and form, each segment shaped through the collection's cache,
//! lazily and in order up to a frontier.

use std::sync::Arc;

use icu_locale_core::LanguageIdentifier;
use icu_properties::props::Script;
use smallvec::SmallVec;

use crate::fonts::{FaceMetrics, Fonts};
use crate::paragraph::paragraph::Cursor;
use crate::paragraph::span::ShapingRun;
use crate::paragraph::{Paragraph, Placeholder, Segment, SegmentForm, ShapedWord, Span, Word, WritingMode};
use crate::shape::{Direction, ShapeRequest, Shaped};
use crate::style::{ShapingStyle, VerticalForm};
use crate::unicode::{Levels, Orientation, ScriptRun, inherits_face, orientation};

impl Paragraph {
    /// Shapes the words up to `count`, analysing first if the words are
    /// stale. Words already shaped are not shaped again, so asking for the
    /// next few words as a breaker reaches them costs only those.
    ///
    /// When `fonts` is another collection than the words were shaped
    /// against, or the same one at another revision, shaping starts again
    /// from the first word; the analysis stands.
    pub fn shape_to(&mut self, fonts: &mut Fonts, count: usize) {
        self.analyse();
        let collection = (fonts.identity(), fonts.revision());
        if self.shaping.fonts != Some(collection) {
            self.shaping.restart();
            self.shaping.fonts = Some(collection);
        }
        let count = count.min(self.analysis.words.len());
        if self.shaping.words.len() >= count {
            return;
        }
        let mut shaper = WordShaper {
            text: &self.text,
            spans: &self.spans,
            runs: &self.runs,
            scripts: &self.analysis.scripts,
            levels: &self.analysis.levels,
            placeholders: &self.placeholders,
            vertical: self.settings.writing_mode == WritingMode::Vertical,
            cursor: &mut self.shaping.cursor,
            fonts,
        };
        while self.shaping.words.len() < count {
            let word = &self.analysis.words[self.shaping.words.len()];
            self.shaping.words.push(shaper.word(word));
        }
    }

    /// Shapes every word, analysing first if the words are stale.
    pub fn shape(&mut self, fonts: &mut Fonts) {
        self.shape_to(fonts, usize::MAX);
    }
}

/// Everything shaping one word reads, borrowed from the paragraph, with the
/// cursors that move forward as words are shaped in order.
pub(super) struct WordShaper<'a> {
    pub(super) text: &'a str,
    pub(super) spans: &'a [Span],
    pub(super) runs: &'a [ShapingRun],
    pub(super) scripts: &'a [ScriptRun],
    pub(super) levels: &'a Levels,
    pub(super) placeholders: &'a [Placeholder],
    pub(super) vertical: bool,
    pub(super) cursor: &'a mut Cursor,
    pub(super) fonts: &'a mut Fonts,
}

impl<'a> WordShaper<'a> {
    /// What shaping adds to `word`: its segments and width, its hyphen and
    /// its glue. An inline slot has no segments and its record's width.
    fn word(&mut self, word: &Word) -> ShapedWord {
        if let Some(index) = word.placeholder {
            return ShapedWord {
                width: self.placeholders[index].width,
                ..ShapedWord::default()
            };
        }
        let (segments, width, last_run) = self.segments(word);
        let hyphen = if word.hyphen {
            let run = last_run.unwrap_or_else(|| self.run_at(word.text.start));
            self.hyphen(run)
        } else {
            None
        };
        ShapedWord {
            width,
            space_width: self.glue(word),
            hyphen,
            segments,
        }
    }

    /// The word's content cut into segments and shaped, with the content's
    /// width and the shaping run the last segment was in.
    ///
    /// A segment ends where:
    ///
    /// 1. the shaping style changes (a change of paint alone is no change:
    ///    segments are cut at shaping runs, not spans),
    /// 2. a script run ends,
    /// 3. the bidirectional level changes,
    /// 4. the face a character resolves to changes, a character that takes
    ///    the face of its neighbour never cutting, or
    /// 5. in a vertical paragraph, the form a character stands in changes.
    ///
    /// Each segment's text is mapped into the case its style asks for (a
    /// capitalisation only on the segment that opens the word), and the
    /// mapped text is what is shaped and what keys the cache. An upright
    /// segment is shaped down the column; every other one across a line, in
    /// the direction of its level. A tate-chu-yoko segment takes its face's
    /// ascent and descent along the column, its offset on its baseline
    /// inside that box.
    fn segments(&mut self, word: &Word) -> (SmallVec<[Segment; 1]>, f32, Option<usize>) {
        let (text, spans, runs, levels) = (self.text, self.spans, self.runs, self.levels);
        let mut segments = SmallVec::new();
        let mut width = 0.0;
        let mut last_run = None;
        let content_end = word.text.end;
        let mut start = word.text.start;
        while start < content_end {
            // 1. to 3. The furthest the segment can reach.
            let run_index = self.run_at(start);
            let run = &runs[run_index];
            let script = self.script_at(start);
            let level = levels.at(start);
            let mut limit = content_end.min(run.range.end).min(script.range.end);
            if let Levels::Mixed(each) = levels {
                limit = start + each[start..limit].iter().take_while(|&&next| next == level).count();
            }
            let style = &spans[run.span].style.shaping;
            let Some(primary) = self.fonts.face(style) else {
                // A collection with no face at all shapes nothing.
                return (segments, width, last_run);
            };

            // 4. and 5. Extend while the face, and in a column the form,
            // stay put.
            let mut face = None;
            let mut form = if self.vertical { SegmentForm::Upright } else { SegmentForm::Flow };
            let mut form_found = false;
            let mut end = start;
            for (at, character) in text[start..limit].char_indices() {
                let at = start + at;
                let after = at + character.len_utf8();
                if inherits_face(character) {
                    end = after;
                    continue;
                }
                if self.vertical {
                    let character_form = vertical_form(style.vertical_form, character);
                    if !form_found {
                        (form, form_found) = (character_form, true);
                    } else if character_form != form {
                        break;
                    }
                }
                let resolved = self.fonts.resolve(&primary, character, script.script, style.language.as_ref());
                match &face {
                    None => face = Some(resolved),
                    Some(face) if *face != resolved => break,
                    Some(_) => {}
                }
                end = after;
            }
            let face = face.unwrap_or(primary);

            // The mapped text, shaped in the direction the form and level
            // ask for.
            let upright = form == SegmentForm::Upright;
            let unknown = LanguageIdentifier::UNKNOWN;
            let language = style.language.as_ref().unwrap_or(&unknown);
            let mapped = style.transform.apply(&text[start..end], language, start == word.text.start);
            let direction = if upright {
                Direction::TopToBottom
            } else if level.is_rtl() {
                Direction::RightToLeft
            } else {
                Direction::LeftToRight
            };
            let shaped = self
                .fonts
                .shape(&ShapeRequest::new(&mapped, &face, style, script.script, direction));
            let offset = if form == SegmentForm::TateChuYoko {
                let metrics = FaceMetrics::of(&face, style.size);
                let offset = width + metrics.ascent;
                width += metrics.ascent + metrics.descent;
                offset
            } else {
                let offset = width;
                width += shaped.advance;
                offset
            };
            segments.push(Segment {
                shaped,
                text: start..end,
                offset,
                form,
            });
            last_run = Some(run_index);
            start = end;
        }
        (segments, width, last_run)
    }

    /// The index of the shaping run `offset` falls in, moving forward from
    /// the last asked.
    pub(super) fn run_at(&mut self, offset: usize) -> usize {
        while self.cursor.run + 1 < self.runs.len() && self.runs[self.cursor.run].range.end <= offset {
            self.cursor.run += 1;
        }
        self.cursor.run
    }

    /// The script run `offset` falls in, moving forward from the last
    /// asked.
    fn script_at(&mut self, offset: usize) -> ScriptRun {
        while self.cursor.script + 1 < self.scripts.len() && self.scripts[self.cursor.script].range.end <= offset {
            self.cursor.script += 1;
        }
        self.scripts[self.cursor.script].clone()
    }

    /// The shaping style of the shaping run at `index`.
    pub(super) fn style(&self, index: usize) -> &'a ShapingStyle {
        &self.spans[self.runs[index].span].style.shaping
    }

    /// `text` shaped in the primary face of the shaping run at `run`, in the
    /// common script, with nothing around it: how the glue and the hyphen
    /// are shaped. `None` when the collection holds no face.
    pub(super) fn shape_apart(&mut self, run: usize, text: &str, direction: Direction) -> Option<Arc<Shaped>> {
        let style = self.style(run);
        let face = self.fonts.face(style)?;
        Some(self.fonts.shape(&ShapeRequest::new(text, &face, style, Script::Common, direction)))
    }
}

/// The form `character` stands in, in a column, under a style's
/// `vertical_form`: the style's own, or with `Auto` upright unless Unicode
/// lays the character on its side. A character a face turns with its
/// vertical forms (brackets, the prolonged sound mark) stands upright and
/// is shaped down the column, where the face substitutes those forms.
fn vertical_form(style: VerticalForm, character: char) -> SegmentForm {
    match style {
        VerticalForm::Upright => SegmentForm::Upright,
        VerticalForm::Sideways => SegmentForm::Sideways,
        VerticalForm::TateChuYoko => SegmentForm::TateChuYoko,
        VerticalForm::Auto => match orientation(character) {
            Orientation::Upright => SegmentForm::Upright,
            Orientation::Sideways => SegmentForm::Sideways,
        },
    }
}
