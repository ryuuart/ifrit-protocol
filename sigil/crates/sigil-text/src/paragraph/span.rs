//! Spans: the style each stretch of a paragraph's text is set in, kept
//! normalised, and the runs of them that share one shaping style.

use std::ops::Range;

use crate::style::Style;

/// A style over a stretch of a paragraph's text.
#[derive(Clone, Debug, PartialEq)]
pub struct Span {
    /// The bytes of the text the style covers.
    pub range: Range<usize>,
    /// The style they are set in.
    pub style: Style,
}

/// A stretch of text over which the shaping style does not change: one or
/// more neighbouring spans that differ only in paint.
#[derive(Clone, Debug, PartialEq, Eq)]
pub(super) struct ShapingRun {
    /// The bytes the run covers.
    pub(super) range: Range<usize>,
    /// The first span of the run, whose shaping style is the run's.
    pub(super) span: usize,
}

/// Puts `spans` in order over a text of `length` bytes so that each byte
/// is in exactly one span and no two neighbours are equal.
///
/// 1. The spans are sorted by where they start; spans that start together
///    keep their order.
/// 2. Each is clamped to the text, and one left empty is dropped.
/// 3. A gap before a span is filled with the style of the span before it,
///    or with the span's own when nothing is before it.
/// 4. A span that overlaps the one before it yields: it starts where the
///    one before ends.
/// 5. A span equal in style to the one it touches joins it, so restyling a
///    text again and again does not fragment it without bound.
/// 6. Text left after the last span takes the last span's style, or
///    `fallback` when there is no span.
///
/// An empty text has no spans.
pub(super) fn normalise(spans: &mut Vec<Span>, length: usize, fallback: &Style) {
    if length == 0 {
        spans.clear();
        return;
    }
    spans.sort_by_key(|span| span.range.start);
    let mut normalised: Vec<Span> = Vec::with_capacity(spans.len());
    let mut cursor = 0;
    for mut span in spans.drain(..) {
        span.range.start = span.range.start.min(length);
        span.range.end = span.range.end.min(length);
        if span.range.end <= span.range.start {
            continue;
        }
        if span.range.start > cursor {
            let fill = normalised.last().map_or(&span.style, |last| &last.style).clone();
            join(&mut normalised, cursor..span.range.start, fill);
        }
        span.range.start = span.range.start.max(cursor);
        if span.range.end <= span.range.start {
            continue;
        }
        cursor = span.range.end;
        join(&mut normalised, span.range, span.style);
    }
    if cursor < length {
        let fill = normalised.last().map_or(fallback, |last| &last.style).clone();
        join(&mut normalised, cursor..length, fill);
    }
    *spans = normalised;
}

/// Adds a span after the last, joining the last when it ends where this
/// begins and has the same style.
pub(super) fn join(spans: &mut Vec<Span>, range: Range<usize>, style: Style) {
    if let Some(last) = spans.last_mut()
        && last.range.end == range.start
        && last.style == style
    {
        last.range.end = range.end;
        return;
    }
    spans.push(Span { range, style });
}

/// The runs of normalised `spans` over which the shaping style does not
/// change.
///
/// This is where a boundary between spans that differ only in paint is
/// decided not to cut a shaped segment: shaping reads runs, never spans,
/// so a change of colour moves no glyph and no width, and a paint edit
/// leaves the runs, and every word shaped from them, as they were.
pub(super) fn shaping_runs(spans: &[Span]) -> Vec<ShapingRun> {
    let mut runs: Vec<ShapingRun> = Vec::new();
    for (index, span) in spans.iter().enumerate() {
        match runs.last_mut() {
            Some(run) if spans[run.span].style.shaping == span.style.shaping => run.range.end = span.range.end,
            _ => runs.push(ShapingRun {
                range: span.range.clone(),
                span: index,
            }),
        }
    }
    runs
}

#[cfg(test)]
mod tests {
    use super::*;

    fn span(range: Range<usize>, size: f32) -> Span {
        Span {
            range,
            style: Style::default().size(size),
        }
    }

    #[test]
    fn spans_are_sorted_clamped_filled_and_joined() {
        // Each case: the spans as given over ten bytes, and the sizes of the
        // spans they normalise to with where each ends.
        let fallback = Style::default().size(99.0);
        let cases = [
            (vec![], vec![(10, 99.0)]),
            (vec![span(4..10, 2.0), span(0..4, 1.0)], vec![(4, 1.0), (10, 2.0)]),
            // A gap takes the style before it; the first gap the style after.
            (vec![span(2..4, 1.0), span(6..8, 2.0)], vec![(6, 1.0), (10, 2.0)]),
            // The later of two overlapping spans yields.
            (vec![span(0..6, 1.0), span(3..10, 2.0)], vec![(6, 1.0), (10, 2.0)]),
            // Equal neighbours join, and a span past the text is clamped.
            (vec![span(0..3, 1.0), span(3..20, 1.0)], vec![(10, 1.0)]),
            (vec![span(0..0, 3.0), span(0..10, 1.0)], vec![(10, 1.0)]),
        ];
        for (index, (mut spans, expected)) in cases.into_iter().enumerate() {
            normalise(&mut spans, 10, &fallback);
            let found: Vec<(usize, f32)> = spans.iter().map(|span| (span.range.end, span.style.shaping.size)).collect();
            assert_eq!(found, expected, "case {index}");
        }
        let mut spans = vec![span(0..3, 1.0)];
        normalise(&mut spans, 0, &fallback);
        assert!(spans.is_empty(), "an empty text has no spans");
    }

    #[test]
    fn spans_that_differ_only_in_paint_are_one_shaping_run() {
        let red = Style::default().fill(sigil_core::Color::rgb(1.0, 0.0, 0.0));
        let spans = vec![
            Span {
                range: 0..3,
                style: Style::default(),
            },
            Span {
                range: 3..5,
                style: red,
            },
            span(5..8, 30.0),
        ];
        let runs = shaping_runs(&spans);
        assert_eq!(
            runs,
            [
                ShapingRun { range: 0..5, span: 0 },
                ShapingRun { range: 5..8, span: 2 }
            ]
        );
    }
}
