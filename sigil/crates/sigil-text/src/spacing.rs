//! The room Chinese and Japanese punctuation takes: a bracket or a stop is
//! drawn on one half of a character's width, and where two meet the blank
//! halves between them add up to a hole.

use std::collections::HashMap;
use std::ops::Range;

use parley::{FontContext, Language, LayoutContext};

use crate::adjust::Half;
use crate::narrowing::widened;
use crate::paragraph::Ink;
use crate::{Paragraph, Partial, Span, Style};

/// Where a full-width mark gives up its blank half. The names are those of the
/// CSS `text-spacing-trim` property, and the default is its `normal`: between
/// two marks, and of a closing mark at the end of a line that has no room for it
/// whole.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub struct SpacingTrim {
    /// An opening mark at the start of a line.
    pub start: TrimStart,
    /// One of two marks that meet on a line.
    pub adjacent: bool,
    /// A closing mark at the end of a line.
    pub end: TrimEnd,
    /// Every mark wherever it is, one whose ink is in its middle too.
    pub everywhere: bool,
}

/// Whether an opening mark at the start of a line gives up its blank half.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TrimStart {
    /// On no line, CSS's `space-start`.
    #[default]
    Never,
    /// On every line but the first of a paragraph, CSS's `space-first`.
    AfterFirst,
    /// On every line, CSS's `trim-start`.
    Always,
}

/// Whether a closing mark at the end of a line gives up its blank half.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TrimEnd {
    /// On no line, CSS's `space-end`.
    Never,
    /// Where the line has no room for it whole, CSS's `allow-end`.
    #[default]
    Allow,
    /// On every line, CSS's `trim-end`.
    Always,
}

impl SpacingTrim {
    pub const NORMAL: Self = Self { start: TrimStart::Never, adjacent: true, end: TrimEnd::Allow, everywhere: false };
    /// Every mark is a whole character wide.
    pub const SPACE_ALL: Self = Self { start: TrimStart::Never, adjacent: false, end: TrimEnd::Never, everywhere: false };
    /// Where marks meet and at both edges of every line.
    pub const TRIM_BOTH: Self = Self { start: TrimStart::Always, adjacent: true, end: TrimEnd::Always, everywhere: false };
    pub const TRIM_ALL: Self = Self { everywhere: true, ..Self::TRIM_BOTH };

    /// The value CSS writes as `text`: `normal`, `auto`, which is the same here,
    /// `space-all`, `trim-both` or `trim-all`, or one of `space-start`,
    /// `space-first` and `trim-start`, one of `space-adjacent` and
    /// `trim-adjacent`, and one of `space-end`, `allow-end` and `trim-end`, in
    /// any order, where one left out is `trim-start`, `trim-adjacent` or
    /// `allow-end`. `None` for anything else.
    pub fn parse(text: &str) -> Option<Self> {
        let words: Vec<&str> = text.split_whitespace().collect();
        match words[..] {
            [] => return None,
            ["normal" | "auto"] => return Some(Self::NORMAL),
            ["space-all"] => return Some(Self::SPACE_ALL),
            ["trim-both"] => return Some(Self::TRIM_BOTH),
            ["trim-all"] => return Some(Self::TRIM_ALL),
            _ => {}
        }
        let (mut start, mut adjacent, mut end) = (None, None, None);
        for word in words {
            let is_first = match word {
                "space-start" => start.replace(TrimStart::Never).is_none(),
                "space-first" => start.replace(TrimStart::AfterFirst).is_none(),
                "trim-start" => start.replace(TrimStart::Always).is_none(),
                "space-adjacent" => adjacent.replace(false).is_none(),
                "trim-adjacent" => adjacent.replace(true).is_none(),
                "space-end" => end.replace(TrimEnd::Never).is_none(),
                "allow-end" => end.replace(TrimEnd::Allow).is_none(),
                "trim-end" => end.replace(TrimEnd::Always).is_none(),
                _ => false,
            };
            if !is_first {
                return None;
            }
        }
        Some(Self {
            start: start.unwrap_or(TrimStart::Always),
            adjacent: adjacent.unwrap_or(true),
            end: end.unwrap_or(TrimEnd::Allow),
            everywhere: false,
        })
    }

    /// Whether `mark` is shaped without its blank half where it `meets` another
    /// as it gives its half up to.
    fn halves(self, mark: Mark, meets: bool) -> bool {
        self.everywhere || self.adjacent && meets && mark != Mark::Middle
    }

    /// Whether `mark` is whole at the edge of a line it may stand at: an opening
    /// one at the start of a paragraph and at that of any other line, and a closing
    /// one at the end of a line that has room for it and of one that has not.
    fn whole_at_edge(self, mark: Mark) -> (bool, bool) {
        match mark {
            Mark::Opening => (self.start != TrimStart::Always, self.start == TrimStart::Never),
            _ => (self.end != TrimEnd::Always, self.end == TrimEnd::Never),
        }
    }
}

impl Default for SpacingTrim {
    fn default() -> Self {
        Self::NORMAL
    }
}

/// What a full-width mark is, by the half its ink stands on.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Mark {
    /// Ink on the later half, as an opening bracket.
    Opening,
    /// Ink on the earlier half, as a closing bracket or a stop.
    Closing,
    /// Ink in the middle, and the ideographic space.
    Middle,
}

/// What `character` is among the full-width marks, if it is one.
pub(crate) fn mark(character: char) -> Option<Mark> {
    Some(match character {
        '〈' | '《' | '「' | '『' | '【' | '〔' | '〖' | '〘' | '〚' | '〝' | '（' | '［' | '｛' | '｟' => Mark::Opening,
        '〉' | '》' | '」' | '』' | '】' | '〕' | '〗' | '〙' | '〛' | '〞' | '〟' | '）' | '］' | '｝' | '｠' => Mark::Closing,
        '、' | '。' | '，' | '．' => Mark::Closing,
        '・' | '：' | '；' | '\u{3000}' => Mark::Middle,
        _ => return None,
    })
}

/// Whether the stops and commas of a language stand in the middle of their
/// width, as traditional Chinese ones do, and so have no blank half.
fn centres_stops(lang: &str) -> bool {
    Language::parse(lang).is_ok_and(|lang| {
        lang.language() == "zh"
            && lang.script().map_or_else(
                || matches!(lang.region(), Some("TW" | "HK" | "MO")),
                |script| script == "Hant",
            )
    })
}

/// A full-width mark of a text.
pub(crate) struct Marked {
    pub(crate) bytes: Range<usize>,
    mark: Mark,
    /// Whether it meets another so that it gives its blank half up to it: an
    /// opening one after an opening or a middle one, and a closing one before
    /// any. Of a closing and an opening mark only the closing one does, so half a
    /// character is left between them.
    meets: bool,
}

impl Marked {
    /// Whether it is shaped without its blank half where `trim` is stated.
    pub(crate) fn is_halved(&self, trim: SpacingTrim) -> bool {
        trim.halves(self.mark, self.meets)
    }

    /// How much wider it is than it is shaped at the edges of a line, as
    /// [`Half::given`] has it, for a blank half `by` wide.
    fn given(&self, trim: SpacingTrim, by: f32) -> (f32, f32) {
        let halved = self.is_halved(trim);
        let given = |whole: bool| match (whole, halved) {
            (true, true) => by,
            (false, false) => -by,
            _ => 0.0,
        };
        let (one, other) = trim.whole_at_edge(self.mark);
        (given(one), given(other))
    }
}

/// Every full-width mark of `text`, but the ideographic space, which is all blank.
pub(crate) fn marks(text: &str) -> impl Iterator<Item = Marked> + '_ {
    let mut before = None;
    let mut characters = text.char_indices().peekable();
    std::iter::from_fn(move || {
        loop {
            let (at, character) = characters.next()?;
            let this = mark(character);
            let after = characters.peek().and_then(|(_, next)| mark(*next));
            let meets = match this {
                Some(Mark::Opening) => matches!(before, Some(Mark::Opening | Mark::Middle)),
                Some(Mark::Closing) => after.is_some(),
                _ => false,
            };
            before = this;
            if let Some(mark) = this.filter(|_| character != '\u{3000}') {
                return Some(Marked { bytes: at..at + character.len_utf8(), mark, meets });
            }
        }
    })
}

/// Whether the mark at the start of `text` has a blank half in `lang`.
pub(crate) fn has_blank_half(text: &str, lang: &str) -> bool {
    !(text.starts_with(['、', '。', '，', '．']) && centres_stops(lang))
}

/// How much of a mark is its blank half, and the face that says so.
type Blank = (f32, u64);

impl Paragraph {
    /// The marks that may be another width at the edge of a line, in the order of
    /// the text: those whose face can take their blank half out. `set` is
    /// the text shaped.
    pub(crate) fn halves(
        &self,
        set: &mut parley::Layout<Ink>,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Vec<Half> {
        let trim = self.trims();
        let marks: Vec<(Marked, SpacingTrim)> = marks(&self.text)
            .filter(|own| own.mark != Mark::Middle)
            .map(|own| {
                let trim = trim(&own.bytes);
                (own, trim)
            })
            .filter(|(own, trim)| own.given(*trim, 1.0) != (0.0, 0.0))
            .collect();
        if marks.is_empty() {
            return Vec::new();
        }
        // How much of each mark is blank, one of each in each style, and in
        // which face.
        let mut measured: HashMap<(char, Vec<bool>), Option<Blank>> = HashMap::new();
        let mut halves = Vec::new();
        set.break_all_lines(None);
        for run in set.lines().flat_map(|line| line.runs().collect::<Vec<_>>()) {
            let bytes = run.text_range();
            let from = marks.partition_point(|(own, _)| own.bytes.start < bytes.start);
            for (own, trim) in marks[from..].iter().take_while(|(own, _)| own.bytes.start < bytes.end) {
                let range = &own.bytes;
                let Some(character) = self.text[range.clone()].chars().next() else {
                    continue;
                };
                let over: Vec<bool> = self.spans.iter().map(|span| span.range.contains(&range.start)).collect();
                let blank = measured
                    .entry((character, over))
                    .or_insert_with_key(|(character, over)| self.blank_half(*character, over, context, scratch));
                if let Some((by, _)) = blank.filter(|(_, face)| *face == run.font().data.id()) {
                    halves.push(Half { at: range.start, opens: own.mark == Mark::Opening, given: own.given(*trim, by) });
                }
            }
        }
        halves.sort_by_key(|half| half.at);
        halves
    }

    /// How much narrower `mark` is where it meets another, in the style of
    /// the text with the spans it is `over`, and the face it is set in.
    fn blank_half(
        &self,
        mark: char,
        over: &[bool],
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Option<Blank> {
        // Of two alike, the one that meets the other gives its half up.
        let text = String::from_iter([mark, mark]);
        let spans = self.spans.iter().zip(over).filter(|(_, over)| **over).map(|(span, _)| Span {
            range: 0..text.len(),
            style: Partial { letter_spacing: None, text_spacing_trim: None, ..span.style.clone() },
        });
        let style = Style { letter_spacing: 0.0, text_spacing_trim: SpacingTrim::NORMAL, ..self.style.clone() };
        let pair = Paragraph {
            spans: spans.collect(),
            writing_mode: self.writing_mode,
            ..Paragraph::new(text.as_str(), style)
        };
        let mut set = pair.shape_spaced(context, scratch, false);
        set.break_all_lines(None);
        let runs: Vec<_> = set.lines().flat_map(|line| line.runs().collect::<Vec<_>>()).collect();
        let face = runs.first()?.font().data.id();
        let advances: Vec<f32> = runs
            .iter()
            .flat_map(|run| run.clusters().map(|cluster| cluster.advance() + widened(&cluster, run.is_upright(), 0.0)).collect::<Vec<_>>())
            .collect();
        let [first, second] = advances[..] else {
            return None;
        };
        let by = (first - second).abs();
        (by > 0.01 && runs.iter().all(|run| run.font().data.id() == face)).then_some((by, face))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_mark_is_trimmed_where_its_blank_half_meets_another() {
        let shaped = |text: &str, trim: SpacingTrim| {
            marks(text).filter(|mark| mark.is_halved(trim)).map(|mark| text[mark.bytes].to_owned()).collect::<String>()
        };
        let trimmed = |text: &str| shaped(text, SpacingTrim::NORMAL);
        for (text, expected) in [
            ("中「中」中", ""),
            ("中」「中", "」"),
            ("中。」中", "。"),
            ("中「『中", "『"),
            ("中」』。中", "」』"),
            ("中・「中」・中", "「」"),
            ("\u{3000}「中", "「"),
            ("(a), (b)", ""),
        ] {
            assert_eq!(trimmed(text), expected, "{text}");
            assert_eq!(shaped(text, SpacingTrim::SPACE_ALL), "", "{text}");
        }
        assert_eq!(shaped("中・「中」\u{3000}中。(a)", SpacingTrim::TRIM_ALL), "・「」。");
    }

    #[test]
    fn a_trim_is_read_as_css_writes_it_and_what_is_left_out_is_not_the_initial_value() {
        let of = |start, adjacent, end| Some(SpacingTrim { start, adjacent, end, everywhere: false });
        for (text, expected) in [
            ("normal", of(TrimStart::Never, true, TrimEnd::Allow)),
            ("auto", Some(SpacingTrim::NORMAL)),
            ("space-all", of(TrimStart::Never, false, TrimEnd::Never)),
            ("trim-both", of(TrimStart::Always, true, TrimEnd::Always)),
            ("trim-all", Some(SpacingTrim::TRIM_ALL)),
            ("space-first", of(TrimStart::AfterFirst, true, TrimEnd::Allow)),
            ("trim-start", of(TrimStart::Always, true, TrimEnd::Allow)),
            ("trim-end", Some(SpacingTrim::TRIM_BOTH)),
            ("space-end space-start  trim-adjacent", of(TrimStart::Never, true, TrimEnd::Never)),
            ("space-adjacent", of(TrimStart::Always, false, TrimEnd::Allow)),
            ("", None),
            ("trim", None),
            ("normal trim-end", None),
            ("trim-start space-first", None),
            ("trim-end trim-end", None),
        ] {
            assert_eq!(SpacingTrim::parse(text), expected, "{text}");
        }
    }

    #[test]
    fn a_stop_in_the_middle_of_its_width_has_no_blank_half() {
        for (lang, blank) in [("", true), ("ja", true), ("zh-Hans", true), ("zh-Hant", false), ("zh-HK", false)] {
            assert_eq!(has_blank_half("。」", lang), blank, "{lang}");
            assert!(has_blank_half("」。", lang), "{lang}");
        }
    }
}
