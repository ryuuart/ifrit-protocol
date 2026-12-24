//! Lines that keep to a grid: every line as high as a whole number of steps,
//! whatever stands on it, so that the baselines of text beside other text meet.

use crate::{Fonts, Layout, LineHeight, Paragraph};

impl Paragraph {
    /// How much is added to a line so `high`, half of it over the line and half
    /// under, for it to be a whole number of steps.
    pub(crate) fn step_over(&self, high: f32) -> f32 {
        let step = self.line_height_step;
        if !(step > 0.0 && step.is_finite() && high.is_finite()) {
            return 0.0;
        }
        // A line a hair past a step, for how its height was added up, is on it.
        ((high / step - 1e-3).ceil().max(1.0) * step - high).max(0.0)
    }

    /// Opens the lines of `layout` to whole numbers of steps. Those set into a
    /// flow are so already.
    pub(crate) fn step_lines(&self, layout: &mut Layout) {
        if self.line_height_step <= 0.0 {
            return;
        }
        let more = |line: &crate::Line| self.step_over(if layout.vertical { line.width } else { line.bottom - line.top }) / 2.0;
        let opened: Vec<(f32, f32)> = layout.lines.iter().map(more).map(|half| (half, half)).collect();
        self.open_by(layout, &opened);
    }

    /// How high a line is that holds nothing but text in this one's own style.
    pub(crate) fn own_height(&self, fonts: &mut Fonts) -> f32 {
        if self.style.line_height != LineHeight::Normal {
            return crate::raising::line_height(&self.style, &mut fonts.context, &mut fonts.scratch);
        }
        // Every text in the style asks again, so what it is read from is kept.
        let blank = Paragraph::new(" ", self.style.clone());
        fonts.shaped(&blank, |shaped| {
            let line = shaped.lines(&blank).lines().next();
            line.map_or(self.style.size, |line| line.metrics().line_height)
        })
    }

    /// How far it is from the top of a line of this text to that of the next,
    /// where nothing but text in its own style is on them.
    pub(crate) fn pitch(&self, fonts: &mut Fonts) -> f32 {
        let own = self.own_height(fonts);
        own + self.step_over(own) + self.line_margin.0 + self.line_margin.1
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use crate::testing::{HAN_THEN_SANS, fonts};
    use crate::{
        Block, Exclusions, InitialLetter, Layout, LineHeight, Paragraph, Partial, Ruby, ShapedParagraph, Span, Style, Wrap, WritingMode,
    };

    /// Type fifteen high in lines eighteen high, on a grid of twenty-one.
    fn paragraph(text: &str) -> Paragraph {
        let style = Style { family: HAN_THEN_SANS.into(), size: 15.0, line_height: LineHeight::Multiple(1.2), ..Style::default() };
        Paragraph { width: Some(60.0), line_height_step: 21.0, ..Paragraph::new(text, style) }
    }

    fn near(found: &[f32], expected: &[f32]) {
        let close = found.len() == expected.len() && found.iter().zip(expected).all(|(a, b)| (a - b).abs() < 0.01);
        assert!(close, "{found:?} is not {expected:?}");
    }

    fn tops(layout: &Layout) -> Vec<f32> {
        layout.lines.iter().map(|line| line.top).collect()
    }

    fn baselines(layout: &Layout) -> Vec<f32> {
        layout.lines.iter().map(|line| line.baseline).collect()
    }

    #[test]
    fn every_baseline_is_a_step_from_the_one_before() {
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            let own = Paragraph { wrap, ..paragraph("aaaa aaaa aaaa") };
            let layout = own.layout(&mut fonts());
            near(&tops(&layout), &[0.0, 21.0, 42.0]);
            assert_eq!(layout.height, 63.0);
            // Half of what is added is over the line.
            let plain = Paragraph { line_height_step: 0.0, ..own.clone() }.layout(&mut fonts());
            near(&baselines(&layout), &[0.0, 1.0, 2.0].map(|line| plain.lines[0].baseline + 1.5 + 21.0 * line));
            let glyph = |layout: &Layout| layout.runs.last().unwrap().glyphs.glyphs[0].y;
            assert!((glyph(&layout) - glyph(&plain) - 1.5 - 6.0).abs() < 0.01);
            // A text held measures as it is set.
            let mut held = ShapedParagraph::new(own.clone());
            assert!(held.measure(Some(60.0), &mut fonts()).is_none_or(|(_, height)| height == 63.0));
        }
        // A line as high as a step is left as it is.
        let whole = Paragraph { line_height_step: 9.0, ..paragraph("aaaa aaaa") }.layout(&mut fonts());
        near(&tops(&whole), &[0.0, 18.0]);
    }

    #[test]
    fn a_line_with_more_on_it_takes_as_many_steps_and_those_after_are_on_the_grid() {
        let larger = Span { range: 0..4, style: Partial { size: Some(20.0), ..Partial::default() } };
        let own = Paragraph { spans: vec![larger], ..paragraph("aaaa aaaa aaaa") };
        let layout = own.layout(&mut fonts());
        near(&tops(&layout), &[0.0, 42.0, 63.0]);
        let ruby = Paragraph { ruby: vec![Ruby { range: 4..7, text: "a".into(), style: Partial::default() }], ..paragraph("aaa 中aaaa") };
        // The annotation is as high as half the type, so its line has two.
        let annotated = ruby.layout(&mut fonts());
        near(&tops(&annotated), &[0.0, 42.0]);
        // In a flow the lines are as they are in a width.
        for own in [own, ruby, Paragraph { wrap: Wrap::Wrap, ..paragraph("aaaa aaaa aaaa") }] {
            let (plain, flowed) = (own.layout(&mut fonts()), own.layout_in(&mut fonts(), &mut Block { width: 60.0, height: None }));
            near(&tops(&flowed), &tops(&plain));
            near(&baselines(&flowed), &baselines(&plain));
            assert!((flowed.height - plain.height).abs() < 0.01);
        }
    }

    #[test]
    fn a_flow_is_asked_for_bands_of_whole_steps() {
        let mut flow = Exclusions::new(60.0, None);
        // It ends in the first step past where a line would without the grid.
        flow.exclude(&Rect::new(20.0, 0.0, 60.0, 20.0).to_path(0.1), 0.0);
        let layout = paragraph("aa aa aa").layout_in(&mut fonts(), &mut flow);
        near(&tops(&layout), &[0.0, 21.0]);
        assert_eq!(layout.lines[0].text, 0..3);
        // One with no room is a whole step too.
        flow.exclude(&Rect::new(0.0, 0.0, 60.0, 30.0).to_path(0.1), 0.0);
        near(&tops(&paragraph("aa aa aa").layout_in(&mut fonts(), &mut flow)), &[42.0, 63.0]);
        // Room kept between lines is besides.
        let apart = Paragraph { line_margin: (0.0, 4.0), ..paragraph("aaaa aaaa") }.layout(&mut fonts());
        near(&tops(&apart), &[0.0, 25.0]);
    }

    #[test]
    fn columns_are_whole_steps_and_an_initial_stands_on_the_line_it_sinks_to() {
        for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
            let layout = Paragraph { writing_mode: mode, ..paragraph("aaaa aaaa") }.layout(&mut fonts());
            assert_eq!((layout.width, layout.lines[0].width), (42.0, 21.0));
            assert_eq!((layout.lines[0].left - layout.lines[1].left).abs(), 21.0);
        }
        let initial = Span { range: 0..1, style: Partial { initial_letter: Some(InitialLetter::new(2.0)), ..Partial::default() } };
        let own = Paragraph { spans: vec![initial], ..paragraph("aaa aaa aaa aaa aaa") };
        for layout in [own.layout(&mut fonts()), own.layout_in(&mut fonts(), &mut Block { width: 60.0, height: None })] {
            let letter = layout.runs.iter().find(|run| run.text == [0]).unwrap();
            assert!((letter.glyphs.glyphs[0].y - layout.lines[1].baseline).abs() < 0.01);
            // The third line is past its foot.
            assert!(layout.lines[1].left > 0.0 && layout.lines[2].left == 0.0);
        }
    }
}
