use std::cmp::Ordering;

use bitflags::bitflags;
use kurbo::BezPath;
use sigil_picture::Picture;

use super::NodeId;
use crate::{Part, Parts, Placing, Reads};

/// Which parts are drawn for an element, and when.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Draws {
    /// The parts that are drawn. One that would show nothing need not be
    /// among them.
    pub parts: Parts,
    /// Those of them asked for at every paint, since nobody can say when
    /// they would draw something else.
    pub always: Parts,
    /// Whether the steps paint what the element holds, so that it is not
    /// painted after them.
    pub paints_children: bool,
}

bitflags! {
    /// What became another since the lists of an element were last written.
    #[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
    pub(crate) struct Changed: u8 {
        /// A part the element draws itself.
        const DRAWN = 1;
        /// What one of the elements it holds draws.
        const HELD = 1 << 1;
        /// Which elements it holds, where they stand, or how they are cut.
        const LISTED = 1 << 2;
    }
}

/// An element as a tree holds it.
///
/// A part is in one of three states. It is *stale* once it was marked, and
/// waits to be asked for; *asked* once it was, and waits to be handed over;
/// and good after that. A mark made while it is asked for, or drawn, makes
/// it stale again whatever is handed over then, so it is asked for at the
/// next paint.
#[derive(Debug, Default)]
pub(crate) struct Node {
    pub(crate) parent: Option<NodeId>,
    /// Where it stands among those its parent holds. The numbers of a parent's
    /// children go up in their order, and may leave some out.
    pub(crate) position: u32,
    /// What it holds, in the order it was described.
    pub(crate) children: Vec<NodeId>,
    /// Those of its children in which there is something to ask for or to
    /// write, each once, in no order. One that is not shown is in no list,
    /// but may stand in one until that is next gone through.
    pub(crate) waiting: Vec<NodeId>,
    /// Whether it is in its parent's list of those. While it is, its parent
    /// is in the list above, up to the root or to one that is not shown.
    pub(crate) listed: bool,

    pub(crate) draws: Draws,
    pub(crate) stale: Parts,
    pub(crate) asked: Parts,
    /// Those that read what is drawn in the element since they were last
    /// asked for: the steps what it holds, the effect what it draws.
    pub(crate) read: Parts,
    pictures: [Option<Picture>; Part::ALL.len()],
    /// What each part read when it was last drawn.
    reads: [Reads; Part::ALL.len()],
    pub(crate) cut: Option<BezPath>,
    pub(crate) placing: Placing,

    pub(crate) changed: Changed,
    /// All it and what it holds draw, from its own corner, before any
    /// effect: what is kept of it. Written anew when what is in `changed`
    /// concerns it, and let go with the element.
    pub(crate) inside: Option<Picture>,
    /// What it holds, for steps that paint it, kept in the same way.
    pub(crate) held: Option<Picture>,
    /// The number of the paint in which what is laid down for it was last
    /// another, and of the one in which its placing was.
    pub(crate) drawn_in: u64,
    pub(crate) placed_in: u64,
}

impl Node {
    pub(crate) fn new(parent: Option<NodeId>, position: u32) -> Self {
        Self { parent, position, ..Self::default() }
    }

    /// Which of two that one element holds is painted first.
    pub(crate) fn before(&self, other: &Self) -> Ordering {
        // A depth is a number, so two of them are always in some order.
        let deeper = self.placing.depth.partial_cmp(&other.placing.depth).unwrap_or(Ordering::Equal);
        deeper.then(self.position.cmp(&other.position))
    }

    pub(crate) fn picture(&self, part: Part) -> Option<&Picture> {
        self.pictures[part as usize].as_ref()
    }

    /// Keeps what was drawn for a part, and says whether it is another.
    pub(crate) fn keep(&mut self, part: Part, picture: Picture, reads: Reads) -> bool {
        self.reads[part as usize] = reads;
        let kept = &mut self.pictures[part as usize];
        let other = match kept {
            Some(kept) => *kept != picture,
            None => !picture.is_empty(),
        };
        if other || kept.is_none() {
            *kept = Some(picture);
        }
        other
    }

    pub(crate) fn let_go(&mut self, part: Part) {
        self.pictures[part as usize] = None;
        self.reads[part as usize] = Reads::empty();
        if part == Part::Cut {
            self.cut = None;
        }
    }

    /// The parts asked for whatever was marked.
    fn restless(&self) -> Parts {
        self.draws.parts.each().filter(|part| !self.reads[*part as usize].is_empty()).map(Parts::from).collect::<Parts>()
            | self.draws.always
    }

    /// The parts to ask for in this paint, for an element that was come to
    /// because something [`waits`](Self::waits) in it.
    pub(crate) fn wanted(&self) -> Parts {
        let mut wanted = self.stale | self.asked | self.restless();
        // What is made of other drawings is made again where any of them may be another.
        let holds_another = !self.waiting.is_empty()
            || self.changed.intersects(Changed::HELD | Changed::LISTED)
            || wanted.contains(Parts::CUT);
        if self.draws.paints_children && self.read.contains(Parts::STEPS) && holds_another {
            wanted |= Parts::STEPS;
        }
        (wanted | Parts::EFFECT) & self.draws.parts
    }

    /// Has a part made again that is made of what became another, unless it
    /// is asked for and has not read any of that yet.
    pub(crate) fn made_of_another(&mut self, part: Parts) {
        if !(self.asked - self.read).contains(part) {
            self.stale |= part & self.draws.parts;
        }
    }

    /// Whether there is anything in it to ask for or to write.
    pub(crate) fn waits(&self) -> bool {
        // Steps that paint what it holds and read none of it are the same whatever becomes of it.
        let unread = self.draws.paints_children && !self.read.contains(Parts::STEPS);
        let concerns = if unread { Changed::DRAWN } else { Changed::all() };
        self.inside.is_none()
            || !(unread || self.waiting.is_empty())
            || self.changed.intersects(concerns)
            || !(self.stale | self.asked | self.restless()).is_empty()
    }
}
