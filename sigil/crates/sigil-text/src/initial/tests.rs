use sigil_core::Color;
use sigil_picture::kurbo::{Affine, Rect, Shape};

use super::*;
use crate::testing::{HAN, HAN_THEN_SANS, SANS, fonts, same_faces, with_face};
use crate::{
    Align, Block, Direction, Exclusions, Frames, HangingEnd, HangingPunctuation, OverEdge, ShapedParagraph, TextCase, TextDecorationLine,
    TextIndent, TextTransform, UnderEdge, Wrap,
};

/// Lines ten tall, whose letters are six wide and seven tall on a baseline
/// eight down, with the first character of each paragraph at `starts` an
/// initial.
fn paragraph(text: &str, letter: &str, starts: &[usize]) -> Paragraph {
    let style = Style {
        family: SANS.into(),
        size: 10.0,
        line_height: LineHeight::Multiple(1.0),
        ..Style::default()
    };
    let initial_letter = InitialLetter::parse(letter);
    assert!(initial_letter.is_some());
    let spans = starts.iter().map(|start| Span {
        range: *start..start + text[*start..].chars().next().unwrap().len_utf8(),
        style: Partial { initial_letter, ..Partial::default() },
    });
    Paragraph { spans: spans.collect(), width: Some(80.0), ..Paragraph::new(text, style) }
}

/// Capitals three lines tall are two lines and a capital, so their type is
/// that over the seven tenths of it they are.
const THREE: f32 = 27.0 / 0.7;

fn near(one: f32, other: f32) -> bool {
    (one - other).abs() < 0.01
}

fn assert_near(found: &[f32], expected: &[f32]) {
    let close = found.len() == expected.len() && found.iter().zip(expected).all(|(one, other)| near(*one, *other));
    assert!(close, "{found:?} is not {expected:?}");
}

/// The ink of the glyphs of the byte `at`.
fn ink(layout: &Layout, at: usize) -> Rect {
    let glyphs = layout.glyphs().into_iter().filter(|glyph| glyph.text == at);
    let boxes = glyphs.map(|glyph| {
        let outline = layout.glyph_outline(glyph.run, glyph.index, &[]).unwrap();
        outline.bounding_box() + sigil_picture::kurbo::Vec2::new(glyph.x.into(), glyph.y.into())
    });
    boxes.reduce(|one, other| one.union(other)).unwrap()
}

fn lefts(layout: &Layout) -> Vec<f32> {
    layout.lines.iter().map(|line| line.left).collect()
}

fn baselines(layout: &Layout) -> Vec<f32> {
    layout.lines.iter().map(|line| line.baseline).collect()
}

const WORDS: &str = "Haa bbb ccc ddd eee fff ggg hhh iii jjj kkk";

#[test]
fn an_initial_is_as_tall_as_its_lines_and_those_beside_it_are_shorter() {
    let layout = paragraph(WORDS, "3", &[0]).layout(&mut fonts());
    let letter = ink(&layout, 0);
    // From the top of the first line's capitals to the third's baseline.
    assert!(near(letter.y0 as f32, 1.0) && near(letter.y1 as f32, 28.0), "{letter:?}");
    assert!(near(layout.runs[0].glyphs.size, THREE), "{}", layout.runs[0].glyphs.size);
    assert_near(&baselines(&layout)[..4], &[8.0, 18.0, 28.0, 38.0]);
    let room = THREE * 0.6;
    assert_near(&lefts(&layout), &[room, room, room, 0.0, 0.0]);
    // Every line holds what it has room for: fifty-seven, and then eighty.
    let texts: Vec<&str> = layout.lines.iter().map(|line| &WORDS[line.text.clone()]).collect();
    assert_eq!(texts, ["Haa bbb ccc ", "ddd eee ", "fff ggg ", "hhh iii jjj ", "kkk"]);
}

#[test]
fn an_initial_stands_as_far_down_as_it_sinks() {
    let set = |letter| paragraph(WORDS, letter, &[0]).layout(&mut fonts());
    // Raised, it has the first line two lower, and shortens that alone.
    let raised = set("3 raise");
    let letter = ink(&raised, 0);
    assert!(near(letter.y0 as f32, 1.0) && near(letter.y1 as f32, 28.0), "{letter:?}");
    assert_near(&baselines(&raised)[..2], &[28.0, 38.0]);
    assert_near(&lefts(&raised)[..2], &[THREE * 0.6, 0.0]);
    let sunken = set("3 2");
    assert!(near(ink(&sunken, 0).y1 as f32, 28.0));
    assert_near(&baselines(&sunken)[..2], &[18.0, 28.0]);
    assert_near(&lefts(&sunken)[..3], &[THREE * 0.6, THREE * 0.6, 0.0]);
    // Lower than it is tall, it leaves the first line over it.
    let low = set("2 3");
    assert!(near(ink(&low, 0).y0 as f32, 11.0) && near(ink(&low, 0).y1 as f32, 28.0));
    // Two lines and a half are as tall as that, and sink to the second.
    let half = set("2.5");
    assert!(near(ink(&half, 0).height() as f32, 22.0) && near(ink(&half, 0).y0 as f32, 1.0));
    let drop = set("3");
    assert_eq!(same_faces(set("3 drop"), &drop), drop);
    assert_eq!(set("1").lines[0].left, 6.0);
}

#[test]
fn no_way_of_wrapping_sets_a_line_over_an_initial() {
    let marks = HangingPunctuation { end: HangingEnd::Force, ..HangingPunctuation::default() };
    for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
        for hanging_punctuation in [HangingPunctuation::default(), marks] {
            for align in [Align::Start, Align::Center, Align::End, Align::Justify] {
                for width in [40.0, 61.0, 80.0, 120.0] {
                    let own = Paragraph { wrap, hanging_punctuation, align, width: Some(width), ..paragraph(WORDS, "3", &[0]) };
                    let layout = own.layout(&mut fonts());
                    let room = THREE * 0.6;
                    assert_eq!(ink(&layout, 0).x0 as f32, ink(&paragraph(WORDS, "3", &[0]).layout(&mut fonts()), 0).x0 as f32);
                    for (index, line) in layout.lines.iter().enumerate() {
                        let edge = if index < 3 { room } else { 0.0 };
                        assert!(line.left >= edge - 0.01, "{wrap:?} {align:?} {width}: {line:?}");
                        assert!(line.left + line.width <= width.max(edge + 18.0) + 0.01, "{wrap:?} {align:?} {width}: {line:?}");
                    }
                }
            }
        }
    }
    // A text no line of which is broken is as wide as the two together.
    let whole = Paragraph { width: None, ..paragraph("Haa bb", "3", &[0]) }.layout(&mut fonts());
    assert!(near(whole.width, THREE * 0.6 + 27.0), "{}", whole.width);
    let spaced = Paragraph { width: None, paragraph_spacing: 5.0, ..paragraph("Haa bb", "3", &[0]) }.layout(&mut fonts());
    assert!(near(spaced.width, whole.width), "{}", spaced.width);
}

#[test]
fn the_least_ragged_breaks_are_chosen_by_the_room_each_line_has() {
    let own = |text: &str, wrap| Paragraph { wrap, width: Some(60.0), ..paragraph(text, "2", &[0]) };
    // Beside an initial just over fourteen wide each line holds two words of
    // three letters, and after it three with nothing left.
    let layout = own("Haaa bbb ccc ddd eee fff ggg", Wrap::Pretty).layout(&mut fonts());
    let starts: Vec<usize> = layout.lines.iter().map(|line| line.text.start).collect();
    assert_eq!(starts, [0, 9, 17]);
    // As narrow as leaves three lines, with the first two shorter still.
    let balanced = own("Haaa bbb ccc ddd eee fff ggg", Wrap::Balance).layout(&mut fonts());
    assert_eq!(balanced.lines.len(), 3);
}

#[test]
fn the_text_after_a_short_paragraph_goes_on_beside_its_initial() {
    // The paragraph of one line leaves two for the next.
    let layout = paragraph("Haa\nbbb ccc ddd eee fff ggg", "3", &[0]).layout(&mut fonts());
    let room = THREE * 0.6;
    assert_near(&lefts(&layout), &[room, room, room, 0.0]);
    // One with an initial of its own starts below the foot of that.
    let text = "Haa\nHbb\nccc ddd";
    let own = paragraph(text, "3", &[0, 4]);
    let layout = own.layout(&mut fonts());
    assert_near(&baselines(&layout), &[8.0, 38.0, 48.0]);
    assert!(near(ink(&layout, 4).y0 as f32, 31.0), "{:?}", ink(&layout, 4));
    let texts: Vec<&str> = layout.lines.iter().map(|line| &text[line.text.clone()]).collect();
    assert_eq!(texts, ["Haa\n", "Hbb\n", "ccc ddd"]);
    // Both alike in a flow, and with room between the paragraphs.
    let mut block = Block { width: 80.0, height: None };
    let flowed = own.layout_in(&mut fonts(), &mut block);
    assert_near(&baselines(&flowed), &baselines(&layout));
    assert_near(&lefts(&flowed), &lefts(&layout));
    let spaced = Paragraph { paragraph_spacing: 15.0, ..paragraph("Haa\nbbb ccc ddd eee fff", "3", &[0]) }.layout(&mut fonts());
    assert_near(&lefts(&spaced), &[room, room, 0.0]);
}

#[test]
fn a_text_that_ends_beside_its_initial_is_as_tall_as_that() {
    for text in ["Haa", "H"] {
        let own = paragraph(text, "3", &[0]);
        let layout = own.layout(&mut fonts());
        assert_eq!((layout.lines.len(), layout.height), (1, 30.0), "{text}");
        assert!(near(ink(&layout, 0).y1 as f32, 28.0), "{text}");
        assert_eq!(layout.lines[0].text, 0..text.len());
        // Cut back to its letters it is the initial that is left.
        let edge = TextBoxEdge { over: OverEdge::Cap, under: UnderEdge::Alphabetic };
        let cut = Paragraph { text_box_trim: TextBoxTrim::TrimBoth, text_box_edge: edge, ..own }.layout(&mut fonts());
        assert!(near(cut.height, 27.0), "{}", cut.height);
        assert!(near(ink(&cut, 0).y0 as f32, 0.0) && near(ink(&cut, 0).y1 as f32, 27.0));
    }
}

#[test]
fn a_flow_goes_round_an_initial_and_a_shape() {
    let own = paragraph(WORDS, "3", &[0]);
    let mut block = Block { width: 80.0, height: None };
    let (plain, flowed) = (own.layout(&mut fonts()), own.layout_in(&mut fonts(), &mut block));
    assert_near(&lefts(&flowed), &lefts(&plain));
    assert_eq!(flowed.glyphs().len(), plain.glyphs().len());
    // It stands where the first stretch that holds a line starts, and the
    // stretch on the other side of a shape is as long as it was.
    let mut flow = Exclusions::new(120.0, None);
    flow.exclude(&Rect::new(0.0, 0.0, 10.0, 30.0).to_path(0.1), 0.0);
    flow.exclude(&Rect::new(60.0, 0.0, 80.0, 20.0).to_path(0.1), 0.0);
    let layout = own.layout_in(&mut fonts(), &mut flow);
    let room = 10.0 + THREE * 0.6;
    assert_near(&lefts(&layout), &[room, 80.0, room, 80.0, room, 0.0][..layout.lines.len()]);
    assert!(near(layout.glyphs()[0].x, 10.0));
}

#[test]
fn what_a_line_of_a_flow_is_opened_for_stands_clear_of_an_initial() {
    let ruby = |at: usize| crate::Ruby { range: at..at + 3, text: "nnn".into(), style: Partial::default() };
    let mut marked = paragraph(WORDS, "3", &[0]);
    marked.style.text_emphasis_style = TextEmphasisStyle::parse("dot").unwrap();
    let read = Paragraph { ruby: vec![ruby(4), ruby(8), ruby(12)], ..paragraph(WORDS, "3", &[0]) };
    for own in [marked, read] {
        for writing_mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl, WritingMode::VerticalLr] {
            for (line_margin, line_height_step) in [((0.0, 0.0), 0.0), ((2.0, 3.0), 0.0), ((0.0, 0.0), 8.0)] {
                let own = Paragraph { writing_mode, line_margin, line_height_step, ..own.clone() };
                let layout = own.layout_in(&mut fonts(), &mut Block { width: 50.0, height: None });
                let letter = ink(&layout, 0);
                assert!(layout.annotations.len() > 2);
                for annotation in &layout.annotations {
                    let met = letter.intersect(annotation.rect);
                    assert!(met.width() <= 0.01 || met.height() <= 0.01, "{letter:?} meets {:?}: {own:?}", annotation.rect);
                }
                let last = layout.lines.last().unwrap();
                assert!(near(if layout.vertical { last.top } else { last.left }, 0.0), "{writing_mode:?}");
            }
        }
    }
}

#[test]
fn an_initial_stands_clear_of_what_a_flow_cuts_out_beside_its_lower_lines() {
    let shapes = [
        Rect::new(0.0, 12.0, 15.0, 60.0),
        Rect::new(12.0, 12.0, 40.0, 60.0),
        // Nothing is left beside it that would hold the initial.
        Rect::new(15.0, 12.0, 90.0, 60.0),
        Rect::new(60.0, 25.0, 100.0, 60.0),
    ];
    for shape in shapes {
        for (writing_mode, direction) in [
            (WritingMode::HorizontalTb, Direction::Ltr),
            (WritingMode::HorizontalTb, Direction::Rtl),
            (WritingMode::VerticalLr, Direction::Ltr),
            (WritingMode::VerticalRl, Direction::Ltr),
        ] {
            let own = Paragraph { writing_mode, direction: Some(direction), ..paragraph(WORDS, "3", &[0]) };
            let (mut flow, shape) = match writing_mode {
                WritingMode::HorizontalTb => (Exclusions::new(100.0, None), shape),
                WritingMode::VerticalLr => (Exclusions::on_page(writing_mode, 200.0, 100.0), Rect::new(shape.y0, shape.x0, shape.y1, shape.x1)),
                WritingMode::VerticalRl => {
                    (Exclusions::on_page(writing_mode, 200.0, 100.0), Rect::new(200.0 - shape.y1, shape.x0, 200.0 - shape.y0, shape.x1))
                }
            };
            flow.exclude(&shape.to_path(0.1), 0.0);
            let layout = own.layout_in(&mut fonts(), &mut flow);
            assert_eq!(layout.overflow, None);
            let letter = ink(&layout, 0);
            for at in 1..WORDS.len() {
                if WORDS.as_bytes()[at] != b' ' {
                    let other = ink(&layout, at);
                    assert!(letter.intersect(other).area() <= 0.01, "{letter:?} meets {other:?}");
                    assert!(shape.intersect(other).area() <= 0.01, "{shape:?} meets {other:?}");
                }
            }
            assert!(shape.intersect(letter).area() <= 0.01, "{shape:?} meets {letter:?}: {writing_mode:?} {direction:?}");
        }
    }
}

#[test]
fn an_initial_on_a_line_of_larger_type_has_the_lines_as_far_down_as_it_goes_beside_it() {
    let mut own = paragraph(WORDS, "3", &[0]);
    own.spans.push(Span { range: 4..5, style: Partial { size: Some(24.0), ..Partial::default() } });
    let layout = own.layout_in(&mut fonts(), &mut Block { width: 70.0, height: None });
    let letter = ink(&layout, 0);
    assert!(letter.y1 > 38.0);
    for line in layout.lines.iter().filter(|line| line.top < letter.y1 as f32) {
        assert!(f64::from(line.left) > letter.x1, "{line:?} meets {letter:?}");
    }
    assert_eq!(layout.lines.last().unwrap().left, 0.0);
}

#[test]
fn a_word_with_no_room_beside_an_initial_is_set_all_the_same() {
    let own = paragraph("Haaaaaaaaaaaa bb", "3", &[0]);
    let mut block = Block { width: 80.0, height: None };
    let layout = own.layout_in(&mut fonts(), &mut block);
    assert_eq!((layout.overflow, layout.lines.len()), (None, 2));
}

#[test]
fn an_initial_as_wide_as_its_flow_leaves_none_of_the_text_unset() {
    for (text, starts, at) in [("A aa aa aa", [0], 0), ("Aaa aa", [0], 0), ("aa aa\nA aa aa aa", [6], 6)] {
        for direction in [Direction::Ltr, Direction::Rtl] {
            // Its room is a little over twenty-three.
            for width in [10.0, 22.0, 23.0, 24.0] {
                let own = Paragraph { direction: Some(direction), width: Some(width), ..paragraph(text, "3", &starts) };
                let layout = own.layout_in(&mut fonts(), &mut Block { width, height: None });
                assert_eq!(layout.overflow, None, "{text:?} {width}");
                let count = text.bytes().filter(|byte| !byte.is_ascii_whitespace()).count();
                assert_eq!(layout.glyphs().iter().filter(|glyph| text.as_bytes()[glyph.text] > b' ').count(), count);
                // What is on its line stands past the edge, where it does in
                // text set to that width, and the rest below it.
                let plain = own.layout(&mut fonts());
                let first = layout.lines.iter().position(|line| line.text.start == at).unwrap();
                let (line, below) = (&layout.lines[first], &layout.lines[first + 1]);
                assert_eq!((line.left, line.width, &line.text), (plain.lines[first].left, plain.lines[first].width, &plain.lines[first].text));
                assert_eq!(ink(&layout, at), ink(&plain, at));
                assert!(near(below.top, line.top + 30.0), "{line:?} {below:?}");
                assert!(near(if direction == Direction::Ltr { below.left } else { below.left + below.width - width }, 0.0), "{below:?} {width}");
            }
        }
    }
}

#[test]
fn an_initial_with_no_room_for_all_of_it_goes_to_the_next_frame() {
    let text = "aaa bbb ccc ddd eee fff\nXaa bbb ccc ddd eee fff";
    let own = Paragraph { width: None, ..paragraph(text, "3", &[24]) };
    // Two lines of the first paragraph leave two in a frame, and one in it.
    let places = |layout: &Layout| layout.lines.iter().map(|line| (line.left, line.top)).collect::<Vec<_>>();
    let layout = own.layout_in(&mut fonts(), &mut Frames::columns(crate::WritingMode::HorizontalTb, 2, 130.0, 40.0, 10.0));
    let room = 70.0 + THREE * 0.6;
    assert_eq!((layout.overflow, layout.lines[2].text.start), (None, 24));
    assert!(ink(&layout, 24).x0 > 70.0 && ink(&layout, 24).y1 <= 40.0);
    for (found, expected) in places(&layout).into_iter().zip([(0.0, 0.0), (0.0, 10.0), (room, 0.0), (room, 10.0), (room, 20.0), (70.0, 30.0)]) {
        assert!(near(found.0, expected.0) && near(found.1, expected.1), "{found:?} is not {expected:?}");
    }
    // With no frame after it, it is left unset.
    let mut block = Block { width: 60.0, height: Some(40.0) };
    let layout = own.layout_in(&mut fonts(), &mut block);
    assert_eq!((layout.lines.len(), layout.height, layout.overflow), (2, 20.0, Some(24)));
    // One that no frame has room for stands at the head of the next.
    let mut frames = Frames::new();
    frames.push(Exclusions::new(60.0, Some(40.0)), 0.0, 0.0);
    frames.push(Exclusions::new(60.0, Some(20.0)), 100.0, 0.0);
    frames.push(Exclusions::new(60.0, Some(20.0)), 200.0, 0.0);
    for _ in 0..2 {
        let layout = own.layout_in(&mut fonts(), &mut frames);
        assert_eq!(layout.overflow, None);
        assert_near(&layout.lines[2..].iter().map(|line| line.top).collect::<Vec<_>>(), &[0.0, 10.0, 0.0]);
        assert_near(&lefts(&layout)[2..], &[100.0 + THREE * 0.6, 100.0 + THREE * 0.6, 200.0]);
    }
    let layout = paragraph(WORDS, "3", &[0]).layout_in(&mut fonts(), &mut Block { width: 60.0, height: Some(20.0) });
    assert_eq!((layout.lines.len(), layout.lines[0].top), (2, 0.0));
}

#[test]
fn an_ellipsis_beside_an_initial_stands_within_the_flow() {
    let own = Paragraph { ellipsis: Some("...".into()), width: Some(50.0), ..paragraph("Xaaaaaaaaaaa bbb ccc", "3", &[0]) };
    for direction in [Direction::Ltr, Direction::Rtl] {
        for writing_mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl] {
            let own = Paragraph { direction: Some(direction), writing_mode, ..own.clone() };
            let plain = Paragraph { max_lines: Some(1), ..own.clone() }.layout(&mut fonts());
            let flowed = own.layout_in(&mut fonts(), &mut Block { width: 50.0, height: Some(10.0) });
            assert_eq!((flowed.lines.len(), flowed.overflow), (1, plain.overflow));
            for layout in [plain, flowed] {
                let line = &layout.lines[0];
                let (start, end) = if layout.vertical { (line.top, line.bottom) } else { (line.left, line.left + line.width) };
                assert!(start >= -0.01 && end <= 50.01, "{line:?}");
            }
        }
    }
}

#[test]
fn a_han_character_is_as_tall_as_its_square() {
    let mut own = paragraph("中中中中中中中中中中中中中中中中中", "3", &[0]);
    own.style.family = HAN.into();
    let layout = own.layout(&mut fonts());
    // Two lines and the square of the first.
    assert!(near(layout.runs[0].glyphs.size, 30.0));
    assert_near(&lefts(&layout)[..4], &[30.0, 30.0, 30.0, 0.0]);
    // The face has eight tenths of the square over the baseline.
    assert!(near(layout.glyphs()[0].y, 24.0), "{}", layout.glyphs()[0].y);
}

#[test]
fn an_initial_hangs_from_the_head_of_a_column_and_sinks_across() {
    let text = "中中中中中中中中中中中中中中中中中中中中";
    for (writing_mode, from_the_right) in [(WritingMode::VerticalRl, true), (WritingMode::VerticalLr, false)] {
        let mut own = paragraph(text, "3", &[0]);
        own.style.family = HAN_THEN_SANS.into();
        own.writing_mode = writing_mode;
        let layout = own.layout(&mut fonts());
        let tops: Vec<f32> = layout.lines.iter().map(|line| line.top).collect();
        assert_near(&tops, &[30.0, 30.0, 30.0, 0.0]);
        // It is thirty wide over three columns of ten, and its ink is from
        // six hundredths in.
        let letter = ink(&layout, 0);
        let from = if from_the_right { layout.width - 30.0 } else { 0.0 };
        assert!(near(letter.x0 as f32, from + 30.0 * 0.06), "{writing_mode:?} {letter:?}");
        // One column alone leaves it room for all three.
        let short = Paragraph { text: "中中".into(), ..own.clone() }.layout(&mut fonts());
        assert_eq!((short.lines.len(), short.width), (1, 30.0));
        assert!(near(ink(&short, 0).x0 as f32, 1.8), "{:?}", ink(&short, 0));
        assert_eq!(short.lines[0].left, if from_the_right { 20.0 } else { 0.0 });
        // A letter on its side is as tall as its capitals, in the middle of
        // those columns.
        let mut latin = Paragraph { text: format!("H{text}"), ..own };
        latin.spans[0].range = 0..1;
        let layout = latin.layout(&mut fonts());
        let letter = ink(&layout, 0);
        let middle = if from_the_right { layout.width - 15.0 } else { 15.0 };
        assert!(near(letter.width() as f32, 27.0) && near(letter.center().x as f32, middle), "{writing_mode:?} {letter:?}");
    }
}

#[test]
fn what_a_line_is_opened_for_and_what_stands_across_a_column_go_beside_an_initial() {
    // The first line is opened for a ruby, and the initial goes down with it.
    let mut own = paragraph(WORDS, "3", &[0]);
    own.ruby = vec![crate::Ruby { range: 4..7, text: "n".into(), style: Partial::default() }];
    let layout = own.layout(&mut fonts());
    assert!(layout.lines[0].baseline > 8.5, "{:?}", layout.lines[0]);
    assert!(near(ink(&layout, 0).y1 as f32, layout.lines[0].baseline + 20.0));
    assert_eq!(layout.annotations[0].text, 4..7);
    // Two figures in the room of one character make the text another one.
    let mut column = paragraph("中中12中中中中中中中中中中中中中中中中", "3", &[0]);
    column.style.family = HAN_THEN_SANS.into();
    column.style.text_combine_upright = crate::TextCombineUpright::Digits(2);
    column.writing_mode = WritingMode::VerticalRl;
    let layout = column.layout(&mut fonts());
    let tops: Vec<f32> = layout.lines.iter().map(|line| line.top).collect();
    assert_near(&tops, &[30.0, 30.0, 30.0, 0.0]);
    assert!(near(ink(&layout, 0).x0 as f32, layout.width - 30.0 + 1.8));
}

#[test]
fn a_ruby_whose_base_holds_an_initial_is_not_set() {
    let mut plain = paragraph("中中あああああああああああああああ", "2", &[0]);
    plain.style.family = HAN.into();
    plain.style.line_height = LineHeight::Multiple(1.0);
    let expected = plain.layout(&mut fonts());
    let ruby = |range| crate::Ruby { range, text: "あああ".into(), style: Partial::default() };
    for base in [0..6, 0..3, 0..9] {
        let own = Paragraph { ruby: vec![ruby(base.clone())], ..plain.clone() };
        let layout = own.layout(&mut fonts());
        assert_eq!((&layout.annotations, &layout.lines), (&Vec::new(), &expected.lines), "{base:?}");
    }
    // One beside it is.
    let own = Paragraph { ruby: vec![ruby(0..6), ruby(3..6)], ..plain };
    let layout = own.layout(&mut fonts());
    assert_eq!((layout.annotations.len(), &layout.annotations[0].text), (1, &(3..6)));
}

#[test]
fn the_stops_of_the_lines_beside_an_initial_are_those_of_the_lines_under_it() {
    let text = "Xx\tb\nx\tb\nx\tb";
    let bs: Vec<usize> = text.match_indices('b').map(|(at, _)| at).collect();
    let by_stops = |own: Paragraph| Paragraph { tab_stops: vec![crate::TabStop { position: 60.0, ..Default::default() }], ..own };
    let by_size = |mut own: Paragraph| {
        own.style.tab_size = crate::TabSize::Length(60.0);
        own
    };
    let own = Paragraph { width: Some(100.0), ..paragraph(text, "2", &[0]) };
    for own in [by_stops(own.clone()), by_size(own)] {
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            let own = Paragraph { wrap, ..own.clone() };
            let natural = Paragraph { width: None, ..own.clone() }.layout(&mut fonts());
            assert!(near(natural.width, 66.0), "{}", natural.width);
            let flowed = own.layout_in(&mut fonts(), &mut Block { width: 100.0, height: None });
            for layout in [own.layout(&mut fonts()), natural, flowed] {
                let starts = layout.glyphs().into_iter().filter(|glyph| bs.contains(&glyph.text)).map(|glyph| glyph.x);
                assert_near(&starts.collect::<Vec<_>>(), &[60.0, 60.0, 60.0]);
            }
            // From the right they are as far from the right edge.
            let turned = Paragraph { direction: Some(Direction::Rtl), ..own }.layout(&mut fonts());
            let ends = turned.glyphs().into_iter().filter(|glyph| bs.contains(&glyph.text)).map(|glyph| glyph.x + 6.0);
            assert_near(&ends.collect::<Vec<_>>(), &[40.0, 40.0, 40.0]);
        }
    }
}

#[test]
fn an_initial_is_on_the_side_its_text_starts_at_and_past_its_indent() {
    let plain = paragraph(WORDS, "3", &[0]);
    let layout = Paragraph { direction: Some(Direction::Rtl), ..plain.clone() }.layout(&mut fonts());
    let room = THREE * 0.6;
    assert!(near(layout.glyphs()[0].x, 80.0 - room));
    let rights: Vec<f32> = layout.lines.iter().map(|line| line.left + line.width).collect();
    assert_near(&rights[..4], &[80.0 - room, 80.0 - room, 80.0 - room, 80.0]);
    // The lines after the first are off the initial and have no indent.
    let text_indent = TextIndent { length: 5.0, ..TextIndent::default() };
    let layout = Paragraph { text_indent, ..plain.clone() }.layout(&mut fonts());
    assert!(near(layout.glyphs()[0].x, 5.0));
    assert_near(&lefts(&layout)[..4], &[5.0 + room, 5.0 + room, 5.0 + room, 0.0]);
    let mut block = Block { width: 80.0, height: None };
    assert_near(&lefts(&Paragraph { text_indent, ..plain }.layout_in(&mut fonts(), &mut block)), &lefts(&layout));
    // The letters of the initial say which way the text reads.
    let mixed = Paragraph { direction: None, ..paragraph("H \u{5d0}\u{5d1}", "2", &[0]) }.layout(&mut fonts());
    assert_eq!(mixed.glyphs()[0].x, 0.0);
}

#[test]
fn the_lines_beside_an_initial_go_by_its_ink_where_they_are_to() {
    // The A of the face is a triangle on a foot from 0.04 to 0.56 em, whose
    // top is seven tenths of an em up in the middle of that.
    let set = |initial_letter_wrap| {
        let mut own = paragraph("Ann nnn nnn nnn nnn nnn nnn", "3", &[0]);
        own.style.family = format!("'Sigil Instrument Optical', '{SANS}'");
        own.style.initial_letter_wrap = initial_letter_wrap;
        own.layout(&mut with_face("Optical.ttf"))
    };
    let room = THREE * 0.6;
    // The first line goes down to twenty over the foot, and the second to ten.
    let tucked = |height: f32| room - 0.26 * height / 0.7;
    assert_near(&lefts(&set(InitialLetterWrap::None))[..3], &[room, room, room]);
    assert_near(&lefts(&set(InitialLetterWrap::First))[..3], &[tucked(20.0), room, room]);
    assert_near(&lefts(&set(InitialLetterWrap::All))[..3], &[tucked(20.0), tucked(10.0), room]);
}

#[test]
fn a_layout_says_all_of_the_text_with_its_initials_in_it() {
    let text = "Haa bb\nH cc dd ee ff gg hh";
    let own = paragraph(text, "2", &[0, 7]);
    let plain = Paragraph { spans: Vec::new(), ..own.clone() }.layout(&mut fonts());
    let units = |layout: &Layout| {
        let mut units: Vec<(usize, usize, usize)> =
            layout.glyphs().iter().map(|glyph| (glyph.text, glyph.cluster, glyph.word)).collect();
        units.sort_unstable();
        units
    };
    let layout = own.layout(&mut fonts());
    assert_eq!((units(&layout), layout.words()), (units(&plain), plain.words()));
    assert!(layout.lines.windows(2).all(|lines| lines[0].text.end == lines[1].text.start));
    // And of one that is cut short.
    let cut = |own: &Paragraph| Paragraph { max_lines: Some(2), ellipsis: Some("-".into()), ..own.clone() }.layout(&mut fonts());
    let layout = cut(&own);
    let end = layout.overflow.unwrap();
    assert_eq!(layout.lines[1].text, 7..end);
    let mut expected: Vec<_> = units(&plain).into_iter().filter(|(byte, ..)| *byte < end).collect();
    let after = (end, expected.last().unwrap().1 + 1);
    let found = units(&layout);
    assert_eq!((found.last().unwrap().0, found.last().unwrap().1), after);
    expected.truncate(found.len() - 1);
    assert_eq!(found[..found.len() - 1], expected);
    assert!(layout.lines.iter().all(|line| line.left + line.width <= 80.0));
    // One whose lines are all left out is left out with them.
    let one = Paragraph { max_lines: Some(1), ..own }.layout(&mut fonts());
    assert_eq!((one.overflow, one.lines[0].text.clone(), one.glyphs().last().unwrap().line), (Some(7), 0..7, 0));
}

#[test]
fn an_initial_looks_as_its_spans_say_and_is_no_part_of_the_line() {
    let blue = Color::rgb(0.0, 0.0, 1.0);
    let mut own = paragraph(WORDS, "3", &[0]);
    own.spans.insert(0, Span { range: 0..1, style: Partial { size: Some(40.0), color: Some(blue), ..Partial::default() } });
    own.style.text_decoration_line = TextDecorationLine::UNDERLINE;
    let layout = own.layout(&mut fonts());
    assert_eq!(layout.runs[0].colored_by, Some(0));
    assert!(near(layout.runs[0].glyphs.size, THREE));
    // The line under it is by its own baseline, as thick as the others are and
    // as far down.
    let lines: Vec<(f64, f64, f64)> = layout.decorations.iter().map(|line| (line.rect.x0, line.rect.y0, line.rect.height())).collect();
    let third = lines.iter().find(|line| line.0 > 0.0 && line.1 > 28.0).unwrap();
    let under = lines.last().unwrap();
    assert!(under.0 == 0.0 && (under.1 - third.1).abs() < 0.01 && (under.2 - third.2).abs() < 0.01, "{lines:?}");
    // What is written in small letters is set in capitals before it is one.
    let mut small = paragraph("haa bbb", "3", &[0]);
    small.style.text_transform = TextTransform { case: TextCase::Uppercase, ..TextTransform::NONE };
    let mut fonts = fonts();
    assert_eq!(small.layout(&mut fonts).runs, paragraph("HAA BBB", "3", &[0]).layout(&mut fonts).runs);
}

#[test]
fn the_ground_of_an_initial_is_the_box_of_its_letter_and_is_behind_no_line_under_it() {
    let ground = |mut own: Paragraph| {
        own.spans[0].style.background = Some(Color::rgb(1.0, 0.8, 0.2));
        let layout = own.layout(&mut fonts());
        let [ground] = &layout.decorations[..] else { panic!("{:?}", layout.decorations) };
        assert_eq!(ground.bars, [ground.rect]);
        (ground.rect, layout)
    };
    let close = |found: Rect, expected: [f64; 4]| {
        let found = [found.x0, found.y0, found.x1, found.y1];
        assert!(found.iter().zip(expected).all(|(one, other)| (one - other).abs() < 0.01), "{found:?} is not {expected:?}");
    };
    // From the top of its capitals to its baseline, which is that of the third
    // line, and as wide as it has those beside it start.
    let (found, layout) = ground(paragraph(&format!("H{}", " aa bb".repeat(12)), "3", &[0]));
    let letter = ink(&layout, 0);
    close(found, [0.0, letter.y0, layout.lines[0].left.into(), letter.y1]);
    assert!(near(found.y1 as f32, layout.lines[2].baseline) && found.y1 < layout.lines[3].top.into());
    // The square of a character that has one, across and in columns.
    let text = "中".repeat(20);
    let mut across = paragraph(&text, "3", &[0]);
    across.style.family = HAN.into();
    close(ground(across).0, [0.0, 0.0, 30.0, 30.0]);
    for (writing_mode, from_the_right) in [(WritingMode::VerticalRl, true), (WritingMode::VerticalLr, false)] {
        let mut own = paragraph(&text, "3", &[0]);
        own.style.family = HAN_THEN_SANS.into();
        own.writing_mode = writing_mode;
        let (found, layout) = ground(own.clone());
        let from = if from_the_right { f64::from(layout.width) - 30.0 } else { 0.0 };
        close(found, [from, 0.0, from + 30.0, 30.0]);
        // A letter on its side in one goes by its capitals there too.
        let (found, layout) = ground(Paragraph { text: format!("H{text}"), spans: vec![Span { range: 0..1, ..own.spans[0].clone() }], ..own });
        let letter = ink(&layout, 0);
        close(found, [letter.x0, 0.0, letter.x1, layout.lines[0].top.into()]);
    }
}

#[test]
fn a_span_that_starts_no_paragraph_or_holds_a_box_states_no_initial() {
    let plain = |own: &Paragraph| Paragraph { spans: Vec::new(), ..own.clone() }.layout(&mut fonts());
    let own = paragraph(WORDS, "3", &[4]);
    assert_eq!(own.layout(&mut fonts()).lines, plain(&own).lines);
    let boxed = Paragraph { inline_boxes: vec![crate::InlineBox::default()], ..paragraph("\u{fffc}aa bbb", "3", &[0]) };
    assert_eq!(boxed.layout(&mut fonts()).lines, plain(&boxed).lines);
    let mut low = paragraph(WORDS, "3", &[0]);
    low.spans[0].style.initial_letter = Some(InitialLetter::new(0.5));
    assert_eq!(low.layout(&mut fonts()).lines, plain(&low).lines);
}

#[test]
fn a_text_held_is_set_beside_its_initials_as_one_that_is_not() {
    let mut fonts = fonts();
    let mut held = ShapedParagraph::new(paragraph(WORDS, "3", &[0]));
    for width in [Some(80.0), Some(50.0), None, Some(80.0)] {
        assert_eq!(held.measure(width, &mut fonts), None);
        let fresh = Paragraph { width, ..paragraph(WORDS, "3", &[0]) }.layout(&mut crate::testing::fonts());
        assert_eq!(same_faces(held.layout(width, &mut fonts), &fresh), fresh);
    }
    // As narrow as leaves a word its room beside it.
    let least = held.least_size(&mut fonts);
    assert!(near(least.0, THREE * 0.6 + 18.0), "{least:?}");
}

#[test]
fn nothing_is_drawn_over_an_initial() {
    let set = |spans: bool| {
        let mut own = paragraph(WORDS, "3", &[0]);
        own.spans[0].style.color = Some(Color::rgb(1.0, 0.0, 0.0));
        own.style.color = Color::rgb(0.0, 0.0, 1.0);
        if !spans {
            own.spans.clear();
        }
        let mut picture = sigil_picture::Picture::new();
        own.layout(&mut fonts()).draw(&mut picture, Affine::scale(4.0));
        sigil_picture::cpu::render(&picture, 320.0, 200.0, &sigil_picture::cpu::Options::default()).unwrap()
    };
    let image = set(true);
    // Every pixel of the initial's room is of it or blank, and it fills its
    // height from the top of the first capitals to the third baseline.
    let (width, mut rows) = ((THREE * 0.6 * 4.0) as u32, Vec::new());
    for y in 0..120 {
        for x in 0..width {
            let [red, _, blue, alpha] = image.pixel(x, y);
            assert_eq!(blue, 0, "{x} {y}");
            if alpha > 127 && red > 127 {
                rows.push(y);
            }
        }
    }
    assert_eq!((rows.first(), rows.last()), (Some(&4), Some(&111)));
}

#[test]
fn an_initial_is_written_as_css_writes_one() {
    let lines = |size, lines| Some(InitialLetter { size, sink: InitialLetterSink::Lines(lines) });
    assert_eq!(InitialLetter::parse("3"), Some(InitialLetter::new(3.0)));
    assert_eq!(InitialLetter::parse("drop 3"), InitialLetter::parse("3 drop"));
    assert_eq!(InitialLetter::parse("raise 2.5"), Some(InitialLetter { size: 2.5, sink: InitialLetterSink::Raise }));
    assert_eq!((InitialLetter::parse("3 2"), InitialLetter::parse("3 1")), (lines(3.0, 2), lines(3.0, 1)));
    for refused in ["", "normal", "0.5", "3 0", "3 1.5", "raise", "3 2 1", "NaN", "inf"] {
        assert_eq!(InitialLetter::parse(refused), None, "{refused}");
    }
}
