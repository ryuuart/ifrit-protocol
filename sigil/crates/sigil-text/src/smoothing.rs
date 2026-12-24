//! Whether the edges of letters are smoothed, over each stretch of a text.
//!
//! The shaper carries it with the colour, in one brush, while a span can
//! state either without the other. So it is laid on after the colours: each
//! stretch a span states it over is given the colour that lies there anew,
//! with the smoothing beside it, and so are how far a slanted letter leans, what
//! of a face may be made up and how wide its letters are drawn.

use std::ops::Range;

use crate::{FontStyle, Paragraph, Partial};
use crate::narrowing::drawable;
use crate::paragraph::Ink;
use crate::settings::stretches;

/// Whether the edges of letters are smoothed by painting in part the pixels
/// they cover in part, by CSS's `font-smooth`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum FontSmooth {
    /// They are.
    #[default]
    Auto,
    /// Every pixel is the letter's or is not, as on a screen of few pixels.
    Never,
}

impl Paragraph {
    /// Hands `push` the brush of each stretch that a span has drawn
    /// otherwise than the whole text is.
    pub(crate) fn push_inks(&self, mut push: impl FnMut(Ink, Range<usize>)) {
        if !self.spans.iter().any(|span| draws(&span.style)) {
            return;
        }
        let whole = Ink::of(&self.style);
        let inked = stretches(
            &self.spans,
            self.text.len(),
            whole,
            |partial| draws(partial) || partial.color.is_some(),
            |ink: &mut Ink, index, partial| {
                if let Some(color) = partial.color {
                    (ink.color, ink.span) = (color, Some(index));
                }
                ink.smooth = partial.font_smooth.unwrap_or(ink.smooth);
                ink.synthesis = partial.font_synthesis.unwrap_or(ink.synthesis);
                ink.lean = partial.font_style.map_or(ink.lean, FontStyle::degrees);
                ink.scale = partial.horizontal_scale.map_or(ink.scale, drawable);
                ink.letter_spacing = partial.letter_spacing.unwrap_or(ink.letter_spacing);
                ink.word_spacing = partial.word_spacing.unwrap_or(ink.word_spacing);
            },
        );
        for (range, ink) in inked {
            let whole_characters = self.text.is_char_boundary(range.start) && self.text.is_char_boundary(range.end);
            let drawn_alike = Ink { color: whole.color, span: None, ..ink } == whole;
            if !drawn_alike && whole_characters {
                push(ink, range);
            }
        }
    }
}

/// Whether `partial` says how letters are drawn, their colour aside.
fn draws(partial: &Partial) -> bool {
    partial.font_smooth.is_some()
        || partial.font_synthesis.is_some()
        || partial.font_style.is_some()
        || partial.horizontal_scale.is_some()
        || partial.letter_spacing.is_some()
        || partial.word_spacing.is_some()
}

#[cfg(test)]
mod tests {
    use sigil_core::Color;
    use sigil_picture::Paint;

    use super::*;
    use crate::{Span, Style};

    /// Each run's letters, its colour, the span that stated it, and whether
    /// it is antialiased.
    fn runs(style: Style, spans: Vec<(Range<usize>, Partial)>) -> Vec<(usize, Color, Option<usize>, bool)> {
        let paragraph = Paragraph {
            spans: spans.into_iter().map(|(range, style)| Span { range, style }).collect(),
            ..Paragraph::new("abcdefgh", style)
        };
        let layout = paragraph.layout(&mut crate::testing::fonts());
        let run = |run: &crate::Run| {
            let Paint::Solid(color) = run.glyphs.paint else { panic!("a text is in one colour") };
            (run.glyphs.glyphs.len(), color, run.colored_by, run.glyphs.antialias)
        };
        layout.runs.iter().map(run).collect()
    }

    fn style(font_smooth: FontSmooth) -> Style {
        Style { family: crate::testing::SANS.into(), font_smooth, ..Style::default() }
    }

    #[test]
    fn a_text_is_antialiased_unless_it_says_never() {
        assert_eq!(runs(style(FontSmooth::Auto), vec![]), [(8, Color::BLACK, None, true)]);
        assert_eq!(runs(style(FontSmooth::Never), vec![]), [(8, Color::BLACK, None, false)]);
    }

    #[test]
    fn a_span_states_its_smoothing_and_its_colour_apart_from_those_of_others() {
        let red = Color::parse("#ff0000").unwrap();
        let color = Partial { color: Some(red), ..Partial::default() };
        let smooth = |font_smooth| Partial { font_smooth: Some(font_smooth), ..Partial::default() };
        assert_eq!(
            runs(style(FontSmooth::Auto), vec![(0..4, color.clone()), (2..6, smooth(FontSmooth::Never))]),
            [(2, red, Some(0), true), (2, red, Some(0), false), (2, Color::BLACK, None, false), (2, Color::BLACK, None, true)]
        );
        // A colour laid on last leaves the letters as smooth as they were.
        assert_eq!(
            runs(style(FontSmooth::Never), vec![(4..8, smooth(FontSmooth::Auto)), (2..6, color)]),
            [(2, Color::BLACK, None, false), (2, red, Some(1), false), (2, red, Some(1), true), (2, Color::BLACK, None, true)]
        );
    }
}
