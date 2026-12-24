//! Text that runs from one frame into the next.
//!
//! A flow is asked for bands by how far down the text has come, and that
//! depth only grows. [`Frames`] lays several columns end to end along that
//! depth and says where on the page each one stands, so text that reaches
//! the foot of one goes on at the head of the next: the columns of a page,
//! or boxes anywhere on it.

use sigil_picture::kurbo::{Affine, BezPath};

use crate::{Exclusions, Flow, Interval, WritingMode};

/// One column of a chain and where its top left corner is on the page.
#[derive(Clone, Debug, PartialEq)]
struct Frame {
    column: Exclusions,
    x: f32,
    y: f32,
    /// How far down the text had come when it entered this frame.
    entered: f32,
}

/// Columns the text fills one after another.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Frames {
    frames: Vec<Frame>,
    /// The frame the last band asked for lies in.
    current: usize,
}

impl Frames {
    /// No frames yet.
    pub fn new() -> Self {
        Self::default()
    }

    /// A part of the page `width` wide and `height` tall shared by `count` frames
    /// with `gap` between one and the next: columns side by side, each as tall, or
    /// for a text whose lines run down the page rows one below another, each as
    /// wide.
    pub fn columns(writing_mode: WritingMode, count: usize, width: f32, height: f32, gap: f32) -> Self {
        let count = count.max(1);
        let is_down = writing_mode.is_vertical();
        let shared = if is_down { height } else { width };
        let each = ((shared - gap * (count - 1) as f32) / count as f32).max(0.0);
        let mut frames = Self::new();
        for column in 0..count {
            let along = column as f32 * (each + gap);
            if is_down {
                frames.push(Exclusions::on_page(writing_mode, width, each), 0.0, along);
            } else {
                frames.push(Exclusions::on_page(writing_mode, each, height), along, 0.0);
            }
        }
        frames
    }

    /// Adds a frame after the others, its top left corner at `(x, y)` on
    /// the page. Text only leaves a column that has a height, so every
    /// frame but the last needs one. The frames of a text in columns are each
    /// made by [`Exclusions::on_page`].
    pub fn push(&mut self, column: Exclusions, x: f32, y: f32) {
        self.frames.push(Frame {
            column,
            x,
            y,
            entered: 0.0,
        });
    }

    /// Cuts a shape given in the page's coordinates out of every frame it
    /// reaches, with `margin` kept clear all round it.
    pub fn exclude(&mut self, shape: &BezPath, margin: f32) {
        for frame in &mut self.frames {
            let mut moved = shape.clone();
            moved.apply_affine(Affine::translate((-f64::from(frame.x), -f64::from(frame.y))));
            frame.column.exclude(&moved, margin);
        }
    }
}

impl Frame {
    /// Where its lines start along them and where the first of them does from
    /// one to the next, in a chain that goes so `deep`.
    fn origin(&self, deep: f32) -> (f32, f32) {
        match self.column.writing_mode {
            WritingMode::HorizontalTb => (self.x, self.y),
            WritingMode::VerticalLr => (self.y, self.x),
            WritingMode::VerticalRl => (self.y, deep - self.x - self.column.height().unwrap_or(0.0)),
        }
    }

    /// How far it goes from one line to the next, from the edge of the page.
    fn foot(&self) -> Option<f32> {
        let start = if self.column.writing_mode.is_vertical() { self.x } else { self.y };
        self.column.height().map(|height| start + height)
    }
}

impl Flow for Frames {
    fn height(&self) -> Option<f32> {
        self.frames.iter().map(Frame::foot).try_fold(0.0, |deep: f32, foot| Some(deep.max(foot?)))
    }


    fn width(&self) -> f32 {
        self.frames.iter().map(|frame| frame.column.width()).fold(0.0, f32::max)
    }

    fn band(&mut self, top: f32, height: f32) -> Option<Vec<Interval>> {
        // A band is asked for again where one of another height was, and text set
        // a second time asks again from the top.
        while self.current > 0 && top <= self.frames[self.current].entered {
            self.current -= 1;
        }
        loop {
            let frame = self.frames.get_mut(self.current)?;
            if let Some(open) = frame.column.band(top - frame.entered, height) {
                let (start, _) = frame.origin(0.0);
                return Some(
                    open.into_iter()
                        .map(|stretch| Interval {
                            start: stretch.start + start,
                            length: stretch.length,
                        })
                        .collect(),
                );
            }
            // Past the last frame the flow has ended, and is still asked
            // again by text that is set more than once.
            if self.current + 1 >= self.frames.len() {
                return None;
            }
            self.current += 1;
            self.frames[self.current].entered = top;
        }
    }

    fn page_top(&self, top: f32) -> f32 {
        self.frames
            .get(self.current)
            .map_or(top, |frame| frame.origin(self.height().unwrap_or(0.0)).1 + top - frame.entered)
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use super::*;
    use crate::{Fonts, LineHeight, Paragraph, Style};

    /// One face whose letters advance 0.6 em and whose space 0.3 em.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn set(text: &str, flow: &mut Frames) -> Vec<(f32, f32, usize)> {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
            ..Style::default()
        };
        let layout = Paragraph::new(text, style).layout_in(&mut fonts(), flow);
        layout.lines.iter().map(|line| (line.left, line.top, line.text.start)).collect()
    }

    #[test]
    fn text_goes_on_at_the_head_of_the_next_column() {
        // Two columns of forty with a gap of ten, twenty tall: two words
        // of eighteen to a line, two lines to a column.
        let mut columns = Frames::columns(WritingMode::HorizontalTb, 2, 90.0, 20.0, 10.0);
        let text = "aaa bbb ccc ddd eee fff ggg hhh";
        assert_eq!(set(text, &mut columns), [(0.0, 0.0, 0), (0.0, 10.0, 8), (50.0, 0.0, 16), (50.0, 10.0, 24)]);
        // Asked again, the same flow answers the same, also once it has
        // run out.
        assert_eq!(set(text, &mut columns).len(), 4);
        let long = "aaa bbb ccc ddd eee fff ggg hhh iii jjj";
        assert_eq!(set(long, &mut columns).len(), 4);
        assert_eq!(set(long, &mut columns).len(), 4);
    }

    #[test]
    fn columns_of_a_text_that_runs_down_are_rows_one_below_another() {
        let style = Style { family: crate::testing::HAN_THEN_SANS.into(), size: 10.0, line_height: LineHeight::Multiple(2.0), ..Style::default() };
        for (mode, across) in [(WritingMode::VerticalRl, [20.0, 0.0]), (WritingMode::VerticalLr, [0.0, 20.0])] {
            let mut rows = Frames::columns(mode, 2, 40.0, 50.0, 10.0);
            let own = Paragraph { writing_mode: mode, ..Paragraph::new("中".repeat(7), style.clone()) };
            let layout = own.layout_in(&mut fonts(), &mut rows);
            let places: Vec<_> = layout.lines.iter().map(|line| (line.left, line.top, line.text.start / 3)).collect();
            assert_eq!(places, [(across[0], 0.0, 0), (across[1], 0.0, 2), (across[0], 30.0, 4), (across[1], 30.0, 6)], "{mode:?}");
        }
    }

    #[test]
    fn frames_stand_anywhere_and_a_shape_is_cut_out_where_it_reaches() {
        let mut frames = Frames::new();
        frames.push(Exclusions::new(40.0, Some(10.0)), 5.0, 100.0);
        frames.push(Exclusions::new(40.0, None), 60.0, 30.0);
        // The shape covers the first band of the second frame only.
        frames.exclude(&Rect::new(60.0, 30.0, 100.0, 40.0).to_path(0.1), 0.0);
        assert_eq!(set("aaa bbb ccc ddd", &mut frames), [(5.0, 100.0, 0), (60.0, 40.0, 8)]);
    }
}
