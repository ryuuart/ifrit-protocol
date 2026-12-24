//! How far a justified line may be opened or drawn together, and what of it
//! gives: its spaces first, then the room between its letters, then the width
//! of the letters themselves.

use crate::justify::is_separator;
use crate::{Align, OBJECT, Paragraph, TextJustify, Wrap, unicode};

/// How far justifying a line may go with each of what it changes, the least and
/// the most. The default lets the spaces be from two thirds of their width to
/// half as wide again, and changes no letter.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct JustificationLimits {
    /// The width of a space as a ratio of what it is by itself, its own spacing
    /// included: at most one and at least one.
    pub word_spacing: (f32, f32),
    /// The room put between two letters, as a ratio of the size of their type:
    /// at most zero and at least zero.
    pub letter_spacing: (f32, f32),
    /// The width of the letters as a ratio of their own: at most one and at
    /// least one.
    pub horizontal_scale: (f32, f32),
}

impl Default for JustificationLimits {
    fn default() -> Self {
        Self { word_spacing: (2.0 / 3.0, 1.5), letter_spacing: (0.0, 0.0), horizontal_scale: (1.0, 1.0) }
    }
}

impl JustificationLimits {
    /// These, or why they are none a line can be set within: each is a least and
    /// a most with what is unchanged between them, a space being no narrower than
    /// nothing, two letters no nearer than the size of their type and a letter no
    /// narrower than a tenth of its width.
    pub fn checked(self) -> Result<Self, String> {
        let of = |name: &str, (least, most): (f32, f32), own: f32, floor: f32| {
            if (floor..=own).contains(&least) && most >= own && most.is_finite() {
                return Ok(());
            }
            Err(format!(
                "the {name} of justification limits is a least from {floor} to {own} and a most of {own} or more, not \
                 ({least}, {most})"
            ))
        };
        of("word_spacing", self.word_spacing, 1.0, 0.0)?;
        of("letter_spacing", self.letter_spacing, 0.0, -1.0)?;
        of("horizontal_scale", self.horizontal_scale, 1.0, 0.1)?;
        Ok(self)
    }

    /// These with every bound on its side of what is unchanged.
    fn sorted(self) -> Self {
        let around = |(least, most): (f32, f32), own: f32, floor: f32| {
            let of = |bound: f32| if bound.is_finite() { bound } else { own };
            (of(least).clamp(floor, own), of(most).max(own))
        };
        Self {
            word_spacing: around(self.word_spacing, 1.0, 0.0),
            letter_spacing: around(self.letter_spacing, 0.0, -1.0),
            // Letters of no width at all would be no letters.
            horizontal_scale: around(self.horizontal_scale, 1.0, 0.1),
        }
    }
}

/// What of a line gives as it is justified.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Gives {
    /// How wide its spaces are together.
    pub spaces: f32,
    /// The sizes of the letters that another follows at once, together.
    pub letters: f32,
    /// How wide its letters are together.
    pub glyphs: f32,
}

impl Gives {
    /// How much shorter the line may be within `limits`.
    pub(crate) fn least(self, limits: JustificationLimits) -> f32 {
        let limits = limits.sorted();
        self.spaces * (1.0 - limits.word_spacing.0) - self.letters * limits.letter_spacing.0
            + self.glyphs * (1.0 - limits.horizontal_scale.0)
    }

    /// How `room` is spent, less than zero where the line is that much too long.
    pub(crate) fn spend(self, room: f32, limits: JustificationLimits) -> Spent {
        let limits = limits.sorted();
        // What one of the three takes of the room that is left, as a ratio of
        // what there is of it.
        let mut left = room;
        let mut take = |of: f32, (least, most): (f32, f32)| {
            let taken = if of > 0.0 { (left / of).clamp(least, most) } else { 0.0 };
            left -= taken * of;
            taken
        };
        let past = |(least, most): (f32, f32)| (least - 1.0, most - 1.0);
        let spaces = take(self.spaces, past(limits.word_spacing));
        let letters = take(self.letters, limits.letter_spacing);
        let glyphs = take(self.glyphs, past(limits.horizontal_scale));
        Spent { spaces, letters, glyphs, left }
    }
}

/// How the room of a line was spent.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub(crate) struct Spent {
    /// How much wider each space is as a ratio of its width, the room after each
    /// letter as one of the size of its type, and how much wider each letter is
    /// as one of its width.
    pub spaces: f32,
    pub letters: f32,
    pub glyphs: f32,
    /// What of the room is left, within none of the limits.
    pub left: f32,
}

/// Whether room may be put between a character and another such: it is no white
/// space, stands for no box and joins no letter beside it.
pub(crate) fn is_letter(character: char) -> bool {
    !unicode::is_white_space(character) && !is_separator(character) && character != OBJECT && !unicode::is_cursive(character)
}

impl Paragraph {
    /// How far justifying the lines of this text may go, where it has limits and
    /// justifies any.
    pub(crate) fn bounds(&self) -> Option<JustificationLimits> {
        let justifies = self.align == Align::Justify || self.text_align_last == Some(Align::Justify);
        self.justification_limits.filter(|_| justifies && self.text_justify != TextJustify::None)
    }

    /// [`Paragraph::bounds`] for whoever chooses the breaks of the lines, which
    /// may then hold more than they have room for: the limits, and whether the
    /// last line of a paragraph and those before it are justified.
    pub(crate) fn drawn_together(&self) -> Option<(JustificationLimits, bool, bool)> {
        // Lines that are as short as they can be are none that are drawn
        // together, and neither is one whose tabs keep what is before them.
        let bounds = self.bounds().filter(|_| self.wrap != Wrap::Balance && !self.keeps_stops())?;
        Some((bounds, self.text_align_last == Some(Align::Justify), self.align == Align::Justify))
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use super::*;
    use crate::testing::{HAN_THEN_SANS, SANS, fonts};
    use crate::{Block, HyphenateCharacter, Layout, LineHeight, Style, WritingMode};

    /// Letters are six wide and a space three.
    fn paragraph(text: &str, width: f32, limits: JustificationLimits) -> Paragraph {
        let style = Style { family: SANS.into(), size: 10.0, line_height: LineHeight::Multiple(1.0), ..Style::default() };
        Paragraph {
            width: Some(width),
            align: Align::Justify,
            justification_limits: Some(limits),
            ..Paragraph::new(text, style)
        }
    }

    fn limits(word_spacing: (f32, f32), letter_spacing: (f32, f32), horizontal_scale: (f32, f32)) -> JustificationLimits {
        JustificationLimits { word_spacing, letter_spacing, horizontal_scale }
    }

    #[test]
    fn limits_that_leave_out_what_is_unchanged_are_none() {
        let own = JustificationLimits::default();
        assert_eq!(own.checked(), Ok(own));
        assert!(limits((0.0, 1.0), (-1.0, 0.2), (0.1, 1.0)).checked().is_ok());
        for (wrong, name) in [
            (limits((1.1, 1.5), (0.0, 0.0), (1.0, 1.0)), "word_spacing"),
            (limits((-0.1, 1.5), (0.0, 0.0), (1.0, 1.0)), "word_spacing"),
            (limits((0.8, 0.9), (0.0, 0.0), (1.0, 1.0)), "word_spacing"),
            (limits((0.8, f32::INFINITY), (0.0, 0.0), (1.0, 1.0)), "word_spacing"),
            (limits((0.8, 1.5), (0.1, 0.2), (1.0, 1.0)), "letter_spacing"),
            (limits((0.8, 1.5), (0.0, f32::NAN), (1.0, 1.0)), "letter_spacing"),
            (limits((0.8, 1.5), (0.0, 0.0), (0.0, 1.0)), "horizontal_scale"),
        ] {
            assert!(wrong.checked().is_err_and(|refusal| refusal.contains(name)), "{wrong:?}");
        }
    }

    fn set(own: &Paragraph) -> Layout {
        let layout = own.layout(&mut fonts());
        // In a flow the lines are as they are in the width.
        let block = &mut Block { width: own.width.unwrap(), height: None };
        if own.wrap == Wrap::Wrap && own.writing_mode == WritingMode::HorizontalTb {
            let flowed = own.layout_in(&mut fonts(), block);
            assert_eq!((&flowed.lines, flowed.glyphs()), (&layout.lines, layout.glyphs()));
        }
        layout
    }

    fn near(found: &[f32], expected: &[f32]) {
        let close = found.len() == expected.len() && found.iter().zip(expected).all(|(a, b)| (a - b).abs() < 0.01);
        assert!(close, "{found:?} is not {expected:?}");
    }

    /// Where the glyphs of a line start, but for a space that hangs.
    fn places(layout: &Layout, line: usize) -> Vec<f32> {
        let end = layout.lines[line].left + layout.lines[line].width - 0.1;
        layout.glyphs().iter().filter(|glyph| glyph.line == line && glyph.x < end).map(|glyph| glyph.x).collect()
    }

    #[test]
    fn the_spaces_open_first_then_the_letters_and_then_the_letters_widen() {
        const NONE: (f32, f32) = (0.0, 0.0);
        const OWN: (f32, f32) = (1.0, 1.0);
        // Fifteen wide, with one space and two letters that are followed by one.
        let text = "aa bb cccccc";
        let first = |width, limits| {
            let layout = set(&paragraph(text, width, limits));
            assert!((layout.lines[0].width - width).abs() < 0.01 && layout.lines[0].left.abs() < 0.01, "{:?}", layout.lines[0]);
            layout
        };
        // Twenty-seven are set in twenty-eight and thirty-one.
        let wide = limits((1.0, 2.0), (0.0, 0.05), (1.0, 1.1));
        near(&places(&first(28.0, wide), 0), &[0.0, 6.0, 12.0, 16.0, 22.0]);
        // The space takes three, and half goes after each word's first letter.
        near(&places(&first(31.0, wide), 0), &[0.0, 6.5, 12.5, 18.5, 25.0]);
        // The letters take one, and the four are wider by a tenth at most.
        let layout = first(32.2, wide);
        near(&places(&layout, 0), &[0.0, 6.8, 13.1, 19.1, 25.9]);
        let glyphs = layout.glyphs();
        near(&glyphs[..2].iter().map(|glyph| glyph.advance).collect::<Vec<_>>(), &[6.8, 6.3]);
        let ink = |layout: &Layout, glyph: usize| {
            let glyph = layout.glyphs()[glyph];
            let bounds = layout.glyph_outline(glyph.run, glyph.index, &[]).unwrap().bounding_box();
            bounds.width() as f32
        };
        let plain = Paragraph { justification_limits: None, ..paragraph(text, 32.2, wide) };
        assert!((ink(&layout, 0) - 1.05 * ink(&set(&plain), 0)).abs() < 0.01);
        assert_eq!(ink(&layout, 6), ink(&set(&plain), 6));
        // What none of them may take, the spaces do.
        near(&places(&first(35.0, wide), 0), &[0.0, 7.1, 13.7, 21.3, 28.4]);
        near(&places(&first(33.0, limits((1.0, 2.0), NONE, OWN)), 0), &[0.0, 6.0, 12.0, 21.0, 27.0]);
        // Without limits the space takes it all.
        assert_eq!(places(&set(&plain), 0)[3], 20.2);
    }

    #[test]
    fn a_line_is_drawn_together_for_a_word_that_all_but_fits() {
        let close = limits((0.5, 2.0), (-0.05, 0.0), (0.9, 1.0));
        let words = |text: &str, width, limits, wrap| {
            let layout = set(&Paragraph { wrap, ..paragraph(text, width, limits) });
            for line in layout.lines[..layout.lines.len() - 1].iter().filter(|line| text[line.text.clone()].trim_end().contains(' ')) {
                assert!((line.width - width).abs() < 0.01, "{line:?}");
            }
            (layout.lines.iter().map(|line| line.text.start).collect::<Vec<_>>(), places(&layout, 0))
        };
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            // Twenty-seven in twenty-six, where one word alone leaves fourteen.
            let (starts, first) = words("aa bb cc", 26.0, close, wrap);
            assert_eq!(starts, [0, 6]);
            near(&first, &[0.0, 6.0, 12.0, 14.0, 20.0]);
            // The space gives a half, the letters another, and the rest is of
            // the letters' width.
            let (starts, first) = words("aa bb cc", 23.0, close, wrap);
            assert_eq!(starts, [0, 6]);
            near(&first, &[0.0, 5.125, 10.75, 12.25, 17.375]);
            // It cannot be drawn so far together.
            assert_eq!(words("aa bb cc", 21.0, close, wrap).0, [0, 3, 6]);
        }
        // A last line that is not justified is not drawn together.
        assert_eq!(words("aa bb", 26.0, close, Wrap::Wrap).0, [0, 3]);
        let mut last = paragraph("aa bb", 26.0, close);
        last.text_align_last = Some(Align::Justify);
        assert_eq!(set(&last).lines.len(), 1);
        // The line is left shorter where that is nearer its own width.
        let far = limits((0.0, 2.0), (0.0, 0.0), (0.8, 1.0));
        assert_eq!(words("aaaaaaa b cc", 44.0, far, Wrap::Wrap).0, [0, 8]);
        assert_eq!(words("aaaaaaa b cc", 49.0, far, Wrap::Wrap).0, [0, 10]);
    }

    #[test]
    fn a_line_with_no_space_is_left_as_it_is_unless_its_letters_reach_the_edge() {
        let own = paragraph("aaa bbbbbb", 36.0, JustificationLimits::default());
        let layout = set(&own);
        near(&places(&layout, 0), &[0.0, 6.0, 12.0]);
        assert_eq!(layout.lines[0].width, 18.0);
        // Its letters open where they may go so far, and not by half.
        let of = |most| places(&set(&paragraph("aaa bbbbbb", 36.0, limits((1.0, 1.0), (0.0, most), (1.0, 1.0)))), 0);
        near(&of(1.0), &[0.0, 15.0, 30.0]);
        near(&of(0.5), &[0.0, 6.0, 12.0]);
        // A word longer than its line is not narrowed either, unless that is
        // enough.
        let long = |least| set(&paragraph("aaaa bb", 21.0, limits((1.0, 1.0), (0.0, 0.0), (least, 1.0)))).lines[0].width;
        assert_eq!((long(0.9), long(0.8)), (24.0, 21.0));
    }

    #[test]
    fn han_characters_open_between_themselves_within_the_limit_and_past_it() {
        let own = |most, width| {
            let mut own = paragraph("中中中中中", width, limits((1.0, 1.0), (-0.1, most), (1.0, 1.0)));
            own.style.family = HAN_THEN_SANS.into();
            places(&set(&own), 0)
        };
        near(&own(0.3, 34.0), &[0.0, 12.0, 24.0]);
        near(&own(0.0, 34.0), &[0.0, 12.0, 24.0]);
        // A fourth is taken where it is nearer.
        near(&own(0.0, 38.0), &[0.0, 28.0 / 3.0, 56.0 / 3.0, 28.0]);
        let mut column = paragraph("中中中中中", 38.0, limits((1.0, 1.0), (-0.1, 0.0), (0.5, 1.0)));
        column.writing_mode = WritingMode::VerticalRl;
        column.style.family = HAN_THEN_SANS.into();
        let layout = set(&column);
        assert_eq!((layout.lines[0].text.end, layout.lines[0].bottom), (12, 38.0));
    }

    #[test]
    fn a_line_that_reads_from_the_right_and_one_that_breaks_a_word_reach_both_edges() {
        let close = limits((0.5, 1.5), (-0.02, 0.05), (0.95, 1.05));
        for width in 30..70 {
            for text in ["\u{200f}aa bb aa bbb a bb aa", "aaa|aaa bb|bbb aaaa|aaa b|bb"] {
                let mut own = paragraph(&text.replace('|', "\u{ad}"), width as f32, close);
                own.style.hyphenate_character = HyphenateCharacter::Text("-".into());
                for wrap in [Wrap::Wrap, Wrap::Pretty] {
                    let layout = set(&Paragraph { wrap, ..own.clone() });
                    let glyphs = layout.glyphs();
                    for (index, line) in layout.lines[..layout.lines.len() - 1].iter().enumerate() {
                        let inked = |byte: usize| !own.text[byte..].starts_with([' ', '\u{200f}']);
                        let letters = || glyphs.iter().filter(|glyph| glyph.line == index && glyph.advance > 0.0 && inked(glyph.text));
                        let from = letters().map(|glyph| glyph.x).fold(f32::MAX, f32::min);
                        let to = letters().map(|glyph| glyph.x + glyph.advance).fold(f32::MIN, f32::max);
                        let whole = own.text[line.text.clone()].trim_end().contains(' ');
                        let ends = (from - line.left).abs() < 0.01 && (to - line.left - line.width).abs() < 0.01;
                        assert!(ends && (!whole || (line.width - width as f32).abs() < 0.02), "{text:?} {width} {wrap:?} {line:?} {from} {to}");
                    }
                }
            }
        }
    }
}
