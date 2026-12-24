use std::collections::HashSet;

use sigil_core::{Error, Result};
use taffy::{AvailableSpace, Layout, NodeId, Size, Style};

use crate::content::Extent;
use crate::tree::Tree;
use crate::{laying, property, rounding};

/// A tree of boxes, kept between layouts.
///
/// A box is a Taffy node: the crate keeps the tree and drives Taffy's
/// algorithms over it. A change to a box's style, children or measured
/// content marks it and the boxes it is in, the next [`Boxes::compute`]
/// lays out only what is marked, and only what that laid out otherwise is
/// rounded and compared.
#[derive(Clone, Debug, Default)]
pub struct Boxes {
    tree: Tree,
}

impl Boxes {
    pub fn new() -> Self {
        Self::default()
    }

    /// A box with Taffy's default style and no children.
    pub fn create(&mut self) -> NodeId {
        self.tree.create()
    }

    /// Takes a box out of the tree. Its children stay, with no parent.
    pub fn remove(&mut self, node: NodeId) -> Result<()> {
        self.known(node)?;
        self.tree.remove(node);
        Ok(())
    }

    /// How many boxes the tree holds, attached or not.
    pub fn len(&self) -> usize {
        self.tree.len()
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Makes `children`, in that order, the whole of what `parent` holds. A
    /// child that had another parent leaves it, and [`Boxes::changed`]
    /// answers it after the next layout wherever that puts it, since where a
    /// box stands is told from its parent. A box is refused among what it
    /// holds, however deep, and the tree is then left as it was.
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
        // Only a child that comes from elsewhere with something in it can hold the parent.
        if children.iter().any(|&child| self.tree[child].parent != Some(parent) && !self.tree[child].children.is_empty()) {
            let mut around = self.tree[parent].parent;
            while let Some(node) = around {
                if seen.contains(&node) {
                    return Err(Error::new("a box cannot be put in one that it holds"));
                }
                around = self.tree[node].parent;
            }
        }
        self.tree.set_children(parent, children);
        Ok(())
    }

    /// Gives boxes their styles, many at once: each of `styles` is the boxes
    /// that take it and what it states.
    ///
    /// Such a box has what is stated and nothing else: Taffy's default with
    /// each property set from CSS text, as [`Boxes::set`] sets one, in the
    /// order given. A style is read once however many boxes take it, and a
    /// box listed under two has the later. A property or a value that is
    /// refused leaves every box as it was.
    pub fn give(&mut self, styles: &[(Vec<NodeId>, Vec<(&str, &str)>)]) -> Result<()> {
        // 1. Everything is read before any box is given anything.
        let mut read = Vec::with_capacity(styles.len());
        for (nodes, declared) in styles {
            for &node in nodes {
                self.known(node)?;
            }
            let mut style = Style::default();
            for (name, value) in declared {
                property::set(&mut style, name, value)?;
            }
            read.push(style);
        }
        // 2. None of it can be refused from here on.
        for ((nodes, _), style) in styles.iter().zip(read) {
            for &node in nodes {
                self.style_with(node, &style);
            }
        }
        Ok(())
    }

    /// Sets one property of a box's style from CSS text, and leaves the rest
    /// as they are.
    ///
    /// The names are those in [`crate::PROPERTIES`]. A length is `12px` or
    /// `50%`; a bare number is refused except where the property is a
    /// number, as `flex-grow` is.
    pub fn set(&mut self, node: NodeId, name: &str, value: &str) -> Result<()> {
        self.known(node)?;
        let mut style = self.tree[node].style.clone();
        property::set(&mut style, name, value)?;
        self.style_with(node, &style);
        Ok(())
    }

    /// Gives a box a style, which is a change only where it is another.
    fn style_with(&mut self, node: NodeId, style: &Style) {
        if self.tree[node].style == *style {
            return;
        }
        self.tree[node].style = style.clone();
        self.tree.mark(node);
    }

    /// Says that a box's own content has a size only the caller knows, such
    /// as text. [`Boxes::compute`] asks for it under `content`; `None` takes
    /// that back. Only a box with no children is asked.
    pub fn set_content(&mut self, node: NodeId, content: Option<u64>) -> Result<()> {
        self.known(node)?;
        self.tree[node].content = content;
        self.tree.mark(node);
        Ok(())
    }

    /// Says that what a box's content measures has changed, so the next
    /// layout asks again.
    pub fn mark(&mut self, node: NodeId) -> Result<()> {
        self.known(node)?;
        self.tree.mark(node);
        Ok(())
    }

    /// [`Boxes::mark`] for every box whose content has a number `changed` says
    /// yes to, for whoever knows contents by their numbers alone.
    pub fn mark_contents(&mut self, changed: impl Fn(u64) -> bool) {
        for node in self.tree.with_content(changed) {
            self.tree.mark(node);
        }
    }

    /// Lays out `root` and everything under it in the room given; an axis
    /// with no length takes what its content wants.
    ///
    /// `measure` answers the size of a leaf's content: it is called with the
    /// number given to [`Boxes::set_content`], the width and height already
    /// decided for the content, if any, inside the leaf's padding and
    /// border, and the room on offer along each axis. Taffy asks about one
    /// leaf more than once, at different widths, and remembers the answers
    /// until the leaf is marked. Where a width nothing had decided comes to
    /// another than the content answered for the room on offer, being longer
    /// than that room or bounded by the style, the height is asked for with
    /// that width decided, and a width with its height in the same way; so a
    /// box is as tall as what it holds is in the width the box has. The last
    /// a layout asks of a leaf it lays
    /// out gives both lengths as decided, in a parent of any kind: they are
    /// the room the content is laid out in, before the leaf's edges are
    /// rounded to whole units, and what `measure` answers then is not read
    /// where the parent left a length to the content.
    pub fn compute(
        &mut self,
        root: NodeId,
        width: Option<f32>,
        height: Option<f32>,
        measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
    ) -> Result<()> {
        self.known(root)?;
        let room = Size {
            width: width.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
            height: height.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
        };
        laying::lay_out(&mut self.tree, root, room, measure);
        rounding::round(&mut self.tree, root);
        Ok(())
    }

    /// The boxes in `root`'s tree, `root` among them, whose layout is not
    /// the one this last answered for them: where each stands in its
    /// parent, its size, its padding or its border differ, or it was never
    /// answered. Each is answered in the tree's order, a box before what it
    /// holds, and is remembered as it is now, so asking again after a
    /// [`Boxes::compute`] that changed nothing answers none.
    ///
    /// A layout notes the boxes it moves, and what is answered here is those
    /// noted since they were last answered that stand elsewhere than they did
    /// then, so what this costs is told by what moved. A note stays until it
    /// is answered: a caller that asks after every compute it takes the
    /// layout of is told exactly what each compute moved; one whose compute
    /// failed does not ask, and the next answer holds what that compute moved
    /// too. A box that is given another parent is answered again, and one
    /// that is removed is forgotten.
    pub fn changed(&mut self, root: NodeId) -> Result<Vec<NodeId>> {
        self.known(root)?;
        Ok(self.tree.changed(root))
    }

    /// Where the last layout put a box: its border box relative to its
    /// parent's, with the padding, border and margin it resolved to.
    pub fn layout(&self, node: NodeId) -> Result<&Layout> {
        self.known(node)?;
        Ok(&self.tree[node].rounded)
    }

    #[cfg(test)]
    pub(crate) fn tree(&mut self) -> &mut Tree {
        &mut self.tree
    }

    fn known(&self, node: NodeId) -> Result<()> {
        if self.tree.contains(node) {
            Ok(())
        } else {
            Err(Error::new(format!("box {} is not in this tree", u64::from(node))))
        }
    }
}
