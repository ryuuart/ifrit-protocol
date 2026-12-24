use taffy::{Display, Layout, NodeId, Point, RoundTree, TraversePartialTree, TraverseTree};

use crate::tree::{Due, Tree};

/// Puts every edge in `root`'s tree on a whole unit, going only where a box
/// was laid out otherwise since it was last rounded or stands elsewhere.
///
/// The arithmetic and the walk are Taffy's. A box's rounded layout follows
/// from its unrounded one and from where the corner of the box it is placed
/// against stands in the root, so Taffy is shown a tree without the boxes
/// for which both are what they were, and which lead to none for which they
/// are not.
pub(crate) fn round(tree: &mut Tree, root: NodeId) {
    let mut entered = std::mem::take(&mut tree.entered);
    entered.clear();
    let mut rounding = Rounding { tree, entered };
    if rounding.enters(root, Point::ZERO) {
        taffy::round_layout(&mut rounding, root);
    }
    let Rounding { tree, entered } = rounding;
    tree.entered = entered;
}

/// The part of a tree that is to be rounded.
struct Rounding<'a> {
    tree: &'a mut Tree,
    /// The boxes gone on to, those of one box side by side, where its
    /// `onward` says.
    entered: Vec<NodeId>,
}

impl Rounding<'_> {
    /// Whether a box placed against one whose corner stands at `against` in
    /// the root is to be gone through; if so it is from then on taken to
    /// stand there.
    fn enters(&mut self, node: NodeId, against: Point<f32>) -> bool {
        #[cfg(test)]
        {
            self.tree.looked_at += 1;
        }
        let held = &mut self.tree[node];
        let enters = !held.hidden && (held.to_round.any() || held.against != against);
        if enters {
            held.against = against;
        }
        enters
    }
}

impl TraversePartialTree for Rounding<'_> {
    type ChildIter<'a>
        = std::iter::Copied<std::slice::Iter<'a, NodeId>>
    where
        Self: 'a;

    fn child_ids(&self, node: NodeId) -> Self::ChildIter<'_> {
        self.entered[self.tree[node].onward.clone()].iter().copied()
    }

    fn child_count(&self, node: NodeId) -> usize {
        self.tree[node].onward.len()
    }

    fn get_child_id(&self, node: NodeId, index: usize) -> NodeId {
        self.entered[self.tree[node].onward.start + index]
    }
}

impl TraverseTree for Rounding<'_> {}

impl RoundTree for Rounding<'_> {
    fn get_unrounded_layout(&self, node: NodeId) -> Layout {
        self.tree[node].unrounded
    }

    /// Takes a box's rounded layout, and finds which of the boxes placed
    /// against it are gone on to: Taffy asks for them next.
    fn set_final_layout(&mut self, node: NodeId, layout: &Layout) {
        self.tree.round_to(node, *layout);
        let held = &mut self.tree[node];
        held.to_round = Due::default();
        let corner =
            Point { x: held.against.x + held.unrounded.location.x, y: held.against.y + held.unrounded.location.y };
        let first = self.entered.len();
        for index in 0..self.tree[node].children.len() {
            let child = self.tree[node].children[index];
            // One out of the flow is come to from the box it is placed against.
            let style = &self.tree[child].style;
            let elsewhere = style.position.is_out_of_flow() && style.display != Display::None;
            if !elsewhere && self.enters(child, corner) {
                self.entered.push(child);
            }
        }
        for index in 0..self.tree[node].hoisted.len() {
            let child = self.tree[node].hoisted[index];
            if self.enters(child, corner) {
                self.entered.push(child);
            }
        }
        self.tree[node].onward = first..self.entered.len();
    }

    /// The boxes gone on to are listed as children, whichever they are.
    fn is_out_of_flow(&self, _: NodeId) -> bool {
        false
    }

    fn hoisted_child_count(&self, _: NodeId) -> usize {
        0
    }

    fn get_hoisted_child_id(&self, _: NodeId, _: usize) -> NodeId {
        unreachable!("no box is listed apart from the children")
    }
}
