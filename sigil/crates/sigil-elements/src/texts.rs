use std::cell::RefCell;
use std::collections::{HashMap, HashSet};
use std::rc::Rc;
use std::sync::{Arc, Mutex, PoisonError};

use sigil_core::{Error, Result};
use sigil_layout::{Boxes, Extent};
use sigil_text::Fonts;

use crate::Text;

/// The text of one leaf.
#[derive(Debug)]
struct Held {
    text: Arc<Mutex<Text>>,
    fonts: Rc<RefCell<Fonts>>,
    /// How long a line could be in the room the leaf was last laid out in.
    extent: Option<f32>,
    /// The extent [`Texts::compute`] last answered for the leaf.
    answered: Option<f32>,
    /// The [`Fonts::revision`] the leaf was last laid out by.
    revision: u64,
}

/// The texts of the leaves of one tree of boxes, by the number each leaf's
/// content was given with [`Boxes::set_content`].
///
/// A text is held for a leaf until another is, or until it is let go of.
/// The boxes keep what they were told of a leaf's size, so whoever gives a
/// leaf another text, or none, marks its box with [`Boxes::mark`]; a leaf
/// taken out of the tree is let go of by whoever took it out.
#[derive(Debug, Default)]
pub struct Texts {
    held: HashMap<u64, Held>,
}

impl Texts {
    pub fn new() -> Self {
        Self::default()
    }

    /// Has the leaf whose content is `content` measured as `text`, set in
    /// `fonts`. The leaf starts anew: the next layout that lays it out
    /// answers the extent it is laid out at.
    pub fn hold(&mut self, content: u64, text: Arc<Mutex<Text>>, fonts: Rc<RefCell<Fonts>>) {
        let revision = fonts.try_borrow().map_or(0, |fonts| fonts.revision());
        self.held.insert(content, Held { text, fonts, extent: None, answered: None, revision });
    }

    /// Lets go of a leaf's text, if one is held: the leaf is the caller's
    /// to measure again.
    pub fn let_go(&mut self, content: u64) {
        self.held.remove(&content);
    }

    /// Whether the fonts of a text held here are setting another text, so
    /// that [`Texts::compute`] is refused.
    pub fn busy(&self) -> bool {
        self.held.values().any(|held| held.fonts.try_borrow_mut().is_err())
    }

    /// Has each leaf whose fonts have had one registered since start anew.
    fn refresh(&mut self, boxes: &mut Boxes) {
        let mut stale = HashSet::new();
        for (content, held) in &mut self.held {
            let revision = held.fonts.try_borrow().map_or(held.revision, |fonts| fonts.revision());
            if held.revision != revision {
                (held.revision, held.extent, held.answered) = (revision, None, None);
                stale.insert(*content);
            }
        }
        if !stale.is_empty() {
            boxes.mark_contents(|content| stale.contains(&content));
        }
    }

    /// Lays out the box numbered `root`, as its id converts to, in the way
    /// [`Boxes::compute`] does, measuring each leaf a
    /// text is held for and asking `other` only for the rest.
    ///
    /// Answers the texts laid out in lines of another length than was last
    /// answered for them, each with that length: how wide the room the
    /// leaf's content was laid out in is, or for text in columns how tall,
    /// before the leaf's edges are rounded to whole units. Set at that
    /// length a text has the lines its box was made for.
    ///
    /// A leaf whose fonts have had one registered since the last layout is
    /// measured anew and answered again, whether or not its length is another.
    ///
    /// The fonts of a text are borrowed only while it is being set, so
    /// `other` may set text in them. Fonts that are setting another text
    /// when this is called are refused, and the leaves whose texts are in
    /// them are given no size, which the boxes keep until those leaves are
    /// marked.
    pub fn compute(
        &mut self,
        boxes: &mut Boxes,
        root: u64,
        width: Option<f32>,
        height: Option<f32>,
        mut other: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
    ) -> Result<Vec<(u64, f32)>> {
        self.refresh(boxes);
        let mut laid_out = Vec::new();
        let mut busy = false;
        boxes.compute(root.into(), width, height, |content, known, offered| {
            let Some(held) = self.held.get_mut(&content) else {
                return other(content, known, offered);
            };
            let Ok(mut fonts) = held.fonts.try_borrow_mut() else {
                busy = true;
                return (0.0, 0.0);
            };
            // A text whose setting panicked still holds a paragraph and
            // whole settings of it, so it is used as it is.
            let mut text = held.text.lock().unwrap_or_else(PoisonError::into_inner);
            if let (Some(width), Some(height)) = known {
                // Both lengths decided are the room the leaf is laid out in.
                held.extent = Some(text.along(width, height));
                laid_out.push(content);
            }
            text.measure(known, offered, &mut fonts)
        })?;
        if busy {
            return Err(Error::new("a text cannot be measured in fonts that are setting another text"));
        }
        // A leaf laid out more than once is answered once, as it was last.
        let mut moved = Vec::new();
        for content in laid_out {
            if let Some(held) = self.held.get_mut(&content)
                && held.extent != held.answered
                && let Some(extent) = held.extent
            {
                held.answered = held.extent;
                moved.push((content, extent));
            }
        }
        Ok(moved)
    }
}
