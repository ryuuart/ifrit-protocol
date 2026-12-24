//! What is to be drawn, and what was drawn: the marks of a tree.

use kurbo::BezPath;
use sigil_picture::Picture;

use super::node::{Changed, Draws};
use super::{NodeId, Tree};
use crate::error::{Error, Result};
use crate::{Part, Parts};

/// A part of an element as it was drawn, from the element's own corner.
#[derive(Clone, Debug, PartialEq)]
pub struct Drawing {
    pub node: NodeId,
    pub part: Part,
    pub picture: Picture,
    /// Whether something was read in drawing it that the tree is not told
    /// the changes of: where on the surface the element stands, what is
    /// painted before it, what another drawing holds in this frame. Such a
    /// part is asked for at every paint.
    pub volatile: bool,
}

/// A step of a walk in painted order.
enum Step {
    /// An element is come to.
    Enter(NodeId),
    /// What it holds was gone through, and these parts of it lie over that.
    Leave(NodeId, Parts),
}

impl Tree {
    /// Says which parts are drawn for elements, and which of those at every
    /// paint. It can be said anew at any time. A part that was not drawn
    /// before is asked for, one that is drawn no more is let go, and the
    /// others stand as they are.
    pub fn draws(&mut self, draws: &[(NodeId, Draws)]) -> Result<()> {
        for &(node, draws) in draws {
            self.known(node)?;
            if let Some(part) = (draws.always - draws.parts).each().next() {
                return Err(Error::NoPart { node, part });
            }
            if draws.paints_children && !draws.parts.contains(Parts::STEPS) {
                return Err(Error::NoSteps(node));
            }
        }
        for &(id, draws) in draws {
            let node = &mut self.nodes[id];
            let before = std::mem::replace(&mut node.draws, draws);
            if before == draws {
                continue;
            }
            let (new, gone) = (draws.parts - before.parts, before.parts - draws.parts);
            for part in gone.each() {
                node.let_go(part);
            }
            node.stale = (node.stale - gone) | new;
            node.asked -= gone;
            if (new | gone).intersects(Parts::UNDER | Parts::OVER) {
                node.changed |= Changed::DRAWN;
            }
            if (new | gone).contains(Parts::CUT) {
                node.changed |= Changed::LISTED;
            }
            if draws.paints_children != before.paints_children {
                node.changed |= Changed::all();
                node.held = None;
                node.stale |= Parts::STEPS & draws.parts;
            }
            if (new | gone).contains(Parts::EFFECT) {
                node.drawn_in = self.paint;
                self.laid_otherwise(id, Changed::HELD);
            }
            self.wait(id);
        }
        Ok(())
    }

    /// Marks parts that would now be drawn otherwise than they were. Parts
    /// an element does not draw are passed over, but that its steps may
    /// read whatever its box and its content do, and are marked with
    /// either.
    ///
    /// A mark made while the tree is being painted is of the next paint,
    /// the part it is of being handed over after it or not.
    pub fn mark(&mut self, marks: &[(NodeId, Parts)]) -> Result<()> {
        for (node, _) in marks {
            self.known(*node)?;
        }
        for &(id, mut parts) in marks {
            if parts.intersects(Parts::BOX | Parts::CONTENT) {
                parts |= Parts::STEPS;
            }
            let node = &mut self.nodes[id];
            let parts = parts & node.draws.parts;
            if !parts.is_empty() {
                node.stale |= parts;
                self.wait(id);
            }
        }
        Ok(())
    }

    /// The parts to draw, in the order they are painted: those marked, those
    /// asked for already and not handed over, and those asked for at every
    /// paint. An effect is among them wherever something in the element is,
    /// or may be, drawn otherwise, and so are steps that paint what the
    /// element holds.
    ///
    /// The whole tree is gone through, or what the element `within` holds,
    /// and with `itself` that element too, whether it is shown or not. Any
    /// other that is not shown is passed over with all it holds, its marks
    /// standing until it is. So is what lies under an element whose steps
    /// paint what it holds: that is asked for `within` it, once those steps
    /// come to it.
    pub fn asks(&mut self, within: Option<NodeId>, itself: bool) -> Result<Vec<(NodeId, Part)>> {
        let mut steps = Vec::new();
        match within {
            Some(within) => {
                self.known(within)?;
                if itself {
                    steps.push(Step::Enter(within));
                } else {
                    self.come_to_waiting(within, &mut steps);
                }
            }
            None => steps.extend(self.root.filter(|root| self.nodes[*root].placing.shown()).map(Step::Enter)),
        }
        let mut asks = Vec::new();
        while let Some(step) = steps.pop() {
            let (id, now) = match step {
                Step::Leave(id, over) => (id, over),
                Step::Enter(id) => {
                    self.counts.visited += 1;
                    let node = &mut self.nodes[id];
                    if !node.waits() {
                        continue;
                    }
                    let wanted = node.wanted();
                    node.stale -= wanted;
                    node.asked |= wanted;
                    node.read -= wanted;
                    let over = wanted & (Parts::OVER | Parts::EFFECT);
                    steps.push(Step::Leave(id, over));
                    if !node.draws.paints_children {
                        self.come_to_waiting(id, &mut steps);
                    }
                    (id, wanted - over)
                }
            };
            asks.extend(now.each().map(|part| (id, part)));
        }
        self.counts.asked += asks.len() as u64;
        Ok(asks)
    }

    /// Every part of what the element `within` holds, and with `itself` of
    /// that element too, good or not, in the order they are painted: for a
    /// reading of the tree with any of them drawn otherwise, which
    /// [`redrawn`](Self::redrawn) makes. No mark is changed. A cut is drawn
    /// in no way of its own, so one is among them only while it is still to
    /// be handed over.
    pub fn every(&mut self, within: NodeId, itself: bool) -> Result<Vec<(NodeId, Part)>> {
        self.known(within)?;
        let mut asks = Vec::new();
        let mut steps = Vec::new();
        if itself {
            steps.push(Step::Enter(within));
        } else {
            self.come_to(within, &mut steps);
        }
        while let Some(step) = steps.pop() {
            let (id, now) = match step {
                Step::Leave(id, over) => (id, over),
                Step::Enter(id) => {
                    self.counts.visited += 1;
                    let node = &mut self.nodes[id];
                    let cut = (node.stale | node.asked) & Parts::CUT;
                    node.stale -= cut;
                    node.asked |= cut;
                    let parts = (node.draws.parts - Parts::CUT) | cut;
                    let over = parts & (Parts::OVER | Parts::EFFECT);
                    steps.push(Step::Leave(id, over));
                    if !node.draws.paints_children {
                        self.come_to(id, &mut steps);
                    }
                    (id, parts - over)
                }
            };
            asks.extend(now.each().map(|part| (id, part)));
        }
        self.counts.asked += asks.len() as u64;
        Ok(asks)
    }

    /// Takes the parts that were drawn. One drawn as it was before changes
    /// nothing. A batch is taken whole or not at all.
    pub fn drawn(&mut self, drawings: Vec<Drawing>) -> Result<()> {
        for &Drawing { node, part, .. } in &drawings {
            if part == Part::Cut || !self.known(node)?.draws.parts.contains(part.into()) {
                return Err(Error::NoPart { node, part });
            }
        }
        for Drawing { node: id, part, picture, volatile } in drawings {
            let node = &mut self.nodes[id];
            node.asked -= part.into();
            if !node.keep(part, picture, volatile) {
                self.counts.unchanged += 1;
            } else if part == Part::Effect {
                node.drawn_in = self.paint;
                self.laid_otherwise(id, Changed::HELD);
            } else {
                node.changed |= Changed::DRAWN;
            }
            self.wait(id);
        }
        Ok(())
    }

    /// Takes the edge what an element holds is cut to, from the element's
    /// own corner. The same edge as before changes nothing.
    pub fn cut(&mut self, node: NodeId, edge: BezPath) -> Result<()> {
        if !self.known(node)?.draws.parts.contains(Parts::CUT) {
            return Err(Error::NoPart { node, part: Part::Cut });
        }
        let cut = &mut self.nodes[node];
        cut.asked -= Parts::CUT;
        if cut.cut.as_ref() == Some(&edge) {
            self.counts.unchanged += 1;
        } else {
            cut.cut = Some(edge);
            cut.changed |= Changed::LISTED;
            self.wait(node);
        }
        Ok(())
    }

    /// Has a walk come next to those an element has waiting.
    fn come_to_waiting(&mut self, id: NodeId, steps: &mut Vec<Step>) {
        let mut waiting = std::mem::take(&mut self.nodes[id].waiting);
        waiting.sort_by(|one, other| self.nodes[*one].before(&self.nodes[*other]));
        let shown = waiting.iter().rev().filter(|child| self.nodes[**child].placing.shown());
        steps.extend(shown.copied().map(Step::Enter));
        self.nodes[id].waiting = waiting;
    }

    /// Has a walk come next to all an element holds that is shown.
    fn come_to(&self, id: NodeId, steps: &mut Vec<Step>) {
        steps.extend(self.sources().shown_in(id).into_iter().rev().map(Step::Enter));
    }
}
