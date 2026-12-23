use std::sync::Arc;

use sigil_layout::Extent;
use sigil_text::{Fonts, Layout, Paragraph, WritingMode};

/// How many settings of one text are kept: the least and the most it can
/// take, and enough rooms besides for one that moves among a dozen lengths
/// and back, as an animation that repeats does, to find each set.
const KEPT: usize = 16;

/// A paragraph, and the settings lately made of it.
///
/// A setting kept is the paragraph's at one extent, which is what names it:
/// how long a line may be, a width, or a height for text that stands in
/// columns, and none for lines that end only where the text does. The
/// paragraph never changes, so no setting goes stale; another paragraph is
/// another `Text`. The settings kept are those asked for most recently, up
/// to a fixed number, and they go with the text. All of them are set in the
/// fonts the first was asked for in, so one text is asked for in one
/// collection of fonts.
#[derive(Debug)]
pub struct Text {
    paragraph: Paragraph,
    /// The settings kept, the one asked for most recently last.
    settings: Vec<(Option<f32>, Arc<Layout>)>,
}

impl Text {
    /// A text to be set as `paragraph` says, but for its `width`: each
    /// setting is made at the extent asked for.
    pub fn new(paragraph: Paragraph) -> Self {
        Self { paragraph, settings: Vec::new() }
    }

    /// The paragraph the text is set from. Its `width` is the extent it
    /// was last set at.
    pub fn paragraph(&self) -> &Paragraph {
        &self.paragraph
    }

    /// The text set in lines no longer than `extent`, or the setting kept
    /// of it.
    pub fn set(&mut self, extent: Option<f32>, fonts: &mut Fonts) -> Arc<Layout> {
        let kept = self.settings.iter().position(|(length, _)| *length == extent);
        let setting = match kept {
            Some(at) => self.settings.remove(at),
            None => {
                if self.settings.len() >= KEPT {
                    self.settings.remove(0);
                }
                self.paragraph.width = extent;
                (extent, Arc::new(self.paragraph.layout(fonts)))
            }
        };
        let layout = Arc::clone(&setting.1);
        self.settings.push(setting);
        layout
    }

    /// The size of the text in the room a layout offers, asked as
    /// [`sigil_layout::Boxes::compute`] asks it: the lengths already
    /// decided, if any, and the room along each axis.
    ///
    /// A length that is decided is answered as it is. Any other is a whole
    /// number of units, so that a box rounded to the surface's grid is
    /// never smaller than what is set in it. None is below zero, which
    /// letters drawn together past where they start would come to.
    pub fn measure(
        &mut self,
        (known_width, known_height): (Option<f32>, Option<f32>),
        (width, height): (Extent, Extent),
        fonts: &mut Fonts,
    ) -> (f32, f32) {
        let whole = |length: f32| length.ceil().max(0.0);
        let decided = |length: f32| length.max(0.0);
        if self.is_vertical() {
            let set = self.set(known_height.or(room(height)), fonts);
            return (whole(set.width), known_height.map_or_else(|| whole(set.height), decided));
        }
        let set = self.set(known_width.or(room(width)), fonts);
        (known_width.map_or_else(|| whole(set.width), decided), whole(set.height))
    }

    /// Of a width and a height, the one the lines of the text run along.
    pub(crate) fn along(&self, width: f32, height: f32) -> f32 {
        if self.is_vertical() { height } else { width }
    }

    fn is_vertical(&self) -> bool {
        self.paragraph.writing_mode != WritingMode::HorizontalTb
    }
}

/// How long a line may be in the room offered: no length at all where a
/// line may be as long as the text wants.
fn room(offered: Extent) -> Option<f32> {
    match offered {
        Extent::Within(length) => length.is_finite().then_some(length),
        Extent::Least => Some(0.0),
        Extent::Most => None,
    }
}
