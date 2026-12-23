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
use sigil_picture::kurbo::{Affine, Rect};
use skrifa::instance::{LocationRef, NormalizedCoord, Size};
use skrifa::{FontRef, MetadataProvider};

use crate::over_parley::{Layout, Paragraph, Run};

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
struct Face<'a> {
    font: Option<FontRef<'a>>,
    size: f32,
    coords: Vec<NormalizedCoord>,
}

impl<'a> Face<'a> {
    fn of(run: &'a Run) -> Self {
        Self {
            font: FontRef::from_index(run.glyphs.font.data.as_ref(), run.glyphs.font.index).ok(),
            size: run.glyphs.size,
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
        let font = self.font.as_ref()?;
        let plain = font.charmap().map(character)?;
        if plain.to_u32() != glyph {
            return None;
        }
        font.glyph_metrics(Size::new(self.size), LocationRef::new(&self.coords)).advance_width(plain)
    }
}

impl Layout {
    /// The layout of `paragraph` stood on end: its lines as columns that
    /// stack from the right, or from the left where its mode is
    /// [`WritingMode::VerticalLr`].
    pub(crate) fn upend(self, paragraph: &Paragraph) -> Layout {
        let text = paragraph.text.as_str();
        let across = self.height;
        let quarter = Affine::new([0.0, 1.0, -1.0, 0.0, 0.0, 0.0]);
        // Where a line's left edge and its baseline go across the page.
        let columns: Vec<(f32, f32, f32)> = self
            .lines
            .iter()
            .map(|line| {
                let left = match paragraph.writing_mode {
                    WritingMode::VerticalLr => line.top,
                    _ => across - line.bottom,
                };
                (left, left + line.bottom - line.baseline, left + (line.bottom - line.top) / 2.0)
            })
            .collect();

        let mut runs: Vec<Run> = Vec::with_capacity(self.runs.len());
        for run in &self.runs {
            let Some(&(_, baseline, middle)) = columns.get(run.line) else {
                continue;
            };
            let across_baseline = self.lines[run.line].baseline;
            let face = Face::of(run);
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
            let mut first = true;
            while from < run.glyphs.glyphs.len() {
                let upright = stands(from);
                let to = from + (from..run.glyphs.glyphs.len()).take_while(|index| stands(*index) == upright).count();
                let mut part = Run {
                    line: run.line,
                    glyphs: run.glyphs.clone(),
                    text: run.text[from..to].to_vec(),
                    clusters: run.clusters[from..to].to_vec(),
                    words: run.words[from..to].to_vec(),
                    advances: run.advances[from..to].to_vec(),
                    starts: Some(starts[from..to].to_vec()),
                    decorations: Vec::new(),
                    colored_by: run.colored_by,
                    upright: None,
                };
                part.glyphs.glyphs = (from..to)
                    .map(|index| {
                        let glyph = &run.glyphs.glyphs[index];
                        let (x, y) = match (&run.upright, lying[index]) {
                            // Where the face puts it, from the column's
                            // middle and the point the glyph starts at.
                            (Some(offsets), None) => (middle + offsets[index].0, glyph.x + offsets[index].1),
                            // On its side in the room it was given down
                            // the column, centred in it.
                            (Some(_), Some(across)) => (baseline, glyph.x + (run.advances[index] - across) / 2.0),
                            (None, _) => (baseline - (glyph.y - across_baseline), glyph.x),
                        };
                        sigil_picture::Glyph { id: glyph.id, x, y }
                    })
                    .collect();
                if !upright {
                    part.glyphs.glyph_transform = Some(match run.glyphs.glyph_transform {
                        Some(slant) => quarter * slant,
                        None => quarter,
                    });
                }
                if first {
                    // A bar under a line lies to the left of a column.
                    part.decorations = run
                        .decorations
                        .iter()
                        .map(|(bar, color)| {
                            let near = f64::from(baseline) - (bar.y1 - f64::from(across_baseline));
                            let far = f64::from(baseline) - (bar.y0 - f64::from(across_baseline));
                            (Rect::new(near, bar.x0, far, bar.x1), *color)
                        })
                        .collect();
                    first = false;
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
                let align = paragraph.inline_boxes.get(placed.index)?.vertical_align;
                let middle = paragraph.stands().then_some(middle);
                Some(placed.upend(align, left, middle, self.lines[placed.line].bottom))
            })
            .collect();
        let lines = self
            .lines
            .iter()
            .zip(&columns)
            .map(|(line, (left, baseline, _))| crate::over_parley::Line {
                text: line.text.clone(),
                baseline: *baseline,
                top: line.left,
                bottom: line.left + line.width,
                left: *left,
                width: line.bottom - line.top,
                ascent: line.ascent,
                descent: line.descent,
                hung: line.hung,
            })
            .collect::<Vec<_>>();
        Layout {
            width: across,
            height: lines.iter().map(|line| line.bottom).fold(0.0, f32::max),
            lines,
            runs,
            boxes,
            clusters: self.clusters,
            words: self.words,
            overflow: self.overflow,
            vertical: true,
        }
    }
}

#[cfg(test)]
mod tests {
    use sigil_picture::kurbo::Shape;

    use super::*;
    use crate::over_parley::{Fonts, LineHeight, Style};

    /// A face of Latin letters that advance 0.6 em and one of a Han
    /// character and a kana that advance a whole em.
    fn fonts() -> Fonts {
        crate::over_parley::testing::fonts()
    }

    fn set(text: &str, mode: WritingMode) -> Layout {
        let style = Style {
            family: crate::over_parley::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(2.0),
            ..Style::default()
        };
        Paragraph {
            width: Some(25.0),
            writing_mode: mode,
            ..Paragraph::new(text, style)
        }
        .layout(&mut fonts())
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
}
