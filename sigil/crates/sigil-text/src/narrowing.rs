//! Letters made narrower or wider than their face draws them, as a face with
//! no axis for its width is condensed.
//!
//! The shaper gives a letter the advance its face has, and breaks and places
//! lines by those. So how much a line is narrower for its letters is kept apart
//! from what the shaper says of it: it is counted as the lines are fitted, and
//! taken from the room of each letter as the lines are read.

use std::ops::Range;

use icu_properties::props::{DefaultIgnorableCodePoint, Script};
use icu_properties::{CodePointMapData, CodePointSetData};
use parley::PositionedLayoutItem;
use sigil_picture::kurbo::Affine;

use crate::Paragraph;
use crate::paragraph::Ink;

/// `scale` where it is one a letter can be drawn at.
pub(crate) fn drawable(scale: f32) -> f32 {
    if scale.is_finite() { scale.max(0.0) } else { 1.0 }
}

impl Paragraph {
    /// Whether any of the text is set in letters of another width than their
    /// face's.
    pub(crate) fn has_scaled_letters(&self) -> bool {
        let scales = |scale: f32| drawable(scale) != 1.0;
        scales(self.style.horizontal_scale) || self.spans.iter().any(|span| span.style.horizontal_scale.is_some_and(scales))
    }
}

/// How much wider `cluster` is for being narrowed or widened, less than zero
/// where it is narrowed, when `spaced` of its advance is spacing, which stays
/// as it is. So does a character that stands in a column, which advances down
/// it.
pub(crate) fn widened(cluster: &parley::Cluster<'_, Ink>, upright: bool, spaced: f32) -> f32 {
    let scale = cluster.style().brush.scale;
    if upright || scale == 1.0 {
        return 0.0;
    }
    let mut glyphs = cluster.glyphs().peekable();
    // The later letters of a ligature have no glyph, and no room of their own.
    if glyphs.peek().is_none() {
        return 0.0;
    }
    (glyphs.map(|glyph| glyph.advance).sum::<f32>() - spaced) * (scale - 1.0)
}

/// How much wider the letters of one line are for being narrowed or widened.
#[derive(Default)]
pub(crate) struct Widened {
    /// Each cluster by the byte it starts at, in the order of the text.
    clusters: Vec<(usize, f32)>,
    /// All that the line is wider, but for the white space that hangs off its
    /// end, and that.
    pub set: f32,
    pub hanging: f32,
}

impl Widened {
    /// Of the letters set on `line`, which is of `text`.
    pub(crate) fn of(line: &parley::Line<'_, Ink>, text: &str) -> Self {
        let mut clusters = Vec::new();
        for run in line.runs() {
            let joins = is_cursive(text, run.text_range());
            clusters.extend(run.clusters().map(|cluster| (cluster.text_range().start, cluster, run.is_upright(), joins)));
        }
        clusters.sort_by_key(|(start, ..)| *start);
        // 1. Which of them hang, and what a space is opened by where the line
        //    is justified. The shaper opens every space but one that hangs or
        //    ends what does not, and counts it in no width of the line's.
        let metrics = line.metrics();
        let mut left = metrics.hanging_advance;
        let hanging = clusters.iter().rev().take_while(|(_, cluster, ..)| {
            let hangs = left > 0.001;
            left -= cluster.advance();
            hangs
        });
        let set = clusters.len() - hanging.count();
        let opens = |index: usize| index + 1 < set && clusters[index].1.is_space_or_nbsp();
        let boxes = line.items().map(|item| if let PositionedLayoutItem::InlineBox(object) = item { object.width } else { 0.0 });
        let opened = clusters.iter().map(|(_, cluster, ..)| cluster.advance()).sum::<f32>() + boxes.sum::<f32>() - metrics.advance;
        let opened = opened / (0..set).filter(|index| opens(*index)).count().max(1) as f32;
        // 2. How wide each is without its spacing.
        let mut widened = Self::default();
        for (index, (start, cluster, upright, joins)) in clusters.iter().enumerate() {
            let ink = &cluster.style().brush;
            let first = text[*start..].chars().next().unwrap_or_default();
            let is_space = cluster.is_space_or_nbsp();
            let mut spaced = if opens(index) { opened } else { 0.0 };
            if is_space {
                spaced += ink.word_spacing;
            }
            if is_spaced(first) && (is_space || !joins) {
                spaced += ink.letter_spacing;
            }
            let by = self::widened(cluster, *upright, spaced);
            widened.clusters.push((*start, by));
            *(if index < set { &mut widened.set } else { &mut widened.hanging }) += by;
        }
        widened
    }

    pub(crate) fn clusters(&self) -> &[(usize, f32)] {
        &self.clusters
    }

    /// How much wider the cluster at a byte is.
    pub(crate) fn at(&self, byte: usize) -> f32 {
        self.clusters.binary_search_by_key(&byte, |(start, _)| *start).map_or(0.0, |found| self.clusters[found].1)
    }
}

/// Whether letter spacing is put after `character`: not after one that shows
/// nothing of its own, nor after one that ends a line.
fn is_spaced(character: char) -> bool {
    !matches!(character, '\n'..='\r' | '\u{85}' | '\u{2028}' | '\u{2029}')
        && !CodePointSetData::new::<DefaultIgnorableCodePoint>().contains(character)
}

/// Whether the bytes in `run`, which are of one script, are of one whose
/// letters join, which are not spaced apart. Characters of every script, as
/// digits are, are of that of the text before them, or where there is none of
/// that after them.
fn is_cursive(text: &str, run: Range<usize>) -> bool {
    const JOINING: [Script; 7] = [
        Script::Arabic,
        Script::HanifiRohingya,
        Script::Mandaic,
        Script::Mongolian,
        Script::Nko,
        Script::PhagsPa,
        Script::Syriac,
    ];
    let script = |character| {
        let script = CodePointMapData::<Script>::new().get(character);
        (script != Script::Common && script != Script::Inherited).then_some(script)
    };
    let own = text[run.clone()].chars().find_map(script);
    let own = own.or_else(|| text[..run.start].chars().rev().find_map(script));
    own.or_else(|| text[run.end..].chars().find_map(script)).is_some_and(|script| JOINING.contains(&script))
}

/// What draws a glyph at `scale` of its width about its own origin, over
/// what slants it.
pub(crate) fn drawn_at(scale: f32, slant: Option<Box<Affine>>) -> Option<Box<Affine>> {
    if scale == 1.0 {
        return slant;
    }
    let narrowed = Affine::scale_non_uniform(f64::from(scale), 1.0);
    Some(slant.map_or(narrowed, |slant| narrowed * *slant).into())
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use crate::testing::{HAN_THEN_SANS, SANS, fonts};
    use crate::{
        Align, Block, FontStyle, Glyph, InlineBox, Kerning, Layout, OBJECT, OverflowWrap, Paragraph, Partial, ShapedParagraph, Span, Style,
        TabSize, TextIndent, WhiteSpaceCollapse, Wrap, WritingMode,
    };

    /// Letters are six wide and a space three, before they are narrowed.
    fn paragraph(text: &str, horizontal_scale: f32) -> Paragraph {
        Paragraph::new(text, Style { family: SANS.into(), size: 10.0, horizontal_scale, ..Style::default() })
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut fonts())
    }

    fn near(found: &[f32], expected: &[f32]) {
        let close = found.len() == expected.len() && found.iter().zip(expected).all(|(a, b)| (a - b).abs() < 0.01);
        assert!(close, "{found:?} is not {expected:?}");
    }

    fn of(layout: &Layout, what: impl Fn(&Glyph) -> f32) -> Vec<f32> {
        layout.glyphs().iter().map(what).collect()
    }

    #[test]
    fn letters_and_their_advances_are_narrowed_and_no_height_is() {
        let (plain, narrow) = (set(&paragraph("ab c", 1.0)), set(&paragraph("ab c", 0.8)));
        near(&of(&narrow, |glyph| glyph.advance), &[4.8, 4.8, 2.4, 4.8]);
        near(&of(&narrow, |glyph| glyph.x), &[0.0, 4.8, 9.6, 12.0]);
        near(&[narrow.width, narrow.lines[0].width], &[16.8, 16.8]);
        assert_eq!((narrow.height, narrow.lines[0].baseline), (plain.height, plain.lines[0].baseline));
        let (own, drawn) = (plain.glyph_outline(0, 1).unwrap().bounding_box(), narrow.glyph_outline(0, 1).unwrap().bounding_box());
        assert!((drawn.x0 - own.x0 * 0.8).abs() < 1e-3 && (drawn.x1 - own.x1 * 0.8).abs() < 1e-3, "{drawn:?} {own:?}");
        assert_eq!((drawn.y0, drawn.y1), (own.y0, own.y1));
        // The letters are drawn as wide as that, not only outlined.
        let mut picture = sigil_picture::Picture::new();
        set(&paragraph("H", 0.5)).draw(&mut picture, sigil_picture::kurbo::Affine::scale(10.0));
        let image = sigil_picture::cpu::render(&picture, 60.0, 130.0, &sigil_picture::cpu::Options::default()).unwrap();
        let inked = (0..image.width()).rev().find(|x| (0..image.height()).any(|y| image.pixel(*x, y)[3] > 127)).unwrap();
        assert!(inked < 30, "{inked}");
        // Wider as well, and one no letter can be drawn at is none.
        near(&[set(&paragraph("ab", 1.5)).width], &[18.0]);
        for scale in [f32::NAN, f32::INFINITY] {
            assert_eq!(set(&paragraph("ab", scale)).width, 12.0);
        }
        assert_eq!(set(&paragraph("ab", -1.0)).width, 0.0);
    }

    #[test]
    fn spacing_is_as_wide_as_it_is_stated_and_a_slanted_letter_leans_as_much_less() {
        let mut own = paragraph("a b", 0.5);
        (own.style.letter_spacing, own.style.word_spacing) = (1.0, 2.0);
        near(&of(&set(&own), |glyph| glyph.advance), &[4.0, 4.5, 4.0]);
        let mut own = paragraph("H", 0.5);
        own.style.font_style = FontStyle::Italic;
        let transform = set(&own).runs[0].glyphs.glyph_transform.as_ref().unwrap().as_coeffs();
        let leans = -14.0_f64.to_radians().tan();
        assert!((transform[0] - 0.5).abs() < 1e-6 && (transform[2] - leans * 0.5).abs() < 1e-6, "{transform:?}");
        // A pair kerned by its outlines is brought as much less together.
        let kerned = |scale| {
            let mut own = paragraph("AVA", scale);
            (own.style.family, own.style.font_kerning) = ("Sigil Instrument Optical".into(), Kerning::Optical);
            set(&own).width
        };
        near(&[kerned(0.5)], &[kerned(1.0) / 2.0]);
        // A ligature is one glyph over three letters.
        near(&[set(&paragraph("affia", 0.8)).width], &[set(&paragraph("affia", 1.0)).width * 0.8]);
    }

    /// The family named here is one a Mac has.
    #[cfg(target_os = "macos")]
    #[test]
    fn text_whose_letters_join_has_only_its_spaces_spaced_and_those_stay_as_wide() {
        let advances = |scale, spacing| {
            let mut own = paragraph("\u{633}\u{644} 12, \u{633}4", scale);
            (own.style.family, own.style.letter_spacing) = ("Geeza Pro".into(), spacing);
            of(&set(&own), |glyph| glyph.advance)
        };
        let (plain, spaced) = (advances(1.0, 0.0), advances(1.0, 1.0));
        let expected: Vec<f32> = plain.iter().zip(&spaced).map(|(own, spaced)| own * 0.5 + (spaced - own)).collect();
        near(&advances(0.5, 1.0), &expected);
    }

    #[test]
    fn lines_break_and_stand_by_the_width_of_the_narrowed_letters() {
        // Nine wide a word and its space, where it is fifteen unnarrowed.
        let text = "aa bb cc dd ee";
        let lines = |own: &Paragraph| -> Vec<std::ops::Range<usize>> { set(own).lines.iter().map(|line| line.text.clone()).collect() };
        let narrow = Paragraph { width: Some(27.0), ..paragraph(text, 0.6) };
        let plain = Paragraph { width: Some(45.0), ..paragraph(text, 1.0) };
        assert_eq!(lines(&narrow), [0..9, 9..14]);
        for wrap in [Wrap::Wrap, Wrap::Balance, Wrap::Pretty] {
            assert_eq!(lines(&Paragraph { wrap, ..narrow.clone() }), lines(&Paragraph { wrap, ..plain.clone() }), "{wrap:?}");
        }
        // Everywhere a line may stand, each is the plain one made as much
        // narrower.
        let shapes = |align| {
            [
                Paragraph { align, ..narrow.clone() },
                Paragraph { align, text_indent: TextIndent { length: 3.0, ..TextIndent::default() }, ..narrow.clone() },
            ]
        };
        for (scaled, align) in [Align::Start, Align::Center, Align::End, Align::Justify].into_iter().flat_map(|align| shapes(align).map(|own| (own, align))) {
            let mut own = Paragraph { width: Some(45.0), ..scaled.clone() };
            own.style.horizontal_scale = 1.0;
            own.text_indent.length /= 0.6;
            let (scaled, own) = (set(&scaled), set(&own));
            near(&of(&scaled, |glyph| glyph.x), &of(&own, |glyph| glyph.x * 0.6));
            near(&of(&scaled, |glyph| glyph.advance), &of(&own, |glyph| glyph.advance * 0.6));
            let edges = |layout: &Layout, by: f32| layout.lines.iter().flat_map(|line| [line.left * by, line.width * by]).collect::<Vec<_>>();
            near(&edges(&scaled, 1.0), &edges(&own, 0.6));
            assert!(align == Align::Justify || scaled.width < 27.0);
        }
        // Justified, the letters fill the line whatever is between them.
        let mut spaced = Paragraph { width: Some(40.0), align: Align::Justify, ..paragraph(text, 0.6) };
        (spaced.style.letter_spacing, spaced.style.word_spacing) = (1.0, 0.5);
        let layout = set(&spaced);
        // Two letters, 4.6 each with what is after it, and a space of 3.3.
        assert_eq!(layout.lines[0].text, 0..9);
        near(&of(&layout, |glyph| glyph.x)[..3], &[0.0, 4.6, 9.2]);
        near(&of(&layout, |glyph| glyph.advance)[..2], &[4.6, 4.6]);
        near(&of(&layout, |glyph| glyph.x)[7..8], &[40.0 - 4.6]);
        // Into a flow, broken in a word, at a hyphen and held.
        let flowed = narrow.layout_in(&mut fonts(), &mut Block { width: 27.0, height: None });
        assert_eq!(flowed.lines, set(&narrow).lines);
        let mut broken = Paragraph { width: Some(6.0), ..paragraph("aaaaa", 0.5) };
        broken.style.overflow_wrap = OverflowWrap::Anywhere;
        assert_eq!(lines(&broken), [0..2, 2..4, 4..5]);
        let hyphened = set(&Paragraph { width: Some(8.0), ..paragraph("aa\u{AD}bb", 0.5) });
        near(&[hyphened.lines[0].width, hyphened.lines[1].width], &[8.0, 6.0]);
        let (mut held, mut fonts) = (ShapedParagraph::new(narrow.clone()), fonts());
        assert_eq!(held.layout(Some(27.0), &mut fonts), narrow.layout(&mut fonts));
        near(&[held.least_size(&mut fonts).0], &[7.2]);
    }

    #[test]
    fn a_span_is_narrowed_among_letters_and_boxes_that_are_not() {
        let half = |range| Span { range, style: Partial { horizontal_scale: Some(0.5), ..Partial::default() } };
        let text = format!("aabb{OBJECT}c");
        let own = Paragraph {
            spans: vec![half(1..3)],
            inline_boxes: vec![InlineBox { width: 5.0, height: 5.0, ..InlineBox::default() }],
            ..paragraph(&text, 1.0)
        };
        let layout = set(&own);
        near(&of(&layout, |glyph| glyph.x), &[0.0, 6.0, 9.0, 12.0, 23.0]);
        near(&[layout.boxes[0].x, layout.width], &[18.0, 29.0]);
        // One within it states its own.
        let whole = Span { range: 2..3, style: Partial { horizontal_scale: Some(1.0), ..Partial::default() } };
        near(&[set(&Paragraph { spans: vec![half(1..3), whole], ..own }).width], &[32.0]);
        // A tab goes on to the stop it went to, and white space that hangs is
        // no part of the line, whichever way it reads.
        let mut tabbed = paragraph("aa\tb  ", 0.5);
        tabbed.style.tab_size = TabSize::Length(20.0);
        tabbed.style.white_space_collapse = WhiteSpaceCollapse::Preserve;
        near(&of(&set(&tabbed), |glyph| glyph.x)[..4], &[0.0, 3.0, 6.0, 20.0]);
        let hebrew = |scale| {
            let mut own = Paragraph { width: Some(40.0), ..paragraph("\u{5D0}\u{5D1} \u{5D2}\u{5D3}\u{5D4}\u{5D5}\u{5D6}", scale) };
            own.style.size = 20.0;
            set(&own)
        };
        let (whole, narrow) = (hebrew(1.0), hebrew(0.9));
        assert_eq!(narrow.lines.len(), 2);
        for (line, plain) in narrow.lines.iter().zip(&whole.lines) {
            near(&[line.width, line.left], &[plain.width * 0.9, 40.0 - plain.width * 0.9]);
            // Its letters start where it does.
            let first = narrow.glyphs().iter().filter(|glyph| line.text.contains(&glyph.text) && glyph.text != 4).map(|glyph| glyph.x).fold(f32::INFINITY, f32::min);
            near(&[first], &[line.left]);
        }
    }

    #[test]
    fn a_character_that_stands_in_a_column_is_narrowed_across_it_alone() {
        let own = |scale| Paragraph {
            writing_mode: WritingMode::VerticalRl,
            ..Paragraph::new("中ab", Style { family: HAN_THEN_SANS.into(), size: 10.0, horizontal_scale: scale, ..Style::default() })
        };
        let (plain, narrow) = (set(&own(1.0)), set(&own(0.5)));
        // The letters that lie on their side are narrowed down the column.
        near(&of(&narrow, |glyph| glyph.y), &[of(&plain, |glyph| glyph.y)[0], 10.0, 13.0]);
        near(&of(&narrow, |glyph| glyph.advance), &[10.0, 3.0, 3.0]);
        let ink = |layout: &Layout| {
            let mut outline = layout.glyph_outline(0, 0).unwrap();
            let glyph = layout.glyphs()[0];
            outline.apply_affine(sigil_picture::kurbo::Affine::translate((f64::from(glyph.x), f64::from(glyph.y))));
            outline.bounding_box()
        };
        let (whole, half) = (ink(&plain), ink(&narrow));
        assert!((half.width() - whole.width() / 2.0).abs() < 0.01 && (half.height() - whole.height()).abs() < 0.01);
        // About the middle of the column.
        let middle = f64::from(plain.lines[0].left + plain.lines[0].width / 2.0);
        assert!((half.center().x - middle - (whole.center().x - middle) / 2.0).abs() < 0.01, "{half:?} {whole:?} {middle}");
    }
}
