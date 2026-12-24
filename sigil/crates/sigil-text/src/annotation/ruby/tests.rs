use std::ops::Range;

use sigil_core::Color;
use sigil_picture::kurbo::{Affine, Rect};
use sigil_picture::{Paint, Picture};

use crate::testing::{HAN_THEN_SANS, fonts, same_faces};
use crate::{
    Align, Block, Direction, Layout, LineHeight, Paragraph, Partial, Ruby, RubyAlign, RubyOverhang, RubyPosition,
    ShapedParagraph, Span, Style, TextBoxTrim, TextCase, TextCombineUpright, TextDecorationLine, TextOrientation,
    TextTransform, VerticalAlign, WhiteSpaceCollapse, Wrap, WritingMode,
};

/// Han characters and kana are twenty wide, letters twelve and a space six, and
/// half of that in an annotation. Both faces reach four fifths of their size
/// above the baseline.
fn style() -> Style {
    Style { family: HAN_THEN_SANS.into(), size: 20.0, line_height: LineHeight::Multiple(1.0), ..Style::default() }
}

fn ruby(range: Range<usize>, text: &str) -> Ruby {
    Ruby { range, text: text.into(), style: Partial::default() }
}

fn paragraph(text: &str, ruby: Vec<Ruby>) -> Paragraph {
    Paragraph { ruby, ..Paragraph::new(text, style()) }
}

fn set(paragraph: &Paragraph) -> Layout {
    paragraph.layout(&mut fonts())
}

fn round(number: f32) -> f32 {
    (number * 100.0).round() / 100.0
}

/// Where the glyphs of the text start along their lines, one after another, and
/// where those of each annotation do.
fn places(layout: &Layout) -> (Vec<f32>, Vec<Vec<f32>>) {
    let along = |runs: &[crate::Run]| -> Vec<f32> {
        let glyphs = runs.iter().flat_map(|run| &run.glyphs.glyphs);
        glyphs.map(|glyph| round(if layout.vertical { glyph.y } else { glyph.x })).collect()
    };
    (along(&layout.runs), layout.annotations.iter().map(|annotation| along(&annotation.runs)).collect())
}

fn texts<'a>(own: &'a Paragraph, layout: &Layout) -> Vec<&'a str> {
    layout.lines.iter().map(|line| &own.text[line.text.clone()]).collect()
}

#[test]
fn an_annotation_stands_in_half_the_size_on_the_square_of_its_base() {
    let layout = set(&paragraph("中中", vec![ruby(0..6, "a")]));
    let [annotation] = &layout.annotations[..] else { panic!("{:?}", layout.annotations) };
    let run = &annotation.runs[0];
    assert_eq!((run.glyphs.size, run.text.as_slice(), annotation.text.clone()), (10.0, &[0][..], 0..6));
    // Six wide in the middle of forty, its foot sixteen above the baseline.
    assert_eq!(places(&layout), (vec![0.0, 20.0], vec![vec![17.0]]));
    let foot = f64::from(layout.lines[0].baseline) - 16.0;
    assert!((f64::from(run.glyphs.glyphs[0].y) - (foot - 2.0)).abs() < 0.01);
    assert_eq!(annotation.rect, Rect::new(17.0, foot - 10.0, 23.0, foot));
    assert_eq!(layout.glyphs().len(), 2);
}

#[test]
fn a_shorter_annotation_is_opened_over_its_base_as_ruby_align_says() {
    let own = |ruby_align, base: usize| {
        let own = paragraph(&"中".repeat(base), vec![ruby(0..base * 3, "ああ")]);
        places(&set(&Paragraph { style: Style { ruby_align, ..style() }, ..own })).1.remove(0)
    };
    assert_eq!(own(RubyAlign::Start, 2), [0.0, 10.0]);
    assert_eq!(own(RubyAlign::Center, 2), [10.0, 20.0]);
    assert_eq!(own(RubyAlign::SpaceBetween, 2), [0.0, 30.0]);
    assert_eq!(own(RubyAlign::SpaceAround, 2), [5.0, 25.0]);
    // No end is left as much as one of its characters blank.
    assert_eq!(own(RubyAlign::SpaceAround, 6), [10.0, 100.0]);
    // Latin letters are not parted.
    let latin = paragraph("中中", vec![ruby(0..6, "ab")]);
    assert_eq!(places(&set(&latin)).1, [[14.0, 20.0]]);
    // What an annotation states goes before what its base does.
    let start = Partial { ruby_align: Some(RubyAlign::Start), ..Partial::default() };
    let stated = paragraph("中中", vec![Ruby { style: start, ..ruby(0..6, "ああ") }]);
    assert_eq!(places(&set(&stated)).1, [[0.0, 10.0]]);
}

#[test]
fn a_base_is_opened_to_its_annotation_and_the_line_with_it() {
    // Forty over twenty between two Han characters, which nothing stands over.
    let layout = set(&paragraph("中中中", vec![ruby(3..6, "ああああ")]));
    assert_eq!(places(&layout), (vec![0.0, 30.0, 60.0], vec![vec![20.0, 30.0, 40.0, 50.0]]));
    assert_eq!((layout.width, layout.lines[0].width), (80.0, 80.0));
    let own = |ruby_align| {
        let own = paragraph("中中中中", vec![ruby(3..9, "ああああああああ")]);
        places(&set(&Paragraph { style: Style { ruby_align, ..style() }, ..own })).0
    };
    assert_eq!(own(RubyAlign::Start), [0.0, 20.0, 40.0, 100.0]);
    assert_eq!(own(RubyAlign::Center), [0.0, 40.0, 60.0, 100.0]);
    assert_eq!(own(RubyAlign::SpaceBetween), [0.0, 20.0, 80.0, 100.0]);
    assert_eq!(own(RubyAlign::SpaceAround), [0.0, 30.0, 70.0, 100.0]);
    // Letters stay together, and their room is part of the text's.
    let latin = set(&paragraph("abab", vec![ruby(1..3, "ああああ")]));
    assert_eq!(places(&latin).0, [0.0, 20.0, 32.0, 52.0]);
    assert_eq!(latin.rooms(), [(0.0, 12.0), (12.0, 32.0), (32.0, 52.0), (52.0, 64.0)]);
}

#[test]
fn a_base_that_ends_in_letters_drawn_as_one_has_its_annotation_over_all_of_it() {
    // Three letters in one glyph thirty wide, past a letter and a space.
    let along = |text: &str, range, annotation: &str, scale| {
        let mut own = paragraph(text, vec![ruby(range, annotation)]);
        own.style.horizontal_scale = scale;
        let layout = set(&own);
        let [one] = &layout.annotations[..] else { panic!("{text}: {:?}", layout.annotations) };
        let xs = layout.glyphs().iter().map(|glyph| round(glyph.x)).collect::<Vec<_>>();
        (round(one.rect.x0 as f32), round(one.rect.x1 as f32), xs, layout.width)
    };
    assert_eq!(along("a ffi b", 2..5, "abc", 1.0), (24.0, 42.0, vec![0.0, 12.0, 18.0, 48.0, 54.0], 66.0));
    assert_eq!(along("a ffi b", 2..5, "abc", 0.5), (12.0, 21.0, vec![0.0, 6.0, 9.0, 24.0, 27.0], 33.0));
    assert_eq!(along("affib", 0..4, "abc", 1.0), (12.0, 30.0, vec![0.0, 12.0, 42.0], 54.0));
    // Forty over thirty opens the base by five at each end.
    assert_eq!(along("affib", 1..4, "ああああ", 1.0), (12.0, 52.0, vec![0.0, 17.0, 52.0], 64.0));
    // A base that is some of the letters has its share of the glyph under it.
    assert_eq!(along("ffi", 1..2, "a", 1.0).0, 12.0);
    assert_eq!(along("ffi", 1..3, "a", 1.0).0, 17.0);
}

/// Geeza Pro joins the two letters at the end of the word into one glyph.
#[cfg(target_os = "macos")]
#[test]
fn a_base_that_reads_from_the_right_ends_in_letters_drawn_as_one_too() {
    let text = "\u{0628} \u{0633}\u{0644}\u{0627} \u{0628}";
    for annotation in ["\u{0628}", "\u{0628}\u{0628}\u{0628}\u{0628}\u{0628}\u{0628}"] {
        let mut own = paragraph(text, vec![ruby(3..9, annotation)]);
        own.style.family = "Geeza Pro".into();
        let layout = set(&own);
        let [one] = &layout.annotations[..] else { panic!("{:?}", layout.annotations) };
        let glyphs = layout.glyphs();
        assert!(!glyphs.iter().any(|glyph| glyph.text == 7), "no ligature");
        // The room between the space at the right of the word and the one at its
        // left holds the annotation in its middle.
        let space = |byte| glyphs.iter().find(|glyph| glyph.text == byte).expect("a space");
        let (from, to) = (space(9).x + space(9).advance, space(2).x);
        assert!((one.rect.center().x as f32 - (from + to) / 2.0).abs() < 0.05, "{:?} in {from}..{to}", one.rect);
        assert!(one.rect.width() < f64::from(to - from) + 0.05, "{:?} in {from}..{to}", one.rect);
    }
}

#[test]
fn an_annotation_stands_over_kana_and_white_space_beside_its_base() {
    let own = |text: &str, overhang, range| {
        let own = paragraph(text, vec![ruby(range, "ああああ")]);
        let layout = set(&Paragraph { style: Style { ruby_overhang: overhang, ..style() }, ..own });
        (places(&layout).0, places(&layout).1.remove(0)[0], layout.width)
    };
    // Half of its own size at either side.
    assert_eq!(own("あ中あ", RubyOverhang::Auto, 3..6), (vec![0.0, 25.0, 50.0], 15.0, 70.0));
    assert_eq!(own("あ中あ", RubyOverhang::Spaces, 3..6), (vec![0.0, 30.0, 60.0], 20.0, 80.0));
    assert_eq!(own("a 中 a", RubyOverhang::Auto, 2..5), (vec![0.0, 12.0, 23.0, 48.0, 54.0], 13.0, 66.0));
    assert_eq!(own("a 中 a", RubyOverhang::None, 2..5), (vec![0.0, 12.0, 28.0, 58.0, 64.0], 18.0, 76.0));
    // Not out of the line, nor over Han characters.
    assert_eq!(own("中あ", RubyOverhang::Auto, 0..3), (vec![10.0, 35.0], 0.0, 55.0));
    assert_eq!(own("中中", RubyOverhang::Auto, 0..3), (vec![10.0, 40.0], 0.0, 60.0));
    // Over no other ruby, and two stand over what is between them by no more
    // than there is of it.
    let two = set(&paragraph("中中", vec![ruby(0..3, "ああああ"), ruby(3..6, "ああああ")]));
    assert_eq!(places(&two).1, [[0.0, 10.0, 20.0, 30.0], [40.0, 50.0, 60.0, 70.0]]);
    let apart = set(&paragraph("中 中", vec![ruby(0..3, "ああああ"), ruby(4..7, "ああああ")]));
    assert_eq!(places(&apart).1, [[0.0, 10.0, 20.0, 30.0], [40.0, 50.0, 60.0, 70.0]]);
}

#[test]
fn a_line_breaks_between_pairs_and_within_none() {
    // Four characters in pairs of two, in room for three.
    let group = Paragraph { width: Some(60.0), ..paragraph("中中中中中", vec![ruby(3..9, "ああ"), ruby(9..15, "ああ")]) };
    let mono = Paragraph { ruby: (0..5).map(|index| ruby(index * 3..index * 3 + 3, "あ")).collect(), ..group.clone() };
    for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
        let own = Paragraph { wrap, ..group.clone() };
        assert_eq!(texts(&own, &set(&own)), ["中中中", "中中"], "{wrap:?}");
        let own = Paragraph { wrap, ..mono.clone() };
        let layout = set(&own);
        assert_eq!(texts(&own, &layout), ["中中中", "中中"], "{wrap:?}");
        assert_eq!(layout.annotations.iter().map(|one| one.line).collect::<Vec<_>>(), [0, 0, 0, 1, 1]);
    }
    // A base longer than the line stands past its end.
    let long = Paragraph { width: Some(30.0), ..group.clone() };
    assert_eq!(texts(&long, &set(&long)), ["中", "中中", "中中"]);
    // What fits is counted with the room a base is opened by, and with none
    // over kana the line does not hold.
    let wide = Paragraph { width: Some(59.0), ..paragraph("中あ中あ", vec![ruby(6..9, "ああああ")]) };
    let layout = set(&wide);
    assert_eq!(texts(&wide, &layout), ["中あ", "中あ"]);
    assert_eq!(places(&layout), (vec![0.0, 20.0, 10.0, 35.0], vec![vec![0.0, 10.0, 20.0, 30.0]]));
    for width in [79.0, 74.9] {
        let own = Paragraph { width: Some(width), ..wide.clone() };
        let expected = if width > 75.0 { vec!["中あ中", "あ"] } else { vec!["中あ", "中あ"] };
        assert_eq!(texts(&own, &set(&own)), expected, "{width}");
    }
}

/// How tall the first line is, and how far its baseline is under its top.
fn line(layout: &Layout) -> (f32, f32) {
    let line = &layout.lines[0];
    (round(line.bottom - line.top), round(line.baseline - line.top))
}

#[test]
fn a_line_too_low_for_what_is_beside_it_is_opened() {
    let own = |height, positions: &[RubyPosition]| {
        let ruby = positions.iter().map(|position| Ruby {
            style: Partial { ruby_position: Some(*position), ..Partial::default() },
            ..ruby(0..3, "あ")
        });
        let own = paragraph("中\n中", ruby.collect());
        set(&Paragraph { style: Style { line_height: LineHeight::Multiple(height), ..style() }, ..own })
    };
    let (over, under) = (RubyPosition::Over, RubyPosition::Under);
    assert_eq!(line(&own(1.0, &[over])), (30.0, 26.0));
    assert_eq!(line(&own(1.25, &[over])), (30.0, 23.5));
    // Where the line is as tall as both, the annotation stands out of its box.
    assert_eq!(line(&own(1.5, &[over])), (30.0, 21.0));
    assert_eq!(line(&own(2.0, &[over])), (40.0, 26.0));
    assert_eq!(line(&own(1.0, &[under])), (30.0, 16.0));
    assert_eq!(line(&own(1.0, &[over, under])), (40.0, 26.0));
    // No other line is, and what is after it goes down.
    let layout = own(1.0, &[over, under]);
    assert_eq!((layout.lines[1].top, layout.lines[1].baseline, layout.height), (40.0, 56.0, 60.0));
    assert_eq!(layout.runs[1].glyphs.glyphs[0].y, 56.0);
    // The same room is kept by whatever breaks its lines, and in a flow.
    let text = paragraph("中\n中", vec![ruby(0..3, "あ")]);
    let spaced = set(&Paragraph { paragraph_spacing: 7.0, ..text.clone() });
    assert_eq!((spaced.lines[0].top, spaced.lines[0].bottom, spaced.lines[1].top), (0.0, 30.0, 37.0));
    assert_eq!((spaced.lines[0].baseline, spaced.height), (26.0, 57.0));
    let mut fonts = fonts();
    let flowed = text.layout_in(&mut fonts, &mut Block { width: 100.0, height: None });
    let whole = text.layout(&mut fonts);
    assert_eq!((flowed.lines.clone(), flowed.annotations, flowed.height), (whole.lines.clone(), whole.annotations, whole.height));
}

#[test]
fn a_flow_with_no_room_for_the_annotation_leaves_the_line_unset() {
    let own = paragraph("中\n中", vec![ruby(4..7, "あ")]);
    let lines = |height| own.layout_in(&mut fonts(), &mut Block { width: 100.0, height: Some(height) }).lines.len();
    assert_eq!((lines(49.0), lines(50.0)), (1, 2));
}

#[test]
fn two_annotations_of_one_base_are_on_two_sides_or_one_past_the_other() {
    let feet = |position: Option<RubyPosition>| {
        let own = paragraph("中中", vec![ruby(0..3, "あ"), ruby(3..6, "あ"), ruby(0..6, "ああ")]);
        let layout = set(&Paragraph { style: Style { ruby_position: position.unwrap_or_default(), ..style() }, ..own });
        let baseline = f64::from(layout.lines[0].baseline);
        let mut feet: Vec<f64> = layout.annotations.iter().map(|one| (baseline - one.rect.y1).round()).collect();
        feet.sort_by(f64::total_cmp);
        feet
    };
    assert_eq!(feet(Some(RubyPosition::Over)), [16.0, 16.0, 26.0]);
    assert_eq!(feet(Some(RubyPosition::Under)), [-24.0, -14.0, -14.0]);
    assert_eq!(feet(None), [-14.0, 16.0, 16.0]);
}

#[test]
fn an_annotation_is_in_the_style_of_its_base_and_its_own() {
    let red = Color::rgb(1.0, 0.0, 0.0);
    let blue = Color::rgb(0.0, 0.0, 1.0);
    let span = Span { range: 0..6, style: Partial { color: Some(red), size: Some(30.0), ..Partial::default() } };
    let own = Partial { color: Some(blue), size: Some(5.0), line_height: Some(LineHeight::Length(9.0)), ..Partial::default() };
    let text = Paragraph {
        spans: vec![span],
        ..paragraph("中中中", vec![ruby(0..3, "あ"), Ruby { style: own, ..ruby(3..6, "あ") }, ruby(6..9, "あ")])
    };
    let layout = set(&text);
    let colors: Vec<&Paint> = layout.annotations.iter().map(|one| &one.runs[0].glyphs.paint).collect();
    assert_eq!(colors, [&Paint::Solid(red), &Paint::Solid(blue), &Paint::Solid(Color::BLACK)]);
    let sizes: Vec<f32> = layout.annotations.iter().map(|one| one.runs[0].glyphs.size).collect();
    assert_eq!(sizes, [15.0, 5.0, 10.0]);
    // Five tall in the middle of a line of nine on the square of its base.
    let (baseline, one) = (f64::from(layout.lines[0].baseline), &layout.annotations[1]);
    assert_eq!((baseline - one.rect.y0, baseline - one.rect.y1), (33.0, 24.0));
    assert!((baseline - f64::from(one.runs[0].glyphs.glyphs[0].y) - 27.0).abs() < 0.01);
    // It goes by the colour of the span its base is in, and not by one of its
    // own.
    let green = Color::rgb(0.0, 1.0, 0.0);
    let other = layout.with_span_colors(&[Some(green)]);
    let colors: Vec<&Paint> = other.annotations.iter().map(|one| &one.runs[0].glyphs.paint).collect();
    assert_eq!(colors, [&Paint::Solid(green), &Paint::Solid(blue), &Paint::Solid(Color::BLACK)]);
}

#[test]
fn a_line_under_the_base_is_not_under_the_annotation_which_has_its_own() {
    let underlined = Style { text_decoration_line: TextDecorationLine::UNDERLINE, ..style() };
    let own = Partial { text_decoration_line: Some(TextDecorationLine::UNDERLINE), ..Partial::default() };
    let text = Paragraph { style: underlined, ..paragraph("中中", vec![ruby(0..3, "ああああ"), Ruby { style: own, ..ruby(3..6, "あ") }]) };
    let layout = set(&text);
    assert!(layout.annotations[0].decorations.is_empty());
    let [line] = &layout.annotations[1].decorations[..] else { panic!("{:?}", layout.annotations[1].decorations) };
    assert_eq!((line.rect.x0, line.rect.x1), (45.0, 55.0));
    // The one under the text runs under the room its base was given.
    assert_eq!((layout.decorations[0].rect.x0, layout.decorations[0].rect.x1), (0.0, 60.0));
}

#[test]
fn down_a_column_the_annotation_is_at_the_right_and_opens_the_column_there() {
    let own = |writing_mode, position| {
        let own = paragraph("中中中\n中", vec![ruby(3..6, "ああああ")]);
        set(&Paragraph { writing_mode, style: Style { ruby_position: position, ..style() }, ..own })
    };
    for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
        let layout = own(mode, RubyPosition::Over);
        assert_eq!(places(&layout).1[0].len(), 4);
        let line = &layout.lines[0];
        assert_eq!((line.width, line.bottom, layout.width), (30.0, 80.0, 50.0), "{mode:?}");
        let annotation = &layout.annotations[0].rect;
        let right = f64::from(line.left + line.width);
        assert_eq!(*annotation, Rect::new(right - 10.0, 20.0, right, 60.0), "{mode:?}");
        // The characters stay in the middle of their twenty, and the other
        // column is clear of it.
        assert_eq!(line.middle, line.left + 10.0);
        assert_eq!(layout.lines[1].left, if mode == WritingMode::VerticalRl { 0.0 } else { 30.0 });
        assert_eq!(line.left, if mode == WritingMode::VerticalRl { 20.0 } else { 0.0 });
        let under = own(mode, RubyPosition::Under);
        assert_eq!((under.annotations[0].rect.x0, under.lines[0].middle), (f64::from(under.lines[0].left), under.lines[0].left + 20.0));
        // Room between paragraphs has the lines set one by one.
        let text = paragraph("中中中\n中", vec![ruby(3..6, "ああああ")]);
        let spaced = set(&Paragraph { writing_mode: mode, paragraph_spacing: 3.0, ..text });
        assert_eq!((spaced.width, spaced.lines[0].width), (53.0, 30.0), "{mode:?}");
        assert_eq!(spaced.annotations[0].rect.x1, f64::from(spaced.lines[0].left + 30.0));
    }
}

#[test]
fn down_a_column_letters_that_stand_or_are_set_across_are_a_base_as_any_other() {
    // A number set across in the room of one character, under forty.
    let combined = Span {
        range: 3..5,
        style: Partial { text_combine_upright: Some(TextCombineUpright::All), ..Partial::default() },
    };
    let own = Paragraph {
        writing_mode: WritingMode::VerticalRl,
        spans: vec![combined],
        ..paragraph("中12中", vec![ruby(3..5, "ああああ")])
    };
    let layout = set(&own);
    assert_eq!((layout.annotations[0].text.clone(), layout.annotations[0].rect.y0, layout.annotations[0].rect.y1), (3..5, 20.0, 60.0));
    assert_eq!(layout.lines[0].bottom, 80.0);
    let last = layout.runs.iter().find(|run| run.text == [5]).unwrap();
    assert_eq!(last.starts()[0], 60.0);
    // Letters stood upright are twenty each, and no column ends between them.
    let own = Paragraph {
        writing_mode: WritingMode::VerticalRl,
        width: Some(50.0),
        style: Style { text_orientation: TextOrientation::Upright, word_break: crate::WordBreak::BreakAll, ..style() },
        ..paragraph("aabba", vec![ruby(2..4, "あ")])
    };
    let layout = set(&own);
    assert_eq!(texts(&own, &layout), ["aa", "bb", "a"]);
    assert_eq!((layout.annotations[0].line, layout.annotations[0].rect.y0, layout.annotations[0].rect.y1), (1, 15.0, 25.0));
    // And a line stood on end has it over its letters.
    let own = Paragraph {
        writing_mode: WritingMode::VerticalRl,
        style: Style { text_orientation: TextOrientation::Sideways, ..style() },
        ..paragraph("ab", vec![ruby(0..2, "a")])
    };
    let layout = set(&own);
    let baseline = f64::from(layout.lines[0].baseline);
    assert_eq!(layout.annotations[0].rect, Rect::new(baseline + 16.0, 9.0, baseline + 26.0, 15.0));
}

#[test]
fn an_annotation_goes_where_its_line_is_aligned_and_justified() {
    let own = |align, width| Paragraph { align, width: Some(width), ..paragraph("中中中中", vec![ruby(3..9, "あ")]) };
    assert_eq!(places(&set(&own(Align::Right, 100.0))).1, [[55.0]]);
    // Three in seventy open by five each, one of them within the base.
    let layout = set(&own(Align::Justify, 70.0));
    assert_eq!(places(&layout), (vec![0.0, 25.0, 50.0, 0.0], vec![vec![42.5]]));
    let trimmed = Paragraph { text_box_trim: TextBoxTrim::TrimBoth, ..own(Align::Left, 100.0) };
    let layout = set(&trimmed);
    assert_eq!((layout.height, layout.lines[0].baseline), (20.0, 16.0));
    assert_eq!(layout.annotations[0].rect.y1, 0.0);
}

#[test]
fn text_that_is_cut_short_keeps_a_base_whole_or_leaves_it_out() {
    let own = |width| Paragraph {
        width: Some(width),
        max_lines: Some(1),
        ellipsis: Some("a".into()),
        ..paragraph("中中中中", vec![ruby(3..9, "ああ")])
    };
    let layout = set(&own(75.0));
    assert_eq!((layout.overflow, layout.annotations.len()), (Some(9), 1));
    let layout = set(&own(70.0));
    assert_eq!((layout.overflow, layout.annotations.len()), (Some(3), 0));
    let cut = Paragraph { ellipsis: None, ..own(45.0) };
    assert_eq!((set(&cut).overflow, set(&cut).annotations.len()), (Some(3), 0));
}

#[test]
fn a_base_is_the_bytes_its_author_wrote() {
    let collapsed = Style { white_space_collapse: WhiteSpaceCollapse::Collapse, ..style() };
    let own = Paragraph { style: collapsed, ..paragraph("a   中中", vec![ruby(4..7, " あ \n あ ")]) };
    let layout = set(&own);
    assert_eq!(layout.annotations[0].text, 4..7);
    assert_eq!(layout.annotations[0].runs.iter().flat_map(|run| &run.text).collect::<Vec<_>>(), [&4, &4]);
    // An annotation is in the letters the text is.
    let capitals = TextTransform { case: TextCase::Uppercase, ..TextTransform::NONE };
    let plain = paragraph("中", vec![ruby(0..3, "ab")]);
    let raised = Paragraph { style: Style { text_transform: capitals, ..style() }, ..plain.clone() };
    let mut fonts = fonts();
    let glyphs = |layout: &Layout| layout.annotations[0].runs[0].glyphs.glyphs.iter().map(|glyph| glyph.id).collect::<Vec<_>>();
    let small = glyphs(&plain.layout(&mut fonts));
    let written = Paragraph { ruby: vec![ruby(0..3, "AB")], ..plain };
    assert_eq!(glyphs(&raised.layout(&mut fonts)), glyphs(&written.layout(&mut fonts)));
    assert_ne!(glyphs(&raised.layout(&mut fonts)), small);
}

#[test]
fn a_ruby_with_no_base_or_no_text_changes_nothing() {
    let mut fonts = fonts();
    let plain = paragraph("中\n中", Vec::new()).layout(&mut fonts);
    for own in [ruby(0..0, "あ"), ruby(0..3, " "), ruby(1..3, "あ"), ruby(0..7, "あ"), ruby(90..99, "あ")] {
        assert_eq!(paragraph("中\n中", vec![own.clone()]).layout(&mut fonts), plain, "{own:?}");
    }
}

#[test]
fn a_kept_text_is_as_a_fresh_one_whatever_was_set_before() {
    let mut kept = fonts();
    let base = paragraph("あ中中あ中", vec![ruby(3..9, "ああああああ")]);
    let align = |ruby_align| Style { ruby_align, ..style() };
    let own = [
        base.clone(),
        Paragraph { ruby: vec![ruby(3..9, "ああああああ"), ruby(12..15, "あ")], ..base.clone() },
        Paragraph { ruby: vec![ruby(3..9, "ああ")], ..base.clone() },
        Paragraph { style: align(RubyAlign::Center), ..base.clone() },
        Paragraph { style: Style { ruby_overhang: RubyOverhang::None, ..style() }, ..base.clone() },
        Paragraph { style: Style { ruby_position: RubyPosition::Under, ..style() }, ..base.clone() },
        Paragraph { ruby: Vec::new(), ..base.clone() },
        base,
    ];
    for own in &own {
        let mut held = ShapedParagraph::new(own.clone());
        for width in [None, Some(60.0), Some(90.0), Some(0.0), None] {
            let own = Paragraph { width, ..own.clone() };
            let fresh = set(&own);
            assert_eq!(same_faces(own.layout(&mut kept), &fresh), fresh);
            assert_eq!(same_faces(held.layout(width, &mut kept), &fresh), fresh);
            if let Some(size) = held.measure(width, &mut kept) {
                assert_eq!(size, (fresh.width, fresh.height));
            }
        }
    }
    // As narrow as it goes it is as wide as the wider of the two.
    let mut narrow = ShapedParagraph::new(own[0].clone());
    assert_eq!(narrow.least_size(&mut kept).0, 60.0);
}

#[test]
fn an_annotation_of_a_raised_base_is_raised_with_it() {
    let span = Span { range: 3..6, style: Partial { vertical_align: Some(VerticalAlign::Raised(6.0)), ..Partial::default() } };
    let own = Paragraph { spans: vec![span], ..paragraph("中中", vec![ruby(3..6, "あ")]) };
    let layout = set(&own);
    assert_eq!(f64::from(layout.lines[0].baseline) - layout.annotations[0].rect.y1, 22.0);
    let column = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..own });
    assert_eq!(column.annotations[0].rect.x0 - f64::from(column.lines[0].middle), 16.0);
}

#[test]
fn an_annotation_is_past_whatever_is_raised_or_sunk_or_larger_within_its_base() {
    let of = |align| Partial { vertical_align: Some(align), ..Partial::default() };
    let large = || Partial { size: Some(40.0), ..Partial::default() };
    let digit = || Partial { text_combine_upright: Some(TextCombineUpright::All), size: Some(40.0), ..Partial::default() };
    // Where the annotation starts past the baseline or the middle of the line,
    // on its side, and how far its line reaches there.
    let past = |text: &str, spans: Vec<(Range<usize>, Partial)>, writing_mode, ruby_position| {
        let spans = spans.into_iter().map(|(range, style)| Span { range, style }).collect();
        let mut own = Paragraph { spans, writing_mode, ..paragraph(text, vec![ruby(0..text.len(), "あ")]) };
        own.style.ruby_position = ruby_position;
        let layout = set(&own);
        let (line, rect) = (&layout.lines[0], layout.annotations[0].rect);
        let found = match (layout.vertical, ruby_position) {
            (false, RubyPosition::Under) => (rect.y0 as f32 - line.baseline, line.bottom - line.baseline),
            (false, _) => (line.baseline - rect.y1 as f32, line.baseline - line.top),
            (true, RubyPosition::Under) => (line.middle - rect.x1 as f32, line.middle - line.left),
            (true, _) => (rect.x0 as f32 - line.middle, line.left + line.width - line.middle),
        };
        (round(found.0), round(found.1))
    };
    let (over, under) = (RubyPosition::Over, RubyPosition::Under);
    let (across, column) = (WritingMode::HorizontalTb, WritingMode::VerticalRl);
    let middle = |partial| vec![(3..6, partial)];
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(8.0))), across, over), (24.0, 34.0));
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(-8.0))), across, over), (16.0, 26.0));
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(-8.0))), across, under), (12.0, 22.0));
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(8.0))), across, under), (4.0, 14.0));
    // The column is eight wider at both sides for what is raised, which is room
    // for all but two.
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(8.0))), column, over), (18.0, 20.0));
    assert_eq!(past("中中中", middle(of(VerticalAlign::Raised(-8.0))), column, under), (18.0, 20.0));
    // Larger type in a column is as wide as it is, also what is set across it.
    assert_eq!(past("中中中", middle(large()), across, over), (32.0, 42.0));
    assert_eq!(past("中中中", middle(large()), column, over).0, 20.0);
    assert_eq!(past("中12中", vec![(3..5, digit())], column, over).0, 20.0);
    // Type of forty at the foot of a line of twenty is raised over it.
    for align in [VerticalAlign::Bottom, VerticalAlign::TextBottom] {
        assert_eq!(past("中中中", middle(Partial { size: Some(40.0), ..of(align) }), across, over), (36.0, 46.0), "{align:?}");
    }
}

#[test]
fn an_annotation_is_clear_of_the_boxes_in_its_base() {
    use VerticalAlign::{Bottom, Middle, Percentage, Raised, Sub, Super, TextBottom, TextTop, Top};
    let mut fonts = fonts();
    let up = |by| Span { range: 0..6, style: Partial { vertical_align: Some(Raised(by)), ..Partial::default() } };
    for writing_mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl, WritingMode::VerticalLr] {
        for (text, range) in [("\u{FFFC}", 0..3), ("\u{FFFC}中", 0..6), ("中中\u{FFFC}中", 0..12)] {
            for align in [Raised(0.0), Raised(9.0), Raised(-9.0), Percentage(20.0), Sub, Super, TextTop, TextBottom, Middle, Top, Bottom] {
                for (ruby_position, by) in [(RubyPosition::Over, 0.0), (RubyPosition::Under, 0.0), (RubyPosition::Over, 7.0)] {
                    let mut own = paragraph(text, vec![ruby(range.clone(), "ab")]);
                    own.style.ruby_position = ruby_position;
                    let object = crate::InlineBox { width: 50.0, height: 50.0, vertical_align: align };
                    let spans = if by > 0.0 { vec![up(by)] } else { Vec::new() };
                    let layout = Paragraph { inline_boxes: vec![object], writing_mode, spans, ..own }.layout(&mut fonts);
                    let [annotation] = &layout.annotations[..] else { panic!("{:?}", layout.annotations) };
                    let (rect, line, placed) = (annotation.rect, &layout.lines[0], &layout.boxes[0]);
                    let across = |rect: Rect| if layout.vertical { (rect.x0, rect.x1) } else { (-rect.y1, -rect.y0) };
                    let (left, top) = (f64::from(placed.x), f64::from(placed.y));
                    let own = across(Rect::new(left, top, left + 50.0, top + 50.0));
                    let near = if ruby_position == RubyPosition::Over { across(rect).0 - own.1 } else { own.0 - across(rect).1 };
                    let what = format!("{writing_mode:?} {text:?} {align:?} {ruby_position:?} {by}: {near}");
                    // By the box, or by the type beside it where that reaches
                    // farther.
                    assert!(near > -0.01 && near < 20.0, "{what}");
                    let of_line = across(if layout.vertical {
                        Rect::new(line.left.into(), 0.0, (line.left + line.width).into(), 0.0)
                    } else {
                        Rect::new(0.0, line.top.into(), 0.0, line.bottom.into())
                    });
                    let tall = of_line.1 - of_line.0;
                    assert!(tall > 59.99, "{what}, {tall}");
                }
            }
        }
    }
    // A picture alone has it right over it, and so has one at the foot of a
    // letter.
    for (text, range) in [("\u{FFFC}", 0..3), ("\u{FFFC}中", 0..6)] {
        let object = crate::InlineBox { width: 50.0, height: 50.0, ..Default::default() };
        let own = Paragraph { inline_boxes: vec![object], ..paragraph(text, vec![ruby(range, "ab")]) };
        let layout = set(&own);
        assert_eq!((layout.boxes[0].y, layout.annotations[0].rect.y0, layout.annotations[0].rect.y1), (10.0, 0.0, 10.0));
        let column = set(&Paragraph { writing_mode: WritingMode::VerticalRl, ..own });
        assert_eq!(f64::from(column.boxes[0].x + 50.0), column.annotations[0].rect.x0);
    }
}

#[test]
fn a_text_that_reads_from_the_right_has_its_first_annotation_at_the_right() {
    let own = |align| {
        let style = Style { ruby_align: align, ..style() };
        let own = paragraph("中 中", vec![ruby(0..3, "ああああ"), ruby(4..7, "あ")]);
        set(&Paragraph { direction: Some(Direction::Rtl), style, ..own })
    };
    // Han characters read from the left where the lines of a text do not, and
    // each pair is a pair still.
    let layout = own(RubyAlign::Center);
    let [first, second] = &layout.annotations[..] else { panic!("{:?}", layout.annotations) };
    let starts = layout.starts("中 中");
    assert_eq!((first.rect.center().x as f32, second.rect.center().x as f32), (starts[0].at + 20.0, starts[2].at + 10.0));
}

#[test]
fn an_annotation_is_drawn_over_its_base_in_what_the_text_is_painted_in() {
    let black = |picture: &Picture, rect: Rect| {
        let image = sigil_picture::cpu::render(picture, 60.0, 40.0, &sigil_picture::cpu::Options::default()).unwrap();
        let over = |x: u32, y: u32| rect.contains((f64::from(x) + 0.5, f64::from(y) + 0.5));
        let mut inked = Vec::new();
        for (x, y) in (0..40).flat_map(|y| (0..60).map(move |x| (x, y))).filter(|(x, y)| over(*x, *y)) {
            if image.pixel(x, y)[3] > 200 {
                inked.push(image.pixel(x, y));
            }
        }
        inked
    };
    let own = Partial { color: Some(Color::rgb(1.0, 0.0, 0.0)), ..Partial::default() };
    let text = paragraph("中中", vec![ruby(0..3, "ああ"), Ruby { style: own, ..ruby(3..6, "ああ") }]);
    let layout = set(&text);
    let mut picture = Picture::new();
    layout.draw_in(&mut picture, Affine::IDENTITY, Some(&Paint::Solid(Color::rgb(0.0, 0.0, 1.0))), false, None);
    let (first, second) = (black(&picture, layout.annotations[0].rect), black(&picture, layout.annotations[1].rect));
    assert!(!first.is_empty() && first.iter().all(|pixel| pixel[2] > 200 && pixel[0] < 50), "{first:?}");
    assert!(!second.is_empty() && second.iter().all(|pixel| pixel[0] > 200 && pixel[2] < 50), "{second:?}");
    // What is over the base is the annotation alone.
    let outline = sigil_picture::kurbo::Shape::bounding_box(&layout.outline());
    assert!(outline.y0 < layout.annotations[0].rect.y1 - 5.0);
}
