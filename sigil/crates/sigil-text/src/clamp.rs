//! Text that is not all set: the lines past a limit left out, and what
//! stands at the end of the text that remains.

use std::ops::Range;

use crate::paragraph::Breaking;
use crate::shaped::Hand;
use crate::{Align, Direction, Flow, Fonts, Layout, Line, OBJECT, Paragraph, Span, TextBoxTrim, unicode};

/// The same flow lent once more, for text that is set more than once.
fn again<'short>(flow: &'short mut Option<&mut dyn Flow>) -> Option<&'short mut (dyn Flow + 'short)> {
    match flow {
        Some(flow) => Some(&mut **flow),
        None => None,
    }
}

/// What `set` makes of the last of `ends` that it says fits, where any does and
/// every one before one that fits does too, tried first where the one past
/// `guess` is.
fn longest(ends: &[usize], guess: Option<usize>, set: &mut impl FnMut(usize) -> (bool, Layout)) -> Option<Layout> {
    let guess = guess.map(|guess| ends.partition_point(|end| *end <= guess)).filter(|at| *at < ends.len());
    let (mut best, mut too_long) = (None, ends.len());
    let mut next = guess.or((!ends.is_empty()).then_some(0));
    while let Some(at) = next {
        match set(ends[at]) {
            (true, layout) => best = Some((at, layout)),
            _ => too_long = at,
        }
        next = match &best {
            Some((fits, _)) => (too_long - fits > 1).then_some((fits + too_long) / 2),
            None => (too_long > 0).then_some(0),
        };
    }
    best.map(|(_, layout)| layout)
}

impl Paragraph {
    /// Shapes the text, breaks it into lines `width` wide and positions
    /// every glyph.
    ///
    /// The text is shaped once in `fonts` and kept there: setting a
    /// paragraph whose text, style, spans and writing mode, vertical or not,
    /// are those of one set before shapes nothing, whatever its width, wrap,
    /// alignment, indent or limits. A [`ShapedParagraph`](crate::ShapedParagraph)
    /// is for text that is set again and again.
    ///
    /// Vertical text is set the same way and then stood on end, so
    /// `width` is how long its columns may be.
    pub fn layout(&self, fonts: &mut Fonts) -> Layout {
        match self.rewritten() {
            None => self.layout_held(&mut Hand::default(), fonts),
            Some(own) => own.authored(own.paragraph.layout_held(&mut Hand::default(), fonts)),
        }
    }

    /// [`Paragraph::layout`] of the text in `hand`, set as it is written.
    pub(crate) fn layout_held(&self, hand: &mut Hand, fonts: &mut Fonts) -> Layout {
        self.round_initials(hand, fonts, |own, hand, fonts| {
            let mut layout =
                if own.writing_mode.is_vertical() { own.columns(hand, fonts, None) } else { own.clamped(hand, fonts, None) };
            own.open_lines(&mut layout, fonts);
            own.step_lines(&mut layout);
            own.trim_box(&mut layout, fonts);
            own.finish(&mut layout, hand, fonts);
            layout
        })
    }

    /// Puts beside the lines of `layout`, and over and under them, what stands
    /// there once they are where they stay.
    fn finish(&self, layout: &mut Layout, hand: &Hand, fonts: &mut Fonts) {
        self.stand_initials(layout, &hand.initials(), fonts);
        self.decorate(layout, fonts);
        self.annotate(layout, fonts);
    }

    /// How wide and how tall the layout of the text in `hand` is, where the
    /// lines Parley breaks it into say so.
    pub(crate) fn measure_held(&self, hand: &mut Hand, fonts: &mut Fonts) -> Option<(f32, f32)> {
        let justified = self.align == Align::Justify || self.text_align_last == Some(Align::Justify);
        if self.breaking() != Breaking::Parley
            || justified
            || self.text_box_trim != TextBoxTrim::None
            || self.writing_mode.is_vertical()
            || self.is_annotated()
            || self.has_initials()
            || self.line_height_step > 0.0
        {
            return None;
        }
        hand.shaped(self, fonts, |shaped| {
            if self.last_line_indent != 0.0 || shaped.is_adjusted(self.width) {
                return None;
            }
            let set = shaped.lines(self);
            if self.ellipsis.is_some() && self.width.is_some_and(|width| set.width() > width) {
                return None;
            }
            self.max_lines.is_none_or(|most| set.len() <= most).then(|| (set.width(), set.height()))
        })
    }

    /// Shapes the text and sets it into `flow`, one line in every stretch
    /// of every band the flow opens, going down. The paragraph's own
    /// `width` is not used: the flow says how wide each line is.
    ///
    /// Each line is aligned within its own stretch. A word wider than a
    /// stretch waits for a wider one, and a word wider than the flow's
    /// full width overflows its line. Text the flow has no room for is
    /// left unset and [`Layout::overflow`] says where it starts. A line
    /// that ends at a soft hyphen ends in a hyphen, within its stretch.
    /// Text in columns is set in them, and reads what the flow says of lines
    /// as of columns. The text is shaped once in `fonts` and kept, as
    /// [`Paragraph::layout`] keeps it.
    pub fn layout_in(&self, fonts: &mut Fonts, flow: &mut dyn Flow) -> Layout {
        match self.rewritten() {
            None => self.layout_in_held(&mut Hand::default(), fonts, flow),
            Some(own) => own.authored(own.paragraph.layout_in_held(&mut Hand::default(), fonts, flow)),
        }
    }

    /// [`Paragraph::layout_in`] of the text in `hand`, set as it is written.
    pub(crate) fn layout_in_held(&self, hand: &mut Hand, fonts: &mut Fonts, flow: &mut dyn Flow) -> Layout {
        self.round_initials(hand, fonts, |own, hand, fonts| {
            let mut layout =
                if own.writing_mode.is_vertical() { own.columns(hand, fonts, Some(flow)) } else { own.clamped(hand, fonts, Some(flow)) };
            own.open_lines(&mut layout, fonts);
            own.finish(&mut layout, hand, fonts);
            layout
        })
    }

    /// The text set whole, however many lines that takes.
    fn whole(&self, hand: &mut Hand, fonts: &mut Fonts, flow: Option<&mut dyn Flow>) -> Layout {
        let mut layout = match flow {
            Some(flow) => self.set_in(hand, fonts, flow),
            None => self.set(hand, fonts),
        };
        if !self.ruby.is_empty() {
            layout.bases = hand.shaped(self, fonts, |shaped| shaped.bases().to_vec());
        }
        self.fill_with_leaders(&mut layout, fonts);
        layout
    }

    /// The byte at which text that does not all fit stops being set.
    fn unset_from(&self, layout: &Layout) -> Option<usize> {
        let past = self
            .max_lines
            .and_then(|most| layout.lines.get(most))
            .map(|line| line.text.start);
        match (past, layout.overflow) {
            (Some(past), Some(overflow)) => Some(past.min(overflow)),
            (past, overflow) => past.or(overflow),
        }
    }

    /// The text in `hand` set, into `flow` where there is one, and cut short
    /// where the paragraph says or the flow has no room for all of it.
    pub(crate) fn clamped(&self, hand: &mut Hand, fonts: &mut Fonts, mut flow: Option<&mut dyn Flow>) -> Layout {
        let mut whole = self.whole(hand, fonts, again(&mut flow));
        // With no line to stand on, the ellipsis is left unset with the text.
        let ellipsis = self.ellipsis.as_deref().filter(|ellipsis| !ellipsis.is_empty() && self.max_lines != Some(0));
        let widest = self.widest_line(flow.as_deref());
        let ends_outside = || widest.is_some_and(|widest| self.ends_outside(&whole, widest));
        let too_long = || (ellipsis.is_some() && ends_outside()).then_some(self.text.len());
        let Some(unset) = self.unset_from(&whole).or_else(too_long) else {
            return whole;
        };
        let Some(ellipsis) = ellipsis else {
            if let Some(most) = self.max_lines {
                whole.lines.truncate(most);
                whole.drop_runs_from(most);
                whole.drop_boxes_from(most);
                whole.height = whole.depth();
            }
            whole.overflow = Some(unset);
            return whole;
        };

        // The text gives way a character at a time, a letter with its marks,
        // an emoji of several and the base of a ruby each being one, from
        // where it stopped fitting until what is left fits with the ellipsis
        // after it.
        let ends: Vec<usize> = unicode::grapheme_boundaries(&self.text)
            .take_while(|at| *at < unset)
            .filter(|at| self.parts_no_base(*at))
            .chain(std::iter::once(unset))
            .collect();
        let within = |part: &Range<usize>| {
            let after = |byte: usize| ends.partition_point(|end| *end <= byte);
            &ends[after(part.start)..after(part.end)]
        };
        // What is left may not hold the letter that says which way it reads.
        let reads = if whole.right_to_left { Direction::Rtl } else { Direction::Ltr };
        // 1. On the last line that is set less of it always fits where more
        //    does. It fitted where it stands, so it still fits once it has lost
        //    as much from its end as the ellipsis is wide, which is nearly
        //    always within a few characters of the answer.
        let last = whole.lines.iter().rposition(|line| line.text.start < unset);
        let start = last.map_or(0, |line| whole.lines[line].text.start);
        let guess = last.and_then(|line| self.last_with_room(ellipsis, &whole, line, widest, fonts));
        let mut set = |end| self.ended(end, ellipsis, reads, hand.beside_the_same(), fonts, again(&mut flow));
        if let Some(best) = longest(within(&(start..unset)), guess, &mut set) {
            return best;
        }
        // 2. Where that line has no room even for its first character, the
        //    text ends before it. A word that ends with the ellipsis may be too
        //    wide for a line where more text, or less of the word, is not, so
        //    each stretch no line breaks in is looked through by itself.
        let parts: Vec<Range<usize>> = hand.shaped(self, fonts, |shaped| {
            let pieces = shaped.measured(self).1.iter();
            pieces.map(|piece| piece.start_byte..piece.end.min(start)).filter(|part| !part.is_empty()).collect()
        });
        for part in parts.into_iter().rev() {
            let ends = within(&part);
            if !ends.first().is_some_and(|end| self.has_room_on_a_line(part.start..*end, ellipsis, widest, fonts)) {
                continue;
            }
            let mut set = |end| self.ended(end, ellipsis, reads, hand.beside_the_same(), fonts, again(&mut flow));
            if let Some(best) = longest(ends, None, &mut set) {
                return best;
            }
        }
        self.ended(ends[0], ellipsis, reads, hand.beside_the_same(), fonts, again(&mut flow)).1
    }

    /// The widest a line of the text may be, set to its width or into `flow`,
    /// where either says.
    fn widest_line(&self, flow: Option<&dyn Flow>) -> Option<f32> {
        flow.map_or(self.width, |flow| Some(flow.width()))
    }

    /// Whether `line`, one of this text, stands within `widest`, how far in it
    /// starts included and what hangs past an edge not.
    fn has_room(&self, line: &Line, widest: f32) -> bool {
        line.inset + self.indent_at(&line.text) + line.width - line.hung <= widest + 0.01
    }

    /// Whether the last line of `layout` runs on past `widest` and none before it
    /// does.
    fn ends_outside(&self, layout: &Layout, widest: f32) -> bool {
        let has_room = |line| self.has_room(line, widest);
        layout.lines.split_last().is_some_and(|(last, before)| !has_room(last) && before.iter().all(has_room))
    }

    /// Whether the character in `own` and the `ellipsis` fit on a line that has
    /// nothing else on it and is as wide as any may be. A character is asked
    /// after by itself so that a long text whose lines are all too short for the
    /// two is not set anew for each of its words.
    fn has_room_on_a_line(&self, own: Range<usize>, ellipsis: &str, widest: Option<f32>, fonts: &mut Fonts) -> bool {
        // A line that starts before the edge has the room there besides.
        let Some(widest) = widest.map(|widest| widest - self.text_indent.length.min(0.0) - self.last_line_indent.min(0.0)) else {
            return true;
        };
        let character = &self.text[own.clone()];
        // What a box is wide is not said by its character.
        if character.contains(OBJECT) {
            return true;
        }
        let style = self.style_of(&own, self.spans.len()).0;
        let pair = Paragraph { width: Some(widest), writing_mode: self.writing_mode, ..Paragraph::new(format!("{character}{ellipsis}"), style) };
        pair.set(&mut Hand::default(), fonts).lines.iter().all(|line| line.width <= widest + 0.01)
    }

    /// The byte of the last character that stays on `line` when it loses as
    /// much from its end as `ellipsis` is wide, when its glyphs say.
    /// A line that stands past the `widest` any may be loses that first.
    fn last_with_room(&self, ellipsis: &str, whole: &Layout, line: usize, widest: Option<f32>, fonts: &mut Fonts) -> Option<usize> {
        let mark = Paragraph::new(ellipsis, self.style.clone()).set(&mut Hand::default(), fonts).width;
        let limit = whole.lines[line].left + whole.lines[line].width.min(widest.unwrap_or(f32::MAX)) - mark;
        whole
            .runs
            .iter()
            .filter(|run| run.line == line)
            .flat_map(|run| {
                run.glyphs
                    .glyphs
                    .iter()
                    .zip(&run.advances)
                    .zip(&run.text)
                    .filter(|((glyph, advance), _)| glyph.x + **advance <= limit)
                    .map(|(_, byte)| *byte)
            })
            .max()
    }

    /// The text up to byte `end` set with `ellipsis` after it, all of it in
    /// lines that read as `reads` says, and whether all of that fits.
    fn ended(
        &self,
        end: usize,
        ellipsis: &str,
        reads: Direction,
        mut hand: Hand,
        fonts: &mut Fonts,
        flow: Option<&mut dyn Flow>,
    ) -> (bool, Layout) {
        let unset = end;
        let kept = self.text[..end].trim_end();
        let end = kept.len();
        let text = format!("{kept}{ellipsis}");
        // The ellipsis is set as the text it follows is. A span that starts
        // past the cut covers nothing, and keeps its place among the spans,
        // so every run still names the span that coloured it.
        let spans = self
            .spans
            .iter()
            .map(|span| Span {
                range: if span.range.start < end.max(1) {
                    span.range.start..if span.range.end >= end { text.len() } else { span.range.end }
                } else {
                    text.len()..text.len()
                },
                style: span.style.clone(),
            })
            .collect();
        // Nor does a ruby whose base is not set stand on anything.
        let ruby = self.ruby_at(|own| if own.end <= unset { own.start..own.end.min(end) } else { text.len()..text.len() });
        let shortened = Paragraph {
            text,
            spans,
            ruby,
            direction: Some(reads),
            max_lines: None,
            ellipsis: None,
            ..self.clone()
        };
        // The widest a line may be, where the paragraph says: a line wider
        // holds a word that overflows it, and the ellipsis after that word
        // would stand outside.
        let widest = self.widest_line(flow.as_deref());
        let mut layout = shortened.whole(&mut hand, fonts, flow);
        let fits = shortened.unset_from(&layout).is_none()
            && self.max_lines.is_none_or(|most| layout.lines.len() <= most)
            && widest.is_none_or(|widest| layout.lines.iter().all(|line| shortened.has_room(line, widest)));
        // The glyphs are numbered as those of the text that is set.
        layout.numbered();
        // Every position is one of the text as it was given: the
        // ellipsis stands at the byte the text was cut at.
        for run in &mut layout.runs {
            for byte in &mut run.text {
                *byte = (*byte).min(end);
            }
        }
        for line in &mut layout.lines {
            line.text = line.text.start.min(end)..line.text.end.min(end);
        }
        layout.overflow = Some(end);
        (fits, layout)
    }
}

#[cfg(test)]
mod tests {
    use crate::{Block, Fonts, LineHeight, Paragraph, Style};

    /// One face whose letters advance 0.6 em, whose space 0.3 em and whose
    /// full stop 0.4 em.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn paragraph(text: &str) -> Paragraph {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        Paragraph {
            width: Some(40.0),
            ..Paragraph::new(text, style)
        }
    }

    #[test]
    fn lines_past_the_most_are_left_unset() {
        let clamped = Paragraph {
            max_lines: Some(2),
            ..paragraph("aaa bbb ccc ddd eee fff")
        }
        .layout(&mut fonts());
        assert_eq!(clamped.lines.len(), 2);
        assert_eq!((clamped.height, clamped.overflow), (20.0, Some(16)));
        assert!(clamped.runs.iter().all(|run| run.line < 2));
        // No line at all holds no text and no ellipsis either.
        for ellipsis in [None, Some("...".to_string())] {
            let none = Paragraph {
                max_lines: Some(0),
                ellipsis: ellipsis.clone(),
                ..paragraph("aaa bbb ccc ddd eee fff")
            }
            .layout(&mut fonts());
            assert_eq!((none.lines.len(), none.runs.len(), none.height, none.overflow), (0, 0, 0.0, Some(0)), "{ellipsis:?}");
        }
        // Text that fits is not marked.
        let whole = Paragraph {
            max_lines: Some(3),
            ellipsis: Some("...".into()),
            ..paragraph("aaa bbb ccc ddd eee fff")
        }
        .layout(&mut fonts());
        assert_eq!((whole.lines.len(), whole.overflow), (3, None));
    }

    #[test]
    fn the_end_of_the_text_gives_way_to_an_ellipsis_that_fits() {
        // Two words and a space are thirty-nine wide of forty. Three full
        // stops are twelve, so the second line keeps "ccc d" and no more.
        let marked = Paragraph {
            max_lines: Some(2),
            ellipsis: Some("...".into()),
            ..paragraph("aaa bbb ccc ddd eee fff")
        }
        .layout(&mut fonts());
        assert_eq!(marked.lines.len(), 2);
        assert_eq!(marked.overflow, Some(13));
        assert_eq!(marked.lines[1].width, 18.0 + 3.0 + 6.0 + 12.0);
        // The ellipsis stands at the byte the text was cut at.
        let last = marked.glyphs().last().unwrap().text;
        assert_eq!(last, 13);

        // A flow that runs out of room ends the same way.
        let mut block = Block {
            width: 40.0,
            height: Some(20.0),
        };
        let flowed = Paragraph {
            ellipsis: Some("...".into()),
            ..paragraph("aaa bbb ccc ddd eee fff")
        }
        .layout_in(&mut fonts(), &mut block);
        assert_eq!(flowed.lines, marked.lines);
    }

    #[test]
    fn the_ellipsis_stands_inside_the_width_when_a_word_before_it_overflows() {
        // A word of eight letters is forty-eight wide, past the forty a
        // line has: the word gives way too, until the ellipsis fits.
        let ended = Paragraph {
            max_lines: Some(1),
            ellipsis: Some("...".into()),
            ..paragraph("aaaaaaaa bbb ccc")
        }
        .layout(&mut fonts());
        assert_eq!(ended.lines.len(), 1);
        assert!(ended.lines[0].width <= 40.0, "{:?}", ended.lines);
        // Four letters and three full stops are thirty-six wide of forty.
        assert_eq!((ended.lines[0].width, ended.overflow), (36.0, Some(4)));
        assert_eq!(ended.glyphs().last().unwrap().text, 4);
    }

    #[test]
    fn an_ellipsis_cuts_no_character_a_reader_would_call_one() {
        // A letter and its mark, a family of four joined into one, a flag,
        // and a syllable written in three letters.
        let text = "ae\u{301}\u{1F468}\u{200D}\u{1F469}\u{200D}\u{1F467}\u{200D}\u{1F466}b\u{1F1EB}\u{1F1F7}\u{1112}\u{1161}\u{11AB}o\u{308}c";
        let whole: Vec<usize> = crate::unicode::grapheme_boundaries(text).collect();
        assert_eq!(whole.len(), 9);
        let mut cuts = Vec::new();
        let mut fonts = fonts();
        for width in 1..120 {
            let cut = Paragraph {
                width: Some(width as f32),
                max_lines: Some(1),
                ellipsis: Some(".".into()),
                ..paragraph(text)
            }
            .layout(&mut fonts)
            .overflow;
            cuts.extend(cut);
        }
        cuts.dedup();
        assert!(cuts.iter().all(|cut| whole.contains(cut)), "{cuts:?} are not all among {whole:?}");
        // Every place there is to cut is one it is cut at, but where a line
        // that is not too long ends.
        assert!(cuts.len() >= whole.len() - 2, "{cuts:?} of {whole:?}");
    }

    #[test]
    fn the_lines_before_the_last_stay_when_the_last_is_short_or_too_long() {
        let clamped = |text: &str, width, most| {
            let own = Paragraph { width: Some(width), max_lines: Some(most), ellipsis: Some("...".into()), ..paragraph(text) };
            let layout = own.layout(&mut fonts());
            (layout.lines.iter().map(|line| line.text.clone()).collect::<Vec<_>>(), layout.overflow)
        };
        // The last line is no wider than the ellipsis, and holds it still.
        assert_eq!(clamped("aaaa bb cccc dd", 26.0, 2), (vec![0..5, 5..7], Some(7)));
        // The last line is a word with no room for itself.
        assert_eq!(clamped("aaaaaa bbbbbbbb cccccc", 40.0, 2), (vec![0..7, 7..11], Some(11)));
        // It is blank, and the word before it has no room for the ellipsis.
        assert_eq!(clamped("a bbbb\n\ncc", 26.0, 3), (vec![0..2, 2..4], Some(4)));
    }

    #[test]
    fn the_text_that_stays_is_the_longest_that_fits() {
        use crate::{SOFT_HYPHEN, Wrap};
        let texts = [
            "aaaa bb cccc dd".to_string(),
            "aaaaaa bbbbbbbb cccccc".into(),
            "a bb ccc dddd eeeee ffffff ggggggg".into(),
            "ggggggg ffffff eeeee dddd ccc bb a".into(),
            "aaaa\n\nbb cccccc\nd".into(),
            format!("aa{SOFT_HYPHEN}aaa{SOFT_HYPHEN}aa bbbb{SOFT_HYPHEN}bb cc"),
            "a-b-cccccc-dd eeeeee-f".into(),
        ];
        let mut fonts = fonts();
        for text in &texts {
            for (width, most) in (6..80).step_by(3).flat_map(|width| (1..5).map(move |most| (width as f32, most))) {
                for (wrap, ellipsis) in [(Wrap::Wrap, "..."), (Wrap::Wrap, "."), (Wrap::Pretty, "...")] {
                    let own = Paragraph { width: Some(width), wrap, ..paragraph(text) };
                    let Some(unset) = own.layout(&mut fonts).lines.get(most).map(|line| line.text.start) else {
                        continue;
                    };
                    let fits = |end: &usize| {
                        let tried = Paragraph { text: format!("{}{ellipsis}", text[..*end].trim_end()), ..own.clone() }.layout(&mut fonts);
                        tried.lines.len() <= most && tried.lines.iter().all(|line| line.width <= width + 0.01)
                    };
                    let longest = crate::unicode::grapheme_boundaries(text).filter(|end| *end <= unset).collect::<Vec<_>>();
                    let longest = longest.into_iter().rev().find(fits).map_or(0, |end| text[..end].trim_end().len());
                    let cut = Paragraph { max_lines: Some(most), ellipsis: Some(ellipsis.into()), ..own }.layout(&mut fonts);
                    assert_eq!(cut.overflow, Some(longest), "{text:?} at {width} in {most} with {ellipsis:?}, {wrap:?}");
                }
            }
        }
    }

    #[test]
    fn a_text_cut_before_its_first_letter_reads_the_way_it_did() {
        let text = "123 \u{5D0}\u{5D1}\u{5D2} \u{5D3}\u{5D4}\u{5D5}";
        let mut fonts = fonts();
        let whole = Paragraph { width: None, ..paragraph(text) }.layout(&mut fonts).width.ceil() as i32;
        for width in 12..whole {
            let width = width as f32;
            let own = Paragraph { width: Some(width), max_lines: Some(1), ellipsis: Some("...".into()), ..paragraph(text) };
            for layout in [own.layout(&mut fonts), own.layout_in(&mut fonts, &mut Block { width, height: Some(10.0) })] {
                let line = &layout.lines[0];
                assert!((line.left + line.width - width).abs() < 0.01, "{line:?} in {width}");
                let cut = layout.overflow.unwrap();
                let (dots, kept): (Vec<_>, Vec<_>) = layout.glyphs().into_iter().partition(|glyph| glyph.text == cut);
                assert!(kept.iter().all(|kept| dots.iter().all(|dot| dot.x < kept.x)), "{width}: {dots:?} {kept:?}");
            }
        }
    }

    #[test]
    fn an_ellipsis_on_an_indented_line_stands_within_the_width() {
        use crate::{TextIndent, Wrap};
        for (text, length, cut) in [("aaaaaaaa bbb", 10.0, 3), ("aaaaaaaa bbb", -10.0, 6), ("aaaaaaaaaaa", 10.0, 3)] {
            for wrap in [Wrap::Wrap, Wrap::Pretty] {
                let text_indent = TextIndent { length, ..TextIndent::default() };
                let own = Paragraph { wrap, text_indent, max_lines: Some(1), ellipsis: Some("...".into()), ..paragraph(&format!("{text}\nccc")) };
                let layout = own.layout(&mut fonts());
                assert_eq!((layout.lines[0].left, layout.overflow), (length, Some(cut)), "{text:?} in by {length}, {wrap:?}");
            }
        }
    }

    #[test]
    fn the_last_line_gives_way_to_an_ellipsis_where_it_is_too_long() {
        use crate::{ShapedParagraph, TextWrapMode, Wrap, WritingMode};
        let own = |text: &str, text_wrap_mode, max_lines| {
            let mut own = Paragraph { max_lines, ellipsis: Some("...".into()), ..paragraph(text) };
            own.style.text_wrap_mode = text_wrap_mode;
            own
        };
        let mut fonts = fonts();
        for max_lines in [None, Some(1)] {
            for (text, mode, cut, width) in [
                // Four letters and a space are twenty-seven of forty wide.
                ("aaa bbb ccc ddd", TextWrapMode::Nowrap, 5, 39.0),
                ("aaaaaaaaaaa", TextWrapMode::Wrap, 4, 36.0),
            ] {
                for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
                    let own = Paragraph { wrap, ..own(text, mode, max_lines) };
                    let mut held = ShapedParagraph::new(own.clone());
                    assert!(held.measure(Some(40.0), &mut fonts).is_none_or(|size| size == (width, 10.0)));
                    let flowed = own.layout_in(&mut fonts, &mut Block { width: 40.0, height: None });
                    for layout in [own.layout(&mut fonts), flowed] {
                        assert_eq!((layout.lines.len(), layout.overflow, layout.lines[0].width), (1, Some(cut), width), "{text:?}, {wrap:?}");
                    }
                }
                let column = Paragraph { writing_mode: WritingMode::VerticalRl, ..own(text, mode, max_lines) }.layout(&mut fonts);
                assert_eq!((column.lines.len(), column.overflow), (1, Some(cut)));
            }
        }
        // A line that has the room is left as it is, and so is one over the
        // edge that others come after.
        for text in ["aaa bb", "aaaaaaaaaaa\nbb"] {
            let layout = own(text, TextWrapMode::Nowrap, None).layout(&mut fonts);
            assert_eq!((layout.overflow, layout.lines.last().unwrap().text.end), (None, text.len()), "{text:?}");
        }
        // It is the last of several, those before it being within the width.
        let last = own("aa bbbbbbbbbbbb", TextWrapMode::Wrap, None).layout(&mut fonts);
        assert_eq!((last.lines.len(), last.lines[1].width, last.overflow), (2, 36.0, Some(7)));
    }

    #[test]
    fn a_long_text_with_no_room_for_the_ellipsis_is_not_tried_word_by_word() {
        let mut fonts = fonts();
        let text = "aaaa bbbb cccc ".repeat(200);
        let own = Paragraph { width: Some(8.0), ellipsis: Some("...".into()), ..paragraph(&text) };
        let cut = own.layout_in(&mut fonts, &mut Block { width: 8.0, height: Some(5000.0) });
        assert_eq!(cut.overflow, Some(0));
        assert!(fonts.kept.built < 50, "{} texts were shaped", fonts.kept.built);
    }

    #[test]
    fn paragraphs_stand_apart_by_their_spacing_however_they_are_wrapped() {
        use crate::{Align, Wrap};
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            for width in [Some(40.0), None] {
                let layout = Paragraph {
                    paragraph_spacing: 5.0,
                    wrap,
                    width,
                    align: Align::End,
                    ..paragraph("aaa bbb ccc\nddd\neee")
                }
                .layout(&mut fonts());
                let tops: Vec<f32> = layout.lines.iter().map(|line| line.top).collect();
                let expected: &[f32] = if width.is_some() { &[0.0, 10.0, 25.0, 40.0] } else { &[0.0, 15.0, 30.0] };
                assert_eq!(tops, expected, "{wrap:?} {width:?}");
                assert_eq!(layout.height, expected[expected.len() - 1] + 10.0);
                // Lines with no width to break at are still aligned to
                // the longest of them.
                let right: Vec<f32> = layout.lines.iter().map(|line| line.left + line.width).collect();
                assert!(right.iter().all(|edge| (edge - right[0]).abs() < 0.01), "{right:?}");
            }
        }
    }
}
