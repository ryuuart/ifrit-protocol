//! Text shaped once and kept, so that setting it again shapes nothing.
//!
//! Shaping reads only a paragraph's text, its style, its spans, the
//! characters kept from a line's edges, the boxes in its lines and whether
//! it is set in columns; those six name a shaped text. Everything else a
//! paragraph says (its width, how it wraps, its flow, its alignment and
//! indent, its limits) is applied when the shaped text is broken into
//! lines, which is done afresh every time it is set.

use std::collections::{BTreeMap, HashMap};
use std::hash::{DefaultHasher, Hash, Hasher};

use parley::{Alignment, AlignmentOptions, IndentOptions};
use sigil_core::Color;

use crate::Kinsoku;
use crate::over_parley::paragraph::Ink;
use crate::over_parley::wrap::{Piece, pieces};
use crate::over_parley::{Fonts, InlineBox, LineHeight, Paragraph, Partial, Span, Style};

/// How much the kept texts of one [`Fonts`] may weigh together, in the
/// units a kept text is weighed in. A behavioural constant: it bounds the
/// memory kept, and the texts past it are shaped again when next set.
const BUDGET: usize = 200_000;

/// What a kept text weighs besides its text's bytes: its share of what
/// every kept text holds whatever its length. A behavioural constant: it
/// makes many short texts weigh more than their bytes alone.
const SHARE: usize = 64;

/// A text shaped, with no lines yet, and the table of its pieces once
/// something has asked for it.
pub(crate) struct Shaped {
    pub(crate) layout: parley::Layout<Ink>,
    pieces: Option<Vec<Piece>>,
}

impl Shaped {
    /// The shaped text and the table of its pieces, measured now if it has
    /// not been yet.
    ///
    /// The table is measured with no alignment and no indent set, so it is
    /// the same whatever the paragraph that asks says of either: the line
    /// choosers add the indent themselves. Measuring leaves the layout with
    /// neither set, so the caller sets them again before breaking lines.
    pub(crate) fn measured(&mut self, text: &str) -> (&mut parley::Layout<Ink>, &[Piece]) {
        let Self { layout, pieces: table } = self;
        let table = table.get_or_insert_with(|| {
            layout.set_alignment(Alignment::Start, AlignmentOptions::default());
            layout.set_text_indent(0.0, IndentOptions::default());
            pieces(layout, text)
        });
        (layout, table)
    }
}

/// What shaping reads of a paragraph, owned, so a kept text can be
/// confirmed to be the one asked for.
struct Name {
    text: String,
    style: Style,
    spans: Vec<Span>,
    kinsoku: Kinsoku,
    inline_boxes: Vec<InlineBox>,
    vertical: bool,
}

impl Name {
    fn of(paragraph: &Paragraph) -> Self {
        Self {
            text: paragraph.text.clone(),
            style: paragraph.style.clone(),
            spans: paragraph.spans.clone(),
            kinsoku: paragraph.kinsoku.clone(),
            inline_boxes: paragraph.inline_boxes.clone(),
            vertical: paragraph.writing_mode.is_vertical(),
        }
    }

    /// Whether `paragraph` shapes as this name says: every input equal,
    /// numbers by their bits.
    fn is(&self, paragraph: &Paragraph) -> bool {
        self.text == paragraph.text
            && self.kinsoku == paragraph.kinsoku
            && self.inline_boxes == paragraph.inline_boxes
            && self.vertical == paragraph.writing_mode.is_vertical()
            && exact_style(&self.style) == exact_style(&paragraph.style)
            && self.spans.len() == paragraph.spans.len()
            && self.spans.iter().zip(&paragraph.spans).all(|(kept, asked)| exact_span(kept) == exact_span(asked))
    }

    fn weight(&self) -> usize {
        self.text.len() + SHARE
    }
}

/// A hash of what shaping reads of `paragraph`, numbers by their bits.
fn hash_of(paragraph: &Paragraph) -> u64 {
    let mut hasher = DefaultHasher::new();
    paragraph.text.hash(&mut hasher);
    paragraph.kinsoku.hash(&mut hasher);
    for object in &paragraph.inline_boxes {
        (object.width.to_bits(), object.height.to_bits()).hash(&mut hasher);
    }
    paragraph.writing_mode.is_vertical().hash(&mut hasher);
    exact_style(&paragraph.style).hash(&mut hasher);
    paragraph.spans.len().hash(&mut hasher);
    for span in &paragraph.spans {
        exact_span(span).hash(&mut hasher);
    }
    hasher.finish()
}

/// Every property of a style as a value that hashes and compares exactly.
/// Naming every field means a property added to [`Style`] is not
/// forgotten here.
fn exact_style(style: &Style) -> impl Hash + Eq + '_ {
    let Style {
        family,
        size,
        weight,
        italic,
        stretch,
        line_height,
        letter_spacing,
        word_spacing,
        variations,
        font_optical_sizing,
        font_kerning,
        features,
        text_spacing_trim,
        lang,
        line_break,
        text_orientation,
        // What is set across a column is shaped apart, and the text it is
        // left out of is another text.
        text_combine_upright: _,
        font_smooth,
        color,
        underline,
        strikethrough,
    } = style;
    (
        (family.as_str(), size.to_bits(), weight.to_bits(), *italic, stretch.to_bits()),
        (exact_line_height(*line_height), letter_spacing.to_bits(), word_spacing.to_bits()),
        (variations.as_str(), *font_optical_sizing, *font_kerning, features.as_str(), *text_spacing_trim),
        (lang.as_str(), *line_break, *text_orientation, *font_smooth, exact_color(*color), *underline, *strikethrough),
    )
}

/// Every property of a span as a value that hashes and compares exactly.
fn exact_span(span: &Span) -> impl Hash + Eq + '_ {
    let Partial {
        family,
        size,
        weight,
        italic,
        stretch,
        line_height,
        letter_spacing,
        word_spacing,
        variations,
        font_optical_sizing,
        font_kerning,
        features,
        text_spacing_trim,
        lang,
        line_break,
        text_orientation,
        // What is set across a column is shaped apart, and the text it is
        // left out of is another text.
        text_combine_upright: _,
        font_smooth,
        color,
        underline,
        strikethrough,
    } = &span.style;
    (
        (span.range.start, span.range.end),
        (family.as_deref(), size.map(f32::to_bits), weight.map(f32::to_bits), *italic, stretch.map(f32::to_bits)),
        (line_height.map(exact_line_height), letter_spacing.map(f32::to_bits), word_spacing.map(f32::to_bits)),
        (variations.as_deref(), *font_optical_sizing, *font_kerning, features.as_deref()),
        (*text_spacing_trim, lang.as_deref(), *line_break, *text_orientation, *font_smooth),
        (color.map(exact_color), *underline, *strikethrough),
    )
}

fn exact_line_height(height: LineHeight) -> (u8, u32) {
    match height {
        LineHeight::Normal => (0, 0),
        LineHeight::Multiple(multiple) => (1, multiple.to_bits()),
        LineHeight::Length(length) => (2, length.to_bits()),
    }
}

fn exact_color(color: Color) -> [u32; 4] {
    [color.r.to_bits(), color.g.to_bits(), color.b.to_bits(), color.a.to_bits()]
}

/// A shaped text in the store, under its name, with when it was last put
/// back.
struct Kept {
    name: Name,
    shaped: Shaped,
    used: u64,
}

/// A shaped text taken out of the store, to be put back once set.
struct Taken {
    hash: u64,
    name: Name,
    shaped: Shaped,
}

/// The shaped texts one [`Fonts`] keeps, least recently used first to go
/// once they weigh more than the budget.
#[derive(Default)]
pub(crate) struct Store {
    kept: HashMap<u64, Vec<Kept>>,
    /// The hash every kept text is under, by when it was last put back.
    /// Its first entry is the least recently used, so letting one go reads
    /// one entry however many texts are kept.
    order: BTreeMap<u64, u64>,
    /// What the kept texts weigh together.
    weight: usize,
    /// Counts every putting back, so a later one has a larger `used`.
    clock: u64,
    /// How many texts the store has shaped.
    #[cfg(test)]
    pub(crate) built: usize,
}

impl Store {
    /// The kept text `paragraph` names, removed from the store.
    fn take(&mut self, hash: u64, paragraph: &Paragraph) -> Option<Taken> {
        // 1. The texts whose name hashes alike.
        let bucket = self.kept.get_mut(&hash)?;
        // 2. Of those, the one whose name is exactly the paragraph's.
        let at = bucket.iter().position(|kept| kept.name.is(paragraph))?;
        let kept = bucket.swap_remove(at);
        if bucket.is_empty() {
            self.kept.remove(&hash);
        }
        self.order.remove(&kept.used);
        self.weight -= kept.name.weight();
        Some(Taken {
            hash,
            name: kept.name,
            shaped: kept.shaped,
        })
    }

    /// Keeps `taken` as the most recently used, and lets the least
    /// recently used go until the store is within its budget.
    fn put(&mut self, taken: Taken) {
        let weight = taken.name.weight();
        // 1. A text heavier than the whole budget would push out
        //    everything and still not fit: it is not kept.
        if weight > BUDGET {
            return;
        }
        // 2. Keep it, newest of all.
        self.clock += 1;
        self.weight += weight;
        self.kept.entry(taken.hash).or_default().push(Kept {
            name: taken.name,
            shaped: taken.shaped,
            used: self.clock,
        });
        self.order.insert(self.clock, taken.hash);
        // 3. While the store weighs too much, the text used longest ago
        //    goes. The text just kept is the newest, so it is never the
        //    one to go.
        while self.weight > BUDGET {
            let Some((used, hash)) = self.order.pop_first() else {
                break;
            };
            let Some(bucket) = self.kept.get_mut(&hash) else {
                continue;
            };
            if let Some(at) = bucket.iter().position(|kept| kept.used == used) {
                let gone = bucket.swap_remove(at);
                self.weight -= gone.name.weight();
            }
            if bucket.is_empty() {
                self.kept.remove(&hash);
            }
        }
    }
}

impl Fonts {
    /// Hands `work` the text of `paragraph` shaped, with the paragraph's
    /// alignment and indent set on it and no lines yet, and keeps it
    /// afterwards for the next setting of the same text.
    ///
    /// The shaped text is taken out of the store, or shaped when the store
    /// has none, and is put back once `work` is done with it, so nothing is
    /// borrowed from the store while lines are broken.
    pub(crate) fn shaped<R>(&mut self, paragraph: &Paragraph, work: impl FnOnce(&mut Shaped) -> R) -> R {
        let hash = hash_of(paragraph);
        let mut taken = match self.kept.take(hash, paragraph) {
            Some(taken) => taken,
            None => {
                #[cfg(test)]
                {
                    self.kept.built += 1;
                }
                Taken {
                    hash,
                    name: Name::of(paragraph),
                    shaped: Shaped {
                        layout: paragraph.shape(&mut self.context, &mut self.scratch),
                        pieces: None,
                    },
                }
            }
        };
        paragraph.arrange(&mut taken.shaped.layout);
        let result = work(&mut taken.shaped);
        self.kept.put(taken);
        result
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::{Rect, Shape};

    use super::{BUDGET, Kinsoku};
    use crate::over_parley::{
        Align, Block, Exclusions, Fonts, HangingPunctuation, Layout, LineHeight, Paragraph, Partial, Span, Style, TextBoxTrim,
        Wrap, WritingMode,
    };

    /// A face of Latin letters, and one of a Han character and a kana, with
    /// the Latin face the default.
    fn fonts() -> Fonts {
        crate::over_parley::testing::fonts()
    }

    fn style() -> Style {
        Style {
            family: crate::over_parley::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(1.2),
            ..Style::default()
        }
    }

    /// Where a setting puts its lines.
    #[derive(Clone, Copy, Debug)]
    enum Into {
        Width,
        Block(f32),
        Exclusions,
    }

    fn set(paragraph: &Paragraph, into: Into, fonts: &mut Fonts) -> Layout {
        match into {
            Into::Width => paragraph.layout(fonts),
            Into::Block(height) => paragraph.layout_in(
                fonts,
                &mut Block {
                    width: paragraph.width.unwrap_or(100.0),
                    height: Some(height),
                },
            ),
            Into::Exclusions => {
                let mut flow = Exclusions::new(paragraph.width.unwrap_or(100.0), None);
                flow.exclude(&Rect::new(30.0, 6.0, 55.0, 40.0).to_path(0.1), 2.0);
                paragraph.layout_in(fonts, &mut flow)
            }
        }
    }

    /// `kept` with each run's face taken from `fresh`, once the two faces
    /// are seen to hold the same bytes: two collections find the same
    /// file as two faces of their own.
    fn same_faces(mut kept: Layout, fresh: &Layout) -> Layout {
        if kept.runs.len() == fresh.runs.len() {
            for (run, other) in kept.runs.iter_mut().zip(&fresh.runs) {
                let (a, b) = (&run.glyphs.font, &other.glyphs.font);
                if a.data.as_ref() == b.data.as_ref() && a.index == b.index {
                    run.glyphs.font = b.clone();
                }
            }
        }
        kept
    }

    /// Settings of a few texts, each after one that could leave behind what
    /// it must not see: justification, an indent, a hanging indent, a table
    /// of pieces measured under another indent, a flow's line positions, a
    /// limit, the shortened texts an ellipsis is tried with.
    fn settings() -> Vec<(Paragraph, Into)> {
        let hyphenated = crate::over_parley::hyphenate(
            "Anfractuous extensive typography considers hyphenation carefully, distributing \
             syllables across consecutive lines.\nA second paragraph follows it here.",
            "en-us",
        )
        .unwrap();
        let plain = hyphenated.replace(crate::over_parley::SOFT_HYPHEN, "");
        let base = Paragraph {
            width: Some(90.0),
            ..Paragraph::new(hyphenated.as_str(), style())
        };
        let red = Span {
            range: 3..30,
            style: Partial {
                color: Some(sigil_core::Color::rgb(1.0, 0.0, 0.0)),
                weight: Some(700.0),
                ..Partial::default()
            },
        };
        let with = |change: &dyn Fn(&mut Paragraph)| {
            let mut paragraph = base.clone();
            change(&mut paragraph);
            paragraph
        };
        vec![
            (with(&|p| p.align = Align::Justify), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.width = Some(140.0)), Into::Width),
            (with(&|p| (p.wrap, p.indent, p.hanging) = (Wrap::Pretty, -40.0, true)), Into::Width),
            (with(&|p| (p.wrap, p.indent) = (Wrap::Pretty, 12.0)), Into::Width),
            (with(&|p| (p.wrap, p.align) = (Wrap::Pretty, Align::Center)), Into::Width),
            (with(&|p| (p.wrap, p.indent, p.hanging, p.align) = (Wrap::Balance, 12.0, true, Align::End)), Into::Width),
            (with(&|p| (p.indent, p.hanging) = (12.0, true)), Into::Width),
            (with(&|p| p.wrap = Wrap::Pretty), Into::Width),
            (with(&|p| (p.wrap, p.align) = (Wrap::Pretty, Align::Justify)), Into::Width),
            (with(&|p| p.wrap = Wrap::Balance), Into::Width),
            (with(&|p| p.align = Align::Justify), Into::Exclusions),
            (base.clone(), Into::Exclusions),
            (base.clone(), Into::Width),
            (with(&|p| p.ellipsis = Some("…".into())), Into::Block(40.0)),
            (base.clone(), Into::Block(40.0)),
            (with(&|p| (p.max_lines, p.ellipsis) = (Some(3), Some("...".into()))), Into::Width),
            (with(&|p| p.max_lines = Some(3)), Into::Width),
            (with(&|p| (p.wrap, p.max_lines, p.ellipsis) = (Wrap::Pretty, Some(2), Some("...".into()))), Into::Width),
            (with(&|p| p.paragraph_spacing = 5.0), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.width = None), Into::Width),
            (with(&|p| p.writing_mode = WritingMode::VerticalRl), Into::Width),
            (with(&|p| p.writing_mode = WritingMode::VerticalLr), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| p.spans = vec![red.clone()]), Into::Width),
            (base.clone(), Into::Width),
            (with(&|p| (p.text, p.wrap) = (plain.clone(), Wrap::Pretty)), Into::Width),
            (with(&|p| p.wrap = Wrap::Pretty), Into::Width),
            (with(&|p| (p.text, p.writing_mode, p.width) = ("中あ中 ab中あ".into(), WritingMode::VerticalRl, Some(25.0))), Into::Width),
            (with(&|p| (p.text, p.width) = ("中あ中 ab中あ".into(), Some(25.0))), Into::Width),
            (with(&|p| p.align = Align::Justify), Into::Width),
        ]
    }

    #[test]
    fn a_kept_text_sets_as_a_text_shaped_afresh() {
        let mut kept = fonts();
        for (index, (paragraph, into)) in settings().iter().enumerate() {
            let again = set(paragraph, *into, &mut kept);
            let fresh = set(paragraph, *into, &mut fonts());
            assert!(!fresh.lines.is_empty(), "setting {index} sets nothing");
            assert_eq!(same_faces(again, &fresh), fresh, "setting {index}: {into:?}");
        }
    }

    #[test]
    fn a_text_measures_as_large_as_it_is_set() {
        let texts = [
            "Signal steady, and level",
            "\u{5e9}\u{5dc}\u{5d5}\u{5dd} \u{5e2}\u{5d5}\u{5dc}\u{5dd} abc 12",
            "\u{627}\u{644}\u{633}\u{644}\u{627}\u{645} \u{639}\u{644}\u{64a}\u{643}\u{645}",
            "\u{4e2d}\u{6587}\u{6392}\u{7248}\u{3002}\u{4e2d}\u{3042}\u{4e2d}",
            "\u{e2a}\u{e27}\u{e31}\u{e2a}\u{e14}\u{e35}\u{e0a}\u{e32}\u{e27}\u{e42}\u{e25}\u{e01}",
            "two lines\nand a break at the end \n",
            "trailing   ",
            "",
        ];
        let aligned = [Align::Start, Align::Center, Align::End, Align::Left, Align::Right].into_iter().flat_map(|align| {
            texts.map(|text| Paragraph { align, indent: 4.0, ..Paragraph::new(text, style()) })
        });
        let mut kept = fonts();
        let mut unread = 0;
        for paragraph in settings().into_iter().map(|(paragraph, _)| paragraph).chain(aligned) {
            for width in [Some(0.0), Some(33.3), Some(90.0), None] {
                let paragraph = Paragraph { width, ..paragraph.clone() };
                let measured = paragraph.measure(&mut kept);
                let set = paragraph.layout(&mut fonts());
                if let Some((width, height)) = measured {
                    assert_eq!(
                        (width.to_bits(), height.to_bits()),
                        (set.width.to_bits(), set.height.to_bits()),
                        "{paragraph:?}"
                    );
                    unread += 1;
                }
            }
        }
        // Every one of the plain texts and more is answered with no glyph
        // read, and what only the setting knows is not answered.
        assert!(unread >= 5 * texts.len() * 4, "{unread}");
        let base = Paragraph { width: Some(40.0), ..Paragraph::new("aaa bbb ccc ddd", style()) };
        assert!(base.measure(&mut kept).is_some());
        assert!(Paragraph { max_lines: Some(2), ..base.clone() }.measure(&mut kept).is_some());
        for paragraph in [
            Paragraph { align: Align::Justify, ..base.clone() },
            Paragraph { text_align_last: Some(Align::Justify), ..base.clone() },
            Paragraph { max_lines: Some(1), ..base.clone() },
            Paragraph { text_box_trim: TextBoxTrim::TrimEnd, ..base.clone() },
            Paragraph { wrap: Wrap::Pretty, ..base.clone() },
            Paragraph { hanging_punctuation: HangingPunctuation { last: true, ..HangingPunctuation::default() }, ..base.clone() },
            Paragraph { paragraph_spacing: 3.0, ..base.clone() },
            Paragraph { line_margin: (1.0, 0.0), ..base.clone() },
            Paragraph { writing_mode: WritingMode::VerticalRl, ..base },
        ] {
            assert_eq!(paragraph.measure(&mut kept), None, "{paragraph:?}");
        }
    }

    #[test]
    fn a_text_is_shaped_again_only_when_what_shaping_reads_changes() {
        let mut fonts = fonts();
        let base = Paragraph::new("aaa bbb ccc ddd eee", style());
        let built = |paragraph: Paragraph, fonts: &mut Fonts| {
            paragraph.layout(fonts);
            fonts.kept.built
        };
        // The same text at three widths, wrapped every way, aligned and
        // indented every way, is shaped once.
        assert_eq!(built(Paragraph { width: Some(40.0), ..base.clone() }, &mut fonts), 1);
        assert_eq!(built(Paragraph { width: Some(80.0), ..base.clone() }, &mut fonts), 1);
        assert_eq!(built(Paragraph { width: Some(120.0), wrap: Wrap::Pretty, ..base.clone() }, &mut fonts), 1);
        let arranged = Paragraph {
            width: Some(60.0),
            wrap: Wrap::Balance,
            align: Align::Justify,
            indent: 5.0,
            hanging: true,
            ..base.clone()
        };
        assert_eq!(built(arranged, &mut fonts), 1);
        // Another text, style, span or writing mode is shaped again.
        assert_eq!(built(Paragraph { text: "aaa bbb ccc ddd eeE".into(), ..base.clone() }, &mut fonts), 2);
        let mut bigger = base.clone();
        bigger.style.size = 11.0;
        assert_eq!(built(bigger, &mut fonts), 3);
        let mut recoloured = base.clone();
        recoloured.style.color = sigil_core::Color::rgb(0.0, 0.0, 1.0);
        assert_eq!(built(recoloured, &mut fonts), 4);
        let spanned = Paragraph {
            spans: vec![Span {
                range: 0..3,
                style: Partial {
                    italic: Some(true),
                    ..Partial::default()
                },
            }],
            ..base.clone()
        };
        assert_eq!(built(spanned, &mut fonts), 5);
        let upright = Paragraph {
            writing_mode: WritingMode::VerticalRl,
            ..base.clone()
        };
        assert_eq!(built(upright.clone(), &mut fonts), 6);
        // Columns that stack the other way shape as columns do.
        assert_eq!(built(Paragraph { writing_mode: WritingMode::VerticalLr, ..upright }, &mut fonts), 6);
        assert_eq!(built(base.clone(), &mut fonts), 6);
        // Characters kept from a line's start take breaks away.
        let kept = Paragraph {
            kinsoku: Kinsoku::new("b".chars(), "".chars()),
            ..base.clone()
        };
        assert_eq!(built(kept, &mut fonts), 7);
    }

    #[test]
    fn the_store_keeps_within_its_budget_and_lets_the_least_recently_used_go() {
        let mut fonts = fonts();
        // Each text weighs a quarter of the budget.
        let quarter = |letter: char| {
            let mut text = String::new();
            while text.len() + super::SHARE + 4 <= BUDGET / 4 {
                text.push_str(&format!("{letter}{letter}{letter} "));
            }
            while text.len() + super::SHARE < BUDGET / 4 {
                text.push(letter);
            }
            Paragraph::new(text, style())
        };
        let (a, b, c, d, e) = (quarter('a'), quarter('b'), quarter('c'), quarter('d'), quarter('e'));
        let built = |paragraph: &Paragraph, fonts: &mut Fonts| {
            paragraph.layout(fonts);
            (fonts.kept.built, fonts.kept.weight)
        };
        for paragraph in [&a, &b, &c, &d] {
            built(paragraph, &mut fonts);
        }
        assert_eq!(built(&a, &mut fonts), (4, BUDGET));
        // A fifth pushes out the one used longest ago, which is `b`.
        assert_eq!(built(&e, &mut fonts), (5, BUDGET));
        for paragraph in [&a, &c, &d, &e] {
            assert_eq!(built(paragraph, &mut fonts), (5, BUDGET));
        }
        assert_eq!(built(&b, &mut fonts).0, 6);
        // A text heavier than the whole budget is shaped every time and
        // pushes nothing out.
        let heavy = Paragraph::new("f".repeat(BUDGET), style());
        assert_eq!(built(&heavy, &mut fonts).0, 7);
        assert_eq!(built(&heavy, &mut fonts).0, 8);
        assert_eq!(built(&b, &mut fonts), (8, BUDGET));
    }
}
