//! Where a line may break, over each stretch of a text: inside a word or not,
//! and whether at all.

use parley::StyleProperty;

use crate::Paragraph;
use crate::paragraph::Ink;

/// Where a line may break between the letters of a word. The names are those
/// of the CSS `word-break` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum WordBreak {
    /// As is usual for the script: between Han characters and kana, and
    /// within no word of letters.
    #[default]
    Normal,
    /// Between any two letters.
    BreakAll,
    /// Within no word, also of Han characters, kana and Hangul.
    KeepAll,
}

/// Whether a word that no line has room for is broken. The names are those of
/// the CSS `overflow-wrap` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum OverflowWrap {
    /// It stands past the edge.
    #[default]
    Normal,
    /// It is broken between any two of its characters, and a text is as wide
    /// at the least as its longest word.
    BreakWord,
    /// It is broken so, and a text is as wide at the least as its widest
    /// character.
    Anywhere,
}

/// Whether lines are broken where there is no room for more of the text. The
/// names are those of the CSS `text-wrap-mode` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextWrapMode {
    #[default]
    Wrap,
    /// Only where the text says so.
    Nowrap,
}

impl WordBreak {
    pub(crate) fn property<'a>(self) -> StyleProperty<'a, Ink> {
        StyleProperty::WordBreak(match self {
            Self::Normal => parley::WordBreak::Normal,
            Self::BreakAll => parley::WordBreak::BreakAll,
            Self::KeepAll => parley::WordBreak::KeepAll,
        })
    }
}

impl OverflowWrap {
    pub(crate) fn property<'a>(self) -> StyleProperty<'a, Ink> {
        StyleProperty::OverflowWrap(match self {
            Self::Normal => parley::OverflowWrap::Normal,
            Self::BreakWord => parley::OverflowWrap::BreakWord,
            Self::Anywhere => parley::OverflowWrap::Anywhere,
        })
    }
}

impl TextWrapMode {
    pub(crate) fn property<'a>(self) -> StyleProperty<'a, Ink> {
        StyleProperty::TextWrapMode(match self {
            Self::Wrap => parley::TextWrapMode::Wrap,
            Self::Nowrap => parley::TextWrapMode::NoWrap,
        })
    }
}

impl Paragraph {
    /// The same with every word whole that is broken only for want of room, or
    /// `None` where there is none to make whole.
    pub(crate) fn with_words_whole(&self) -> Option<Self> {
        let whole = |stated: &OverflowWrap| *stated == OverflowWrap::BreakWord;
        let breaks = whole(&self.style.overflow_wrap)
            || self.spans.iter().any(|span| span.style.overflow_wrap.as_ref().is_some_and(whole));
        breaks.then(|| {
            let mut own = self.clone();
            let stated = own.spans.iter_mut().filter_map(|span| span.style.overflow_wrap.as_mut());
            for stated in stated.chain([&mut own.style.overflow_wrap]) {
                if whole(stated) {
                    *stated = OverflowWrap::Normal;
                }
            }
            own
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN, SANS, fonts};
    use crate::{Align, Block, Fonts, Kerning, Kinsoku, LineBreak, Partial, ShapedParagraph, Span, Style, TextIndent, Wrap, WritingMode};

    /// Letters are six wide, a space three and a Han character ten.
    fn paragraph(text: &str, width: f32, style: Style) -> Paragraph {
        let family = format!("'{SANS}', '{HAN}'");
        Paragraph { width: Some(width), ..Paragraph::new(text, Style { family, size: 10.0, ..style }) }
    }

    /// The text of each line.
    fn lines(paragraph: &Paragraph) -> Vec<String> {
        let layout = paragraph.layout(&mut fonts());
        layout.lines.iter().map(|line| paragraph.text[line.text.clone()].to_owned()).collect()
    }

    #[test]
    fn a_word_is_broken_anywhere_or_nowhere_as_word_break_says() {
        let set = |text: &str, word_break| lines(&paragraph(text, 30.0, Style { word_break, ..Style::default() }));
        assert_eq!(set("ab abcdefg", WordBreak::Normal), ["ab ", "abcdefg"]);
        assert_eq!(set("ab abcdefg", WordBreak::BreakAll), ["ab ab", "cdefg"]);
        assert_eq!(set("中中中中", WordBreak::Normal), ["中中中", "中"]);
        assert_eq!(set("中中中中 中", WordBreak::KeepAll), ["中中中中 ", "中"]);
    }

    #[test]
    fn a_word_no_line_holds_is_broken_only_where_it_must_be() {
        for overflow_wrap in [OverflowWrap::BreakWord, OverflowWrap::Anywhere] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                let style = Style { overflow_wrap, ..Style::default() };
                let own = Paragraph { wrap, ..paragraph("ab abcdefg abcd", 30.0, style) };
                // The long word starts a line of its own, as it does unbroken.
                assert_eq!(lines(&own), ["ab ", "abcde", "fg ", "abcd"], "{overflow_wrap:?} {wrap:?}");
                // Nothing is broken that need not be, for a more even edge.
                let own = Paragraph { text: "abcde ab ab abcde".into(), ..own };
                assert_eq!(lines(&own), ["abcde ", "ab ab ", "abcde"], "{wrap:?}");
            }
        }
        assert_eq!(lines(&paragraph("ab abcdefg", 30.0, Style::default())), ["ab ", "abcdefg"]);
    }

    #[test]
    fn a_word_no_line_holds_is_broken_first_where_it_says_it_may_be() {
        let fonts = &mut fonts();
        for overflow_wrap in [OverflowWrap::Normal, OverflowWrap::BreakWord, OverflowWrap::Anywhere] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                let mut starts = |text: &str, width| {
                    let own = Paragraph { wrap, ..paragraph(text, width, Style { overflow_wrap, ..Style::default() }) };
                    let layout = own.layout(fonts);
                    // The table of the pieces is the same for a flow.
                    let mut block = Block { width, height: None };
                    let flowed = own.layout_in(fonts, &mut block);
                    assert_eq!(flowed.lines.len(), layout.lines.len(), "{text:?} {overflow_wrap:?} {wrap:?}");
                    layout.lines.iter().map(|line| (line.text.start, line.width)).collect::<Vec<_>>()
                };
                // At a soft hyphen, and at a space with no width.
                assert_eq!(starts("ab\u{ad}cd\u{ad}ef", 25.0), [(0, 16.0), (4, 24.0)], "{overflow_wrap:?} {wrap:?}");
                assert_eq!(starts("abc\u{200b}def", 31.0), [(0, 18.0), (6, 18.0)], "{overflow_wrap:?} {wrap:?}");
                // One that ends the text, or stands before a space or the end
                // of a paragraph, is no line and breaks no word.
                assert_eq!(starts("abc\u{ad}", 18.0), [(0, 18.0)], "{overflow_wrap:?} {wrap:?}");
                assert_eq!(starts("abc\u{ad} de\u{ad}\nf", 18.0), [(0, 18.0), (6, 12.0), (11, 6.0)], "{overflow_wrap:?} {wrap:?}");
            }
        }
    }

    #[test]
    fn a_word_is_not_broken_at_a_soft_hyphen_before_a_mark_that_starts_no_line() {
        for (kinsoku, text) in [(Kinsoku::default(), "abc\u{ad}.def"), (Kinsoku::new(['x'], []), "abc\u{ad}xdef")] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                let style = Style { overflow_wrap: OverflowWrap::BreakWord, ..Style::default() };
                let own = Paragraph { wrap, kinsoku: kinsoku.clone(), ..paragraph(text, 30.0, style) };
                assert_eq!(lines(&own), [&text[..7], &text[7..]], "{wrap:?}");
            }
        }
    }

    #[test]
    fn a_broken_word_is_broken_the_same_with_room_given_between_its_letters() {
        // Kerned by their outlines, lines are chosen from the pieces.
        let style = Style { overflow_wrap: OverflowWrap::Anywhere, font_kerning: Kerning::Optical, ..Style::default() };
        let own = paragraph("ab nnnnnnn nnnn", 32.0, style);
        assert_eq!(lines(&own), ["ab ", "nnnnn", "nn ", "nnnn"]);
        // And in a flow.
        let mut block = Block { width: 32.0, height: None };
        assert_eq!(own.layout_in(&mut fonts(), &mut block).lines.len(), 4);
    }

    #[test]
    fn a_text_is_as_narrow_as_the_widest_part_it_is_not_broken_within() {
        let least = |paragraph: Paragraph| ShapedParagraph::new(paragraph).least_size(&mut fonts()).0;
        let own = |overflow_wrap| paragraph("ab abcd", 0.0, Style { overflow_wrap, ..Style::default() });
        assert_eq!(least(own(OverflowWrap::Normal)), 24.0);
        assert_eq!(least(own(OverflowWrap::BreakWord)), 24.0);
        assert_eq!(least(own(OverflowWrap::Anywhere)), 6.0);
        // Also where the lines are chosen over the whole of it, with its
        // indent, and down a column.
        assert_eq!(least(Paragraph { wrap: Wrap::Balance, ..own(OverflowWrap::Normal) }), 24.0);
        let indent = TextIndent { length: 20.0, ..TextIndent::default() };
        assert_eq!(least(Paragraph { wrap: Wrap::Pretty, text_indent: indent, ..own(OverflowWrap::Normal) }), 32.0);
        let column = Paragraph { writing_mode: WritingMode::VerticalRl, ..own(OverflowWrap::BreakWord) };
        assert_eq!(ShapedParagraph::new(column).least_size(&mut fonts()).1, 24.0);
    }

    #[test]
    fn the_least_size_of_a_text_is_that_of_the_text_made_as_narrow() {
        let fonts = &mut fonts();
        for text in ["a b cdefg", "ab cd", "a bb c dddd e f "] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                for writing_mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl] {
                    let own = Paragraph { wrap, writing_mode, ..paragraph(text, 0.0, Style::default()) };
                    let least = ShapedParagraph::new(own.clone()).least_size(fonts);
                    let narrow = if writing_mode.is_vertical() { least.1 } else { least.0 };
                    let set = Paragraph { width: Some(narrow), ..own }.layout(fonts);
                    assert_eq!(least, (set.width, set.height), "{text:?} {wrap:?} {writing_mode:?}");
                }
            }
        }
        // The two short words are on one line beside the long one's.
        let least = ShapedParagraph::new(paragraph("a b cdefg", 0.0, Style::default())).least_size(fonts);
        assert_eq!(least, (30.0, 20.0));
    }

    #[test]
    fn a_text_with_room_between_its_lines_is_set_where_there_is_no_width() {
        let fonts = &mut fonts();
        let plain = paragraph("ab abcd", 0.0, Style::default());
        let lines = plain.layout(fonts).lines.len();
        for own in [Paragraph { paragraph_spacing: 4.0, ..plain.clone() }, Paragraph { line_margin: (1.0, 1.0), ..plain }] {
            assert_eq!(own.layout(fonts).lines.len(), lines);
            assert_eq!(ShapedParagraph::new(own).least_size(fonts).0, 24.0);
        }
    }

    #[test]
    fn a_text_cut_short_is_as_narrow_as_all_of_it() {
        let fonts = &mut fonts();
        for (max_lines, text) in [(1, "aaa bbbbbbbb"), (1, "aaa bbbbbbbb c"), (2, "aaa bb bbbbbbbb")] {
            for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                let own = paragraph(text, 0.0, Style::default());
                let own = Paragraph { wrap, max_lines: Some(max_lines), ellipsis: Some(".".into()), ..own };
                let least = |own: &Paragraph, fonts: &mut Fonts| ShapedParagraph::new(own.clone()).least_size(fonts);
                assert_eq!(least(&own, fonts).0, 48.0, "{text:?} {wrap:?}");
                // As tall as the lines it has.
                let set = Paragraph { width: Some(48.0), ..own.clone() }.layout(fonts);
                assert_eq!(least(&own, fonts).1, set.height, "{text:?} {wrap:?}");
                assert_eq!(least(&Paragraph { writing_mode: WritingMode::VerticalRl, ..own }, fonts).1, 48.0, "{text:?} {wrap:?}");
            }
        }
    }

    #[test]
    fn text_that_does_not_wrap_breaks_only_where_it_says() {
        let nowrap = Style { text_wrap_mode: TextWrapMode::Nowrap, ..Style::default() };
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let own = Paragraph { wrap, ..paragraph("ab cd ef\ngh ij kl", 20.0, nowrap.clone()) };
            assert_eq!(lines(&own), ["ab cd ef\n", "gh ij kl"], "{wrap:?}");
        }
        // Nor does a word no line has room for.
        let long = Style { overflow_wrap: OverflowWrap::Anywhere, ..nowrap };
        assert_eq!(lines(&paragraph("abcdefg", 20.0, long)), ["abcdefg"]);
        // A span is kept whole in a text that wraps.
        let name = Span { range: 3..8, style: Partial { text_wrap_mode: Some(TextWrapMode::Nowrap), ..Partial::default() } };
        let own = Paragraph { spans: vec![name], ..paragraph("ab cd ef gh", 30.0, Style::default()) };
        assert_eq!(lines(&own), ["ab ", "cd ef ", "gh"]);
    }

    #[test]
    fn a_line_broken_in_a_word_is_aligned_and_justified_as_any_other() {
        let style = Style { overflow_wrap: OverflowWrap::BreakWord, ..Style::default() };
        let own = Paragraph { align: Align::Right, ..paragraph("abcdefg", 32.0, style.clone()) };
        let lefts: Vec<f32> = own.layout(&mut fonts()).lines.iter().map(|line| line.left).collect();
        assert_eq!(lefts, [2.0, 20.0]);
        let own = Paragraph { align: Align::Justify, ..paragraph("a bcdefghij", 27.0, Style { word_break: WordBreak::BreakAll, ..style }) };
        assert_eq!(own.layout(&mut fonts()).lines[0].width, 27.0);
    }

    #[test]
    fn letters_that_stand_in_a_column_break_as_they_do_across() {
        let upright = |style: Style| {
            let style = Style { text_orientation: crate::TextOrientation::Upright, ..style };
            let own = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph("ab abcd", 30.0, style) };
            lines(&own)
        };
        assert_eq!(upright(Style::default()), ["ab ", "abcd"]);
        assert_eq!(upright(Style { word_break: WordBreak::BreakAll, ..Style::default() }), ["ab ", "abc", "d"]);
        assert_eq!(upright(Style { line_break: LineBreak::Anywhere, ..Style::default() }), ["ab ", "abc", "d"]);
    }
}
