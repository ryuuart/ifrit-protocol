//! A paragraph set into a flow.

use parley::{BreakReason, YieldData};

use sigil_core::Color;

use crate::{Flow, Fonts, Layout, Paragraph, hyphen};

/// How many bands in a row may have no room before the flow is taken to
/// have none left at all.
const EMPTY_BANDS: usize = 4096;

impl Paragraph {
    /// Shapes the text and sets it into `flow`, one line in every stretch
    /// of every band the flow opens, going down. The paragraph's own
    /// `width` is not used: the flow says how wide each line is.
    ///
    /// Each line is aligned within its own stretch. A word wider than a
    /// stretch waits for a wider one, and a word wider than the flow's
    /// full width overflows its line. Text the flow has no room for is
    /// left unset and [`Layout::overflow`] says where it starts. A line
    /// that ends at a soft hyphen ends in a hyphen, within its stretch.
    pub(crate) fn set_in(&self, fonts: &mut Fonts, flow: &mut dyn Flow) -> Layout {
        let mut set = self.shape(fonts);
        // A line that ends where a word broke ends in a hyphen, and the
        // hyphen needs room the breaker did not count. Which lines those
        // are is only known once they are broken, so the lines are broken
        // again with that room kept on the first such line, until no line
        // is left that kept none. Lines above a line do not change when it
        // does, so every round settles one more.
        let mut kept: Vec<(usize, f32)> = Vec::new();
        let mut room = self.fill(&mut set, flow, &kept);
        if self.breaks_words() {
            let mut from = 0;
            while let Some((line, hyphen)) = hyphen::first_broken(&set, &self.text, from) {
                kept.push((line, hyphen));
                from = line + 1;
                room = self.fill(&mut set, flow, &kept);
            }
        }
        let mut layout = Layout::read(&set, &self.text);
        layout.width = layout.lines.iter().map(|line| line.left + line.width).fold(0.0, f32::max);
        layout.height = layout.lines.iter().map(|line| line.bottom).fold(0.0, f32::max);
        if !room {
            let set_to = layout.lines.iter().map(|line| line.text.end).max().unwrap_or(0);
            if set_to < self.text.len() {
                layout.overflow = Some(set_to);
            }
        }
        layout
    }

    /// Breaks `set` into the stretches `flow` opens and says whether the
    /// flow had room for all of it. `kept` names lines, by their place in
    /// the layout, that end short of their stretch by a length.
    fn fill(&self, set: &mut parley::Layout<Color>, flow: &mut dyn Flow, kept: &[(usize, f32)]) -> bool {
        let widest = flow.width();
        // A band is asked for before the line that will stand in it has
        // been broken, so its height is a guess: the height of the line
        // before, and the em for the first. A line that comes out taller
        // is broken again in a band of its real height.
        let mut pitch = self.style.size * self.style.line_height.unwrap_or(1.0);
        let mut top = 0.0_f32;
        let mut empty = 0;
        let mut set_lines = 0;
        let mut breaker = set.break_lines();
        breaker.state_mut().set_layout_max_advance(widest);
        'bands: while !breaker.is_done() {
            let mut height = pitch;
            let mut retried = 0;
            loop {
                let Some(stretches) = flow.band(top, height) else {
                    breaker.finish();
                    return false;
                };
                let before_band = breaker.state().clone();
                let mut tallest = 0.0_f32;
                let mut lines = 0;
                let mut ended = false;
                for stretch in stretches {
                    if breaker.is_done() {
                        break;
                    }
                    let short = kept
                        .iter()
                        .find(|(line, _)| *line == set_lines + lines)
                        .map_or(0.0, |(_, length)| *length);
                    let length = stretch.length.min(widest);
                    if length - short <= 0.0 {
                        continue;
                    }
                    let before_line = breaker.state().clone();
                    let state = breaker.state_mut();
                    state.set_line_x(stretch.start);
                    state.set_line_max_advance(length - short);
                    state.set_line_y(f64::from(flow.page_top(top)));
                    let broken = loop {
                        match breaker.break_next() {
                            Some(YieldData::LineBreak(line)) => break Some(line),
                            // A box out of the flow takes no room here.
                            Some(YieldData::InlineBoxBreak(_)) => {
                                let at = breaker.state().line_x();
                                breaker.state_mut().append_inline_box_to_line(at, 0.0, 0.0);
                            }
                            Some(YieldData::MaxHeightExceeded(_)) | None => break None,
                        }
                    };
                    let Some(line) = broken else {
                        break;
                    };
                    let content = line.metrics.advance - line.metrics.hanging_advance;
                    if content > length - short + 0.5 && length < widest - 0.5 {
                        breaker.revert_to(before_line);
                        continue;
                    }
                    tallest = tallest.max(line.metrics.line_height);
                    lines += 1;
                    if line.reason == BreakReason::Explicit {
                        ended = true;
                        break;
                    }
                }
                if lines == 0 {
                    breaker.revert_to(before_band);
                    empty += 1;
                    if empty > EMPTY_BANDS {
                        breaker.finish();
                        return false;
                    }
                    top += height;
                    continue 'bands;
                }
                if tallest > height + 0.01 && retried < 3 {
                    breaker.revert_to(before_band);
                    height = tallest;
                    retried += 1;
                    continue;
                }
                empty = 0;
                set_lines += lines;
                pitch = tallest;
                top += tallest;
                if ended {
                    top += self.paragraph_spacing;
                }
                break;
            }
        }
        breaker.finish();
        true
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use crate::{Align, Block, Exclusions, Fonts, Paragraph, Style};

    /// One face whose letters advance 0.6 em and whose space 0.3 em.
    fn fonts() -> Fonts {
        let mut fonts = Fonts::new();
        let names = fonts
            .register(include_bytes!("../../../assets/fonts/Sans.ttf").to_vec())
            .unwrap();
        fonts.set_default(&names[0]).unwrap();
        fonts
    }

    fn ten() -> Style {
        Style {
            size: 10.0,
            line_height: Some(1.0),
            ..Style::default()
        }
    }

    #[test]
    fn a_block_flow_sets_what_a_width_sets() {
        let paragraph = Paragraph {
            width: Some(40.0),
            ..Paragraph::new("aaa bbb ccc", ten())
        };
        let mut block = Block {
            width: 40.0,
            height: None,
        };
        let plain = paragraph.layout(&mut fonts());
        let flowed = paragraph.layout_in(&mut fonts(), &mut block);
        assert_eq!(flowed.lines, plain.lines);
        assert_eq!(flowed.glyphs(), plain.glyphs());
        assert_eq!(flowed.overflow, None);
    }

    #[test]
    fn text_fills_both_sides_of_a_shape_and_the_full_width_below_it() {
        // Words of three letters are eighteen wide, and a space three.
        let paragraph = Paragraph::new("aaa bbb ccc ddd eee fff ggg", ten());
        let mut flow = Exclusions::new(64.0, None);
        flow.exclude(&Rect::new(22.0, 0.0, 42.0, 10.0).to_path(0.1), 0.0);
        let layout = paragraph.layout_in(&mut fonts(), &mut flow);
        let places: Vec<(f32, f32, usize)> =
            layout.lines.iter().map(|line| (line.left, line.top, line.text.start)).collect();
        assert_eq!(places, [(0.0, 0.0, 0), (42.0, 0.0, 4), (0.0, 10.0, 8), (0.0, 20.0, 20)]);
        assert_eq!(layout.height, 30.0);
    }

    #[test]
    fn a_line_is_aligned_within_its_own_stretch() {
        let paragraph = Paragraph {
            align: Align::End,
            ..Paragraph::new("aaa bbb", ten())
        };
        let mut flow = Exclusions::new(70.0, None);
        flow.exclude(&Rect::new(25.0, 0.0, 45.0, 10.0).to_path(0.1), 0.0);
        let layout = paragraph.layout_in(&mut fonts(), &mut flow);
        let lefts: Vec<f32> = layout.lines.iter().map(|line| line.left).collect();
        assert_eq!(lefts, [7.0, 52.0]);
    }

    #[test]
    fn a_word_too_wide_for_a_stretch_waits_for_a_wider_one() {
        let paragraph = Paragraph::new("aaaaaa b", ten());
        let mut flow = Exclusions::new(60.0, None);
        flow.exclude(&Rect::new(20.0, 0.0, 60.0, 10.0).to_path(0.1), 0.0);
        let layout = paragraph.layout_in(&mut fonts(), &mut flow);
        assert_eq!((layout.lines[0].left, layout.lines[0].top), (0.0, 10.0));
    }

    #[test]
    fn text_a_flow_has_no_room_for_is_left_unset_and_named() {
        let paragraph = Paragraph::new("aaa bbb ccc", ten());
        let mut block = Block {
            width: 20.0,
            height: Some(20.0),
        };
        let layout = paragraph.layout_in(&mut fonts(), &mut block);
        assert_eq!(layout.lines.len(), 2);
        assert_eq!(layout.overflow, Some(8));
    }
}
