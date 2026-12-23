//! The room Chinese and Japanese punctuation takes: a bracket or a stop is
//! drawn on one half of a character's width, and where two meet the blank
//! halves between them add up to a hole.

use std::ops::Range;

use parley::Language;

/// Whether the blank half of a full-width mark is taken out where it meets
/// another. The names are those of the CSS `text-spacing-trim` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum SpacingTrim {
    /// Taken out between two marks.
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
    let mut before = None;
    let mut characters = text.char_indices().peekable();
    std::iter::from_fn(move || {
        loop {
            let (at, character) = characters.next()?;
            let this = mark(character);
            let after = characters.peek().and_then(|(_, next)| mark(*next));
            let trimmed = match this {
                Some(Mark::Opening) => matches!(before, Some(Mark::Opening | Mark::Middle)),
                Some(Mark::Closing) => after.is_some(),
                _ => false,
            };
            before = this;
            if trimmed {
                return Some(at..at + character.len_utf8());
            }
        }
    })
}

/// Whether the mark at the start of `text` has a blank half in `lang`.
pub(crate) fn has_blank_half(text: &str, lang: &str) -> bool {
    !(text.starts_with(['、', '。', '，', '．']) && centres_stops(lang))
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
