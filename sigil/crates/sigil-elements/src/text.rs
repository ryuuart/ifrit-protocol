use std::sync::Arc;

use sigil_layout::Extent;
use sigil_text::{Flow, Fonts, Layout, Paragraph, ShapedParagraph, WritingMode};

/// How many settings of one text are kept, and how many sizes: the least and the most it can
/// take, and enough rooms besides for one that moves among a dozen lengths
/// and back, as an animation that repeats does, to find each set.
const KEPT: usize = 16;

/// A paragraph, and the sizes and the settings lately worked out of it.
///
/// What is kept is the paragraph's at one extent, which is what names it:
/// how long a line may be, a width, or a height for text that stands in
/// columns, and none for lines that end only where the text does. A size
/// is kept apart from the setting, since most lengths layout asks about are
/// never painted and their glyphs never read. The paragraph never changes,
/// another being another `Text`, so what is kept goes stale only when a font
/// is registered in the fonts it was set in, and is then let go of. The
/// settings kept are those asked for most recently and the sizes those
/// worked out most recently, each up to a fixed number, and they go with
/// the text. All of them are set in the fonts the first was asked for in,
/// so one text is asked for in one collection of fonts. The text is held
/// shaped for as long, so no further length shapes it again.
#[derive(Debug)]
pub struct Text {
    paragraph: ShapedParagraph,
    /// The settings kept, the one asked for most recently last.
    settings: Vec<(Option<f32>, Arc<Layout>)>,
    /// The sizes kept, the one worked out last at the end.
    sizes: Vec<(Option<f32>, (f32, f32))>,
    /// The size of the text made as narrow as it goes, once asked for.
    least: Option<(f32, f32)>,
    /// The [`Fonts::revision`] all of them are of.
    revision: u64,
}

impl Text {
    /// A text to be set as `paragraph` says, but for its `width`: each
    /// setting is made at the extent asked for.
    pub fn new(paragraph: Paragraph) -> Self {
        Self { paragraph: ShapedParagraph::new(paragraph), settings: Vec::new(), sizes: Vec::new(), least: None, revision: 0 }
    }

    /// Lets go of what was set in faces another might now be found before.
    fn refresh(&mut self, fonts: &Fonts) {
        if self.revision != fonts.revision() {
            self.revision = fonts.revision();
            self.settings.clear();
            self.sizes.clear();
            self.least = None;
        }
    }

    /// The paragraph the text is set from. Its `width` is the extent it
    /// was last set at.
    pub fn paragraph(&self) -> &Paragraph {
        self.paragraph.paragraph()
    }

    /// The text set in lines no longer than `extent`, or the setting kept
    /// of it.
    pub fn set(&mut self, extent: Option<f32>, fonts: &mut Fonts) -> Arc<Layout> {
        self.refresh(fonts);
        let kept = self.settings.iter().position(|(length, _)| *length == extent);
        let setting = match kept {
            Some(at) => self.settings.remove(at),
            None => {
                if self.settings.len() >= KEPT {
                    self.settings.remove(0);
                }
                (extent, Arc::new(self.paragraph.layout(extent, fonts)))
            }
        };
        let layout = Arc::clone(&setting.1);
        self.settings.push(setting);
        layout
    }

    /// The text set into `flow`, afresh each time: a flow says nothing of
    /// whether it opens where it did before.
    pub fn set_in(&mut self, flow: &mut dyn Flow, fonts: &mut Fonts) -> Layout {
        self.paragraph.layout_in(fonts, flow)
    }

    /// How wide and how tall the text is in lines no longer than `extent`:
    /// what [`Text::set`] would set there, whose glyphs are read only where
    /// its lines alone do not say.
    pub fn size(&mut self, extent: Option<f32>, fonts: &mut Fonts) -> (f32, f32) {
        self.refresh(fonts);
        if let Some((_, size)) = self.sizes.iter().find(|(length, _)| *length == extent) {
            return *size;
        }
        let size = match self.paragraph.measure(extent, fonts) {
            Some(size) => size,
            None => {
                let set = self.set(extent, fonts);
                (set.width, set.height)
            }
        };
        if self.sizes.len() >= KEPT {
            self.sizes.remove(0);
        }
        self.sizes.push((extent, size));
        size
    }

    /// How wide and how tall the text is made as narrow as it goes: as wide as
    /// the widest part of it no line breaks within, and as tall as it is there.
    pub fn least_size(&mut self, fonts: &mut Fonts) -> (f32, f32) {
        self.refresh(fonts);
        *self.least.get_or_insert_with(|| self.paragraph.least_size(fonts))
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
        self.refresh(fonts);
        let whole = |length: f32| length.ceil().max(0.0);
        let decided = |length: f32| length.max(0.0);
        if self.is_vertical() {
            let set = self.offered(known_height, height, fonts);
            return (whole(set.0), known_height.map_or_else(|| whole(set.1), decided));
        }
        let set = self.offered(known_width, width, fonts);
        (known_width.map_or_else(|| whole(set.0), decided), whole(set.1))
    }

    /// How wide and how tall the text is in lines of the length `known`, or of
    /// what is `offered` where none is.
    fn offered(&mut self, known: Option<f32>, offered: Extent, fonts: &mut Fonts) -> (f32, f32) {
        match offered {
            _ if known.is_some() => self.size(known, fonts),
            Extent::Least => self.least_size(fonts),
            Extent::Within(length) => self.size(length.is_finite().then_some(length), fonts),
            Extent::Most => self.size(None, fonts),
        }
    }

    /// Of a width and a height, the one the lines of the text run along.
    pub(crate) fn along(&self, width: f32, height: f32) -> f32 {
        if self.is_vertical() { height } else { width }
    }

    fn is_vertical(&self) -> bool {
        self.paragraph().writing_mode != WritingMode::HorizontalTb
    }
}
