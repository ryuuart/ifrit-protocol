//! White space as it is set: kept as its author wrote it, or run together
//! into one space, which a break of a line in the source is then one of.

use icu_properties::CodePointMapData;
use icu_properties::props::{EastAsianWidth, Script};
use parley::StyleProperty;

use crate::paragraph::Ink;
use crate::rewriting::Written;
use crate::settings::stretches;
use crate::{Paragraph, Partial, unicode};

/// What becomes of the spaces, the tabs and the breaks in a text. The names
/// are those of the CSS `white-space-collapse` property, whose initial value
/// is `Collapse`: here it is `Preserve`, since a text is a string of its
/// author's and not the source of a document, and what it breaks at is where a
/// paragraph ends.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum WhiteSpaceCollapse {
    /// Any run of them is one space, and none at the start or the end of the
    /// text.
    Collapse,
    /// All are set, and those a line that wraps has no room for at its end hang
    /// past it.
    #[default]
    Preserve,
    /// Every break is kept. Spaces and tabs are one space, and none on either
    /// side of a break.
    PreserveBreaks,
    /// All are set and none hangs: a line may break after each of them, and one
    /// for which it has no room goes to the next.
    BreakSpaces,
}

impl WhiteSpaceCollapse {
    pub(crate) fn property<'a>(self) -> StyleProperty<'a, Ink> {
        StyleProperty::WhiteSpaceCollapse(match self {
            Self::Collapse => parley::WhiteSpaceCollapse::Collapse,
            Self::Preserve => parley::WhiteSpaceCollapse::Preserve,
            Self::PreserveBreaks => parley::WhiteSpaceCollapse::PreserveBreaks,
            Self::BreakSpaces => parley::WhiteSpaceCollapse::BreakSpaces,
        })
    }

    fn collapses(self) -> bool {
        matches!(self, Self::Collapse | Self::PreserveBreaks)
    }

    /// Whether `character` is run together with the white space beside it.
    fn runs_together(self, character: char) -> bool {
        match character {
            ' ' | '\t' => self.collapses(),
            '\n' | '\r' => self == Self::Collapse,
            _ => false,
        }
    }
}

/// White space that is run together, up to where it has been read.
#[derive(Clone, Copy)]
struct Run {
    /// The byte it starts at.
    at: usize,
    /// Whether it holds a break of the source.
    breaks: bool,
}

/// Whether a break of the source between two characters is nothing at all and
/// not a space: beside a zero-width space, and where both are of a script that
/// is written without spaces, which are as wide as they are tall. Korean is
/// written with them.
fn joins(before: char, after: char) -> bool {
    const ZERO_WIDTH_SPACE: char = '\u{200B}';
    let wide = |character: char| {
        let width = CodePointMapData::<EastAsianWidth>::new().get(character);
        matches!(width, EastAsianWidth::Fullwidth | EastAsianWidth::Halfwidth | EastAsianWidth::Wide)
            && CodePointMapData::<Script>::new().get(character) != Script::Hangul
            && !unicode::is_emoji(character)
    };
    before == ZERO_WIDTH_SPACE || after == ZERO_WIDTH_SPACE || (wide(before) && wide(after))
}

impl Paragraph {
    /// Whether any of the text says its white space collapses.
    fn collapses(&self) -> bool {
        self.style.white_space_collapse.collapses()
            || self.spans.iter().any(|span| span.style.white_space_collapse.is_some_and(WhiteSpaceCollapse::collapses))
    }

    /// The text with the white space that collapses run together, or `None`
    /// where all of it is kept.
    pub(crate) fn collapsed(&self) -> Option<Written> {
        if !self.collapses() {
            return None;
        }
        let whole = self.style.white_space_collapse;
        let stated = stretches(
            &self.spans,
            self.text.len(),
            whole,
            |partial| partial.white_space_collapse.is_some(),
            |stated, _, partial: &Partial| *stated = partial.white_space_collapse.unwrap_or(*stated),
        );
        let mut stated = stated.iter().peekable();
        let mut written = Written::default();
        // What was written last, and the white space since.
        let mut before: Option<char> = None;
        let mut run: Option<Run> = None;
        for (at, character) in self.text.char_indices() {
            while stated.next_if(|(range, _)| range.end <= at).is_some() {}
            let mode = stated.peek().filter(|(range, _)| range.contains(&at)).map_or(whole, |(_, mode)| *mode);
            if mode.runs_together(character) {
                let run = run.get_or_insert(Run { at, breaks: false });
                run.breaks |= matches!(character, '\n' | '\r');
                continue;
            }
            // Nothing is left of it at the start of a line, nor at the end of
            // one the text breaks itself.
            if let Some(run) = run.take()
                && let Some(last) = before.filter(|last| !unicode::is_hard_line_break(*last))
                && !unicode::is_hard_line_break(character)
                && !(run.breaks && joins(last, character))
            {
                written.keep(' ', run.at);
            }
            written.keep(character, at);
            before = Some(character);
        }
        Some(written)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testing::{HAN, SANS, fonts};
    use crate::{InlineBox, Layout, OBJECT, ShapedParagraph, Span, Style, TextWrapMode, Wrap, WritingMode};

    /// Letters are six wide, a space three and a Han character ten.
    fn paragraph(text: &str, white_space_collapse: WhiteSpaceCollapse) -> Paragraph {
        let family = format!("'{SANS}', '{HAN}'");
        Paragraph::new(text, Style { family, size: 10.0, white_space_collapse, ..Style::default() })
    }

    /// The text as it is set.
    fn written(paragraph: &Paragraph) -> String {
        paragraph.rewritten().map_or(paragraph.text.clone(), |own| own.paragraph.text)
    }

    /// Where every glyph is of the text, and how far along its line.
    fn glyphs(layout: &Layout) -> Vec<(usize, f32)> {
        layout.glyphs().iter().map(|glyph| (glyph.text, glyph.x)).collect()
    }

    #[test]
    fn white_space_runs_together_as_its_name_says() {
        let table = [
            ("  a \t b\n  c  ", "a b c", "a b\nc"),
            ("a\r\n\r\nb", "a b", "a\r\n\r\nb"),
            ("a\u{2028} b", "a\u{2028}b", "a\u{2028}b"),
            ("a\u{A0} \u{A0}b", "a\u{A0} \u{A0}b", "a\u{A0} \u{A0}b"),
            ("   ", "", ""),
            // Between two Han characters a break of the source is nothing,
            // and a space is one.
            ("中\n  中 中\na", "中中 中 a", "中\n中 中\na"),
            ("한\n한", "한 한", "한\n한"),
            ("a\u{200B}\nb", "a\u{200B}b", "a\u{200B}\nb"),
        ];
        for (text, collapsed, with_breaks) in table {
            assert_eq!(written(&paragraph(text, WhiteSpaceCollapse::Collapse)), collapsed, "{text:?}");
            assert_eq!(written(&paragraph(text, WhiteSpaceCollapse::PreserveBreaks)), with_breaks, "{text:?}");
            for kept in [WhiteSpaceCollapse::Preserve, WhiteSpaceCollapse::BreakSpaces] {
                assert!(paragraph(text, kept).rewritten().is_none());
            }
            // Text that is set is set as it is written.
            let set = paragraph(collapsed, WhiteSpaceCollapse::Collapse);
            assert!(set.rewritten().is_none(), "{text:?}");
        }
    }

    #[test]
    fn a_layout_of_it_speaks_of_the_text_as_it_was_written() {
        let text = " a  b\n\ncd ";
        let own = Paragraph { width: Some(16.0), ..paragraph(text, WhiteSpaceCollapse::Collapse) };
        let mut fonts = fonts();
        let layout = own.layout(&mut fonts);
        assert_eq!(layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), [0..7, 7..10]);
        assert_eq!(glyphs(&layout), [(1, 0.0), (2, 6.0), (4, 9.0), (5, 15.0), (7, 0.0), (8, 6.0)]);
        assert_eq!((layout.words(), layout.clusters()), (3, 6));
        assert_eq!(layout.glyphs()[4].word, 2);
        // However it is held, and measured.
        let mut held = ShapedParagraph::new(own.clone());
        assert_eq!(held.measure(Some(16.0), &mut fonts), Some((layout.width, layout.height)));
        assert_eq!(held.layout(Some(16.0), &mut fonts), layout);
        assert_eq!(held.paragraph().text, text);
        assert_eq!(held.least_size(&mut fonts).0, 12.0);
        // Text that is cut short stops at a byte of it.
        let cut = Paragraph { max_lines: Some(1), ..own }.layout(&mut fonts);
        assert_eq!(cut.overflow, Some(7));
        // Nothing at all is one line of nothing.
        let nothing = paragraph("  \n", WhiteSpaceCollapse::Collapse).layout(&mut fonts);
        assert_eq!((nothing.lines.len(), nothing.lines[0].text.clone(), nothing.width), (1, 0..3, 0.0));
    }

    #[test]
    fn spans_and_boxes_go_with_the_text_they_are_of() {
        let big = |range| Span { range, style: Partial { size: Some(20.0), ..Partial::default() } };
        // The space is of the span the white space starts in.
        let own = Paragraph { spans: vec![big(4..6)], ..paragraph("ab  cd  ef", WhiteSpaceCollapse::Collapse) };
        let layout = own.layout(&mut fonts());
        let sizes: Vec<(f64, usize)> = layout.runs.iter().map(|run| (f64::from(run.glyphs.size), run.text.len())).collect();
        assert_eq!(sizes, [(10.0, 3), (20.0, 2), (10.0, 3)]);
        let own = Paragraph { spans: vec![big(3..7)], ..own };
        let sizes: Vec<usize> = own.layout(&mut fonts()).runs.iter().map(|run| run.text.len()).collect();
        assert_eq!(sizes, [3, 3, 2]);
        // A span may keep what the text round it runs together.
        let kept = Partial { white_space_collapse: Some(WhiteSpaceCollapse::Preserve), ..Partial::default() };
        let own = Paragraph { spans: vec![Span { range: 1..5, style: kept }], ..paragraph("a  b   c", WhiteSpaceCollapse::Collapse) };
        assert_eq!(written(&own), "a  b  c");
        // A box has a space on either side as a letter does.
        let boxed = InlineBox { width: 10.0, height: 4.0, ..InlineBox::default() };
        let own = Paragraph { inline_boxes: vec![boxed], ..paragraph(&format!("a  {OBJECT}  b"), WhiteSpaceCollapse::Collapse) };
        let layout = own.layout(&mut fonts());
        assert_eq!((layout.boxes[0].x, layout.width), (9.0, 28.0));
    }

    #[test]
    fn spaces_a_line_has_no_room_for_hang_or_go_to_the_next() {
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let set = |mode| Paragraph { width: Some(16.0), wrap, ..paragraph("ab   cd", mode) }.layout(&mut fonts());
            let hung = set(WhiteSpaceCollapse::Preserve);
            assert_eq!(hung.lines.iter().map(|line| (line.text.start, line.width)).collect::<Vec<_>>(), [(0, 12.0), (5, 12.0)]);
            let broken = set(WhiteSpaceCollapse::BreakSpaces);
            let lines: Vec<(usize, f32)> = broken.lines.iter().map(|line| (line.text.start, line.width)).collect();
            // A more even edge has one space less on the second line.
            let second = if wrap == Wrap::Wrap { [(3, 6.0), (5, 12.0)] } else { [(3, 3.0), (4, 15.0)] };
            assert_eq!(lines, [&[(0, 15.0)], &second[..]].concat(), "{wrap:?}");
        }
        // At the end of the text what there is room for is part of the line,
        // and all of it where lines do not wrap.
        let mut own = Paragraph { width: Some(14.0), ..paragraph("ab  ", WhiteSpaceCollapse::Preserve) };
        assert_eq!(own.layout(&mut fonts()).lines[0].width, 14.0);
        own.style.text_wrap_mode = TextWrapMode::Nowrap;
        assert_eq!(own.layout(&mut fonts()).lines[0].width, 18.0);
    }

    #[test]
    fn text_in_columns_and_in_a_flow_collapses_as_text_across_does() {
        let column = |text: &str, mode| {
            Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph(text, mode) }.layout(&mut fonts())
        };
        let set = column(" 中\n中  a", WhiteSpaceCollapse::Collapse);
        assert_eq!(set.height, column("中中 a", WhiteSpaceCollapse::Preserve).height);
        assert_eq!(set.glyphs().iter().map(|glyph| glyph.text).collect::<Vec<_>>(), [1, 5, 8, 10]);
        let own = paragraph("ab  cd  ef", WhiteSpaceCollapse::Collapse);
        let layout = own.layout_in(&mut fonts(), &mut crate::Block { width: 30.0, height: Some(12.0) });
        assert_eq!(layout.overflow, Some(8));
    }
}
