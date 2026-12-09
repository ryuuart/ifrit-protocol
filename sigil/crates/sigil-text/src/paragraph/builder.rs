//! A paragraph built run by run, under a stack of partial styles laid over
//! a base.

use crate::paragraph::{Paragraph, Placeholder, Settings};
use crate::style::{Partial, Style};

/// Builds a [`Paragraph`] from runs of text, each set in the style on top of
/// a stack: the base at the bottom, and each partial pushed laid over the
/// style beneath it.
///
/// ```
/// # use sigil_text::paragraph::Paragraph;
/// # use sigil_text::style::{Partial, Style};
/// let paragraph = Paragraph::builder(Style::default())
///     .text("plain ")
///     .push(Partial { size: Some(24.0), ..Partial::default() })
///     .text("large")
///     .pop()
///     .build();
/// assert_eq!(paragraph.spans().len(), 2);
/// assert_eq!(paragraph.style_at(6).shaping.size, 24.0);
/// ```
#[derive(Debug)]
pub struct ParagraphBuilder {
    paragraph: Paragraph,
    /// The base and every style pushed over it; never empty.
    styles: Vec<Style>,
}

impl ParagraphBuilder {
    /// A builder whose runs are set in `base` until a partial is pushed.
    pub fn new(base: Style) -> Self {
        Self {
            paragraph: Paragraph::empty(base.clone()),
            styles: vec![base],
        }
    }

    fn style(&self) -> Style {
        self.styles.last().cloned().unwrap_or_default()
    }

    /// Appends `text` in the style on top of the stack.
    pub fn text(mut self, text: &str) -> Self {
        let style = self.style();
        self.paragraph.push(text, style);
        self
    }

    /// Lays `partial` over the style on top of the stack, for the runs that
    /// follow until it is popped.
    pub fn push(mut self, partial: Partial) -> Self {
        let style = self.style().with(&partial);
        self.styles.push(style);
        self
    }

    /// Takes the last partial pushed off the stack. The base stays.
    pub fn pop(mut self) -> Self {
        if self.styles.len() > 1 {
            self.styles.pop();
        }
        self
    }

    /// Appends an inline slot, its glue measured in the style on top of the
    /// stack.
    pub fn placeholder(mut self, placeholder: Placeholder) -> Self {
        let style = self.style();
        self.paragraph.push_placeholder(placeholder, style);
        self
    }

    /// Sets the paragraph's settings.
    pub fn settings(mut self, settings: Settings) -> Self {
        self.paragraph.set_settings(settings);
        self
    }

    /// The paragraph built.
    pub fn build(self) -> Paragraph {
        self.paragraph
    }
}
