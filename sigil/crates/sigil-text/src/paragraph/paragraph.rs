//! The paragraph: text, the spans that style it, its inline slots and its
//! settings, with the words analysis and shaping keep for it.

use std::fmt;
use std::sync::OnceLock;

use unicode_bidi::Level;

use crate::paragraph::edit_log::EditLog;
use crate::paragraph::opportunities::Opportunity;
use crate::paragraph::span::{ShapingRun, join};
use crate::paragraph::{ParagraphBuilder, Placeholder, Settings, ShapedWord, Span, TextEdit, Word};
use crate::style::Style;
use crate::unicode::{Levels, ScriptRun, sentence_starts};

/// Text with its styles, inline slots and the settings that decide where it
/// may break: the value a layout sets.
///
/// Edits go through methods, each of which marks what must be done again.
/// The work is done by [`analyse`](Paragraph::analyse), which cuts the text
/// into [`Word`]s without touching a font, and by
/// [`shape_to`](Paragraph::shape_to), which shapes words lazily in order up
/// to a frontier, into [`ShapedWord`]s. The readers ([`words`],
/// [`shaped`], [`text`]) take `&self`, so a breaker can hold all of them at
/// once; the methods that work take `&mut self` and hand back nothing
/// borrowed.
///
/// ```
/// # use sigil_text::paragraph::Paragraph;
/// # use sigil_text::style::Style;
/// let mut paragraph = Paragraph::new("one two", Style::default());
/// paragraph.analyse();
/// let words: Vec<&str> = paragraph.words().iter().map(|word| &paragraph.text()[word.text.clone()]).collect();
/// assert_eq!(words, ["one", "two"]);
/// ```
///
/// Two paragraphs are equal when their text, spans, placeholders and
/// settings are, and for an empty text the style it would be set in; what
/// was analysed or shaped is never compared.
///
/// [`words`]: Paragraph::words
/// [`shaped`]: Paragraph::shaped
/// [`text`]: Paragraph::text
#[derive(Clone)]
pub struct Paragraph {
    pub(super) text: String,
    /// Normalised: sorted, covering the text, no two equal neighbours.
    pub(super) spans: Vec<Span>,
    /// The spans grouped where their shaping style does not change.
    pub(super) runs: Vec<ShapingRun>,
    /// The style text is set in when there is none to take it from: an
    /// empty paragraph's, and what is inserted into one.
    pub(super) base: Style,
    pub(super) placeholders: Vec<Placeholder>,
    pub(super) settings: Settings,
    pub(super) log: EditLog,
    pub(super) words_revision: u64,
    pub(super) sentences: OnceLock<Vec<usize>>,
    pub(super) analysis: Analysis,
    pub(super) shaping: Shaping,
}

/// What analysis leaves: the words, and what lazy shaping reads besides.
#[derive(Clone, Debug)]
pub(super) struct Analysis {
    /// Whether the words no longer follow from the text and settings.
    pub(super) stale: bool,
    pub(super) words: Vec<Word>,
    pub(super) scripts: Vec<ScriptRun>,
    pub(super) levels: Levels,
    /// Lists every analysis fills, kept to spare the allocation.
    pub(super) opportunities: Vec<Opportunity>,
    pub(super) merged: Vec<Opportunity>,
}

/// What shaping has done so far, and where it stands.
#[derive(Clone, Debug, Default)]
pub(super) struct Shaping {
    /// One for each word up to the frontier.
    pub(super) words: Vec<ShapedWord>,
    /// The collection the words were shaped against, by identity and
    /// revision.
    pub(super) fonts: Option<(u64, u64)>,
    pub(super) cursor: Cursor,
}

/// Where shaping forward stands in the lists it reads, and the last glue it
/// measured. Each index only moves forward while words are shaped in
/// order, and returns to the start when shaping does.
#[derive(Clone, Debug, Default)]
pub(super) struct Cursor {
    /// The shaping run the last position asked about fell in.
    pub(super) run: usize,
    /// The script run the last position asked about fell in.
    pub(super) script: usize,
    /// The last glue shaped: its shaping run, its text and its width before
    /// word spacing.
    pub(super) glue: Option<(usize, String, f32)>,
    /// The glue's text with hard breaks dropped and tabs made spaces.
    pub(super) glue_text: String,
}

impl Shaping {
    /// Forgets every shaped word, so shaping starts again from the first.
    pub(super) fn restart(&mut self) {
        self.words.clear();
        self.cursor.run = 0;
        self.cursor.script = 0;
        self.cursor.glue = None;
    }
}

impl Default for Analysis {
    fn default() -> Self {
        Self {
            stale: true,
            words: Vec::new(),
            scripts: Vec::new(),
            levels: Levels::Uniform {
                level: Level::ltr(),
                length: 0,
            },
            opportunities: Vec::new(),
            merged: Vec::new(),
        }
    }
}

impl Paragraph {
    /// `text` set in `style`, with the default settings.
    pub fn new(text: impl Into<String>, style: Style) -> Self {
        let mut paragraph = Self::empty(style.clone());
        paragraph.push(&text.into(), style);
        paragraph
    }

    /// A builder that starts from `style`, for text in several styles laid
    /// over it.
    pub fn builder(style: Style) -> ParagraphBuilder {
        ParagraphBuilder::new(style)
    }

    /// A paragraph with no text, whose text will be set in `base` until a
    /// span says otherwise.
    pub(super) fn empty(base: Style) -> Self {
        Self {
            text: String::new(),
            spans: Vec::new(),
            runs: Vec::new(),
            base,
            placeholders: Vec::new(),
            settings: Settings::default(),
            log: EditLog::default(),
            words_revision: 0,
            sentences: OnceLock::new(),
            analysis: Analysis::default(),
            shaping: Shaping::default(),
        }
    }

    /// The paragraph's text.
    pub fn text(&self) -> &str {
        &self.text
    }

    /// The spans that style the text: sorted, covering it, no two equal
    /// neighbours. An empty text has none.
    pub fn spans(&self) -> &[Span] {
        &self.spans
    }

    /// The style of the span `offset` falls in; past the end of the text,
    /// the last span's; with no text, the style it would be set in.
    pub fn style_at(&self, offset: usize) -> &Style {
        let index = self.spans.partition_point(|span| span.range.end <= offset);
        self.spans
            .get(index)
            .or(self.spans.last())
            .map_or(&self.base, |span| &span.style)
    }

    /// The inline slots, in the order their characters occur in the text.
    pub fn placeholders(&self) -> &[Placeholder] {
        &self.placeholders
    }

    /// What decides where the text may break and which way it is set.
    pub fn settings(&self) -> &Settings {
        &self.settings
    }

    /// A number that counts the edits to the text.
    ///
    /// It does not move for a restyle or a change of settings, which move
    /// [`words_revision`](Paragraph::words_revision).
    pub fn revision(&self) -> u64 {
        self.log.revision()
    }

    /// A number that moves whenever the word list or a shaped word's width
    /// can have changed: an edit, a restyle that can move a glyph, a change
    /// of placeholder or of settings. Anything kept by this paragraph's
    /// words is good while it stands. A paint edit and shaping further do
    /// not move it.
    pub fn words_revision(&self) -> u64 {
        self.words_revision
    }

    /// The edits to the text made after `revision`, oldest first, for a
    /// caller that keeps ranges into the text to follow them. `None` when
    /// the log no longer reaches back that far: the log keeps at least the
    /// last 128 edits, and a caller further behind starts its ranges again.
    pub fn edits_since(&self, revision: u64) -> Option<&[TextEdit]> {
        self.log.since(revision)
    }

    /// The words the last analysis left, in text order. Empty after an edit
    /// that can change them, until [`analyse`](Paragraph::analyse) runs
    /// again.
    pub fn words(&self) -> &[Word] {
        &self.analysis.words
    }

    /// What shaping added to each word, parallel to
    /// [`words`](Paragraph::words) and as long as the shaped frontier: a
    /// word past its end is not shaped yet.
    pub fn shaped(&self) -> &[ShapedWord] {
        &self.shaping.words
    }

    /// The byte offset where each sentence begins, in order: 0 first, and
    /// none for an empty text, so the sentence holding an offset begins at
    /// the last entry not past it. Found from the text alone the first time
    /// it is asked after an edit to the text.
    pub fn sentence_starts(&self) -> &[usize] {
        self.sentences.get_or_init(|| sentence_starts(&self.text).collect())
    }

    /// Appends a span over `range`, which must follow the last, keeping the
    /// spans and the shaping runs normalised without going over them again.
    pub(super) fn append_span(&mut self, range: std::ops::Range<usize>, style: Style) {
        let shaping_joins = self
            .runs
            .last()
            .is_some_and(|run| self.spans[run.span].style.shaping == style.shaping);
        join(&mut self.spans, range.clone(), style);
        match self.runs.last_mut() {
            Some(run) if shaping_joins => run.range.end = range.end,
            _ => self.runs.push(ShapingRun {
                range,
                span: self.spans.len() - 1,
            }),
        }
    }
}

impl PartialEq for Paragraph {
    fn eq(&self, other: &Self) -> bool {
        self.text == other.text
            && self.spans == other.spans
            && self.placeholders == other.placeholders
            && self.settings == other.settings
            && (!self.text.is_empty() || self.base == other.base)
    }
}

impl fmt::Debug for Paragraph {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Paragraph")
            .field("text", &self.text)
            .field("spans", &self.spans)
            .field("placeholders", &self.placeholders)
            .field("settings", &self.settings)
            .field("revision", &self.revision())
            .field("words", &self.analysis.words.len())
            .field("shaped", &self.shaping.words.len())
            .finish_non_exhaustive()
    }
}
