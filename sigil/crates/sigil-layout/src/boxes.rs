use std::collections::{HashMap, HashSet};

use sigil_core::{Error, Result};
use taffy::{AvailableSpace, Layout, NodeId, Point, Rect, RunMode, Size, Style, TaffyTree, TraversePartialTree};

use crate::property;

/// How much room a leaf is offered along one axis when it is asked its size.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Extent {
    /// This much and no more.
    Within(f32),
    /// As little as the content can take: text breaks wherever it may.
    Least,
    /// As much as the content wants: text breaks only where it must.
    Most,
}

impl From<AvailableSpace> for Extent {
    fn from(space: AvailableSpace) -> Self {
        match space {
            AvailableSpace::Definite(length) => Self::Within(length),
            AvailableSpace::MinContent => Self::Least,
            AvailableSpace::MaxContent => Self::Most,
        }
    }
}

/// What of a box's layout [`Boxes::changed`] compares: where it stands in
/// its parent, its size, its padding and its border.
#[derive(Clone, Copy, Debug, PartialEq)]
struct Answered {
    location: Point<f32>,
    size: Size<f32>,
    padding: Rect<f32>,
    border: Rect<f32>,
}

impl From<&Layout> for Answered {
    fn from(layout: &Layout) -> Self {
        Self { location: layout.location, size: layout.size, padding: layout.padding, border: layout.border }
    }
}

/// A tree of boxes, kept between layouts.
///
/// A box is a Taffy node. A change to a box's style, children or measured
/// content marks it and its ancestors, and the next [`Boxes::compute`] lays
/// out only what is marked.
#[derive(Debug)]
pub struct Boxes {
    tree: TaffyTree<u64>,
    live: HashSet<NodeId>,
    /// The layout [`Boxes::changed`] last answered for each box it answered.
    answered: HashMap<NodeId, Answered>,
}

impl Default for Boxes {
    fn default() -> Self {
        Self::new()
    }
}

impl Boxes {
    pub fn new() -> Self {
        Self { tree: TaffyTree::new(), live: HashSet::new(), answered: HashMap::new() }
    }

    /// A box with Taffy's default style and no children.
    pub fn create(&mut self) -> NodeId {
        let node = self
            .tree
            .new_leaf(Style::default())
            .expect("a Taffy tree makes a leaf without failing");
        self.live.insert(node);
        node
    }

    /// Takes a box out of the tree. Its children stay, with no parent.
    pub fn remove(&mut self, node: NodeId) -> Result<()> {
        self.known(node)?;
        self.tree.remove(node).map_err(taffy_error)?;
        self.live.remove(&node);
        self.answered.remove(&node);
        Ok(())
    }

    /// How many boxes the tree holds, attached or not.
    pub fn len(&self) -> usize {
        self.live.len()
    }

    pub fn is_empty(&self) -> bool {
        self.live.is_empty()
    }

    /// Makes `children`, in that order, the whole of what `parent` holds. A
    /// child that had another parent leaves it.
    pub fn set_children(&mut self, parent: NodeId, children: &[NodeId]) -> Result<()> {
        self.known(parent)?;
        let mut seen = HashSet::with_capacity(children.len());
        for &child in children {
            self.known(child)?;
            if child == parent {
                return Err(Error::new("a box cannot be its own child"));
            }
            if !seen.insert(child) {
                return Err(Error::new("a box is listed twice among the children of one parent"));
            }
        }
        self.tree.set_children(parent, children).map_err(taffy_error)
    }

    /// Sets one property of a box's style from CSS text.
    ///
    /// The names are those in [`crate::PROPERTIES`]. A length is `12px` or
    /// `50%`; a bare number is refused except where the property is a
    /// number, as `flex-grow` is.
    pub fn set(&mut self, node: NodeId, name: &str, value: &str) -> Result<()> {
        self.known(node)?;
        let mut style = self.tree.style(node).map_err(taffy_error)?.clone();
        property::set(&mut style, name, value)?;
        self.tree.set_style(node, style).map_err(taffy_error)
    }

    /// Puts one property of a box's style back to Taffy's default.
    pub fn reset(&mut self, node: NodeId, name: &str) -> Result<()> {
        self.known(node)?;
        let mut style = self.tree.style(node).map_err(taffy_error)?.clone();
        property::reset(&mut style, name)?;
        self.tree.set_style(node, style).map_err(taffy_error)
    }

    /// Says that a box's own content has a size only the caller knows, such
    /// as text. [`Boxes::compute`] asks for it under `content`; `None` takes
    /// that back. Only a box with no children is asked.
    pub fn set_content(&mut self, node: NodeId, content: Option<u64>) -> Result<()> {
        self.known(node)?;
        self.tree.set_node_context(node, content).map_err(taffy_error)
    }

    /// Says that what a box's content measures has changed, so the next
    /// layout asks again.
    pub fn mark(&mut self, node: NodeId) -> Result<()> {
        self.known(node)?;
        self.tree.mark_dirty(node).map_err(taffy_error)
    }

    /// Lays out `root` and everything under it in the room given; an axis
    /// with no length takes what its content wants.
    ///
    /// `measure` answers the size of a leaf's content: it is called with the
    /// number given to [`Boxes::set_content`], the width and height already
    /// decided for the content, if any, inside the leaf's padding and
    /// border, and the room on offer along each axis. Taffy asks about one
    /// leaf more than once, at different widths, and remembers the answers
    /// until the leaf is marked. The last a layout asks of a leaf it lays
    /// out gives both lengths as decided: they are the room the content
    /// is laid out in, before the leaf's edges are rounded to whole units.
    pub fn compute(
        &mut self,
        root: NodeId,
        width: Option<f32>,
        height: Option<f32>,
        mut measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
    ) -> Result<()> {
        self.known(root)?;
        let room = Size {
            width: width.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
            height: height.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
        };
        self.tree
            .compute_layout_with_measure(root, room, |inputs, _, content, style| {
                let laying_out = inputs.run_mode == RunMode::PerformLayout;
                taffy::compute_leaf_layout(
                    inputs,
                    style,
                    |_, _| 0.0,
                    |known, available| {
                        // Taffy gives the border box's lengths as known, and
                        // along an axis whose length is known the room on
                        // offer is the content's share of it, inside the
                        // padding and border. Laying a leaf out, it gives no
                        // length as known and offers the content exactly
                        // the room it is laid out in.
                        let content_box = |known: Option<f32>, offered: AvailableSpace| {
                            if known.is_some() || laying_out { offered.into_option() } else { None }
                        };
                        let known = Size {
                            width: content_box(known.width, available.width),
                            height: content_box(known.height, available.height),
                        };
                        if let (Size { width: Some(width), height: Some(height) }, false) = (known, laying_out) {
                            return Size { width, height };
                        }
                        let Some(&mut content) = content else {
                            return Size::ZERO;
                        };
                        let (width, height) = measure(
                            content,
                            (known.width, known.height),
                            (available.width.into(), available.height.into()),
                        );
                        Size { width, height }
                    },
                )
            })
            .map_err(taffy_error)
    }

    /// The boxes in `root`'s tree, `root` among them, whose layout is not
    /// the one this last answered for them: where each stands in its
    /// parent, its size, its padding or its border differ, or it was never
    /// answered. Each is answered in the tree's order, a box before what it
    /// holds, and is remembered as it is now, so asking again after a
    /// [`Boxes::compute`] that changed nothing answers none.
    ///
    /// A caller that asks after every compute it takes the layout of is told
    /// exactly what each compute moved; one whose compute failed does not
    /// ask, and the next answer holds what that compute moved too.
    pub fn changed(&mut self, root: NodeId) -> Result<Vec<NodeId>> {
        self.known(root)?;
        let mut changed = Vec::new();
        let mut waiting = vec![root];
        while let Some(node) = waiting.pop() {
            let now = Answered::from(self.tree.layout(node).map_err(taffy_error)?);
            if self.answered.insert(node, now) != Some(now) {
                changed.push(node);
            }
            let first = waiting.len();
            waiting.extend(self.tree.child_ids(node));
            waiting[first..].reverse();
        }
        Ok(changed)
    }

    /// Where the last layout put a box: its border box relative to its
    /// parent's, with the padding, border and margin it resolved to.
    pub fn layout(&self, node: NodeId) -> Result<&Layout> {
        self.known(node)?;
        self.tree.layout(node).map_err(taffy_error)
    }

    #[cfg(test)]
    pub(crate) fn style(&self, node: NodeId) -> &Style {
        self.tree.style(node).expect("a box made in a test is in its tree")
    }

    fn known(&self, node: NodeId) -> Result<()> {
        if self.live.contains(&node) {
            Ok(())
        } else {
            Err(Error::new(format!("box {} is not in this tree", u64::from(node))))
        }
    }
}

fn taffy_error(error: taffy::TaffyError) -> Error {
    Error::new(error.to_string())
}
