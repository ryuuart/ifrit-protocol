//! The places a paragraph's text may break, filtered by its settings: the
//! first four steps of analysis.

use crate::paragraph::{Settings, Span};
use crate::unicode::{SOFT_HYPHEN, is_hard_line_break, is_white_space, line_breaks};

/// One place a line may end, as analysis keeps it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) struct Opportunity {
    /// The byte offset just past the last character a line would hold.
    pub(super) offset: usize,
    /// Whether the text demands a line end here.
    pub(super) mandatory: bool,
    /// Whether a hyphenator gave this place inside a word, so a line that
    /// ends here draws a hyphen.
    pub(super) hyphen: bool,
}

/// Fills `opportunities` with every place a line may end in `text` under
/// `settings`, in order, the end of the text last. `merged` is a list the
/// hyphenation step fills and swaps in; both keep their allocation.
///
/// 1. The places the Unicode line breaking rules give, under the
///    paragraph's tailoring.
/// 2. With soft hyphens off, the place right after a typed soft hyphen is
///    dropped, so the two halves are one word that a line takes whole and
///    the hyphen, now inside it, shapes as the invisible character it is.
///    A soft hyphen followed by white space keeps its place: that break
///    belongs to the space.
/// 3. Kinsoku: a place that would open a line with a character that may not
///    open one, or close a line with one that may not close one, is
///    dropped, so the character before comes down with it. A break the text
///    demands is never dropped.
/// 4. With a hyphenator and soft hyphens on, the points it gives inside
///    each word's content, filtered by the limits, each become a place of
///    their own, marked as one that draws a hyphen.
///
/// The end of the text survives every step, so a text that is not empty
/// always has a place.
pub(super) fn find(
    text: &str,
    spans: &[Span],
    settings: &Settings,
    opportunities: &mut Vec<Opportunity>,
    merged: &mut Vec<Opportunity>,
) {
    // 1. The places the line breaking rules give.
    opportunities.clear();
    opportunities.extend(line_breaks(text, &settings.line_breaks).map(|place| Opportunity {
        offset: place.offset,
        mandatory: place.mandatory,
        hyphen: false,
    }));

    // 2. A typed soft hyphen is no place to break when soft hyphens are off.
    if !settings.soft_hyphens {
        opportunities.retain(|place| place.offset >= text.len() || !text[..place.offset].ends_with(SOFT_HYPHEN));
    }

    // 3. Kinsoku drops the places that would leave a forbidden character at
    // a line's edge.
    let kinsoku = &settings.kinsoku;
    if !kinsoku.is_empty() {
        opportunities.retain(|place| {
            if place.mandatory || place.offset >= text.len() {
                return true;
            }
            let opens = text[place.offset..].chars().next().is_some_and(|next| kinsoku.forbids_start(next));
            let closes = text[..place.offset].chars().next_back().is_some_and(|last| kinsoku.forbids_end(last));
            !(opens || closes)
        });
    }

    // 4. A hyphenator opens places inside words.
    if let Some(hyphenator) = settings.hyphenator.as_deref()
        && settings.soft_hyphens
    {
        let limits = &settings.hyphenation_limits;
        merged.clear();
        let mut span = 0;
        let mut start = 0;
        for &place in opportunities.iter() {
            if place.offset > start {
                // The word's content: its trailing white space and a typed
                // soft hyphen are analysis's own and never reach the
                // hyphenator.
                let mut end = trailing_space_start(text, start, place.offset);
                if text[start..end].ends_with(SOFT_HYPHEN) {
                    end -= SOFT_HYPHEN.len_utf8();
                }
                let word = &text[start..end];
                if limits.admits_word(word) {
                    // The language is that of the span the word starts in.
                    while span + 1 < spans.len() && spans[span].range.end <= start {
                        span += 1;
                    }
                    let language = spans.get(span).and_then(|span| span.style.shaping.language.as_ref());
                    for point in hyphenator.break_points(word, language) {
                        let offset = start + point;
                        let follows = merged.last().is_none_or(|last: &Opportunity| last.offset < offset);
                        if limits.keeps_point(word, point) && follows {
                            merged.push(Opportunity {
                                offset,
                                mandatory: false,
                                hyphen: true,
                            });
                        }
                    }
                }
                start = place.offset;
            }
            merged.push(place);
        }
        std::mem::swap(opportunities, merged);
    }
}

/// Where the white space and hard breaks at the end of `text[start..end]`
/// begin; `end` when there are none.
pub(super) fn trailing_space_start(text: &str, start: usize, end: usize) -> usize {
    let trimmed = text[start..end].trim_end_matches(|character| is_white_space(character) || is_hard_line_break(character));
    start + trimmed.len()
}
