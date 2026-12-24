//! The room over a text's first line and under its last, cut back to its
//! letters, so that a box holds the type and not the line it stands in.

use parley::PositionedLayoutItem;
use sigil_picture::kurbo::Shape;

use crate::{Fonts, Layout, Paragraph, WritingMode};

/// Which ends of a text are cut back to its letters. The names are those of
/// the CSS `text-box-trim` property.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum TextBoxTrim {
    #[default]
    None,
    TrimStart,
    TrimEnd,
    TrimBoth,
}

/// The line of the face a first line is cut back to.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum OverEdge {
    /// The top the face gives its letters.
    #[default]
    Text,
    /// The top of its capitals.
    Cap,
    /// The top of its letter x.
    Ex,
}

/// The line of the face a last line is cut back to.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub enum UnderEdge {
    /// The bottom the face gives its letters.
    #[default]
    Text,
    /// The baseline.
    Alphabetic,
}

/// Where a text is cut back to, as the CSS `text-box-edge` property says
/// it.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct TextBoxEdge {
    pub over: OverEdge,
    pub under: UnderEdge,
}

impl TextBoxEdge {
    /// The value CSS writes as `text`: auto, text, or a line over, one of
    /// text, cap and ex, and one under, text or alphabetic.
    pub fn parse(text: &str) -> Option<Self> {
        if text == "auto" {
            return Some(Self::default());
        }
        let words: Vec<&str> = text.split_whitespace().collect();
        let (over, under) = match words[..] {
            ["auto" | "text"] => ("text", "text"),
            [over, under] => (over, under),
            _ => return None,
        };
        Some(Self {
            over: match over {
                "text" => OverEdge::Text,
                "cap" => OverEdge::Cap,
                "ex" => OverEdge::Ex,
                _ => return None,
            },
            under: match under {
                "text" => UnderEdge::Text,
                "alphabetic" => UnderEdge::Alphabetic,
                _ => return None,
            },
        })
    }
}

impl Paragraph {
    /// Cuts `layout` back to the letters at the ends the paragraph says,
    /// and moves what is left up to its top. In columns the line over is to
    /// the right of the letters, and the first column's side is cut first.
    pub(crate) fn trim_box(&self, layout: &mut Layout, fonts: &mut Fonts) {
        let (start, end) = match self.text_box_trim {
            TextBoxTrim::None => return,
            TextBoxTrim::TrimStart => (true, false),
            TextBoxTrim::TrimEnd => (false, true),
            TextBoxTrim::TrimBoth => (true, true),
        };
        let Some((over, under)) = self.edges(fonts) else {
            return;
        };
        let Some(last) = layout.lines.len().checked_sub(1) else {
            return;
        };
        match self.writing_mode {
            WritingMode::HorizontalTb => {
                if start {
                    let line = &mut layout.lines[0];
                    let cut = line.baseline - over - line.top;
                    line.top += cut;
                    layout.shift(0.0, -cut);
                    layout.height -= cut;
                }
                if end {
                    let line = &mut layout.lines[last];
                    let cut = line.bottom - line.baseline - under;
                    line.bottom -= cut;
                    layout.height -= cut;
                }
            }
            mode => {
                let from_the_right = mode == WritingMode::VerticalRl;
                let (rightmost, leftmost) = if from_the_right { (0, last) } else { (last, 0) };
                let (trim_right, trim_left) = if from_the_right { (start, end) } else { (end, start) };
                if trim_right {
                    let line = &mut layout.lines[rightmost];
                    let cut = line.left + line.width - line.baseline - over;
                    line.width -= cut;
                    layout.width -= cut;
                }
                if trim_left {
                    let line = &mut layout.lines[leftmost];
                    let cut = line.baseline - under - line.left;
                    line.left += cut;
                    line.width -= cut;
                    layout.shift(-cut, 0.0);
                    layout.width -= cut;
                }
            }
        }
    }

    /// How far above the baseline and below it the lines the text is cut
    /// back to are, in the face it sets the letter of its top edge in.
    pub(crate) fn edges(&self, fonts: &mut Fonts) -> Option<(f32, f32)> {
        let letter = if self.text_box_edge.over == OverEdge::Ex { "x" } else { "H" };
        let letter = Paragraph::new(letter, self.style.clone());
        fonts.shaped(&letter, |shaped| {
            let set = shaped.lines(&letter);
            let line = set.lines().next()?;
            let face = line.items().find_map(|item| match item {
                PositionedLayoutItem::GlyphRun(run) => Some(*run.run().font_metrics()),
                PositionedLayoutItem::InlineBox(_) => None,
            })?;
            // Many a face does not say how tall its capitals or its x are,
            // and the letter itself does.
            let tall = |stated: Option<f32>| {
                stated.filter(|height| *height > 0.0).unwrap_or_else(|| {
                    let outline = Layout::read(set, &letter.text).outline();
                    line.metrics().baseline - outline.bounding_box().y0 as f32
                })
            };
            let over = match self.text_box_edge.over {
                OverEdge::Text => face.ascent,
                OverEdge::Cap => tall(face.cap_height),
                OverEdge::Ex => tall(face.x_height),
            };
            let under = match self.text_box_edge.under {
                UnderEdge::Text => face.descent,
                UnderEdge::Alphabetic => 0.0,
            };
            Some((over, under))
        })
    }
}

impl Layout {
    /// Moves all of it.
    pub(crate) fn shift(&mut self, across: f32, down: f32) {
        for line in &mut self.lines {
            line.baseline += if self.vertical { across } else { down };
            line.left += across;
            line.middle += across;
            line.top += down;
            line.bottom += down;
        }
        for run in &mut self.runs {
            for glyph in &mut run.glyphs.glyphs {
                glyph.x += across;
                glyph.y += down;
            }
        }
        for placed in &mut self.boxes {
            placed.x += across;
            placed.y += down;
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{LineHeight, Style};

    /// Lines thirty tall of a face that reaches eight above the baseline
    /// and two below it, whose capitals are seven tall.
    fn paragraph(text: &str, text_box_trim: TextBoxTrim, edge: &str) -> Paragraph {
        let style = Style {
            family: crate::testing::SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(3.0),
            ..Style::default()
        };
        Paragraph { text_box_trim, text_box_edge: TextBoxEdge::parse(edge).unwrap(), ..Paragraph::new(text, style) }
    }

    fn set(paragraph: &Paragraph) -> Layout {
        paragraph.layout(&mut crate::testing::fonts())
    }

    #[test]
    fn the_ends_are_cut_back_to_the_face_and_the_lines_between_keep_their_pitch() {
        let plain = set(&paragraph("a\nb", TextBoxTrim::None, "text"));
        assert_eq!((plain.height, plain.lines[0].baseline), (60.0, 18.0));
        let both = set(&paragraph("a\nb", TextBoxTrim::TrimBoth, "text"));
        assert_eq!((both.height, both.lines[0].baseline, both.lines[1].baseline), (40.0, 8.0, 38.0));
        assert_eq!((both.lines[0].top, both.lines[1].top, both.lines[1].bottom), (0.0, 20.0, 40.0));
        assert_eq!(both.glyphs()[1].y, 38.0);
        let start = set(&paragraph("a", TextBoxTrim::TrimStart, "text"));
        assert_eq!((start.height, start.lines[0].baseline), (20.0, 8.0));
        let end = set(&paragraph("a", TextBoxTrim::TrimEnd, "text alphabetic"));
        assert_eq!((end.height, end.lines[0].baseline), (18.0, 18.0));
    }

    #[test]
    fn a_text_seated_on_its_capitals_is_as_tall_as_they_are() {
        let layout = set(&paragraph("H", TextBoxTrim::TrimBoth, "cap alphabetic"));
        let bounds = layout.outline().bounding_box();
        assert!((bounds.y0.abs()) < 0.01, "{bounds:?}");
        assert!((bounds.y1 - f64::from(layout.height)).abs() < 0.01, "{bounds:?} {}", layout.height);
        let small = set(&paragraph("x", TextBoxTrim::TrimBoth, "ex alphabetic"));
        assert!(small.height < layout.height);
    }

    #[test]
    fn columns_are_cut_at_their_own_sides() {
        let own = |mode| Paragraph { writing_mode: mode, ..paragraph("a\nb", TextBoxTrim::TrimStart, "text") };
        let right = set(&own(WritingMode::VerticalRl));
        assert_eq!((right.width, right.lines[0].baseline, right.lines[0].left), (50.0, 42.0, 30.0));
        let left = set(&own(WritingMode::VerticalLr));
        assert_eq!((left.width, left.lines[0].baseline, left.lines[0].left), (50.0, 2.0, 0.0));
    }

    #[test]
    fn an_edge_is_read_as_css_writes_it() {
        for text in ["cap", "", "alphabetic", "text cap", "cap ex", "text text text"] {
            assert_eq!(TextBoxEdge::parse(text), None, "{text:?}");
        }
        assert_eq!(TextBoxEdge::parse("auto"), TextBoxEdge::parse("text text"));
    }

    #[test]
    fn a_column_cut_back_has_its_lines_where_its_characters_are() {
        use crate::{TextDecorationLine, WritingMode};
        // An underline runs along the square of the type, which is as far from
        // its characters whatever room is cut off beside them.
        let style = Style {
            family: crate::testing::HAN_THEN_SANS.into(),
            size: 10.0,
            line_height: LineHeight::Multiple(3.0),
            text_decoration_line: TextDecorationLine::UNDERLINE,
            ..Style::default()
        };
        let own = |text_box_trim| {
            let own = Paragraph { text_box_trim, writing_mode: WritingMode::VerticalRl, ..Paragraph::new("\u{4e2d}", style.clone()) };
            let layout = own.layout(&mut crate::testing::fonts());
            layout.decorations[0].rect.x0 - f64::from(layout.glyphs()[0].x)
        };
        for trim in [TextBoxTrim::TrimStart, TextBoxTrim::TrimEnd, TextBoxTrim::TrimBoth] {
            assert!((own(trim) - own(TextBoxTrim::None)).abs() < 0.01, "{trim:?}");
        }
    }
}
