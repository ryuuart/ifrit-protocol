//! Optical kerning: the room between two letters worked out from their
//! outlines, where the face's own table of pairs is not wanted.
//!
//! Each pair of letters is brought to the narrowest gap that two of the
//! face's own `n` leave between them, which is what the face calls an even
//! pair. The gap is the distance between the right edge of one outline and
//! the left edge of the next, read at the same heights of both. It measures a
//! distance where a designer judges an area, so it is an approximation.

use std::collections::HashMap;
use std::ops::Range;

use icu_properties::CodePointMapData;
use icu_properties::props::JoiningType;
use sigil_picture::kurbo::{PathEl, PathSeg, Shape};
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::{FontRef, MetadataProvider};

use crate::adjust::Kern;
use crate::outline::drawn;
use crate::paragraph::Ink;

/// The heights an outline's edges are read at, evenly between [`LOWEST`]
/// and [`HIGHEST`]. A behavioural constant: a mark thinner than the step
/// between two of them can be passed over.
const HEIGHTS: usize = 96;
const LOWEST: f64 = -0.4;
const HIGHEST: f64 = 1.1;

/// The furthest a pair is moved, in ems. A behavioural constant: two
/// outlines that share little height, as a T and a full stop, are not
/// slid under one another.
const FURTHEST: f32 = 0.2;

/// The size outlines are read at. A scaler rounds what it draws to a
/// fraction of a pixel, which at the size of the type could be seen.
const MEASURED: f32 = 1000.0;

/// The left and right edges of an outline at each height, in ems from its
/// origin. Where there is no ink the left is infinitely far right and the
/// right infinitely far left.
#[derive(Clone)]
struct Edges {
    left: [f32; HEIGHTS],
    right: [f32; HEIGHTS],
}

impl Edges {
    const NONE: Self = Self { left: [f32::INFINITY; HEIGHTS], right: [f32::NEG_INFINITY; HEIGHTS] };

    /// The edges of an outline drawn at [`MEASURED`], y running down.
    fn of(outline: &impl Shape) -> Self {
        let mut edges = Self::NONE;
        let step = (HIGHEST - LOWEST) / HEIGHTS as f64;
        let height = |index: usize| -(LOWEST + step * (index as f64 + 0.5)) * f64::from(MEASURED);
        let mut elements: Vec<PathEl> = Vec::new();
        sigil_picture::kurbo::flatten(outline.path_elements(0.5), 0.5, |element| elements.push(element));
        for segment in sigil_picture::kurbo::segments(elements) {
            let PathSeg::Line(line) = segment else {
                continue;
            };
            let (top, bottom) = (line.p0.y.min(line.p1.y), line.p0.y.max(line.p1.y));
            for index in 0..HEIGHTS {
                let y = height(index);
                if y < top || y >= bottom {
                    continue;
                }
                let x = (line.p0.x + (line.p1.x - line.p0.x) * (y - line.p0.y) / (line.p1.y - line.p0.y)) as f32 / MEASURED;
                edges.left[index] = edges.left[index].min(x);
                edges.right[index] = edges.right[index].max(x);
            }
        }
        edges
    }

    /// Takes in another outline whose origin is `across` from this one's.
    fn join(&mut self, other: &Edges, across: f32) {
        for index in 0..HEIGHTS {
            self.left[index] = self.left[index].min(other.left[index] + across);
            self.right[index] = self.right[index].max(other.right[index] + across);
        }
    }

    /// The narrowest gap between this outline and `next`, whose origin is
    /// `advance` from this one's, or `None` where they share no height.
    fn gap(&self, advance: f32, next: &Edges) -> Option<f32> {
        let narrowest = (0..HEIGHTS)
            .map(|index| advance + next.left[index] - self.right[index])
            .fold(f32::INFINITY, f32::min);
        narrowest.is_finite().then_some(narrowest)
    }
}

/// One face at one variation, and the edges of the glyphs measured in it.
struct Face<'a> {
    font: FontRef<'a>,
    coords: Vec<NormalizedCoord>,
    measured: HashMap<u32, Edges>,
}

impl Face<'_> {
    fn edges(&mut self, glyph: u32) -> Edges {
        let Self { font, coords, measured } = self;
        measured
            .entry(glyph)
            .or_insert_with(|| {
                drawn(font, glyph, MEASURED, coords).map_or(Edges::NONE, |outline| Edges::of(&outline))
            })
            .clone()
    }

    /// The gap two of the face's own `n` leave between them.
    fn even(&mut self) -> Option<f32> {
        let glyph = self.font.charmap().map('n')?;
        let advance =
            self.font.glyph_metrics(Size::new(1.0), LocationRef::new(&self.coords)).advance_width(glyph)?;
        let edges = self.edges(glyph.to_u32());
        edges.gap(advance, &edges)
    }
}

/// The room each pair of letters of `set` is to have between them, or lose
/// when below zero, to be an even one, in the layout's units. `set` is one
/// shaped with no kerning and no letter spacing; its lines are broken only
/// where the text breaks.
///
/// Pairs are within a word and in one face at one size. Letters that join,
/// as Arabic ones do, and characters standing upright in a column are left
/// as they are.
pub(crate) fn even_pairs(set: &mut parley::Layout<Ink>, text: &str) -> Vec<Kern> {
    set.break_all_lines(None);
    let mut moves = Vec::new();
    for run in set.lines().flat_map(|line| line.runs().collect::<Vec<_>>()) {
        let Ok(font) = FontRef::from_index(run.font().data.as_ref(), run.font().index) else {
            continue;
        };
        if run.is_upright() || run.font_size() <= 0.0 {
            continue;
        }
        let size = run.font_size();
        let coords = run.normalized_coords().iter().map(|coord| NormalizedCoord::from_bits(coord.to_bits())).collect();
        let mut face = Face { font, coords, measured: HashMap::new() };
        let Some(even) = face.even() else {
            continue;
        };
        // The cluster to the left, as its bytes, its advance and its edges.
        let mut before: Option<(Range<usize>, f32, Edges)> = None;
        for cluster in run.visual_clusters() {
            let range = cluster.text_range();
            let pairs = text[range.clone()].chars().next().is_some_and(|character| {
                !character.is_whitespace()
                    && CodePointMapData::<JoiningType>::new().get(character) == JoiningType::NonJoining
            });
            if !pairs || cluster.is_ligature_continuation() {
                before = None;
                continue;
            }
            let scale = cluster.style().brush.scale;
            let mut edges = Edges::NONE;
            let mut across = 0.0;
            for glyph in cluster.glyphs() {
                edges.join(&face.edges(glyph.id), (across + glyph.x) / size);
                across += glyph.advance;
            }
            if let Some((left, advance, left_edges)) = before.take()
                && let Some(gap) = left_edges.gap(advance, &edges)
            {
                let moved = (even - gap).clamp(-FURTHEST, FURTHEST) * size * scale;
                if moved.abs() > 1e-4 {
                    moves.push(Kern { left: left.start, between: left.start.max(range.start), by: moved });
                }
            }
            before = Some((range, across / size, edges));
        }
    }
    moves
}

#[cfg(test)]
mod tests {
    use crate::{Align, Block, Fonts, Kerning, Paragraph, Partial, Span, Style};

    /// A face whose A and V lean past each other by a third of an em, whose
    /// `n` leaves 0.16 em beside another, and whose letters advance 0.6.
    const OPTICAL: &str = "Sigil Instrument Optical";

    fn fonts() -> Fonts {
        let mut fonts = crate::testing::fonts();
        assert!(fonts.has(OPTICAL), "the font '{OPTICAL}' is not installed: run `python assets/fonts/install.py`");
        fonts
    }

    fn paragraph(text: &str, font_kerning: Kerning) -> Paragraph {
        Paragraph::new(text, Style { family: OPTICAL.into(), size: 100.0, font_kerning, ..Style::default() })
    }

    fn places(paragraph: &Paragraph) -> Vec<f32> {
        paragraph.layout(&mut fonts()).glyphs().iter().map(|glyph| glyph.x).collect()
    }

    fn near(found: &[f32], expected: &[f32]) {
        let close = found.len() == expected.len() && found.iter().zip(expected).all(|(a, b)| (a - b).abs() < 0.05);
        assert!(close, "{found:?} is not {expected:?}");
    }

    #[test]
    fn a_pair_is_brought_to_the_gap_the_faces_own_n_leaves() {
        near(&places(&paragraph("nnn", Kerning::Optical)), &[0.0, 60.0, 120.0]);
        // Between the diagonals of A and V there are 0.34 em all the way up.
        near(&places(&paragraph("AVA", Kerning::Optical)), &[0.0, 42.0, 84.0]);
        near(&places(&paragraph("AVA", Kerning::Auto)), &[0.0, 60.0, 120.0]);
        // The o is 0.02 em further from its edges than the n.
        near(&places(&paragraph("no", Kerning::Optical)), &[0.0, 58.0]);
        // A space keeps the width it has.
        near(&places(&paragraph("A V", Kerning::Optical)), &[0.0, 60.0, 90.0]);
    }

    #[test]
    fn it_stands_with_the_letter_spacing_and_holds_when_lines_break() {
        let mut spaced = paragraph("AV AV", Kerning::Optical);
        spaced.style.letter_spacing = 5.0;
        near(&places(&spaced), &[0.0, 47.0, 112.0, 147.0, 194.0]);
        spaced.width = Some(120.0);
        let layout = spaced.layout(&mut fonts());
        assert_eq!(layout.lines.len(), 2);
        near(&[layout.lines[1].width], &[112.0]);
    }

    #[test]
    fn a_pair_a_line_breaks_between_is_no_pair_and_the_lines_hold_what_fits() {
        // Between the hyphen and the V a line may break.
        let whole = paragraph("nnA-VA", Kerning::Optical).layout(&mut fonts());
        let mut broken = paragraph("nnA-VA", Kerning::Optical);
        broken.width = Some(whole.width - 1.0);
        let broken = broken.layout(&mut fonts());
        assert_eq!(broken.lines.len(), 2);
        let last = |layout: &crate::Layout, byte: usize| {
            let glyph = layout.glyphs().into_iter().find(|glyph| glyph.text == byte).unwrap();
            (glyph.x, glyph.advance)
        };
        // The hyphen ends its line with the advance its face gives it.
        let hyphen = crate::Paragraph::new("-", paragraph("", Kerning::Auto).style).layout(&mut fonts()).width;
        near(&[last(&broken, 3).1], &[hyphen]);
        near(&[broken.lines[0].width], &[last(&whole, 3).0 + hyphen]);
        // A width that holds the text only once it is kerned holds it.
        let narrow = Paragraph { width: Some(144.5), ..paragraph("AVA", Kerning::Optical) };
        let two = Paragraph { width: Some(330.0), ..paragraph("AVAVAV AV", Kerning::Optical) };
        assert_eq!(narrow.layout(&mut fonts()).lines.len(), 1);
        assert_eq!(two.layout(&mut fonts()).lines.len(), 2);
        assert_eq!(Paragraph { width: Some(402.5), ..two }.layout(&mut fonts()).lines.len(), 1);
    }

    #[test]
    fn kerned_lines_stand_where_their_alignment_says() {
        for (align, left) in [(Align::Start, 0.0), (Align::Center, 78.0), (Align::End, 156.0), (Align::Justify, 0.0)] {
            let own = Paragraph { align, width: Some(300.0), ..paragraph("AVA AV", Kerning::Optical) };
            // The first line of two, and the one of a text unbroken.
            let layout = Paragraph { width: Some(300.0), ..own.clone() }.layout(&mut fonts());
            assert_eq!(layout.lines.len(), 1);
            near(&[layout.lines[0].width], &[276.0]);
            near(&[layout.lines[0].left], &[left * 24.0 / 156.0]);
        }
        let ends = Paragraph { align: Align::Justify, width: Some(300.0), ..paragraph("AVA AV AVA", Kerning::Optical) };
        let layout = ends.layout(&mut fonts());
        near(&[layout.lines[0].left, layout.lines[0].width, layout.lines[0].hung], &[0.0, 300.0, 0.0]);
        near(&places(&ends)[..6], &[0.0, 42.0, 84.0, 144.0, 198.0, 240.0]);
        // With no width, lines stand within the widest of them.
        let own = Paragraph { align: Align::End, ..paragraph("AVA\nA", Kerning::Optical) };
        let layout = own.layout(&mut fonts());
        near(&[layout.width, layout.lines[0].left, layout.lines[1].left], &[144.0, 0.0, 84.0]);
        // A flow is filled as a width is.
        let own = Paragraph { width: Some(300.0), ..ends };
        let flowed = own.layout_in(&mut fonts(), &mut Block { width: 300.0, height: None });
        assert_eq!(flowed.lines, own.layout(&mut fonts()).lines);
        assert_eq!(flowed.glyphs(), own.layout(&mut fonts()).glyphs());
    }

    #[test]
    fn kerned_text_is_one_run_and_its_letters_take_the_forms_they_took() {
        let layout = paragraph("AVAVA", Kerning::Optical).layout(&mut fonts());
        assert_eq!(layout.runs.len(), 1);
    }

    /// The machine's own face sets a colon higher between two digits than
    /// elsewhere, and a hyphen between two capitals.
    #[cfg(target_os = "macos")]
    #[test]
    fn a_form_that_depends_on_the_letters_beside_it_is_kept() {
        let mut fonts = fonts();
        let mut glyphs = |font_kerning| {
            let mut own = paragraph("10:30 A-B", font_kerning);
            own.style.family = "System Font".into();
            own.style.features = "\"kern\" 0, \"liga\" 0, \"clig\" 0".into();
            own.layout(&mut fonts).runs.iter().flat_map(|run| run.glyphs.glyphs.iter().map(|glyph| glyph.id)).collect::<Vec<_>>()
        };
        assert_eq!(glyphs(Kerning::Optical), glyphs(Kerning::None));
    }

    /// The family named here is one a Mac has: no instrument face states pairs
    /// for a column.
    #[cfg(target_os = "macos")]
    #[test]
    fn characters_that_stand_in_a_column_are_kerned_where_that_is_asked_for() {
        let mut fonts = fonts();
        let mut long = |font_kerning, features: &str| {
            let mut own = paragraph("」「ト、ノ", font_kerning);
            own.writing_mode = crate::WritingMode::VerticalRl;
            own.style.family = "Hiragino Mincho ProN".into();
            own.style.text_spacing_trim = crate::SpacingTrim::SPACE_ALL;
            own.style.features = features.into();
            own.layout(&mut fonts).height
        };
        let kerned = long(Kerning::Auto, "\"vkrn\"");
        assert!(kerned < long(Kerning::Auto, "") - 1.0);
        near(&[long(Kerning::Normal, ""), long(Kerning::None, "")], &[kerned, long(Kerning::Auto, "")]);
        near(&[long(Kerning::Normal, "\"vkrn\" 0")], &[long(Kerning::Auto, "")]);
    }

    #[test]
    fn a_span_is_kerned_by_itself() {
        let mut some = paragraph("AVAV", Kerning::Auto);
        let optical = Partial { font_kerning: Some(Kerning::Optical), ..Partial::default() };
        some.spans = vec![Span { range: 2..4, style: optical }];
        near(&places(&some), &[0.0, 60.0, 120.0, 162.0]);
    }
}
