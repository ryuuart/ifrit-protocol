//! What a paragraph measures as a whole: the strut every line is at least
//! as tall as, and the width it would take on one line.

use crate::fonts::{FaceMetrics, Fonts};
use crate::paragraph::Paragraph;
use crate::style::Style;

impl Paragraph {
    /// The paragraph's strut: the metrics of the face its first span is set
    /// in, at that span's size, which a default single-spaced line is
    /// measured from. `None` only when the collection holds no face.
    pub fn strut(&self, fonts: &mut Fonts) -> Option<FaceMetrics> {
        strut_of(fonts, self.style_at(0))
    }

    /// The strut of the span `offset` falls in, past the end of the text
    /// the last span's: a block's own strut, which its line pitch is
    /// measured from. A text of one style answers alike wherever it is
    /// asked.
    pub fn strut_at(&self, fonts: &mut Fonts, offset: usize) -> Option<FaceMetrics> {
        strut_of(fonts, self.style_at(offset))
    }

    /// The width the paragraph would take on one line: every word's content
    /// and the glue between them, the last word's glue left out. Shapes
    /// every word that is not yet shaped.
    pub fn natural_width(&mut self, fonts: &mut Fonts) -> f32 {
        self.shape(fonts);
        let shaped = self.shaped();
        let mut width = 0.0;
        for (index, word) in shaped.iter().enumerate() {
            width += word.width;
            if index + 1 < shaped.len() {
                width += word.space_width;
            }
        }
        width
    }
}

fn strut_of(fonts: &mut Fonts, style: &Style) -> Option<FaceMetrics> {
    let face = fonts.face(&style.shaping)?;
    Some(FaceMetrics::of(&face, style.shaping.size))
}
