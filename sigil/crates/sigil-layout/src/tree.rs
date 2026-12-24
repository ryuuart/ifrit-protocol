use std::ops::Range;

use slotmap::{DefaultKey, SlotMap};
use taffy::{Cache, ClearState, DetailedLayoutInfo, Layout, NodeId, Point, Rect, Size, Style};

/// What of a box's layout is compared to say that it moved: where it stands
/// in the box it is placed against, its size, its padding and its border.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct Stance {
    location: Point<f32>,
    size: Size<f32>,
    padding: Rect<f32>,
    border: Rect<f32>,
}

impl From<&Layout> for Stance {
    fn from(layout: &Layout) -> Self {
        Self { location: layout.location, size: layout.size, padding: layout.padding, border: layout.border }
    }
}

/// Whether a walk down the tree has work at a box, and whether it has any
/// further down. Where a box has either, every box it is in has work
/// beneath it, so a walk enters only what leads to work.
#[derive(Clone, Copy, Debug, Default)]
pub(crate) struct Due {
    pub itself: bool,
    pub beneath: bool,
}

impl Due {
    pub fn any(self) -> bool {
        self.itself || self.beneath
    }
}

/// One box, with what is kept of it between layouts.
#[derive(Clone, Debug)]
pub(crate) struct Held {
    pub style: Style,
    /// The number the caller measures the box's own content under.
    pub content: Option<u64>,
    pub parent: Option<NodeId>,
    pub children: Vec<NodeId>,
    /// The boxes out of the flow that are placed against this one, as its
    /// last layout found them.
    pub hoisted: Vec<NodeId>,
    /// The tracks of a grid, which what is placed against it reads.
    pub tracks: DetailedLayoutInfo,
    /// Sizes and the layout Taffy worked out for the box, each by the room
    /// it was asked about. They last until [`Tree::mark`] is told that the
    /// box or something in it is another.
    pub cache: Cache,
    /// Whether something in the box was laid out whole while the box was
    /// only being measured, since it was last laid out itself: what it holds
    /// then stands otherwise than the layout kept for it says, and it is
    /// laid out again before that is answered for.
    pub overlaid: bool,
    /// The box as it was laid out, from the corner of the box it is placed
    /// against.
    pub unrounded: Layout,
    /// `unrounded` with every edge on a whole unit of the root's room. It
    /// stands for `unrounded` and `against` as they were when it was
    /// written; `to_round` says that `unrounded` is another since.
    pub rounded: Layout,
    /// Where the corner of the box this one is placed against stood in the
    /// root, unrounded, when `rounded` was written.
    pub against: Point<f32>,
    /// Whether the box is in one that is not displayed, and so has no size
    /// wherever that one stands.
    pub hidden: bool,
    /// Whether `unrounded` is another since it was rounded, and whether
    /// something beneath the box is or may be placed elsewhere.
    pub to_round: Due,
    /// Which boxes the walk that rounds goes on to from this one: a part of
    /// its list, of no meaning once it is done.
    pub onward: Range<usize>,
    /// What was last answered for the box, or `None` when it was never
    /// answered in the box that holds it.
    pub answered: Option<Stance>,
    /// Whether the box may stand otherwise than `answered` says.
    pub to_answer: Due,
}

impl Held {
    fn new() -> Self {
        Self {
            style: Style::default(),
            content: None,
            parent: None,
            children: Vec::new(),
            hoisted: Vec::new(),
            tracks: DetailedLayoutInfo::None,
            cache: Cache::new(),
            overlaid: false,
            unrounded: Layout::new(),
            rounded: Layout::new(),
            against: Point::ZERO,
            hidden: false,
            to_round: Due::default(),
            onward: 0..0,
            answered: None,
            to_answer: Due { itself: true, beneath: false },
        }
    }
}

/// The boxes and what each holds, with the marks that lead a layout, the
/// rounding after it and the answer after that to what changed.
///
/// A box's id is its key in the map, whole, so one that was removed never
/// names another made since.
#[derive(Clone, Debug, Default)]
pub(crate) struct Tree {
    boxes: SlotMap<DefaultKey, Held>,
    /// The boxes the last rounding went through, kept for its room alone.
    pub entered: Vec<NodeId>,
    /// How many boxes the walks after a layout looked at.
    #[cfg(test)]
    pub looked_at: usize,
    /// How many times a box was asked its height again in the width it came
    /// to.
    #[cfg(test)]
    pub overfull: usize,
}

impl std::ops::Index<NodeId> for Tree {
    type Output = Held;

    fn index(&self, node: NodeId) -> &Held {
        &self.boxes[node.into()]
    }
}

impl std::ops::IndexMut<NodeId> for Tree {
    fn index_mut(&mut self, node: NodeId) -> &mut Held {
        &mut self.boxes[node.into()]
    }
}

impl Tree {
    pub fn create(&mut self) -> NodeId {
        self.boxes.insert(Held::new()).into()
    }

    pub fn contains(&self, node: NodeId) -> bool {
        self.boxes.contains_key(node.into())
    }

    pub fn len(&self) -> usize {
        self.boxes.len()
    }

    /// The boxes whose content has a number `is` says yes to.
    pub fn with_content(&self, is: impl Fn(u64) -> bool) -> Vec<NodeId> {
        self.boxes.iter().filter(|(_, held)| held.content.is_some_and(&is)).map(|(node, _)| node.into()).collect()
    }

    /// Takes a box out of the box it is in and forgets it. What it holds
    /// stays, in no box.
    pub fn remove(&mut self, node: NodeId) {
        self.leave(node);
        if let Some(gone) = self.boxes.remove(node.into()) {
            for child in gone.children {
                self[child].parent = None;
            }
        }
    }

    /// Takes a box out of the box it is in, if it is in one.
    fn leave(&mut self, node: NodeId) {
        if let Some(parent) = self[node].parent.take() {
            self[parent].children.retain(|&child| child != node);
            self.mark(parent);
        }
    }

    /// Makes `children` the whole of what `parent` holds, in that order. One
    /// that was in another box leaves it, and is to be answered anew, since
    /// where a box stands is told from the box it is in.
    pub fn set_children(&mut self, parent: NodeId, children: &[NodeId]) {
        if self[parent].children == children {
            return;
        }
        let come: Vec<NodeId> =
            children.iter().copied().filter(|&child| self[child].parent != Some(parent)).collect();
        for child in std::mem::take(&mut self[parent].children) {
            self[child].parent = None;
        }
        for &child in children {
            self.leave(child);
            self[child].parent = Some(parent);
        }
        self[parent].children = children.to_vec();
        self.mark(parent);
        for child in come {
            self[child].answered = None;
            self.due(child, |held| &mut held.to_answer);
        }
    }

    /// Has the next layout work a box out anew, and every box it is in.
    ///
    /// A box with nothing kept is in boxes with nothing kept, so there the
    /// walk up ends; but one that is hidden never has anything kept, and the
    /// box not displayed that it is in does.
    pub fn mark(&mut self, node: NodeId) {
        let mut at = Some(node);
        while let Some(node) = at {
            let held = &mut self[node];
            at = match held.cache.clear() {
                ClearState::Cleared => held.parent,
                ClearState::AlreadyEmpty => held.parent.filter(|_| held.hidden),
            };
        }
    }

    /// Says that a box has work of the kind `which` picks out.
    pub fn due(&mut self, node: NodeId, which: fn(&mut Held) -> &mut Due) {
        let held = &mut self[node];
        which(held).itself = true;
        if let Some(parent) = held.parent {
            self.due_beneath(parent, which);
        }
    }

    /// Says that something beneath a box has work of the kind `which` picks
    /// out: of the box, and of each box it is in up to the first that says
    /// so already.
    pub fn due_beneath(&mut self, node: NodeId, which: fn(&mut Held) -> &mut Due) {
        let mut at = Some(node);
        while let Some(node) = at {
            let held = &mut self[node];
            at = if std::mem::replace(&mut which(held).beneath, true) { None } else { held.parent };
        }
    }

    /// Gives a box its rounded layout, to be answered if it moved.
    pub fn round_to(&mut self, node: NodeId, layout: Layout) {
        let held = &mut self[node];
        let moved = Stance::from(&held.rounded) != Stance::from(&layout);
        held.rounded = layout;
        if moved {
            self.due(node, |held| &mut held.to_answer);
        }
    }

    /// The boxes in `root`'s tree that do not stand as they were last
    /// answered, a box before what it holds, each remembered as answered.
    pub fn changed(&mut self, root: NodeId) -> Vec<NodeId> {
        let mut changed = Vec::new();
        let mut waiting = vec![root];
        while let Some(node) = waiting.pop() {
            #[cfg(test)]
            {
                self.looked_at += 1;
            }
            let held = &mut self[node];
            let due = std::mem::take(&mut held.to_answer);
            if due.itself {
                let now = Stance::from(&held.rounded);
                if held.answered.replace(now) != Some(now) {
                    changed.push(node);
                }
            }
            if due.beneath {
                let held = &self[node];
                waiting.extend(held.children.iter().rev().filter(|&&child| self[child].to_answer.any()));
            }
        }
        changed
    }
}
