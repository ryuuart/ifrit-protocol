//! A leaf that shows a text is as large as the text, asked of nobody else.

use std::cell::RefCell;
use std::rc::Rc;
use std::sync::{Arc, Mutex};

use sigil_elements::{Text, Texts};
use sigil_layout::{Boxes, Extent};
use sigil_text::{Align, Fonts, LineHeight, OverflowWrap, Paragraph, Style, TextBoxTrim, TextIndent, Wrap, WritingMode};

/// The family whose letters advance 0.6 em and whose space advances 0.3 em.
const SANS: &str = "Sigil Instrument Sans";
/// The family of one Han character and one kana, each a whole em, then the
/// Latin one.
const HAN: &str = "'Sigil Instrument Han Sans', 'Sigil Instrument Sans'";

fn fonts() -> Fonts {
    let mut fonts = Fonts::new();
    for family in [SANS, "Sigil Instrument Han Sans"] {
        assert!(fonts.has(family), "the font '{family}' is not installed: run `python assets/fonts/install.py`");
    }
    fonts
}

/// Text 10 units high, a line 10 units tall.
fn paragraph(text: &str) -> Paragraph {
    Paragraph::new(
        text,
        Style { family: SANS.to_owned(), size: 10.0, line_height: LineHeight::Multiple(1.0), ..Style::default() },
    )
}

fn columns(text: &str) -> Paragraph {
    let mut paragraph = paragraph(text);
    paragraph.style.family = HAN.to_owned();
    paragraph.writing_mode = WritingMode::VerticalRl;
    paragraph
}

/// A surface 200 wide holding one leaf for each number, and the texts of
/// its leaves.
struct Page {
    boxes: Boxes,
    texts: Texts,
    fonts: Rc<RefCell<Fonts>>,
    root: u64,
    leaves: Vec<u64>,
}

impl Page {
    fn new(leaves: usize) -> Self {
        Self::set_in(leaves, Rc::new(RefCell::new(fonts())))
    }

    /// A page whose texts are set in `fonts`.
    fn set_in(leaves: usize, fonts: Rc<RefCell<Fonts>>) -> Self {
        let mut boxes = Boxes::new();
        let root = boxes.create();
        for (name, value) in [("display", "flex"), ("flex-direction", "column"), ("align-items", "start")] {
            boxes.set(root, name, value).unwrap();
        }
        let made: Vec<_> = (0..leaves).map(|_| boxes.create()).collect();
        boxes.set_children(root, &made).unwrap();
        for leaf in &made {
            boxes.set_content(*leaf, Some(u64::from(*leaf))).unwrap();
        }
        Self {
            boxes,
            texts: Texts::new(),
            fonts,
            root: root.into(),
            leaves: made.into_iter().map(u64::from).collect(),
        }
    }

    /// Has the leaf at `index` show `paragraph`, measured anew.
    fn show(&mut self, index: usize, paragraph: Paragraph) {
        let content = self.leaves[index];
        self.texts.hold(content, Arc::new(Mutex::new(Text::new(paragraph))), Rc::clone(&self.fonts));
        self.boxes.mark(content.into()).unwrap();
    }

    fn set(&mut self, index: usize, name: &str, value: &str) {
        self.boxes.set(self.leaves[index].into(), name, value).unwrap();
    }

    /// Lays the page out with nobody else to ask.
    fn lay_out(&mut self) -> Vec<(u64, f32)> {
        self.texts
            .compute(&mut self.boxes, self.root, Some(200.0), Some(100.0), |content, _, _| {
                panic!("leaf {content} shows a text")
            })
            .unwrap()
    }

    fn size(&self, index: usize) -> (f32, f32) {
        let size = self.boxes.layout(self.leaves[index].into()).unwrap().size;
        (size.width, size.height)
    }
}

#[test]
fn a_leaf_is_as_large_as_its_text_in_the_room_it_has() {
    let mut page = Page::new(2);
    page.show(0, paragraph("ab cd"));
    page.show(1, paragraph("ab cd"));
    page.set(1, "width", "20.5px");
    page.lay_out();
    // Four letters of 6 and a space of 3 on one line; and two lines of two letters.
    assert_eq!(page.size(0), (27.0, 10.0));
    assert_eq!(page.size(1).1, 20.0);
}

#[test]
fn a_box_is_as_tall_as_its_text_in_the_width_the_box_comes_to() {
    // Letters of 6 and spaces of 3: the last word is 66 long, and two lines hold the text beside it.
    for (stated, expected) in [
        (&[("width", "30px")][..], (66.0, 20.0)),
        (&[("width", "30px"), ("display", "block")], (30.0, 30.0)),
        (&[("width", "30px"), ("display", "grid")], (66.0, 20.0)),
        (&[("width", "30px"), ("flex-direction", "row")], (66.0, 20.0)),
    ] {
        let mut page = Page::new(2);
        let root = page.root.into();
        page.boxes.set(root, "display", "flex").unwrap();
        for (name, value) in stated {
            page.boxes.set(root, name, value).unwrap();
        }
        page.boxes.set(root, "height", "100px").unwrap();
        page.show(0, paragraph("aa bb cc wonderfully"));
        page.show(1, paragraph("a"));
        page.lay_out();
        assert_eq!(page.size(0), expected, "{stated:?}");
    }
}

#[test]
fn a_box_is_as_large_as_its_text_set_at_the_extent_it_is_answered_whatever_bounds_it() {
    let words = ["a", "ab", "abcd", "wonderfully", "abcdefghijklmn"];
    let fonts = Rc::new(RefCell::new(fonts()));
    let mut chance = fastrand::Rng::with_seed(7);
    for case in 0..400 {
        let mut page = Page::set_in(6, Rc::clone(&fonts));
        let root = page.root.into();
        let display = ["flex", "block", "grid"][chance.usize(..3)];
        page.boxes.set(root, "display", display).unwrap();
        page.boxes.set(root, "width", &format!("{}px", chance.u32(5..160))).unwrap();
        let mut shown = Vec::new();
        for index in 0..6 {
            let text: Vec<&str> = (0..chance.usize(1..8)).map(|_| words[chance.usize(..words.len())]).collect();
            let across = chance.usize(..4) > 0;
            let paragraph = if across { paragraph(&text.join(" ")) } else { columns(&text.join(" ")) };
            page.show(index, paragraph.clone());
            page.set(index, "flex-shrink", "0");
            let bound = ["", "max-width", "min-width", "padding", "align-self", "max-height"][chance.usize(..6)];
            let length = format!("{}px", chance.u32(1..90));
            match bound {
                "" => {}
                "align-self" => page.set(index, bound, "stretch"),
                "padding" => page.set(index, bound, "2.5px 1.25px"),
                "max-height" if across => {}
                _ => page.set(index, bound, &length),
            }
            shown.push((paragraph, bound));
        }
        for (leaf, extent) in page.lay_out() {
            let index = page.leaves.iter().position(|other| *other == leaf).unwrap();
            let (paragraph, bound) = shown[index].clone();
            let text = Paragraph { width: Some(extent), ..paragraph.clone() }.layout(&mut fonts.borrow_mut());
            let layout = page.boxes.layout(leaf.into()).unwrap();
            let (box_is, text_is) = if paragraph.writing_mode == WritingMode::HorizontalTb {
                (layout.size.height - layout.padding.top - layout.padding.bottom, text.height)
            } else if display == "flex" && matches!(bound, "" | "max-height") {
                (layout.size.width, text.width)
            } else {
                continue;
            };
            // Rounded to the grid, a box is less than a unit from what it was laid out as.
            assert!((box_is - text_is.ceil()).abs() < 1.0, "{case} {display} {bound}: {box_is} for {text_is}");
        }
    }
}

#[test]
fn a_leaf_with_no_text_held_is_the_callers_to_measure_and_may_set_text_in_the_same_fonts() {
    let mut page = Page::new(2);
    page.show(0, paragraph("ab"));
    let (fonts, theirs) = (Rc::clone(&page.fonts), page.leaves[1]);
    let mut asked = Vec::new();
    page.texts
        .compute(&mut page.boxes, page.root, Some(200.0), Some(100.0), |content, _, _| {
            asked.push(content);
            let set = paragraph("abc").layout(&mut fonts.borrow_mut());
            (set.width, 7.0)
        })
        .unwrap();
    assert!(!asked.is_empty() && asked.iter().all(|content| *content == theirs));
    assert_eq!((page.size(0), page.size(1)), ((12.0, 10.0), (18.0, 7.0)));
}

#[test]
fn a_layout_answers_the_extents_it_laid_texts_out_at_once_for_each_change() {
    let mut page = Page::new(2);
    page.show(0, paragraph("ab cd"));
    page.show(1, columns("ab"));
    page.set(0, "width", "45.5px");
    page.set(1, "height", "30.25px");
    let (across, down) = (page.leaves[0], page.leaves[1]);
    let mut answered = page.lay_out();
    answered.sort_by(|one, other| one.1.total_cmp(&other.1));
    // Before the boxes are rounded, along the lines of each.
    assert_eq!(answered, [(down, 30.25), (across, 45.5)]);
    assert_eq!(page.lay_out(), []);
    page.set(0, "width", "46px");
    assert_eq!(page.lay_out(), [(across, 46.0)]);
    // Another text at the same extent is another to set there.
    page.show(0, paragraph("ab ef"));
    assert_eq!(page.lay_out(), [(across, 46.0)]);
}

#[test]
fn a_page_after_edits_is_laid_out_as_a_page_made_so() {
    let described = [("ab cd", "20.5px"), ("a", "80px"), ("ab cd ab", "31px"), ("ab cd", "20.5px")];
    let mut kept = Page::new(1);
    for (text, width) in described {
        kept.show(0, paragraph(text));
        kept.set(0, "width", width);
        kept.lay_out();
        let mut fresh = Page::new(1);
        fresh.show(0, paragraph(text));
        fresh.set(0, "width", width);
        fresh.lay_out();
        assert_eq!(kept.size(0), fresh.size(0), "{text} {width}");
    }
    // Let go of, the leaf is the caller's again.
    kept.texts.let_go(kept.leaves[0]);
    kept.boxes.mark(kept.leaves[0].into()).unwrap();
    kept.texts
        .compute(&mut kept.boxes, kept.root, Some(200.0), Some(100.0), |_, known, _| (known.0.unwrap_or(1.0), 3.0))
        .unwrap();
    assert_eq!(kept.size(0).1, 3.0);
}

#[test]
fn a_font_that_is_registered_has_every_text_in_its_fonts_laid_out_again() {
    const FACE: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../../assets/fonts/Variable.ttf");
    let mut page = Page::new(2);
    let mut own = paragraph("ab");
    own.style.family = format!("'A Face Of Its Own', '{SANS}'");
    own.style.weight = 900.0;
    page.show(0, own);
    page.show(1, paragraph("ab cd"));
    page.set(1, "width", "45.5px");
    page.lay_out();
    assert_eq!(page.size(0), (12.0, 10.0));
    page.fonts.borrow_mut().register_file(FACE, Some("A Face Of Its Own")).unwrap();
    // Both are answered, as which text names the face is not told apart, and
    // the letters of the one that does are eight wide at that weight.
    let mut answered = page.lay_out();
    answered.sort_by(|one, other| one.1.total_cmp(&other.1));
    assert_eq!(answered, [(page.leaves[0], 16.0), (page.leaves[1], 45.5)]);
    assert_eq!(page.size(0), (16.0, 10.0));
    assert_eq!(page.lay_out(), []);
}

#[test]
fn a_size_kept_of_a_text_is_let_go_of_once_a_font_is_registered() {
    const FACE: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../../assets/fonts/Variable.ttf");
    let mut fonts = fonts();
    let mut own = paragraph("ab");
    own.style.family = format!("'A Face Of Another', '{SANS}'");
    own.style.weight = 900.0;
    let mut text = Text::new(own);
    assert_eq!(text.size(None, &mut fonts), (12.0, 10.0));
    fonts.register_file(FACE, Some("A Face Of Another")).unwrap();
    assert_eq!(text.size(None, &mut fonts), (16.0, 10.0));
}

#[test]
fn fonts_that_are_setting_another_text_are_refused() {
    let mut page = Page::new(1);
    page.show(0, paragraph("ab"));
    let fonts = Rc::clone(&page.fonts);
    let setting = fonts.borrow_mut();
    let refused =
        page.texts.compute(&mut page.boxes, page.root, Some(200.0), Some(100.0), |_, _, _| (0.0, 0.0)).unwrap_err();
    assert!(refused.message().contains("setting another text"));
    assert!(page.texts.busy());
    drop(setting);
    assert!(!page.texts.busy());
    page.boxes.mark(page.leaves[0].into()).unwrap();
    page.lay_out();
    assert_eq!(page.size(0), (12.0, 10.0));
}

#[test]
fn each_question_is_answered_by_the_text_set_at_the_length_it_leaves_a_line() {
    let fonts = &mut fonts();
    let (least, most) = (Extent::Least, Extent::Most);
    let mut across = Text::new(paragraph("ab cd"));
    let table = [
        ((None, None), (most, most), (27.0, 10.0)),
        ((None, None), (least, most), (12.0, 20.0)),
        ((None, None), (Extent::Within(20.5), most), (12.0, 20.0)),
        ((Some(20.5), None), (Extent::Within(20.5), most), (20.5, 20.0)),
        // A height that is decided says nothing of how lines run across.
        ((None, Some(5.0)), (most, Extent::Within(5.0)), (27.0, 10.0)),
        ((Some(40.5), Some(5.0)), (Extent::Within(40.5), Extent::Within(5.0)), (40.5, 10.0)),
    ];
    for (known, offered, expected) in table {
        assert_eq!(across.measure(known, offered, fonts), expected, "{known:?} {offered:?}");
    }

    let mut down = Text::new(columns("中中中"));
    let table = [
        ((None, None), (most, most), (10.0, 30.0)),
        ((None, None), (most, Extent::Within(20.5)), (20.0, 20.0)),
        ((None, Some(20.5)), (most, Extent::Within(20.5)), (20.0, 20.5)),
        ((Some(50.0), Some(30.5)), (Extent::Within(50.0), Extent::Within(30.5)), (10.0, 30.5)),
    ];
    for (known, offered, expected) in table {
        assert_eq!(down.measure(known, offered, fonts), expected, "{known:?} {offered:?}");
    }

    // Letters drawn together until they end before they start take no room.
    let mut together = paragraph("il");
    together.style.letter_spacing = -8.0;
    assert_eq!(Text::new(together).measure((None, None), (most, most), fonts), (0.0, 10.0));
}

#[test]
fn a_text_is_as_large_as_it_is_set_whichever_is_asked_first() {
    let fonts = &mut fonts();
    let plain = Paragraph { text_indent: TextIndent { length: 4.0, ..TextIndent::default() }, ..paragraph("ab cd efg h") };
    let texts = [
        plain.clone(),
        Paragraph { align: Align::Justify, ..plain.clone() },
        Paragraph { wrap: Wrap::Balance, ..plain.clone() },
        Paragraph { max_lines: Some(1), ellipsis: Some(".".into()), ..plain.clone() },
        Paragraph { text_box_trim: TextBoxTrim::TrimBoth, ..plain },
        columns("中中ab中"),
    ];
    for paragraph in texts {
        let (mut measured, mut set) = (Text::new(paragraph.clone()), Text::new(paragraph));
        for length in [30.0, 12.5, 200.0, 30.0] {
            let offered = (Extent::Within(length), Extent::Within(length));
            let size = measured.measure((None, None), offered, fonts);
            let fresh = set.set(Some(length), fonts);
            assert_eq!(size, (fresh.width.ceil(), fresh.height.ceil()), "{:?} {length}", set.paragraph());
            assert_eq!(set.measure((None, None), offered, fonts), size);
            assert_eq!(measured.set(Some(length), fonts), fresh);
        }
    }
}

#[test]
fn a_text_is_set_once_at_each_length_among_the_last_asked_for() {
    let fonts = &mut fonts();
    let mut text = Text::new(paragraph("ab cd"));
    let first = text.set(Some(20.5), fonts);
    for length in 0..15 {
        text.set(Some(30.0 + length as f32), fonts);
    }
    // Sixteen are kept, and one asked for again is the last to go.
    assert!(Arc::ptr_eq(&first, &text.set(Some(20.5), fonts)));
    for length in 0..16 {
        text.set(Some(60.0 + length as f32), fonts);
    }
    let again = text.set(Some(20.5), fonts);
    assert!(!Arc::ptr_eq(&first, &again));
    assert_eq!(first, again);
}

#[test]
fn a_leaf_as_narrow_as_it_goes_holds_the_widest_part_no_line_breaks_within() {
    let wide = |text: Paragraph| {
        let mut page = Page::new(1);
        page.show(0, text);
        page.set(0, "width", "min-content");
        page.lay_out();
        page.size(0).0
    };
    for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
        for (overflow_wrap, width) in
            [(OverflowWrap::Normal, 24.0), (OverflowWrap::BreakWord, 24.0), (OverflowWrap::Anywhere, 6.0)]
        {
            let mut text = Paragraph { wrap, ..paragraph("ab abcd") };
            text.style.overflow_wrap = overflow_wrap;
            assert_eq!(wide(text), width, "{wrap:?} {overflow_wrap:?}");
        }
    }
}
