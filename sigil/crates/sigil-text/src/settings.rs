//! The variation and feature settings each stretch of a text is shaped
//! with: what its author wrote, and what follows from the rest of its style.
//!
//! A span can state a size and another the settings of the text it covers,
//! so what a stretch is shaped with is known only once every span over it
//! is laid on. The text is cut where any span that has a say starts or ends,
//! and each stretch between two cuts is worked out whole.

use std::borrow::Cow;
use std::collections::BTreeSet;
use std::ops::Range;

use parley::setting::Tag;
use parley::{FontFeature, FontFeatures, FontVariation, FontVariations, StyleProperty};

use crate::adjust::Kern;
use crate::paragraph::Ink;
use crate::variants::Variants;
use crate::{FontVariantPosition, Kerning, OpticalSizing, Paragraph, Partial, SpacingTrim, Span, Style, kerning, spacing};

/// The settings of a variable face's axes that CSS writes as `text`, each an
/// axis's four-letter tag and its value, or why the list cannot be read whole.
/// `normal` and nothing at all are no settings.
pub fn parse_variation_settings(text: &str) -> Result<Vec<([u8; 4], f32)>, String> {
    if matches!(text.trim(), "" | "normal") {
        return Ok(Vec::new());
    }
    FontVariation::parse_css_list(text)
        .map(|setting| setting.map(|setting| (setting.tag.to_bytes(), setting.value)))
        .collect::<Result<_, _>>()
        .map_err(|problem| {
            format!("'{text}' is not a list of variation settings as CSS writes them, such as '\"wght\" 650': {problem}")
        })
}

/// The axis of a face that is drawn for the size it is set at.
const OPTICAL_SIZE: Tag = Tag::new(b"opsz");

/// The features a face adjusts pairs of letters by, across and down a column.
const KERNING: [Tag; 2] = [Tag::new(b"kern"), Tag::new(b"vkrn")];

/// The features that take the blank half of a full-width mark out, across
/// and down a column.
const HALF_WIDTH: Tag = Tag::new(b"halt");
const HALF_HEIGHT: Tag = Tag::new(b"vhal");

/// The features that join letters into one where they need not be, which
/// letters given room of their own are set without.
const OPTIONAL_LIGATURES: [Tag; 2] = [Tag::new(b"liga"), Tag::new(b"clig")];

/// The features that draw a character as an index or an exponent is drawn.
const INDEX: Tag = Tag::new(b"subs");
const EXPONENT: Tag = Tag::new(b"sups");

/// What of a style its settings are worked out from.
#[derive(Clone, Copy, PartialEq)]
struct Stated<'a> {
    size: f32,
    variations: &'a str,
    optical_sizing: OpticalSizing,
    features: &'a str,
    kerning: Kerning,
    position: FontVariantPosition,
    variants: Variants,
    spacing_trim: SpacingTrim,
    lang: &'a str,
}

impl<'a> Stated<'a> {
    fn of(style: &'a Style) -> Self {
        Self {
            size: style.size,
            variations: &style.variations,
            optical_sizing: style.font_optical_sizing,
            features: &style.features,
            kerning: style.font_kerning,
            position: style.font_variant_position,
            variants: Variants {
                caps: style.font_variant_caps,
                numeric: style.font_variant_numeric,
                ligatures: style.font_variant_ligatures,
                east_asian: style.font_variant_east_asian,
            },
            spacing_trim: style.text_spacing_trim,
            lang: &style.lang,
        }
    }

    /// Where `mark` gives its blank half up: nowhere where it has none, but where
    /// every mark does, one that is blank on both sides too.
    fn trim_of(&self, mark: &str) -> SpacingTrim {
        if self.spacing_trim.everywhere || spacing::has_blank_half(mark, self.lang) {
            self.spacing_trim
        } else {
            SpacingTrim::SPACE_ALL
        }
    }

    /// Whether `partial` states any of it.
    fn is_changed_by(partial: &Partial) -> bool {
        partial.size.is_some()
            || partial.variations.is_some()
            || partial.font_optical_sizing.is_some()
            || partial.features.is_some()
            || partial.font_kerning.is_some()
            || partial.font_variant_position.is_some()
            || partial.font_variant_caps.is_some()
            || partial.font_variant_numeric.is_some()
            || partial.font_variant_ligatures.is_some()
            || partial.font_variant_east_asian.is_some()
            || partial.text_spacing_trim.is_some()
            || partial.lang.is_some()
    }

    fn lay(&mut self, partial: &'a Partial) {
        self.size = partial.size.unwrap_or(self.size);
        self.variations = partial.variations.as_deref().unwrap_or(self.variations);
        self.optical_sizing = partial.font_optical_sizing.unwrap_or(self.optical_sizing);
        self.features = partial.features.as_deref().unwrap_or(self.features);
        self.kerning = partial.font_kerning.unwrap_or(self.kerning);
        self.position = partial.font_variant_position.unwrap_or(self.position);
        self.variants.caps = partial.font_variant_caps.unwrap_or(self.variants.caps);
        self.variants.numeric = partial.font_variant_numeric.unwrap_or(self.variants.numeric);
        self.variants.ligatures = partial.font_variant_ligatures.unwrap_or(self.variants.ligatures);
        self.variants.east_asian = partial.font_variant_east_asian.unwrap_or(self.variants.east_asian);
        self.spacing_trim = partial.text_spacing_trim.unwrap_or(self.spacing_trim);
        self.lang = partial.lang.as_deref().unwrap_or(self.lang);
    }

    /// The variations written, and the optical size where the author leaves
    /// it to follow the size of the type. A face with no such axis passes
    /// over it, and one with a shorter range takes the nearest it has.
    fn variations(&self) -> Vec<FontVariation> {
        let mut settings: Vec<FontVariation> =
            FontVariation::parse_css_list(self.variations).map_while(Result::ok).collect();
        if self.optical_sizing == OpticalSizing::Auto && !settings.iter().any(|setting| setting.tag == OPTICAL_SIZE) {
            settings.push(FontVariation::new(OPTICAL_SIZE, self.size));
        }
        settings
    }

    /// The features the rest of the style asks for, and after them the ones written,
    /// since of two settings of one feature the later is heeded.
    fn features(&self) -> Vec<FontFeature> {
        let off = |tag: &Tag| FontFeature::new(*tag, 0);
        let mut settings: Vec<FontFeature> = match self.kerning {
            Kerning::Auto => Vec::new(),
            Kerning::Normal => KERNING.iter().map(|tag| FontFeature::new(*tag, 1)).collect(),
            Kerning::None => KERNING.iter().map(off).collect(),
            Kerning::Optical => KERNING.iter().chain(&OPTIONAL_LIGATURES).map(off).collect(),
        };
        settings.extend(match self.position {
            FontVariantPosition::Normal => None,
            FontVariantPosition::Sub => Some(FontFeature::new(INDEX, 1)),
            FontVariantPosition::Super => Some(FontFeature::new(EXPONENT, 1)),
        });
        settings.extend(self.variants.features());
        settings.extend(FontFeature::parse_css_list(self.features).map_while(Result::ok));
        settings
    }
}

/// The stretches of a text `length` long over which the spans that `has_say`
/// picks are the same, in order, each with what `lay`, given each of those
/// spans' place and style in the order the spans are given, makes of
/// `whole`. A stretch no such span covers is left out.
pub(crate) fn stretches<'a, T: Copy>(
    spans: &'a [Span],
    length: usize,
    whole: T,
    has_say: impl Fn(&Partial) -> bool,
    lay: impl Fn(&mut T, usize, &'a Partial),
) -> Vec<(Range<usize>, T)> {
    let covering = |span: &Span| span.range.start.min(length)..span.range.end.min(length);
    // 1. Where each span with a say starts and ends.
    let mut edges: Vec<(usize, usize)> = Vec::new();
    for (index, span) in spans.iter().enumerate() {
        let range = covering(span);
        if has_say(&span.style) && !range.is_empty() {
            edges.extend([(range.start, index), (range.end, index)]);
        }
    }
    edges.sort_unstable();
    // 2. Go from edge to edge with the spans open there, which are laid on
    //    in the order they are given.
    let mut open: BTreeSet<usize> = BTreeSet::new();
    let mut found = Vec::new();
    let mut from = 0;
    for (at, index) in edges {
        if at > from && !open.is_empty() {
            let mut stated = whole;
            for span in &open {
                lay(&mut stated, *span, &spans[*span].style);
            }
            found.push((from..at, stated));
        }
        from = at;
        if !open.remove(&index) {
            open.insert(index);
        }
    }
    found
}

/// What the text at `byte` comes to: its stretch's, or `whole` outside them.
fn stated_at<'a>(stretches: &[(Range<usize>, Stated<'a>)], whole: Stated<'a>, byte: usize) -> Stated<'a> {
    let at = stretches.partition_point(|(range, _)| range.end <= byte);
    stretches.get(at).filter(|(range, _)| range.contains(&byte)).map_or(whole, |(_, stated)| *stated)
}

impl Paragraph {
    /// The settings of each stretch that spans change them over.
    fn stated(&self) -> Vec<(Range<usize>, Stated<'_>)> {
        let whole = Stated::of(&self.style);
        stretches(&self.spans, self.text.len(), whole, Stated::is_changed_by, |stated, _, partial| stated.lay(partial))
    }

    /// Hands `push` the settings the whole text is shaped with, over no
    /// range, and then those of each stretch that spans change them over.
    pub(crate) fn push_settings(&self, mut push: impl FnMut(StyleProperty<'static, Ink>, Option<Range<usize>>)) {
        let variations = |stated: &Stated| {
            StyleProperty::FontVariations(FontVariations::List(Cow::Owned(stated.variations())))
        };
        let features = |stated: &Stated| {
            StyleProperty::FontFeatures(FontFeatures::List(Cow::Owned(stated.features())))
        };
        let whole = Stated::of(&self.style);
        push(variations(&whole), None);
        push(features(&whole), None);
        let stretches = self.stated();
        for (range, stated) in &stretches {
            if *stated != whole && self.text.is_char_boundary(range.start) && self.text.is_char_boundary(range.end) {
                push(variations(stated), Some(range.clone()));
                push(features(stated), Some(range.clone()));
            }
        }
        // A mark that gives up its blank half is shaped by itself. The
        // feature is ahead of the ones written, which are heeded over it.
        let half = if self.stands() { HALF_HEIGHT } else { HALF_WIDTH };
        for mark in spacing::marks(&self.text) {
            let range = mark.bytes.clone();
            let stated = stated_at(&stretches, whole, range.start);
            if mark.is_halved(stated.trim_of(&self.text[range.clone()])) {
                let mut settings = vec![FontFeature::new(half, 1)];
                settings.extend(stated.features());
                push(StyleProperty::FontFeatures(FontFeatures::List(Cow::Owned(settings))), Some(range));
            }
        }
    }

    /// Where the full-width mark over the bytes it is asked about gives its blank
    /// half up, by the style and the language it is in.
    pub(crate) fn trims(&self) -> impl Fn(&Range<usize>) -> SpacingTrim + '_ {
        let whole = Stated::of(&self.style);
        let stretches = self.stated();
        move |range| {
            stated_at(&stretches, whole, range.start).trim_of(&self.text[range.clone()])
        }
    }

    /// Whether any of the text is kerned by its outlines.
    pub(crate) fn has_optical_kerning(&self) -> bool {
        let optical = |kerning: Option<Kerning>| kerning == Some(Kerning::Optical);
        optical(Some(self.style.font_kerning)) || self.spans.iter().any(|span| optical(span.style.font_kerning))
    }

    /// Whether any of the text is given room between its letters.
    pub(crate) fn has_letter_spacing(&self) -> bool {
        self.style.letter_spacing != 0.0
            || self.spans.iter().any(|span| span.style.letter_spacing.is_some_and(|spacing| spacing != 0.0))
    }

    /// The pairs of `shaped` that are kerned by their outlines. It is the text
    /// shaped with no letter spacing.
    pub(crate) fn optical_kerning(&self, shaped: &mut parley::Layout<Ink>) -> Vec<Kern> {
        let whole = Stated::of(&self.style);
        let stretches = self.stated();
        let mut pairs = kerning::even_pairs(shaped, &self.text);
        pairs.retain(|pair| stated_at(&stretches, whole, pair.left).kerning == Kerning::Optical);
        pairs
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::WritingMode;

    /// Each stretch's range and its variations, as CSS writes them.
    fn set(paragraph: &Paragraph) -> Vec<(Option<Range<usize>>, String)> {
        let mut pushed = Vec::new();
        paragraph.push_settings(|property, range| {
            if let StyleProperty::FontVariations(FontVariations::List(settings)) = property {
                let written: Vec<String> =
                    settings.iter().map(|setting| format!("{} {}", setting.tag, setting.value)).collect();
                pushed.push((range, written.join(", ")));
            }
        });
        pushed
    }

    fn paragraph(variations: &str, spans: Vec<(Range<usize>, Partial)>) -> Paragraph {
        let style = Style { size: 14.0, variations: variations.into(), ..Style::default() };
        Paragraph {
            spans: spans.into_iter().map(|(range, style)| Span { range, style }).collect(),
            ..Paragraph::new("abcdefghij", style)
        }
    }

    #[test]
    fn the_optical_size_is_the_type_size_unless_the_author_sets_it_or_says_none() {
        assert_eq!(set(&paragraph("", vec![])), [(None, "opsz 14".into())]);
        assert_eq!(set(&paragraph("\"wght\" 650", vec![])), [(None, "wght 650, opsz 14".into())]);
        assert_eq!(set(&paragraph("\"opsz\" 28", vec![])), [(None, "opsz 28".into())]);
        let mut none = paragraph("", vec![]);
        none.style.font_optical_sizing = OpticalSizing::None;
        assert_eq!(set(&none), [(None, String::new())]);
    }

    #[test]
    fn a_mark_that_meets_another_is_set_on_half_its_width_ahead_of_what_is_written() {
        let set = |mode: WritingMode, spans: Vec<(Range<usize>, Partial)>| {
            let mut paragraph = paragraph("", spans);
            paragraph.text = "中」「中」「".into();
            paragraph.style.features = "\"pkna\" 1".into();
            paragraph.writing_mode = mode;
            let mut pushed = Vec::new();
            paragraph.push_settings(|property, range| {
                if let (StyleProperty::FontFeatures(FontFeatures::List(settings)), Some(range)) = (property, range) {
                    let written: Vec<String> =
                        settings.iter().map(|setting| format!("{} {}", setting.tag, setting.value)).collect();
                    pushed.push((range, written.join(", ")));
                }
            });
            pushed
        };
        assert_eq!(
            set(WritingMode::HorizontalTb, vec![]),
            [(3..6, "halt 1, pkna 1".into()), (12..15, "halt 1, pkna 1".into())]
        );
        let kept = Partial { text_spacing_trim: Some(SpacingTrim::SPACE_ALL), ..Partial::default() };
        assert_eq!(
            set(WritingMode::VerticalRl, vec![(9..18, kept)]),
            [(9..18, "pkna 1".into()), (3..6, "vhal 1, pkna 1".into())]
        );
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn two_marks_that_meet_take_a_character_and_a_half() {
        let mut fonts = crate::testing::fonts();
        let mut long = |text: &str, trim, mode| {
            let style = Style {
                family: "Hiragino Mincho ProN".into(),
                size: 20.0,
                text_spacing_trim: trim,
                ..Style::default()
            };
            let layout = Paragraph { writing_mode: mode, ..Paragraph::new(text, style) }.layout(&mut fonts);
            layout.width.max(layout.height)
        };
        for mode in [WritingMode::HorizontalTb, WritingMode::VerticalRl] {
            assert_eq!(long("中」「中", SpacingTrim::SPACE_ALL, mode), 80.0, "{mode:?}");
            assert_eq!(long("中」「中", SpacingTrim::NORMAL, mode), 70.0, "{mode:?}");
            assert_eq!(long("「中」中", SpacingTrim::NORMAL, mode), 80.0, "{mode:?}");
        }
    }

    #[cfg(target_os = "macos")]
    #[test]
    fn a_mark_at_the_edge_of_a_line_is_whole_where_it_fits_and_half_where_it_does_not() {
        use crate::{Align, HangingPunctuation, Layout};
        use sigil_picture::kurbo::Shape;
        let mut fonts = crate::testing::fonts();
        let mut set = |text: &str, width: f32, change: &dyn Fn(&mut Paragraph)| {
            let style = Style { family: "Hiragino Mincho ProN".into(), size: 20.0, ..Style::default() };
            let mut own = Paragraph { width: Some(width), ..Paragraph::new(text, style) };
            change(&mut own);
            own.layout(&mut fonts)
        };
        let widths = |layout: &Layout| -> Vec<(usize, f32)> {
            layout
                .lines
                .iter()
                .map(|line| {
                    let long = if layout.vertical { line.bottom - line.top } else { line.width };
                    (line.text.end / 3, (long * 10.0).round() / 10.0)
                })
                .collect()
        };
        let as_it_is = |_: &mut Paragraph| {};
        let down = |own: &mut Paragraph| own.writing_mode = WritingMode::VerticalRl;
        for change in [&as_it_is as &dyn Fn(&mut Paragraph), &down] {
            // Four characters and a closing mark: whole in a hundred, half
            // in ninety, and in eighty-nine it takes one along.
            for (width, first) in [(100.0, (5, 100.0)), (99.0, (5, 90.0)), (90.0, (5, 90.0)), (89.0, (3, 60.0))] {
                assert_eq!(widths(&set("中中中中」中中中", width, change))[0], first, "{width}");
            }
            // Two marks that met are parted by a line's end, and whole.
            assert_eq!(widths(&set("中中」「中」", 60.0, change)), [(3, 60.0), (6, 60.0)]);
            assert_eq!(widths(&set("中中」「中」", 50.0, change)), [(3, 50.0), (6, 50.0)]);
            // On one line they are as they were.
            assert_eq!(widths(&set("中中」「中」", 110.0, change)), [(6, 110.0)]);
            // An opening one that met what is before it is whole too, with its
            // ink on the later half.
            let parted = set("中中・「中", 65.0, change);
            assert_eq!(widths(&parted), [(3, 60.0), (5, 40.0)]);
            let alone = set("「中", 65.0, change);
            let at = |layout: &Layout, line: usize, index: usize| {
                let glyph = layout.glyphs().into_iter().filter(|glyph| glyph.line == line).nth(index).unwrap();
                if layout.vertical { glyph.y } else { glyph.x }
            };
            let (opening, next) = (at(&parted, 1, 0) - at(&alone, 0, 0), at(&parted, 1, 1) - at(&alone, 0, 1));
            assert!(opening.abs() < 0.01 && next.abs() < 0.01, "{opening} {next}");
            let kept = |own: &mut Paragraph| {
                change(own);
                own.style.text_spacing_trim = SpacingTrim::SPACE_ALL;
            };
            assert_eq!(widths(&set("中中中中」中中中", 99.0, &kept))[0], (3, 60.0));
        }
        // An opening one at the start of a paragraph, one at that of another line
        // and closing ones at the ends of lines, each by its own word.
        for change in [&as_it_is as &dyn Fn(&mut Paragraph), &down] {
            let mut trimmed = |trim: &str, width: f32| {
                let stated = |own: &mut Paragraph| {
                    change(own);
                    own.style.text_spacing_trim = SpacingTrim::parse(trim).unwrap();
                };
                widths(&set("「中中」「中」中\n「中」", width, &stated))
            };
            for (trim, lines) in [
                // The two that meet in the middle are parted by the first line's end.
                ("normal", [(4, 80.0), (8, 80.0), (11, 60.0)]),
                ("space-all", [(4, 80.0), (8, 80.0), (11, 60.0)]),
                ("space-first", [(4, 80.0), (8, 70.0), (11, 60.0)]),
                ("trim-start", [(4, 70.0), (8, 70.0), (11, 50.0)]),
                ("trim-both", [(4, 60.0), (8, 70.0), (11, 40.0)]),
                ("space-start trim-end", [(4, 70.0), (8, 80.0), (11, 50.0)]),
                ("trim-all", [(4, 60.0), (8, 60.0), (11, 40.0)]),
            ] {
                assert_eq!(trimmed(trim, 80.0), lines, "{trim}");
            }
            // Whole where the line has no room for it, it goes to the next.
            assert_eq!(trimmed("space-end trim-start", 69.0)[0], (2, 30.0));
            assert_eq!(trimmed("allow-end trim-start", 69.0)[0], (4, 60.0));
            // One line, that nothing but the text ends, is trimmed at its edges too,
            // and the ink of its first mark starts where the line does.
            let alone = |trim: &str| {
                let own = Style { family: "Hiragino Mincho ProN".into(), size: 20.0, text_spacing_trim: SpacingTrim::parse(trim).unwrap(), ..Style::default() };
                let mut own = Paragraph::new("「中」", own);
                change(&mut own);
                own.layout(&mut crate::testing::fonts())
            };
            assert_eq!([widths(&alone("trim-both")), widths(&alone("normal"))], [vec![(3, 40.0)], vec![(3, 60.0)]]);
            let ink = |layout: &Layout| {
                let glyph = layout.glyphs().into_iter().next().unwrap();
                let own = layout.glyph_outline(glyph.run, glyph.index, &[]).unwrap().bounding_box();
                if layout.vertical { f64::from(glyph.y) + own.y0 } else { f64::from(glyph.x) + own.x0 }
            };
            let (trimmed, whole) = (ink(&alone("trim-both")), ink(&alone("normal")));
            assert!((whole - trimmed - 10.0).abs() < 0.01 && trimmed > -0.01, "{whole} {trimmed}");
        }
        // It is trimmed before the line is justified or set to its end.
        let ended = set("中中中中」中中中", 95.0, &|own| own.align = Align::End);
        assert!((ended.lines[0].left - 5.0).abs() < 0.01 && (ended.lines[0].width - 90.0).abs() < 0.01);
        let justified = set("中中中中」中中中", 95.0, &|own| own.align = Align::Justify);
        assert!((justified.lines[0].left + justified.lines[0].width - 95.0).abs() < 0.01);
        // One that hangs is whole.
        let hung = set("中中中中。中中中", 85.0, &|own| own.hanging_punctuation = HangingPunctuation::parse("allow-end").unwrap());
        assert_eq!(widths(&hung)[0], (5, 100.0));
        // A flow's lines are the same.
        let style = Style { family: "Hiragino Mincho ProN".into(), size: 20.0, ..Style::default() };
        let own = Paragraph { width: Some(95.0), ..Paragraph::new("中中中中」中中」「中", style) };
        let flowed = own.layout_in(&mut fonts, &mut crate::Block { width: 95.0, height: None });
        let plain = own.layout(&mut fonts);
        assert_eq!((&flowed.lines, flowed.glyphs()), (&plain.lines, plain.glyphs()));
        assert_eq!(widths(&flowed)[0], (5, 90.0));
    }

    #[test]
    fn the_optical_size_of_a_stretch_follows_every_span_over_it() {
        let size = |size| Partial { size: Some(size), ..Partial::default() };
        let weight = Partial { variations: Some("\"wght\" 700".into()), ..Partial::default() };
        let none = Partial { font_optical_sizing: Some(OpticalSizing::None), ..Partial::default() };
        // The size is one span's and the weight another's where both lie,
        // and a span that states neither cuts nothing.
        let italic = Partial { font_style: Some(crate::FontStyle::Italic), ..Partial::default() };
        let spans = vec![(0..6, size(30.0)), (4..8, weight), (5..6, italic), (8..10, none)];
        assert_eq!(
            set(&paragraph("", spans)),
            [
                (None, "opsz 14".into()),
                (Some(0..4), "opsz 30".into()),
                (Some(4..6), "wght 700, opsz 30".into()),
                (Some(6..8), "wght 700, opsz 14".into()),
                (Some(8..10), String::new()),
            ]
        );
    }
}
