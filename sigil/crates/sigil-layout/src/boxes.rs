use std::collections::HashSet;

use sigil_core::{Error, Result};
use taffy::{AlignItems, AvailableSpace, Layout, NodeId, Size, Style};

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
    /// The boxes whose style lines up by baselines: what they hold, or
    /// themselves in the box that holds them.
    lined: HashSet<NodeId>,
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
        self.lined.remove(&node);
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

    /// Gives each of `nodes` the style that `declared` states and nothing
    /// else: Taffy's default with each property set from CSS text, as
    /// [`Boxes::set`] sets one, in the order given.
    ///
    /// The style is read once however many boxes are given it. A property or
    /// a value that is refused leaves every box as it was.
    pub fn give(&mut self, nodes: &[NodeId], declared: &[(&str, &str)]) -> Result<()> {
        for &node in nodes {
            self.known(node)?;
        }
        let mut style = Style::default();
        for (name, value) in declared {
            property::set(&mut style, name, value)?;
        }
        for &node in nodes {
            self.style_with(node, style.clone());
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
        self.style_with(node, style);
        Ok(())
    }

    /// Gives a box a style, which is a change only where it is another.
    fn style_with(&mut self, node: NodeId, style: Style) {
        if self.tree[node].style == style {
            return;
        }
        if style.align_items == AlignItems::BASELINE || style.align_self == Some(AlignItems::BASELINE) {
            self.lined.insert(node);
        } else {
            self.lined.remove(&node);
        }
        self.tree[node].style = style;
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
        self.mark_lined();
        let room = Size {
            width: width.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
            height: height.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
        };
        laying::lay_out(&mut self.tree, root, room, measure);
        rounding::round(&mut self.tree, root);
        Ok(())
    }

    /// Marks every box whose children are lined up by their baselines.
    ///
    /// workaround: to find the baselines of a row's children, Taffy lays each
    /// child out in full even where the row is only being measured, over the
    /// layout the child's own boxes were last given; and where nothing in the
    /// row was marked it answers the row's final layout as kept, so nothing
    /// puts theirs back. A row that is marked is laid out again after it was
    /// measured, and with it what it holds.
    fn mark_lined(&mut self) {
        let mut rows = HashSet::new();
        for &node in &self.lined {
            let held = &self.tree[node];
            if held.style.align_items == AlignItems::BASELINE {
                rows.insert(node);
            }
            if held.style.align_self == Some(AlignItems::BASELINE) {
                rows.extend(held.parent);
            }
        }
        for row in rows {
            self.tree.mark(row);
        }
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
