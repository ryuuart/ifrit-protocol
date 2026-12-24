//! Text set in columns that read downward.
//!
//! Parley sets lines along one axis. A vertical layout is such a layout
//! stood on end: each line becomes a column, and every glyph is either
//! turned a quarter with its line, as Latin letters lie on their side in
//! a column, or stands upright in the column's middle, as Han characters
//! and kana do. Which a character does is Unicode's own answer for it,
//! and the runs that stand were shaped top to bottom, so their advances
//! and the place of each glyph are the face's own for a column.

use icu_properties::CodePointMapData;
use icu_properties::props::VerticalOrientation;
use sigil_picture::kurbo::Affine;
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::{FontRef, MetadataProvider};

use crate::raising::Raises;
use crate::{Fonts, Layout, Paragraph, Run, synthesis};

/// Which way lines run and stack. The names are those of the CSS
/// `writing-mode` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum WritingMode {
    /// Lines run across and stack downward.
    #[default]
    HorizontalTb,
    /// Columns run downward and stack from the right, as Chinese and
    /// Japanese are set.
    VerticalRl,
    /// Columns run downward and stack from the left, as Mongolian is set.
    VerticalLr,
}

impl WritingMode {
    pub(crate) fn is_vertical(self) -> bool {
        self != Self::HorizontalTb
    }
}

/// What a face says about the glyphs of one run.
pub(crate) struct RunFace<'a> {
    font: Option<FontRef<'a>>,
    size: f32,
    /// How wide its glyphs are drawn, as a ratio of what it has.
    scale: f32,
    coords: Vec<NormalizedCoord>,
}

impl<'a> RunFace<'a> {
    pub(crate) fn of(run: &'a Run) -> Self {
        Self {
            font: FontRef::from_index(run.glyphs.font.data.as_ref(), run.glyphs.font.index).ok(),
            size: run.glyphs.size,
            scale: run.glyphs.glyph_transform.as_ref().map_or(1.0, |drawn| drawn.as_coeffs()[0].hypot(drawn.as_coeffs()[1]) as f32),
            coords: run.glyphs.coords.iter().map(|bits| NormalizedCoord::from_bits(*bits)).collect(),
        }
    }

    /// How far `glyph` advances across, when it was shaped for a column
    /// and has no form for one. Unicode turns such a character, a bracket
    /// or a long dash, unless its face drew it for a column, and shaping
    /// chose that form exactly when the glyph is not the face's plain one.
    fn lying(&self, character: char, glyph: u32) -> Option<f32> {
        let orientation = CodePointMapData::<VerticalOrientation>::new().get(character);
        if orientation != VerticalOrientation::TransformedRotated {
            return None;
        }
        let plain = self.font.as_ref()?.charmap().map(character)?;
        if plain.to_u32() == glyph { self.advance(glyph) } else { None }
    }

    /// How far a glyph advances across by the face alone, with no spacing and no
    /// kerning, as wide as it is drawn.
    pub(crate) fn advance(&self, glyph: u32) -> Option<f32> {
        let metrics = self.font.as_ref()?.glyph_metrics(Size::new(self.size), LocationRef::new(&self.coords));
        metrics.advance_width(glyph.into()).map(|across| across * self.scale)
    }
}

impl Layout {
    /// The layout of `paragraph` stood on end: its lines as columns that
    /// stack from the right, or from the left where its mode is
    /// [`WritingMode::VerticalLr`]. The right is as far `across` as is said, or
    /// as the columns reach.
    pub(crate) fn upend(self, paragraph: &Paragraph, across: Option<f32>, fonts: &mut Fonts) -> Layout {
        let text = paragraph.text.as_str();
        // What is raised in a column that characters stand in the middle of,
        // and how much wider each has to be on both sides for it.
        let (context, scratch) = (&mut fonts.context, &mut fonts.scratch);
        let raises = if paragraph.stands() { paragraph.raises(context, scratch) } else { Raises::default() };
        let boxes = paragraph.raised_boxes(&raises, context, scratch);
        let opened: Vec<f32> = self
            .lines
            .iter()
            // One that was set into a flow was given that room there.
            .map(|line| (raises.over(&line.text, line.bottom - line.top) - line.kept.0.min(line.kept.1)).max(0.0))
            .collect();
        let across = across.unwrap_or(self.height) + 2.0 * opened.iter().sum::<f32>();
        let mut before = 0.0;
        let quarter = Affine::new([0.0, 1.0, -1.0, 0.0, 0.0, 0.0]);
        // Where a line's left edge and its baseline go across the page.
        let columns: Vec<(f32, f32, f32)> = self
            .lines
            .iter()
            .zip(&opened)
            .map(|(line, opened)| {
                let (top, bottom) = (line.top + before, line.bottom + before + 2.0 * opened);
                before += 2.0 * opened;
                let left = match paragraph.writing_mode {
                    WritingMode::VerticalLr => top,
                    _ => across - bottom,
                };
                (left, left + opened + line.bottom - line.baseline, left + (bottom - top) / 2.0)
            })
            .collect();

        let mut runs: Vec<Run> = Vec::with_capacity(self.runs.len());
        for run in &self.runs {
            let Some(&(_, baseline, middle)) = columns.get(run.line) else {
                continue;
            };
            let across_baseline = self.lines[run.line].baseline;
            let face = RunFace::of(run);
            // How far across a glyph advances when it lies on its side in
            // a run that stands, and `None` for one that stands.
            let lying: Vec<Option<f32>> = run
                .glyphs
                .glyphs
                .iter()
                .zip(&run.text)
                .map(|(glyph, byte)| {
                    text.get(*byte..)
                        .and_then(|rest| rest.chars().next())
                        .and_then(|character| face.lying(character, glyph.id))
                })
                .collect();
            let starts = run.starts();
            let stands = |index: usize| run.upright.is_some() && lying[index].is_none();

            let mut from = 0;
            while from < run.glyphs.glyphs.len() {
                let upright = stands(from);
                let to = from + (from..run.glyphs.glyphs.len()).take_while(|index| stands(*index) == upright).count();
                let mut part = Run {
                    line: run.line,
                    glyphs: run.glyphs.clone(),
                    text: run.text[from..to].to_vec(),
                    advances: run.advances[from..to].to_vec(),
                    starts: Some(starts[from..to].to_vec()),
                    colored_by: run.colored_by,
                    upright: None,
                };
                part.glyphs.glyphs = (from..to)
                    .map(|index| {
                        let glyph = &run.glyphs.glyphs[index];
                        let raise = raises.at(run.text[index]);
                        let (x, y) = match (&run.upright, lying[index]) {
                            // Where the face puts it, from the column's
                            // middle and the point the glyph starts at.
                            (Some(offsets), None) => {
                                let (left, down) = offsets[index];
                                let slanted = synthesis::leaning_about(run, down - run.glyphs.size / 2.0);
                                (middle + left + slanted, glyph.x + down)
                            }
                            // On its side in the room it was given down
                            // the column, centred in it.
                            (Some(_), Some(across)) => (baseline, glyph.x + (run.advances[index] - across) / 2.0),
                            (None, _) => (baseline - (glyph.y - across_baseline), glyph.x),
                        };
                        sigil_picture::Glyph { id: glyph.id, x: x + raise, y }
                    })
                    .collect();
                if !upright {
                    part.glyphs.glyph_transform = Some(match &run.glyphs.glyph_transform {
                        Some(slant) => Box::new(quarter * **slant),
                        None => quarter.into(),
                    });
                }
                runs.push(part);
                from = to;
            }
        }

        let boxes = self
            .boxes
            .iter()
            .filter_map(|placed| {
                let (left, _, middle) = *columns.get(placed.line)?;
                let align = boxes.get(placed.index)?.vertical_align;
                let middle = paragraph.stands().then_some(middle);
                let line = placed.line;
                Some(placed.upend(align, left + opened[line], middle, self.lines[line].bottom))
            })
            .collect();
        let lines = self
            .lines
            .iter()
            .zip(columns.iter().zip(&opened))
            .map(|(line, ((left, baseline, middle), opened))| crate::Line {
                text: line.text.clone(),
                baseline: *baseline,
                top: line.left,
                bottom: line.left + line.width,
                left: *left,
                width: line.bottom - line.top + 2.0 * opened,
                ascent: line.ascent,
                descent: line.descent,
                middle: *middle,
                reach: line.reach,
                kept: line.kept,
                hung: line.hung,
                inset: line.inset,
            })
            .collect::<Vec<_>>();
        Layout {
            width: across,
            height: lines.iter().map(|line| line.bottom).fold(0.0, f32::max),
            lines,
            runs,
            decorations: Vec::new(),
            annotations: Vec::new(),
            bases: self.bases,
            led: self.led,
            right_to_left: self.right_to_left,
            initials: self.initials,
            boxes,
            overflow: self.overflow,
            vertical: true,
            // The glyphs are the same ones in the same order.
            units: self.units,
        }
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use super::*;
    use crate::{Fonts, LineHeight, Style, TextAutospace};

    /// A face of Latin letters that advance 0.6 em and one of a Han
    /// character and a kana that advance a whole em.
    fn fonts() -> Fonts {
        crate::testing::fonts()
    }

    fn style() -> Style {
        Style {
            family: crate::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(2.0),
            text_autospace: TextAutospace::NONE,
            ..Style::default()
        }
    }

    fn set(text: &str, mode: WritingMode) -> Layout {
        Paragraph {
            width: Some(25.0),
            writing_mode: mode,
            ..Paragraph::new(text, style())
        }
        .layout(&mut fonts())
    }

    /// `text` in one column.
    fn set_wide(text: &str, mode: WritingMode) -> Layout {
        Paragraph { writing_mode: mode, ..Paragraph::new(text, style()) }.layout(&mut fonts())
    }

    #[test]
    fn columns_run_down_and_stack_from_the_right() {
        // Two characters of ten fit in a column of twenty-five.
        let layout = set("中あ中あ中", WritingMode::VerticalRl);
        assert!(layout.vertical);
        assert_eq!((layout.width, layout.height), (60.0, 20.0));
        let columns: Vec<(f32, f32, f32, f32)> =
            layout.lines.iter().map(|line| (line.left, line.width, line.top, line.bottom)).collect();
        assert_eq!(columns, [(40.0, 20.0, 0.0, 20.0), (20.0, 20.0, 0.0, 20.0), (0.0, 20.0, 0.0, 10.0)]);
        // Each character stands upright, centred across its column, one
        // em below the one before.
        let glyphs = layout.glyphs();
        assert_eq!(glyphs[0].x, 45.0);
        assert_eq!(glyphs[2].x, 25.0);
        assert_eq!(glyphs[1].y - glyphs[0].y, 10.0);
        assert!(layout.runs.iter().all(|run| run.glyphs.glyph_transform.is_none()));

        let from_left = set("中あ中あ中", WritingMode::VerticalLr);
        let lefts: Vec<f32> = from_left.lines.iter().map(|line| line.left).collect();
        assert_eq!(lefts, [0.0, 20.0, 40.0]);
    }

    #[test]
    fn latin_lies_on_its_side_between_characters_that_stand() {
        let layout = set("中ab", WritingMode::VerticalRl);
        let turned: Vec<bool> = layout.runs.iter().map(|run| run.glyphs.glyph_transform.is_some()).collect();
        assert_eq!(turned, [false, true]);
        let glyphs = layout.glyphs();
        // The letters follow the character down the column, six apart,
        // on one baseline across it.
        assert_eq!((glyphs[1].y, glyphs[2].y), (10.0, 16.0));
        assert_eq!(glyphs[1].x, glyphs[2].x);
        assert_eq!(glyphs[1].x, layout.lines[0].baseline);
        // A letter's outline is turned with it: taller than wide becomes
        // wider than tall.
        let upright = set("b", WritingMode::HorizontalTb).outline().bounding_box();
        let lying = set("b", WritingMode::VerticalRl).outline().bounding_box();
        assert!((upright.width() - lying.height()).abs() < 0.01);
        assert!((upright.height() - lying.width()).abs() < 0.01);
    }

    #[test]
    fn a_character_that_stands_and_is_slanted_stays_in_the_middle_of_its_column() {
        use crate::{FontStyle, TextCombineUpright, TextOrientation};

        let ink = |text: &str, style: Style| {
            let layout = Paragraph { writing_mode: WritingMode::VerticalRl, ..Paragraph::new(text, style) }.layout(&mut fonts());
            (layout.outline().bounding_box(), layout.width)
        };
        let large = || Style { size: 100.0, line_height: LineHeight::Multiple(1.0), ..style() };
        let standing = Style { text_orientation: TextOrientation::Upright, ..large() };
        let combined = Style { text_combine_upright: TextCombineUpright::All, ..large() };
        let narrow = Style { horizontal_scale: 0.5, ..large() };
        // A letter's ink is not as high as the square its face has it in.
        for (text, style, off) in [("中", large(), 1.0), ("あ", large(), 1.0), ("中", narrow, 1.0), ("H", standing, 2.0), ("nn", combined, 3.0)] {
            let (upright, _) = ink(text, style.clone());
            for font_style in [FontStyle::Italic, FontStyle::Oblique(-20.0)] {
                let (slanted, width) = ink(text, Style { font_style, ..style.clone() });
                assert!(slanted.width() > upright.width() + 5.0, "{text} {slanted:?}");
                let away = slanted.center().x - upright.center().x;
                assert!(away.abs() < off, "{text} {font_style:?} is {away} off in a column of {width}");
                assert_eq!((slanted.y0, slanted.y1), (upright.y0, upright.y1));
            }
        }
    }

    #[test]
    fn characters_that_stand_and_are_read_from_the_right_come_last_first() {
        for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
            // Each letter before or after the two emoji has the text read
            // from the right.
            for (text, first, second, letter) in
                [("\u{1F642}\u{1F642}\u{0629}", 0, 4, 8), ("\u{05DD}\u{1F642}\u{1F642}", 2, 6, 0)]
            {
                let layout = set_wide(text, mode);
                let glyphs = layout.glyphs();
                assert_eq!(glyphs.len(), 3, "{text:?}");
                let at = |byte: usize| *glyphs.iter().find(|glyph| glyph.text == byte).expect("a glyph of the character");
                let (first, second, letter) = (at(first), at(second), at(letter));
                assert_eq!(first.x, second.x);
                assert!((first.y - second.y - 10.0).abs() < 0.01, "{text:?}: {} and {}", first.y, second.y);
                // What is read later stands higher, the letter too.
                assert_eq!(letter.y < second.y, letter.text > second.text, "{text:?}");
            }
        }
    }

    #[test]
    fn every_character_that_stands_is_set_when_it_is_read_from_the_right() {
        let texts = [
            "©©\u{0629}",
            "©©\u{05DD}",
            "\u{05D0}±±\u{05DD}",
            "\u{0629}①②",
            "\u{0629}©\u{FE0F}",
            "\u{0629}\u{2764}\u{FE0F}\u{2764}\u{FE0F}",
            "\u{202E}中中",
        ];
        for text in texts {
            for mode in [WritingMode::VerticalRl, WritingMode::VerticalLr] {
                let layout = set_wide(text, mode);
                let mut set: Vec<usize> = layout.glyphs().iter().map(|glyph| glyph.text).collect();
                set.sort_unstable();
                set.dedup();
                let visible = |c: char| !matches!(c, '\u{FE0F}' | '\u{202E}');
                let characters: Vec<usize> =
                    text.char_indices().filter(|&(_, c)| visible(c)).map(|(byte, _)| byte).collect();
                assert!(characters.iter().all(|byte| set.contains(byte)), "{text:?}: {set:?}");
                // Broken after every character, it is set too.
                let broken = Paragraph { width: Some(1.0), writing_mode: mode, ..Paragraph::new(text, style()) };
                assert!(!broken.layout(&mut fonts()).lines.is_empty());
            }
        }
    }
}
