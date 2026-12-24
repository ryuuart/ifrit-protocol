use std::collections::HashSet;
use std::fmt;

use sigil_picture::Picture;
use slotmap::{Key, KeyData, SlotMap, new_key_type};

use crate::error::{Error, Result};
use crate::Placing;

mod asks;
mod beneath;
mod compose;
mod list;
mod node;
mod redrawn;

pub use asks::Drawing;
pub use compose::Changes;
pub(crate) use list::enter;
pub use node::Draws;
pub use redrawn::Redrawn;

use node::{Changed, Node};

new_key_type! {
    /// Names an element of a [`Tree`]. It converts to a number and back. The
    /// name of an element that was let go never means another one.
    pub struct NodeId;
}

impl From<NodeId> for u64 {
    fn from(node: NodeId) -> Self {
        node.data().as_ffi()
    }
}

impl From<u64> for NodeId {
    fn from(number: u64) -> Self {
        KeyData::from_ffi(number).into()
    }
}

impl fmt::Display for NodeId {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{}", u64::from(*self))
    }
}

/// What a tree did since it was made. Each number only goes up, so what was
/// done in between is one reading less another.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Counts {
    /// Parts asked for.
    pub asked: u64,
    /// Parts handed over that were drawn as they were before.
    pub unchanged: u64,
    /// Lists written: what one element and those it holds draw.
    pub written: u64,
    /// Elements laid down in those lists as they were drawn in an earlier
    /// paint.
    pub kept: u64,
    /// Elements come to, in looking for what to ask for and what to write.
    pub visited: u64,
}

/// What is painted for each element of a tree, kept from one paint to the
/// next.
///
/// An element is drawn in [`Part`](crate::Part)s, each a picture of its
/// own, by whoever knows how. The tree holds them, and the recording made of
/// an element's parts and of the recordings of those it holds, each laid
/// down as its [`Placing`] says. A paint goes so:
///
/// 1. What changed is told: [`mark`](Self::mark) the parts that would be
///    drawn otherwise, [`place`](Self::place) what moved or faded.
/// 2. [`asks`](Self::asks) answers the parts to draw.
/// 3. Each is drawn, with the tree free to be asked anything meanwhile, and
///    handed over: [`drawn`](Self::drawn).
/// 4. [`picture`](Self::picture) answers the whole.
///
/// Between asking and the last only a mark may be made, or a move that
/// changes no depth. Everything else there is to tell is told before, since
/// what is mounted, or first shown, once the parts were asked for has not
/// been drawn, and the whole is refused for it until the next paint.
///
/// What is kept is the picture of each part and the recording of each
/// element, under its name. A part is stale once it is marked, and a
/// recording once one of the parts in it, or how, where or in what order one
/// of the elements in it is laid down, is another; both are let go when the
/// element is, or no longer draws that part. A picture answered is never
/// written again. Nothing kept says anything of a device or of how large
/// the tree is shown, so no other device or size makes any of it stale.
///
/// What a change costs is told by where it is: the elements it is in are
/// written again, each by laying down once more all that it holds, and no
/// other element is come to.
#[derive(Debug, Default)]
pub struct Tree {
    nodes: SlotMap<NodeId, Node>,
    root: Option<NodeId>,
    /// The root as it stands on the surface, until what is laid down for it,
    /// or where, is another.
    whole: Option<Picture>,
    /// The number of the paint to come, or under way.
    paint: u64,
    counts: Counts,
}

impl Tree {
    pub fn new() -> Self {
        Self::default()
    }

    /// How many elements there are.
    pub fn len(&self) -> usize {
        self.nodes.len()
    }

    pub fn is_empty(&self) -> bool {
        self.nodes.is_empty()
    }

    /// The work done so far.
    pub fn counts(&self) -> Counts {
        self.counts
    }

    /// Adds an element that draws nothing, the last of those `parent` holds,
    /// or the root of a tree that has none.
    pub fn mount(&mut self, parent: Option<NodeId>) -> Result<NodeId> {
        let position = match parent {
            Some(parent) => {
                let last = self.known(parent)?.children.last();
                last.map_or(0, |last| self.nodes[*last].position + 1)
            }
            None if self.root.is_some() => return Err(Error::Rooted),
            None => 0,
        };
        let node = self.nodes.insert(Node::new(parent, position));
        match parent {
            Some(parent) => self.nodes[parent].children.push(node),
            None => self.root = Some(node),
        }
        self.laid_otherwise(node, Changed::LISTED);
        self.wait(node);
        Ok(node)
    }

    /// States the whole of what an element holds, in order. One that
    /// another element held goes over to this one, with all it holds. None
    /// that this one held may be left out: let go of it first.
    pub fn order(&mut self, node: NodeId, children: &[NodeId]) -> Result<()> {
        let held = &self.known(node)?.children;
        if held == children {
            return Ok(());
        }
        let mut listed = HashSet::with_capacity(children.len());
        let mut coming = Vec::new();
        for &child in children {
            if self.known(child)?.parent != Some(node) {
                coming.push(child);
            }
            if !listed.insert(child) {
                return Err(Error::Twice(child));
            }
        }
        if let Some(&child) = held.iter().find(|child| !listed.contains(child)) {
            return Err(Error::LeftOut { node, child });
        }
        if !coming.is_empty() {
            let outwards: HashSet<NodeId> = self.outwards(node).collect();
            if let Some(&child) = coming.iter().find(|child| outwards.contains(child)) {
                return Err(Error::Inside { node: child, holds: node });
            }
        }
        for &child in &coming {
            // It is in neither the node nor what the node is in, so it is no root.
            if let Some(before) = self.nodes[child].parent {
                self.laid_otherwise(child, Changed::LISTED);
                let before = &mut self.nodes[before];
                before.children.retain(|other| *other != child);
                before.waiting.retain(|other| *other != child);
            }
            let child = &mut self.nodes[child];
            (child.parent, child.listed) = (Some(node), false);
        }
        for (position, child) in (0..).zip(children) {
            self.nodes[*child].position = position;
        }
        let holds = &mut self.nodes[node];
        holds.children = children.to_vec();
        holds.changed |= Changed::LISTED;
        self.wait(node);
        for child in coming {
            if self.nodes[child].waits() {
                self.wait(child);
            }
        }
        Ok(())
    }

    /// Lets go of elements, each with all it holds and all that is kept of
    /// either.
    pub fn release(&mut self, nodes: &[NodeId]) -> Result<()> {
        for node in nodes {
            self.known(*node)?;
        }
        let mut last: Vec<NodeId> = nodes.to_vec();
        for &node in nodes {
            self.laid_otherwise(node, Changed::LISTED);
        }
        // Every element that is let go of goes before those that held one are looked through, each once.
        let mut holding = HashSet::new();
        while let Some(node) = last.pop() {
            if let Some(gone) = self.nodes.remove(node) {
                holding.extend(gone.parent);
                last.extend(gone.children);
            }
        }
        for parent in holding {
            if let Some(node) = self.nodes.get_mut(parent) {
                let (mut children, mut waiting) = (std::mem::take(&mut node.children), std::mem::take(&mut node.waiting));
                children.retain(|child| self.nodes.contains_key(*child));
                waiting.retain(|child| self.nodes.contains_key(*child));
                let node = &mut self.nodes[parent];
                (node.children, node.waiting) = (children, waiting);
            }
        }
        if self.root.is_some_and(|root| !self.nodes.contains_key(root)) {
            self.root = None;
        }
        Ok(())
    }

    /// Says where and how elements are laid down in what holds them. One
    /// given the placing it has changes nothing. An element starts out on
    /// the corner of what holds it, as it was drawn.
    pub fn place(&mut self, placings: &[(NodeId, Placing)]) -> Result<()> {
        let mut checked = Vec::with_capacity(placings.len());
        for &(node, placing) in placings {
            self.known(node)?;
            checked.push((node, placing.checked().map_err(|what| Error::Placing { node, what })?));
        }
        for (id, placing) in checked {
            let node = &mut self.nodes[id];
            if node.placing == placing {
                continue;
            }
            let before = std::mem::replace(&mut node.placing, placing);
            node.placed_in = self.paint;
            let came = placing.shown() && !before.shown() && node.waits();
            if placing.shown() || before.shown() {
                self.laid_otherwise(id, Changed::LISTED);
            }
            if came {
                self.wait(id);
            }
        }
        Ok(())
    }

    fn known(&self, node: NodeId) -> Result<&Node> {
        self.nodes.get(node).ok_or(Error::Unknown(node))
    }

    /// The elements an element is in, itself first and the root last.
    fn outwards(&self, node: NodeId) -> impl Iterator<Item = NodeId> {
        std::iter::successors(Some(node), |node| self.nodes[*node].parent)
    }

    /// What holds an element lays it down otherwise, and is written again.
    fn laid_otherwise(&mut self, node: NodeId, how: Changed) {
        match self.nodes[node].parent {
            Some(parent) => {
                self.nodes[parent].changed |= how;
                self.wait(parent);
            }
            None => self.whole = None,
        }
    }

    /// Lists an element among those its parent has waiting, and its parent
    /// so too, up to the first that is listed already.
    ///
    /// Nothing is painted of an element that is not shown, so it is not
    /// listed. It keeps what waits in it, and is listed once it is shown.
    fn wait(&mut self, mut id: NodeId) {
        loop {
            let node = &mut self.nodes[id];
            if node.listed || !node.placing.shown() {
                return;
            }
            let Some(parent) = node.parent else {
                return;
            };
            node.listed = true;
            self.nodes[parent].waiting.push(id);
            id = parent;
        }
    }

    /// Goes through those an element has waiting, and leaves out each in
    /// which nothing does any more or that is not shown.
    fn sort_out(&mut self, node: NodeId) {
        let mut waiting = std::mem::take(&mut self.nodes[node].waiting);
        waiting.retain(|id| {
            let child = &mut self.nodes[*id];
            child.listed = child.placing.shown() && child.waits();
            child.listed
        });
        self.nodes[node].waiting = waiting;
    }
}
