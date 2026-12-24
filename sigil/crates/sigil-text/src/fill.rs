//! A paragraph set into a flow.

use std::ops::Range;

use parley::{BreakLines, BreakReason, YieldData};

use crate::adjust::Due;
use crate::annotation::Beside;
use crate::initial::{Initial, Stood};
use crate::paragraph::Ink;
use crate::raising::Raises;
use crate::shaped::Hand;
use crate::wrap::Pieces;
use crate::{Flow, Fonts, Interval, Layout, Paragraph};

/// How many bands in a row may have no room before the flow is taken to
/// have none left at all.
const EMPTY_BANDS: usize = 4096;

impl Paragraph {
    /// Sets the text in `hand` into `flow`, one line in
    /// every stretch of every band the flow opens, going down. The
    /// paragraph's own `width` is not used: the flow says how wide each
    /// line is.
    ///
    /// Each line is aligned within its own stretch. A word wider than a
    /// stretch waits for a wider one, and a word wider than the flow's
    /// full width overflows its line. Text the flow has no room for is
    /// left unset and [`Layout::overflow`] says where it starts. A line
    /// that ends at a soft hyphen ends in a hyphen, within its stretch.
    pub(crate) fn set_in(&self, hand: &mut Hand, fonts: &mut Fonts, flow: &mut dyn Flow) -> Layout {
        let bases = if self.ruby.is_empty() { Vec::new() } else { hand.shaped(self, fonts, |shaped| shaped.bases().to_vec()) };
        let besides = self.besides(&bases, self.writing_mode.is_vertical(), fonts);
        let raises = if self.stands() { self.raises(&mut fonts.context, &mut fonts.scratch) } else { Raises::default() };
        let mut kept = Vec::new();
        let initials = hand.initials();
        let mut round = Round { own_height: self.own_height(fonts), initials: &initials, ..Round::default() };
        let (room, mut layout) = hand.shaped(self, fonts, |shaped| {
            let mut dues = Vec::new();
            let plain = self.last_line_indent == 0.0
                && !self.hangs()
                && !self.limits_hyphenated_lines()
                && self.bounds().is_none()
                && besides.is_empty()
                && raises.is_empty()
                && initials.is_empty();
            if plain && !shaped.is_adjusted(Some(flow.width())) {
                let set = shaped.unbroken(self);
                let room = self.fill(set, None, (&besides, &raises), (&mut dues, &mut kept), &mut round, flow);
                let mut layout = self.read(set);
                layout.width = layout.lines.iter().map(|line| line.left + line.width).fold(0.0, f32::max);
                return (room, layout);
            }
            let (set, pieces, adjustments) = shaped.measured(self);
            self.arrange(set);
            let pieces = Pieces::new(pieces, self, adjustments, set.is_rtl());
            let room = self.fill(set, Some(pieces), (&besides, &raises), (&mut dues, &mut kept), &mut round, flow);
            let mut layout = self.read_adjusted(set, adjustments, &dues);
            // What hangs past the right of a line is past the edge it ends at.
            let past = |due: &Due| if layout.right_to_left { due.hung.0 } else { due.hung.1 };
            layout.width = layout.lines.iter().zip(&dues).map(|(line, due)| line.left + line.width - past(due)).fold(0.0, f32::max);
            (room, layout)
        });
        for (line, kept) in layout.lines.iter_mut().zip(kept) {
            line.kept = kept;
        }
        layout.initials = round.stood;
        layout.height = layout.depth();
        if !room {
            let set_to = layout.lines.iter().map(|line| line.text.end).max().unwrap_or(0);
            if set_to < self.text.len() {
                layout.overflow = Some(set_to);
            }
        }
        layout
    }

    /// Breaks `set` into the stretches `flow` opens and says whether the
    /// flow had room for all of it. What a line holds is Parley's to say, or
    /// that of the `pieces`, where lines are given what Parley does not count,
    /// and `dues` then takes what is due to each. `kept` takes the room each
    /// is given before it and after it for what stands `besides` it or is raised
    /// in it, and the lines go `round` the initials of its paragraphs.
    fn fill(
        &self,
        set: &mut parley::Layout<Ink>,
        mut pieces: Option<Pieces<'_>>,
        (besides, raises): (&[Beside], &Raises),
        (dues, kept): (&mut Vec<Due>, &mut Vec<(f32, f32)>),
        round: &mut Round<'_>,
        flow: &mut dyn Flow,
    ) -> bool {
        let widest = flow.width();
        let own_height = round.own_height;
        // A line stands in its band below the room kept before it.
        let (before, after) = self.line_margin;
        let mut top = 0.0_f32;
        let mut empty = 0;
        // How far down the page the last band stood from its place in the flow,
        // which changes where the flow goes on somewhere else.
        let mut away: Option<f32> = None;
        let mut breaker = set.break_lines();
        breaker.state_mut().set_layout_max_advance(widest);
        let done = |breaker: &BreakLines<'_, Ink>, pieces: &Option<Pieces<'_>>| {
            pieces.as_ref().map_or_else(|| breaker.is_done(), Pieces::is_done)
        };
        'bands: while !done(&breaker, &pieces) {
            // A band is asked for before the line that will stand in it has
            // been broken, so its height is a guess: that of a line in the
            // text's own style, which none is lower than. A line that comes out
            // taller is broken again in a band of its real height.
            let mut height = own_height;
            let mut retried = 0;
            let own = pieces.as_ref().and_then(Pieces::opens).and_then(|opened| round.starting(opened));
            if own.is_some() {
                top = round.foot().map_or(top, |foot| top.max(foot));
            }
            let before = before + own.map_or(0.0, |own| round.initials[own].over);
            // Where the room starts that an initial takes in this band.
            let mut edge = 0.0;
            // What the lines of a band are opened by is known only once they
            // are broken too, and is the same for all of them, so that they
            // stay on one baseline. So is how much is added for them to be whole
            // steps of a grid.
            let mut open = (self.step_over(own_height) / 2.0, self.step_over(own_height) / 2.0);
            // The most they were opened by over them. A line that is shortened for
            // what stands there stays so, though what is left on it needs less.
            let mut opened_over = 0.0_f32;
            loop {
                // An initial has its place in what is open as far down as it goes.
                let deep = own.and_then(|own| flow.band(top, before + open.0 + height + round.initials[own].down - 0.01));
                let Some(stretches) = flow.band(top, before + open.0 + height + open.1) else {
                    breaker.finish();
                    return false;
                };
                let before_band = (breaker.state().clone(), pieces, dues.len());
                let mut tallest = 0.0_f32;
                let mut needed = (0.0_f32, 0.0_f32);
                let mut lines = 0;
                let mut ended = false;
                let page = flow.page_top(top);
                let line_top = top + before + open.0;
                opened_over = opened_over.max(open.0);
                let page_top = page + before + open.0;
                // Where that is past the end of the flow it stands out of the foot
                // of a frame that is too short for it, at the head of that alone.
                let at_head = away.is_none_or(|away| (page - top - away).abs() > 0.01);
                let deep = deep.unwrap_or_else(|| if own.is_some() && at_head { stretches.clone() } else { Vec::new() });
                for stretch in stretches {
                    if done(&breaker, &pieces) {
                        break;
                    }
                    let whole = Interval { length: stretch.length.min(widest), ..stretch };
                    let mut widens = None;
                    let from_the_right = pieces.as_ref().is_some_and(|pieces| pieces.right_to_left);
                    let stretch = match own.filter(|_| lines == 0) {
                        Some(own) => {
                            let initial = &round.initials[own];
                            let indent = self.text_indent.of(true, initial.paragraph == 0).max(0.0);
                            let Some(found) = held(whole, &deep, (initial.advance + indent).min(widest), from_the_right) else {
                                continue;
                            };
                            edge = found;
                            // No band is wider for the line it starts, which is set
                            // past the edge where that leaves nothing of it.
                            widens = Some(if from_the_right { edge - whole.start } else { whole.start + whole.length - edge });
                            cut(whole, edge, initial.insets[0], from_the_right)
                        }
                        None if own.is_none() => round.cut(whole, (line_top, page_top), opened_over, from_the_right),
                        None => whole,
                    };
                    let length = stretch.length;
                    let widens = widens.unwrap_or(length);
                    let inset = if from_the_right { whole.length - length } else { stretch.start - whole.start };
                    if length <= 0.0 && widens < widest - 0.5 {
                        continue;
                    }
                    let before_line = (breaker.state().clone(), pieces);
                    let state = breaker.state_mut();
                    state.set_line_x(stretch.start);
                    state.set_line_max_advance(length);
                    state.set_line_y(f64::from(page_top));
                    let broken = match &mut pieces {
                        Some(pieces) => self.break_piece_line(&mut breaker, pieces, (stretch.start, length), inset),
                        None => break_line(&mut breaker),
                    };
                    let Some(Broken { text, width: content, height: line_height, last, due }) = broken else {
                        break;
                    };
                    if content > length + 0.5 && widens < widest - 0.5 {
                        breaker.revert_to(before_line.0);
                        pieces = before_line.1;
                        continue;
                    }
                    tallest = tallest.max(line_height);
                    let opened = self.opened_before(besides, &text, line_height);
                    let raised = raises.over(&text, line_height);
                    needed = (needed.0.max(opened.0).max(raised), needed.1.max(opened.1).max(raised));
                    dues.push(due);
                    lines += 1;
                    if last {
                        ended = true;
                        break;
                    }
                }
                if lines == 0 {
                    breaker.revert_to(before_band.0);
                    pieces = before_band.1;
                    dues.truncate(before_band.2);
                    empty += 1;
                    if empty > EMPTY_BANDS {
                        breaker.finish();
                        return false;
                    }
                    away = Some(page - top);
                    // A band with no room is a whole step of a grid as well.
                    top += self.line_margin.0 + height + self.step_over(height);
                    continue 'bands;
                }
                let wanted = needed;
                let step = self.step_over(needed.0 + tallest + needed.1) / 2.0;
                needed = (needed.0 + step, needed.1 + step);
                let off = |needed: f32, open: f32| if self.line_height_step > 0.0 { (needed - open).abs() > 0.01 } else { needed > open + 0.01 };
                if (tallest > height + 0.01 || off(needed.0, open.0) || off(needed.1, open.1)) && retried < 3 {
                    breaker.revert_to(before_band.0);
                    pieces = before_band.1;
                    dues.truncate(before_band.2);
                    height = height.max(tallest);
                    open = if self.line_height_step > 0.0 { needed } else { (open.0.max(needed.0), open.1.max(needed.1)) };
                    retried += 1;
                    continue;
                }
                // Where no band had the lines that asked for it, what is under
                // them makes up the step.
                if self.line_height_step > 0.0 {
                    open.1 = wanted.1 + self.step_over(open.0 + tallest + wanted.1);
                }
                empty = 0;
                away = Some(page - top);
                if let Some(initial) = own {
                    let indent = self.text_indent.of(true, round.initials[initial].paragraph == 0);
                    let from_the_right = pieces.as_ref().is_some_and(|pieces| pieces.right_to_left);
                    let own = &round.initials[initial];
                    let along = own.along(edge, 0.0, indent, from_the_right);
                    round.stood.push(Stood { initial, line: before_band.2, along, zero: 0.0 });
                    // It goes down with the baseline of a line that larger type
                    // is on, by no more than the line is higher for it.
                    let lower = (tallest - own_height).max(0.0);
                    round.beside = Some(Sunk { initial, edge, indent, top: line_top + lower, page: page_top + lower });
                }
                kept.resize(kept.len() + lines, open);
                top += before + open.0 + tallest + open.1 + after;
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

/// The initials of a text and where the lines of a flow have come to beside
/// them.
#[derive(Default)]
struct Round<'a> {
    /// How high a line in the text's own style is.
    own_height: f32,
    initials: &'a [Initial],
    stood: Vec<Stood>,
    beside: Option<Sunk>,
}

/// The initial the lines are beside.
#[derive(Clone, Copy)]
struct Sunk {
    initial: usize,
    /// Where the stretch it stands in starts, and how far in from there it is.
    edge: f32,
    indent: f32,
    /// How far down the flow and the page the top of its first line is, which is
    /// where that of one in the text's own type would be.
    top: f32,
    page: f32,
}

impl Round<'_> {
    /// The initial that paragraph of the text starts with.
    fn starting(&self, paragraph: usize) -> Option<usize> {
        self.initials.iter().position(|initial| initial.paragraph == paragraph)
    }

    /// How far down the flow the lines beside the last initial go.
    fn foot(&self) -> Option<f32> {
        self.beside.map(|sunk| sunk.top + self.initials[sunk.initial].depth())
    }

    /// What an initial leaves of `stretch` to a line whose top is so far down
    /// the flow and the page, and which is `opened` by so much over that.
    fn cut(&self, stretch: Interval, (top, page): (f32, f32), opened: f32, from_the_right: bool) -> Interval {
        let Some(sunk) = self.beside else {
            return stretch;
        };
        let initial = &self.initials[sunk.initial];
        let down = top - sunk.top;
        // It is beside no line of another column.
        let elsewhere = (page - sunk.page - down).abs() > 0.01;
        // What a line under it is opened for may be beside it still, down to the
        // foot of the line it stands on.
        let least = initial.pitch * 0.05;
        let clear = down > initial.depth() - least && down - opened > initial.down + self.own_height - least;
        if elsewhere || clear {
            return stretch;
        }
        let line = (down / initial.pitch).round() as usize;
        let inset = initial.insets.get(line).or(initial.insets.last()).map_or(0.0, |inset| inset + sunk.indent);
        cut(stretch, sunk.edge, inset, from_the_right)
    }
}

/// The edge an initial stands at in the first place of `stretch` that holds one
/// so `long`, of those that are open as far down as it goes.
fn held(stretch: Interval, deep: &[Interval], long: f32, from_the_right: bool) -> Option<f32> {
    let end = stretch.start + stretch.length;
    let places = deep.iter().map(|open| (open.start.max(stretch.start), (open.start + open.length).min(end)));
    let mut places = places.filter(|(start, end)| end - start >= long - 0.01);
    if from_the_right { places.next_back().map(|(_, end)| end) } else { places.next().map(|(start, _)| start) }
}

/// `stretch` without what of it is within `inset` of `edge`.
fn cut(stretch: Interval, edge: f32, inset: f32, from_the_right: bool) -> Interval {
    let end = stretch.start + stretch.length;
    let (start, end) = match from_the_right {
        true if stretch.start < edge && end > edge - inset => (stretch.start, edge - inset),
        false if stretch.start < edge + inset && end > edge => (edge + inset, end),
        _ => (stretch.start, end),
    };
    Interval { start, length: end - start }
}

/// A line broken into a stretch.
struct Broken {
    /// The bytes it holds.
    text: Range<usize>,
    width: f32,
    height: f32,
    /// Whether it ends its paragraph.
    last: bool,
    due: Due,
}

/// Breaks the line that Parley finds room for.
fn break_line(breaker: &mut BreakLines<'_, Ink>) -> Option<Broken> {
    loop {
        match breaker.break_next()? {
            YieldData::LineBreak(line) => {
                return Some(Broken {
                    // Nothing stands beside a line that is broken here.
                    text: 0..0,
                    width: line.metrics.advance - line.metrics.hanging_advance,
                    height: line.metrics.line_height,
                    last: line.reason == BreakReason::Explicit,
                    due: Due::default(),
                });
            }
            // A floated box takes no room on the line: the breaker goes on
            // past it as if it were not there.
            YieldData::FloatedBox(_) => {}
            YieldData::MaxHeightExceeded(_) => return None,
        }
    }
}

impl Paragraph {
    /// Breaks the line that `pieces` find room for in a stretch `length` long,
    /// which starts at `start`, as far in as `inset` for an initial letter.
    fn break_piece_line(
        &self,
        breaker: &mut BreakLines<'_, Ink>,
        pieces: &mut Pieces<'_>,
        (start, length): (f32, f32),
        inset: f32,
    ) -> Option<Broken> {
        let line = pieces.line(length, inset)?;
        let state = breaker.state_mut();
        let top = state.line_y();
        let last_indent = if line.last { self.last_line_indent } else { 0.0 };
        // The line is set between edges as far out as its marks and the white
        // space at its end hang.
        let (before, after) = (line.due.hung.0, line.due.hung.1 + line.due.over);
        state.set_line_x(if pieces.right_to_left { start - after } else { start + last_indent - before });
        state.set_line_max_advance(length + before + after - line.given - last_indent);
        breaker.break_next_with_length(line.characters)?;
        Some(Broken { text: line.text, width: line.width, height: (breaker.state().line_y() - top) as f32, last: line.last, due: line.due })
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use crate::{Align, Block, Exclusions, Fonts, LineHeight, Paragraph, Partial, Span, Style, Wrap};

    /// One face whose letters advance 0.6 em and whose space 0.3 em.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn ten() -> Style {
        Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.0),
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
    fn room_is_kept_before_every_line_and_after_every_line_but_the_last() {
        let set = |line_margin, wrap| {
            let text = Paragraph { width: Some(40.0), wrap, line_margin, ..Paragraph::new("aaa bbb ccc", ten()) };
            let layout = text.layout(&mut fonts());
            let tops: Vec<(f32, f32)> = layout.lines.iter().map(|line| (line.top, line.bottom)).collect();
            (tops, layout.height)
        };
        for wrap in [Wrap::Wrap, Wrap::Pretty] {
            assert_eq!(set((4.0, 0.0), wrap), (vec![(4.0, 14.0), (18.0, 28.0)], 28.0), "{wrap:?}");
            assert_eq!(set((0.0, 4.0), wrap), (vec![(0.0, 10.0), (14.0, 24.0)], 24.0), "{wrap:?}");
        }
    }

    #[test]
    fn the_room_before_a_line_is_kept_clear_of_what_a_flow_cuts_out() {
        // The shape ends within the first line's room, above the line itself.
        let text = Paragraph { line_margin: (8.0, 0.0), ..Paragraph::new("aaa", ten()) };
        let mut flow = Exclusions::new(40.0, None);
        flow.exclude(&Rect::new(0.0, 0.0, 20.0, 6.0).to_path(0.1), 0.0);
        let layout = text.layout_in(&mut fonts(), &mut flow);
        assert_eq!((layout.lines[0].left, layout.lines[0].top), (20.0, 8.0));
    }

    #[test]
    fn a_line_after_a_taller_one_takes_no_more_room_than_it_needs() {
        let large = Partial { size: Some(20.0), ..Partial::default() };
        for line_height in [LineHeight::Multiple(1.0), LineHeight::Normal] {
            let own = Paragraph {
                spans: vec![Span { range: 0..2, style: large.clone() }],
                ..Paragraph::new("aa aa aa aa", Style { line_height, ..ten() })
            };
            // The last line that has room is as low as any after the first.
            let whole = own.layout_in(&mut fonts(), &mut Block { width: 25.0, height: None });
            let [first, second, third, ..] = &whole.lines[..] else { panic!("{:?}", whole.lines) };
            let low = third.bottom - third.top;
            assert!(first.bottom - first.top > low + 5.0);
            assert_eq!(second.bottom - second.top, low);
            let height = Some(second.bottom + low / 2.0);
            let layout = own.layout_in(&mut fonts(), &mut Block { width: 25.0, height });
            assert_eq!((&layout.lines[..], layout.overflow), (&whole.lines[..2], Some(6)), "{line_height:?}");
            // Nor is it narrowed for what is under it.
            let mut flow = Exclusions::new(25.0, None);
            let under = f64::from(second.bottom + 1.0);
            flow.exclude(&Rect::new(0.0, under, 25.0, under + 20.0).to_path(0.1), 0.0);
            assert_eq!(own.layout_in(&mut fonts(), &mut flow).lines[1], whole.lines[1], "{line_height:?}");
        }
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
