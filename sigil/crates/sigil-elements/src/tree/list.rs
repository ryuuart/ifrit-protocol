//! What one element and those it holds draw, written as one picture.
//!
//! Nothing here changes a tree, so what is written is told by the pictures
//! and the placings it is written from and by nothing that went before.

use std::collections::{HashMap, HashSet};

use kurbo::Affine;
use sigil_picture::{Layer, Op, Picture};
use slotmap::SlotMap;

use super::node::Node;
use super::{NodeId, Tree};
use crate::error::{Error, Result};
use crate::{Part, Parts, Placing};

/// The most operations a drawing is copied out in rather than held by
/// reference: what reading a reference costs is worth no more than that.
const FEW: usize = 2;

/// The most elements an outline that is copied out has: a rectangle with
/// four round corners has fewer.
const SHORT: usize = 16;

/// Pictures that stand for one reading in place of those a tree keeps.
#[derive(Debug, Default)]
pub(super) struct Given {
    pub(super) parts: HashMap<(NodeId, Part), Picture>,
    pub(super) insides: HashMap<NodeId, Picture>,
    /// The elements given a part, and every element those are in.
    pub(super) touched: HashSet<NodeId>,
}

/// What a list is written from.
#[derive(Clone, Copy)]
pub(super) struct Sources<'a> {
    pub(super) nodes: &'a SlotMap<NodeId, Node>,
    pub(super) given: Option<&'a Given>,
    /// The number of the paint under way.
    paint: u64,
}

/// A list being written.
#[derive(Default)]
pub(super) struct List {
    picture: Picture,
    /// The part that is all there is so far, not entered yet: a list of one
    /// part is that part, with no copy of it and no reference between.
    alone: Option<Picture>,
    /// How many elements were laid down as they were drawn in an earlier
    /// paint.
    pub(super) kept: u64,
}

impl List {
    /// Enters what the element itself drew.
    fn draw(&mut self, part: &Picture) {
        if part.is_empty() {
            return;
        }
        if self.picture.is_empty() && self.alone.is_none() {
            self.alone = Some(part.clone());
        } else {
            enter(part, Affine::IDENTITY, self.open());
        }
    }

    /// The picture to enter more into.
    fn open(&mut self) -> &mut Picture {
        if let Some(part) = self.alone.take() {
            enter(&part, Affine::IDENTITY, &mut self.picture);
        }
        &mut self.picture
    }

    pub(super) fn finish(self) -> Picture {
        self.alone.unwrap_or(self.picture)
    }
}

/// Enters a drawing under `transform`, copied out where it is no more than a
/// few short operations. It is told by the drawing alone, so a list is
/// written the same by a tree that kept it and by one that never did.
pub(crate) fn enter(drawing: &Picture, transform: Affine, into: &mut Picture) {
    if drawing.len() > FEW || !drawing.ops().all(|op| short(&op)) {
        into.append(drawing, transform);
        return;
    }
    let mut open = 0_usize;
    for op in drawing.ops().map(|op| op.under(transform)) {
        match op {
            Op::Push(_) => open += 1,
            Op::Pop => open = open.saturating_sub(1),
            _ => {}
        }
        into.record(op);
    }
    // What it left open closes with it.
    for _ in 0..open {
        into.pop();
    }
}

/// Whether an operation is copied in no more than a few numbers. A run of
/// glyphs is not said to be: it is as long as its text, and where its glyphs
/// can leave ink is worked out once for as long as it is held.
fn short(op: &Op) -> bool {
    let outline = match op {
        Op::Glyphs(_) => return false,
        Op::Fill { shape, .. } | Op::Stroke { shape, .. } => Some(shape),
        Op::BlurredRect { within, .. } => within.as_ref(),
        Op::Push(layer) => layer.clip.as_ref(),
        Op::Image { .. } | Op::Surface { .. } | Op::Instances(_) | Op::Pop => None,
    };
    outline.is_none_or(|outline| outline.elements().len() <= SHORT)
}

impl Tree {
    /// What the tree keeps, to write lists from.
    pub(super) fn sources(&self) -> Sources<'_> {
        Sources { nodes: &self.nodes, given: None, paint: self.paint }
    }
}

impl<'a> Sources<'a> {
    pub(super) fn with(self, given: &'a Given) -> Self {
        Self { given: Some(given), ..self }
    }

    /// What was drawn for a part.
    fn part(self, id: NodeId, part: Part) -> Result<&'a Picture> {
        if let Some(given) = self.given {
            if let Some(picture) = given.parts.get(&(id, part)) {
                return Ok(picture);
            }
            // An effect was made of what the element drew before some of it was drawn otherwise.
            if part == Part::Effect && given.touched.contains(&id) {
                return Err(Error::Undrawn { node: id, part });
            }
        }
        let node = &self.nodes[id];
        let handed = !node.asked.contains(part.into());
        node.picture(part).filter(|_| handed).ok_or(Error::Undrawn { node: id, part })
    }

    /// What is laid down for an element: what an effect makes of it, or all
    /// that it and what it holds draw.
    pub(super) fn whole(self, id: NodeId) -> Result<&'a Picture> {
        let node = &self.nodes[id];
        if node.draws.parts.contains(Parts::EFFECT) {
            return self.part(id, Part::Effect);
        }
        let given = self.given.and_then(|given| given.insides.get(&id));
        Ok(given.or(node.inside.as_ref()).expect("what an element draws is written before what holds it"))
    }

    /// What an element holds that is shown, in the order it is painted.
    pub(super) fn shown_in(self, id: NodeId) -> Vec<NodeId> {
        let mut shown: Vec<NodeId> =
            self.nodes[id].children.iter().copied().filter(|child| self.nodes[*child].placing.shown()).collect();
        // Most are all at one depth, and stand in order as they are.
        let order = |one: &NodeId, other: &NodeId| self.nodes[*one].before(&self.nodes[*other]);
        if !shown.is_sorted_by(|one, other| order(one, other).is_le()) {
            shown.sort_by(order);
        }
        shown
    }

    /// Enters the parts of an element that lie on one side of what it holds.
    pub(super) fn draw(self, id: NodeId, parts: Parts, list: &mut List) -> Result<()> {
        for part in (parts & self.nodes[id].draws.parts).each() {
            list.draw(self.part(id, part)?);
        }
        Ok(())
    }

    /// Enters some of what an element holds, cut where it cuts them, and
    /// `last` over them, laid down as it says. With a `last`, what cuts it
    /// is entered though nothing is in it yet.
    pub(super) fn hold(
        self,
        id: NodeId,
        children: &[NodeId],
        last: Option<(&Placing, &Picture)>,
        list: &mut List,
    ) -> Result<()> {
        let mut entries = Vec::with_capacity(children.len() + 1);
        for &child in children {
            let drawing = self.whole(child)?;
            let node = &self.nodes[child];
            if !node.placing.lays_nothing(drawing) {
                list.kept += u64::from(node.drawn_in < self.paint);
                entries.push((&node.placing, drawing));
            }
        }
        entries.extend(last.filter(|(placing, drawing)| !placing.lays_nothing(drawing)));
        let node = &self.nodes[id];
        let cut = node.draws.parts.contains(Parts::CUT);
        if entries.is_empty() && !(cut && last.is_some()) {
            return Ok(());
        }
        let onto = list.open();
        if cut {
            let handed = !node.asked.contains(Parts::CUT);
            let edge = node.cut.clone().filter(|_| handed).ok_or(Error::Undrawn { node: id, part: Part::Cut })?;
            onto.push(Layer { clip: Some(edge), ..Layer::default() });
        }
        for (placing, drawing) in entries {
            placing.lay(drawing, onto);
        }
        if cut {
            onto.pop();
        }
        Ok(())
    }

    /// All an element and what it holds draw, from its own corner.
    pub(super) fn inside(self, id: NodeId) -> Result<List> {
        let mut list = List::default();
        self.draw(id, Parts::UNDER, &mut list)?;
        if !self.nodes[id].draws.paints_children {
            self.hold(id, &self.shown_in(id), None, &mut list)?;
        }
        self.draw(id, Parts::OVER, &mut list)?;
        Ok(list)
    }

    /// What an element holds, from its own corner.
    pub(super) fn held(self, id: NodeId) -> Result<List> {
        let mut list = List::default();
        self.hold(id, &self.shown_in(id), None, &mut list)?;
        Ok(list)
    }
}
