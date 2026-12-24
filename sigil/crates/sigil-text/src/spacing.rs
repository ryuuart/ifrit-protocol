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

/// Whether the blank half of a full-width mark is taken out where it meets
/// another. The names are those of the CSS `text-spacing-trim` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum SpacingTrim {
    /// Taken out between two marks on one line, and of a closing mark at the
    /// end of a line that has no room for it whole.
    #[default]
    Normal,
    /// Kept everywhere: every mark is a whole character wide.
    SpaceAll,
}

/// What a full-width mark is, by the half its ink stands on.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Mark {
    /// Ink on the later half, as an opening bracket.
    Opening,
    /// Ink on the earlier half, as a closing bracket or a stop.
    Closing,
    /// Ink in the middle, and the ideographic space.
    Middle,
}

fn mark(character: char) -> Option<Mark> {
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

/// The marks of `text` whose blank half meets another mark, by their bytes:
/// an opening one after an opening or a middle one, and a closing one
/// before any. Of a closing and an opening mark only the closing one is
/// named, so half a character is left between them.
pub(crate) fn meeting(text: &str) -> impl Iterator<Item = Range<usize>> + '_ {
    marks(text).filter(|(_, meets)| *meets).map(|(range, _)| range)
}

/// The marks of `text` with a blank half where a line may start or end, by
/// their bytes, each with whether that half meets another mark: a closing one
/// may end a line and give its half up for want of room, and one that meets
/// another has it back where a line ends between them.
pub(crate) fn at_edges(text: &str) -> impl Iterator<Item = (Range<usize>, bool)> + '_ {
    marks(text).filter(|(range, meets)| *meets || text[range.clone()].chars().next().and_then(mark) == Some(Mark::Closing))
}

/// Every opening and closing mark of `text`, by its bytes, with whether its
/// blank half meets another mark.
fn marks(text: &str) -> impl Iterator<Item = (Range<usize>, bool)> + '_ {
    let mut before = None;
    let mut characters = text.char_indices().peekable();
    std::iter::from_fn(move || {
        loop {
            let (at, character) = characters.next()?;
            let this = mark(character);
            let after = characters.peek().and_then(|(_, next)| mark(*next));
            let meets = match this {
                Some(Mark::Opening) => Some(matches!(before, Some(Mark::Opening | Mark::Middle))),
                Some(Mark::Closing) => Some(after.is_some()),
                _ => None,
            };
            before = this;
            if let Some(meets) = meets {
                return Some((at..at + character.len_utf8(), meets));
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
    /// The marks that are another width at the edge of a line, in the order of
    /// the text: those whose face can take their blank half out. `set` is
    /// the text shaped.
    pub(crate) fn halves(
        &self,
        set: &mut parley::Layout<Ink>,
        context: &mut FontContext,
        scratch: &mut LayoutContext<Ink>,
    ) -> Vec<Half> {
        let trims = self.trims_marks();
        let marks: Vec<(Range<usize>, bool)> = at_edges(&self.text).filter(|(range, _)| trims(range)).collect();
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
            let from = marks.partition_point(|(range, _)| range.start < bytes.start);
            for (range, halved) in marks[from..].iter().take_while(|(range, _)| range.start < bytes.end) {
                let Some(character) = self.text[range.clone()].chars().next() else {
                    continue;
                };
                let over: Vec<bool> = self.spans.iter().map(|span| span.range.contains(&range.start)).collect();
                let blank = measured
                    .entry((character, over))
                    .or_insert_with_key(|(character, over)| self.blank_half(*character, over, context, scratch));
                if let Some((by, _)) = blank.filter(|(_, face)| *face == run.font().data.id()) {
                    halves.push(Half { at: range.start, by, halved: *halved });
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
            style: Partial { letter_spacing: None, ..span.style.clone() },
        });
        let pair = Paragraph {
            spans: spans.collect(),
            writing_mode: self.writing_mode,
            ..Paragraph::new(text.as_str(), Style { letter_spacing: 0.0, ..self.style.clone() })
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
        let trimmed = |text: &str| meeting(text).map(|range| text[range].to_owned()).collect::<String>();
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
