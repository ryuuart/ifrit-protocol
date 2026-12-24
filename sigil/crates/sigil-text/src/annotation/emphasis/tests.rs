use sigil_core::Color;
use sigil_picture::Paint;
use sigil_picture::kurbo::Rect;

use crate::testing::{HAN_THEN_SANS, SANS, fonts, same_faces};
use crate::{
    Align, Block, EmphasisMark, Layout, LineHeight, Paragraph, Partial, Ruby, ShapedParagraph, Span, Style,
    TextAutospace, TextCombineUpright, TextEmphasisPosition, TextEmphasisStyle, TextOrientation, VerticalAlign,
    WritingMode,
};

/// Marks that are a letter six wide on each character, of which Han characters
/// are twenty wide and letters twelve.
fn style() -> Style {
    Style {
        family: HAN_THEN_SANS.into(),
        size: 20.0,
        line_height: LineHeight::Multiple(1.0),
        text_emphasis_style: TextEmphasisStyle::Text("x".into()),
        text_autospace: TextAutospace::NONE,
        ..Style::default()
    }
}

fn paragraph(text: &str) -> Paragraph {
    Paragraph::new(text, style())
}

fn set(paragraph: &Paragraph) -> Layout {
    paragraph.layout(&mut fonts())
}

fn round(number: f32) -> f32 {
    (number * 100.0).round() / 100.0
}

fn rounded(rect: Rect) -> Rect {
    let round = |number: f64| (number * 100.0).round() / 100.0;
    Rect::new(round(rect.x0), round(rect.y0), round(rect.x1), round(rect.y1))
}

/// The byte each mark is beside, and where its middle is along the line.
fn marks(layout: &Layout) -> Vec<(usize, f32)> {
    let runs = layout.annotations.iter().flat_map(|annotation| &annotation.runs);
    runs.flat_map(|run| run.text.iter().zip(run.starts().iter()).zip(&run.advances).map(|((byte, start), advance)| (*byte, round(start + advance / 2.0))).collect::<Vec<_>>())
        .collect()
}

fn part(range: std::ops::Range<usize>, style: Partial) -> Span {
    Span { range, style }
}

#[test]
fn a_mark_stands_over_the_middle_of_each_character_and_over_no_stop_or_space() {
    let layout = set(&paragraph("中a あ.&中"));
    assert_eq!(marks(&layout), [(0, 10.0), (3, 26.0), (5, 48.0), (9, 70.0), (10, 84.0)]);
    let [annotation] = &layout.annotations[..] else { panic!("{:?}", layout.annotations) };
    assert_eq!((annotation.text.clone(), annotation.runs[0].glyphs.size), (0..13, 10.0));
    let line = &layout.lines[0];
    let foot = f64::from(line.baseline) - 16.0;
    assert_eq!(rounded(annotation.rect), Rect::new(7.0, foot - 10.0, 87.0, foot));
    assert!((f64::from(annotation.runs[0].glyphs.glyphs[0].y) - (foot - 2.0)).abs() < 0.01);
    // The line is opened for them, and stands as tall as both.
    assert_eq!((line.top, line.bottom, layout.width), (0.0, 30.0, 94.0));
}

#[test]
fn a_mark_goes_up_with_a_character_that_stands_against_the_face_or_the_line() {
    use VerticalAlign::{Bottom, Raised, TextBottom, TextTop, Top};
    for align in [Raised(5.0), TextTop, TextBottom, Top, Bottom] {
        let span = part(3..6, Partial { size: Some(40.0), vertical_align: Some(align), ..Partial::default() });
        let layout = set(&Paragraph { spans: vec![span], ..paragraph("中中") });
        let foot = |mark: usize| round(layout.glyphs()[mark].y - layout.annotations[mark].rect.y1 as f32);
        assert_eq!((foot(0), foot(1)), (16.0, 32.0), "{align:?}");
    }
}

#[test]
fn a_letter_a_face_draws_for_several_has_a_mark_for_each() {
    let latin = Style { family: SANS.into(), ..style() };
    let layout = set(&Paragraph::new("ffia", latin));
    assert_eq!(layout.glyphs().len(), 2);
    let marks = marks(&layout);
    let wide = layout.glyphs()[1].x;
    let expected = [wide / 6.0, wide / 2.0, wide * 5.0 / 6.0, wide + 6.0];
    assert!(marks.iter().zip(expected).all(|((_, at), expected)| (at - expected).abs() < 0.01), "{marks:?} {wide}");
    assert_eq!(marks.iter().map(|(byte, _)| *byte).collect::<Vec<_>>(), [0, 1, 2, 3]);
    // A letter and what is put on it are one.
    let accented = Style { family: SANS.into(), ..style() };
    assert_eq!(self::marks(&set(&Paragraph::new("a\u{301}b", accented))).len(), 2);
}

/// Geeza Pro draws the two letters as one glyph, the first at its right.
#[cfg(target_os = "macos")]
#[test]
fn letters_read_from_the_right_that_are_drawn_as_one_have_their_marks_from_the_right() {
    let arabic = Style { family: "Geeza Pro".into(), ..style() };
    let layout = set(&Paragraph::new("\u{0644}\u{0627}", arabic));
    assert_eq!(layout.glyphs().len(), 1);
    let [(0, first), (2, second)] = marks(&layout)[..] else { panic!("{:?}", marks(&layout)) };
    assert!(first > second, "{first} {second}");
}

#[test]
fn spacing_after_a_character_does_not_move_its_mark() {
    let spaced = Paragraph { style: Style { letter_spacing: 8.0, ..style() }, ..paragraph("中中") };
    assert_eq!(marks(&set(&spaced)), [(0, 10.0), (3, 38.0)]);
    let justified = Paragraph { width: Some(50.0), align: Align::Justify, ..paragraph("中中中") };
    assert_eq!(marks(&set(&justified)), [(0, 10.0), (3, 40.0), (6, 10.0)]);
    let right = Paragraph { width: Some(50.0), align: Align::Right, ..paragraph("中") };
    assert_eq!(marks(&set(&right)), [(0, 40.0)]);
}

#[test]
fn marks_are_in_the_size_and_the_colour_of_their_text_or_in_their_own() {
    let (red, blue) = (Color::rgb(1.0, 0.0, 0.0), Color::rgb(0.0, 0.0, 1.0));
    let own = Paragraph {
        spans: vec![
            part(3..6, Partial { color: Some(red), size: Some(40.0), ..Partial::default() }),
            part(6..9, Partial { text_emphasis_color: Some(Some(blue)), ..Partial::default() }),
            part(9..12, Partial { text_emphasis_style: Some(TextEmphasisStyle::None), ..Partial::default() }),
        ],
        ..paragraph("中中中中")
    };
    let layout = set(&own);
    let seen: Vec<_> = layout.annotations.iter().map(|one| (one.text.clone(), one.runs[0].glyphs.size, one.own_color)).collect();
    assert_eq!(seen, [(0..3, 10.0, false), (3..6, 20.0, false), (6..9, 10.0, true)]);
    let paints = |layout: &Layout| layout.annotations.iter().map(|one| one.runs[0].glyphs.paint.clone()).collect::<Vec<_>>();
    assert_eq!(paints(&layout), [Color::BLACK, red, blue].map(Paint::Solid));
    let green = Color::rgb(0.0, 1.0, 0.0);
    let other = layout.with_span_colors(&[Some(green), Some(green), None]);
    assert_eq!(paints(&other), [Color::BLACK, green, blue].map(Paint::Solid));
}

#[test]
fn marks_are_on_the_side_that_is_named() {
    let own = |under, left, writing_mode| {
        let position = TextEmphasisPosition { under, left };
        set(&Paragraph { writing_mode, style: Style { text_emphasis_position: position, ..style() }, ..paragraph("中\n中") })
    };
    let under = own(true, false, WritingMode::HorizontalTb);
    assert_eq!(rounded(under.annotations[0].rect), Rect::new(7.0, 20.0, 13.0, 30.0));
    assert_eq!((under.lines[0].baseline, under.lines[1].top, under.height), (16.0, 30.0, 60.0));
    for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
        let layout = own(true, false, mode);
        let (line, rect) = (&layout.lines[0], layout.annotations[0].rect);
        assert_eq!((rect.x1, rect.width(), layout.width), (f64::from(line.left + 30.0), 10.0, 60.0));
        assert_eq!(line.middle, line.left + 10.0);
        let layout = own(false, true, mode);
        assert_eq!(layout.annotations[0].rect.x0, f64::from(layout.lines[0].left));
        assert_eq!(layout.lines[0].middle, layout.lines[0].left + 20.0);
    }
}

#[test]
fn down_a_column_each_character_has_one_however_it_stands() {
    let own = |text: &str, change: &dyn Fn(&mut Paragraph)| {
        let mut own = Paragraph { writing_mode: WritingMode::VerticalRl, ..paragraph(text) };
        change(&mut own);
        marks(&set(&own))
    };
    // The letters lie on their side, twelve long.
    assert_eq!(own("中ab。中", &|_| {}), [(0, 10.0), (3, 26.0), (4, 38.0), (8, 74.0)]);
    let upright = |own: &mut Paragraph| own.style.text_orientation = TextOrientation::Upright;
    assert_eq!(own("中ab", &upright), [(0, 10.0), (3, 30.0), (4, 50.0)]);
    let spaced = |own: &mut Paragraph| (own.style.text_orientation, own.style.letter_spacing) = (TextOrientation::Upright, 4.0);
    assert_eq!(own("ab", &spaced), [(0, 10.0), (1, 34.0)]);
    let combined = |own: &mut Paragraph| own.style.text_combine_upright = TextCombineUpright::Digits(2);
    assert_eq!(own("中12中", &combined), [(0, 10.0), (3, 30.0), (5, 50.0)]);
    let sideways = |own: &mut Paragraph| own.style.text_orientation = TextOrientation::Sideways;
    assert_eq!(own("ab中", &sideways), [(0, 6.0), (1, 18.0), (2, 34.0)]);
    // A column of nothing else than a number set across is opened for its
    // mark, whatever breaks its lines.
    for paragraph_spacing in [0.0, 5.0] {
        let mut own = Paragraph { writing_mode: WritingMode::VerticalRl, paragraph_spacing, ..paragraph("12\n中") };
        combined(&mut own);
        let layout = set(&own);
        assert_eq!((layout.lines[0].width, layout.lines[1].width, layout.width), (30.0, 30.0, 60.0 + paragraph_spacing));
    }
}

#[test]
fn a_character_with_a_ruby_on_that_side_has_no_mark() {
    let ruby = |position| Paragraph {
        ruby: vec![Ruby {
            range: 3..6,
            text: "ああああ".into(),
            style: Partial { ruby_position: Some(position), ..Partial::default() },
        }],
        ..paragraph("中中中")
    };
    let over = set(&ruby(crate::RubyPosition::Over));
    let marked = over.annotations.iter().find(|one| one.runs[0].text != [3; 4]).unwrap();
    assert_eq!(marked.runs[0].text, [0, 6]);
    assert_eq!(round(marked.runs[0].starts()[1]), 67.0);
    // On the other side it has, in the middle of the character and not of the
    // room that was opened for it, and the line is as tall as all three.
    for mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl] {
        let under = set(&Paragraph {
            writing_mode: mode,
            style: Style { ruby_align: crate::RubyAlign::Start, text_emphasis_position: TextEmphasisPosition { under: true, left: true }, ..style() },
            ..ruby(crate::RubyPosition::Over)
        });
        let marked = under.annotations.iter().find(|one| one.runs[0].text != [3; 4]).unwrap();
        assert_eq!((marked.runs[0].text.as_slice(), round(marked.runs[0].starts()[1])), (&[0, 3, 6][..], if mode.is_vertical() { 25.0 } else { 27.0 }));
        assert_eq!(if mode.is_vertical() { under.width } else { under.height }, 40.0);
        let centred = set(&Paragraph {
            writing_mode: mode,
            style: Style { text_emphasis_position: TextEmphasisPosition { under: true, left: true }, ..style() },
            ..ruby(crate::RubyPosition::Over)
        });
        let places: Vec<(usize, f32)> = marks(&centred).into_iter().filter(|(byte, at)| *byte != 3 || *at == 40.0).collect();
        assert!(places.contains(&(3, 40.0)), "{places:?}");
    }
}

#[test]
fn marks_are_on_each_line_and_only_on_what_is_set() {
    let own = Paragraph { width: Some(45.0), ..paragraph("中中中 中中") };
    let layout = set(&own);
    assert_eq!(layout.annotations.iter().map(|one| (one.line, one.text.clone())).collect::<Vec<_>>(), [(0, 0..6), (1, 6..9), (2, 10..16)]);
    assert_eq!(layout.lines.iter().map(|line| (line.top, line.bottom)).collect::<Vec<_>>(), [(0.0, 30.0), (30.0, 60.0), (60.0, 90.0)]);
    let cut = Paragraph { max_lines: Some(1), ellipsis: Some("ab".into()), ..own.clone() };
    assert_eq!(marks(&set(&cut)), [(0, 10.0)]);
    let cut = Paragraph { max_lines: Some(1), ..own.clone() };
    assert_eq!(marks(&set(&cut)), [(0, 10.0), (3, 30.0)]);
    // In a flow the lines are as they are in a width.
    let mut fonts = fonts();
    let flowed = own.layout_in(&mut fonts, &mut Block { width: 45.0, height: None });
    assert_eq!(flowed, own.layout(&mut fonts));
}

#[test]
fn a_kept_text_has_the_marks_a_fresh_one_has() {
    let mut kept = fonts();
    let plain = paragraph("中a中 中");
    let with = |change: &dyn Fn(&mut Style)| {
        let mut own = plain.clone();
        change(&mut own.style);
        own
    };
    let own = [
        plain.clone(),
        with(&|style| style.text_emphasis_style = TextEmphasisStyle::None),
        with(&|style| style.text_emphasis_style = TextEmphasisStyle::Text("a".into())),
        with(&|style| style.text_emphasis_position.under = true),
        with(&|style| style.text_emphasis_color = Some(Color::rgb(1.0, 0.0, 0.0))),
        plain.clone(),
    ];
    for own in &own {
        let mut held = ShapedParagraph::new(own.clone());
        for width in [None, Some(40.0), None] {
            let own = Paragraph { width, ..own.clone() };
            let fresh = set(&own);
            assert_eq!(same_faces(own.layout(&mut kept), &fresh), fresh);
            assert_eq!(same_faces(held.layout(width, &mut kept), &fresh), fresh);
            assert!(held.measure(width, &mut kept).is_none_or(|size| size == (fresh.width, fresh.height)));
        }
    }
}

#[test]
fn a_mark_is_read_as_css_writes_it() {
    let mark = |mark, open| Some(TextEmphasisStyle::Mark { mark, open });
    for (text, expected) in [
        ("none", Some(TextEmphasisStyle::None)),
        ("filled", mark(None, false)),
        ("open", mark(None, true)),
        ("dot", mark(Some(EmphasisMark::Dot), false)),
        ("open  double-circle", mark(Some(EmphasisMark::DoubleCircle), true)),
        ("sesame open", mark(Some(EmphasisMark::Sesame), true)),
        ("triangle filled", mark(Some(EmphasisMark::Triangle), false)),
        ("circle", mark(Some(EmphasisMark::Circle), false)),
        ("\"x y\"", Some(TextEmphasisStyle::Text("x y".into()))),
        ("'x'", Some(TextEmphasisStyle::Text("x".into()))),
        ("", None),
        ("x", None),
        ("'x", None),
        ("'", None),
        ("dot circle", None),
        ("open filled", None),
        ("none open", None),
    ] {
        assert_eq!(TextEmphasisStyle::parse(text), expected, "{text}");
    }
    for (text, expected) in [
        ("over", Some((false, false))),
        ("under right", Some((true, false))),
        ("left over", Some((false, true))),
        ("right", None),
        ("over under", None),
        ("over middle", None),
    ] {
        assert_eq!(TextEmphasisPosition::parse(text), expected.map(|(under, left)| TextEmphasisPosition { under, left }), "{text}");
    }
}

#[test]
fn a_mark_with_no_shape_is_a_circle_across_and_a_sesame_in_a_column() {
    let character = |style: &str, vertical| TextEmphasisStyle::parse(style).unwrap().character(vertical).map(str::to_string);
    assert_eq!(character("filled", false).as_deref(), Some("\u{25CF}"));
    assert_eq!(character("open", true).as_deref(), Some("\u{FE46}"));
    assert_eq!(character("open circle", true).as_deref(), Some("\u{25CB}"));
    assert_eq!(character("'e\u{301}x'", false).as_deref(), Some("e\u{301}"));
    assert_eq!((character("''", false), character("none", false)), (None, None));
}

/// Needs a face of the system's with the marks CSS names, which no instrument
/// face has.
#[cfg(target_os = "macos")]
#[test]
fn the_marks_css_names_are_drawn_small_in_the_middle_over_their_characters() {
    use sigil_picture::Picture;
    let own = Paragraph::new("永", Style {
        family: "Hiragino Mincho ProN".into(),
        size: 40.0,
        line_height: LineHeight::Multiple(1.0),
        text_emphasis_style: TextEmphasisStyle::Mark { mark: Some(EmphasisMark::Circle), open: true },
        ..Style::default()
    });
    let layout = set(&own);
    let mut picture = Picture::new();
    layout.draw(&mut picture, sigil_picture::kurbo::Affine::IDENTITY);
    let image = sigil_picture::cpu::render(&picture, 40.0, 60.0, &sigil_picture::cpu::Options::default()).unwrap();
    let inked = |x: u32, y: u32| image.pixel(x, y)[3] > 60;
    let over: Vec<(u32, u32)> = (0..20).flat_map(|y| (0..40).map(move |x| (x, y))).filter(|(x, y)| inked(*x, *y)).collect();
    let (left, right) = (over.iter().map(|(x, _)| *x).min().unwrap(), over.iter().map(|(x, _)| *x).max().unwrap());
    // A ring in the middle of forty, open in its own middle.
    assert!((left + right).abs_diff(39) <= 1 && (10..=20).contains(&(right - left)), "{left} {right}");
    let middle = over.iter().map(|(_, y)| *y).min().unwrap().midpoint(over.iter().map(|(_, y)| *y).max().unwrap());
    assert!(!inked(20, middle) && inked(left, middle));
    assert!((20..60).any(|y| (0..40).any(|x| inked(x, y))));
}
