use std::collections::{HashMap, HashSet};

use sigil_core::{Error, Result};
use taffy::{
    AlignItems, AvailableSpace, Layout, NodeId, Point, Rect, ResolveOrZero, RunMode, Size, Style, TaffyTree,
    TraversePartialTree,
};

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
    /// The boxes whose style lines up by baselines: what they hold, or
    /// themselves in the box that holds them.
    lined: HashSet<NodeId>,
    /// The boxes that were ever out of the flow, so that a list of Taffy's
    /// may name them.
    positioned: HashSet<NodeId>,
    /// Those of them that were taken out and that Taffy still holds, each in
    /// no box and holding none, until a layout leaves it in no list.
    lingering: HashSet<NodeId>,
}

impl Default for Boxes {
    fn default() -> Self {
        Self::new()
    }
}

impl Boxes {
    pub fn new() -> Self {
        Self {
            tree: TaffyTree::new(),
            live: HashSet::new(),
            answered: HashMap::new(),
            lined: HashSet::new(),
            positioned: HashSet::new(),
            lingering: HashSet::new(),
        }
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
        if self.positioned.remove(&node) {
            if let Some(parent) = self.tree.parent(node) {
                self.tree.remove_child(parent, node).map_err(taffy_error)?;
            }
            self.tree.set_children(node, &[]).map_err(taffy_error)?;
            self.lingering.insert(node);
        } else {
            self.tree.remove(node).map_err(taffy_error)?;
        }
        self.live.remove(&node);
        self.answered.remove(&node);
        self.lined.remove(&node);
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
    /// child that had another parent leaves it, and [`Boxes::changed`]
    /// answers it after the next layout wherever that puts it, since where a
    /// box stands is told from its parent.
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
        for child in children {
            if self.tree.parent(*child) != Some(parent) {
                self.answered.remove(child);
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
        self.style_with(node, style)
    }

    /// Puts one property of a box's style back to Taffy's default.
    pub fn reset(&mut self, node: NodeId, name: &str) -> Result<()> {
        self.known(node)?;
        let mut style = self.tree.style(node).map_err(taffy_error)?.clone();
        property::reset(&mut style, name)?;
        self.style_with(node, style)
    }

    fn style_with(&mut self, node: NodeId, style: Style) -> Result<()> {
        if style.align_items == AlignItems::BASELINE || style.align_self == Some(AlignItems::BASELINE) {
            self.lined.insert(node);
        } else {
            self.lined.remove(&node);
        }
        if style.position.is_out_of_flow() {
            self.positioned.insert(node);
        }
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
    /// out gives both lengths as decided, in a parent of any kind: they are
    /// the room the content is laid out in, before the leaf's edges are
    /// rounded to whole units, and what `measure` answers then is not read
    /// where the parent left a length to the content.
    pub fn compute(
        &mut self,
        root: NodeId,
        width: Option<f32>,
        height: Option<f32>,
        mut measure: impl FnMut(u64, (Option<f32>, Option<f32>), (Extent, Extent)) -> (f32, f32),
    ) -> Result<()> {
        self.known(root)?;
        self.mark_lined()?;
        let room = Size {
            width: width.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
            height: height.map_or(AvailableSpace::MaxContent, AvailableSpace::Definite),
        };
        self.tree
            .compute_layout_with_measure(root, room, |inputs, _, content, style| {
                let laying_out = inputs.run_mode == RunMode::PerformLayout;
                let content = content.copied();
                let mut told = false;
                let output = taffy::compute_leaf_layout(
                    inputs,
                    style,
                    |_, _| 0.0,
                    |known, available| {
                        // Taffy gives the border box's lengths as known, and
                        // along an axis whose length is known the room on
                        // offer is the content's share of it, inside the
                        // padding and border. Laying a leaf out, it gives no
                        // length as known and offers the content the room it
                        // is laid out in, along each axis the parent decided.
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
                        let Some(content) = content else {
                            return Size::ZERO;
                        };
                        told = known.width.is_some() && known.height.is_some();
                        let (width, height) = measure(
                            content,
                            (known.width, known.height),
                            (available.width.into(), available.height.into()),
                        );
                        Size { width, height }
                    },
                );
                if let (Some(content), true, false) = (content, laying_out, told) {
                    // The parent took a length from the content, as a block
                    // takes its children's heights, and the content has not
                    // been told what that came to.
                    let across = inputs.parent_size.width;
                    let edges = style.padding.resolve_or_zero(across, |_, _| 0.0)
                        + style.border.resolve_or_zero(across, |_, _| 0.0);
                    let width = (output.size.width - edges.horizontal_axis_sum()).max(0.0);
                    let height = (output.size.height - edges.vertical_axis_sum()).max(0.0);
                    measure(content, (Some(width), Some(height)), (Extent::Within(width), Extent::Within(height)));
                }
                output
            })
            .map_err(taffy_error)?;
        self.let_go()
    }

    /// Takes the lingering boxes that Taffy lists nowhere any more out of it.
    ///
    /// workaround: Taffy lists each box out of the flow in the box it is
    /// placed against, and goes through that list after every layout. A list
    /// is written again only when its box is laid out, so that of a box
    /// inside a hidden one, or of a box that holds nothing, goes on naming a
    /// box that was removed, and Taffy panics as it looks that one up. So a
    /// box that may be in a list stays in Taffy, empty and in no box, until
    /// none names it.
    fn let_go(&mut self) -> Result<()> {
        if self.lingering.is_empty() {
            return Ok(());
        }
        // One that is listed is gone through in its turn, with a list of its own.
        let mut gone = self.lingering.clone();
        let mut listing: Vec<NodeId> = self.live.iter().copied().collect();
        while let Some(node) = listing.pop() {
            let listed = self.tree.hoisted_children(node).map_err(taffy_error)?;
            listing.extend(listed.iter().filter(|listed| gone.remove(listed)));
        }
        for node in gone {
            self.lingering.remove(&node);
            self.tree.remove(node).map_err(taffy_error)?;
        }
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
    fn mark_lined(&mut self) -> Result<()> {
        let mut rows = HashSet::new();
        for &node in &self.lined {
            let style = self.tree.style(node).map_err(taffy_error)?;
            if style.align_items == AlignItems::BASELINE {
                rows.insert(node);
            }
            if style.align_self == Some(AlignItems::BASELINE) {
                rows.extend(self.tree.parent(node));
            }
        }
        rows.into_iter().try_for_each(|row| self.tree.mark_dirty(row).map_err(taffy_error))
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
    pub(crate) fn holds_no_box_removed(&self) -> bool {
        self.tree.total_node_count() == self.live.len()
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
