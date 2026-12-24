//! Writing what changed into what holds it, from the deepest up.

use sigil_picture::Picture;

use super::node::Changed;
use super::{NodeId, Tree};
use crate::error::{Error, Result};
use crate::{Part, Parts};

/// When what is painted for an element was last another, as the numbers of
/// the paints it was so in.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Changes {
    /// What it and all it holds draw, after any effect. One asked for at
    /// every paint that draws the same each time is not another.
    pub drawing: u64,
    /// Its placing.
    pub placing: u64,
}

impl Tree {
    /// The whole tree as it stands on the surface, every part as it was
    /// last handed over: the picture answered before while nothing in it is
    /// another. It ends the paint, and what is told after it is of the next.
    ///
    /// A part that was asked for and not handed over is refused.
    pub fn picture(&mut self) -> Result<Picture> {
        let Some(root) = self.root else {
            return Ok(Picture::new());
        };
        if self.nodes[root].placing.shown() {
            self.settle(root)?;
        }
        let whole = match &self.whole {
            Some(whole) => whole.clone(),
            None => self.standing(root)?,
        };
        self.whole = Some(whole.clone());
        self.paint += 1;
        Ok(whole)
    }

    /// What is laid down for an element, from its own corner: all that it and
    /// what it holds draw, or what its effect makes of that. It is for steps
    /// that lay one element down by itself, which are to be drawn at every
    /// paint: only [`children`](Self::children) has the tree know that steps
    /// were made of what they hold.
    pub fn whole_of(&mut self, node: NodeId) -> Result<Picture> {
        self.known(node)?;
        self.settle(node)?;
        self.sources().whole(node).cloned()
    }

    /// What was last handed over for a part of an element, from the
    /// element's own corner, or nothing where nothing was. The edge of a cut
    /// is no picture.
    pub fn part(&self, node: NodeId, part: Part) -> Result<Option<Picture>> {
        Ok(self.known(node)?.picture(part).cloned())
    }

    /// All an element and what it holds draw, from the element's own corner:
    /// what an effect of the element is made of.
    pub fn inside(&mut self, node: NodeId) -> Result<Picture> {
        self.known(node)?;
        self.settle_inside(node)?;
        let node = &mut self.nodes[node];
        node.read |= Parts::EFFECT;
        Ok(node.inside.clone().unwrap_or_default())
    }

    /// What an element holds, cut as the element cuts it, from the
    /// element's own corner: what steps that paint it lay down. It is the
    /// picture answered before while nothing in it is another, for an
    /// element whose steps do.
    pub fn children(&mut self, node: NodeId) -> Result<Picture> {
        self.known(node)?;
        for child in self.nodes[node].waiting.clone() {
            if self.nodes[child].placing.shown() {
                self.settle(child)?;
            }
        }
        let holds = &self.nodes[node];
        let concerns = Changed::HELD | Changed::LISTED;
        if let Some(held) = &holds.held
            && !holds.changed.intersects(concerns)
        {
            let held = held.clone();
            self.nodes[node].read |= Parts::STEPS;
            self.sort_out(node);
            return Ok(held);
        }
        let list = self.sources().held(node)?;
        self.counts.written += 1;
        self.counts.kept += list.kept;
        let held = list.finish();
        self.sort_out(node);
        let holds = &mut self.nodes[node];
        if holds.draws.paints_children {
            holds.changed -= concerns;
            if holds.held.as_ref() != Some(&held) {
                holds.made_of_another(Parts::STEPS);
            }
            holds.read |= Parts::STEPS;
            holds.held = Some(held.clone());
            if self.nodes[node].waits() {
                self.wait(node);
            }
        }
        Ok(held)
    }

    /// When what is painted for an element was last another.
    pub fn changes(&self, node: NodeId) -> Result<Changes> {
        let node = self.known(node)?;
        Ok(Changes { drawing: node.drawn_in, placing: node.placed_in })
    }

    /// The number of the paint to come, or under way. The one
    /// [`picture`](Self::picture) last answered is the one before it.
    pub fn paint(&self) -> u64 {
        self.paint
    }

    /// An element laid down as its placing says.
    fn standing(&self, node: NodeId) -> Result<Picture> {
        let placing = &self.nodes[node].placing;
        if !placing.shown() {
            return Ok(Picture::new());
        }
        Ok(placing.standing(self.sources().whole(node)?))
    }

    /// Has what is laid down for an element written, and refuses when the
    /// element's own effect was asked for and not handed over.
    pub(super) fn settle(&mut self, node: NodeId) -> Result<()> {
        self.settle_inside(node)?;
        self.effect_handed_over(node)
    }

    fn effect_handed_over(&self, node: NodeId) -> Result<()> {
        if self.nodes[node].asked.contains(Parts::EFFECT) {
            return Err(Error::Undrawn { node, part: Part::Effect });
        }
        Ok(())
    }

    /// Writes what an element draws, and first that of everything waiting in
    /// it. Nothing under steps that paint what they hold is come to, which
    /// [`children`](Self::children) writes.
    fn settle_inside(&mut self, node: NodeId) -> Result<()> {
        let mut to_write = vec![(node, false)];
        while let Some((id, come_to)) = to_write.pop() {
            if come_to {
                self.write(id)?;
                if id != node {
                    self.effect_handed_over(id)?;
                }
                continue;
            }
            self.counts.visited += 1;
            to_write.push((id, true));
            let holds = &self.nodes[id];
            if !holds.draws.paints_children {
                to_write.extend(
                    holds.waiting.iter().filter(|child| self.nodes[**child].placing.shown()).map(|child| (*child, false)),
                );
            }
        }
        Ok(())
    }

    /// Writes what one element draws, all that waits in it being written.
    fn write(&mut self, id: NodeId) -> Result<()> {
        let node = &self.nodes[id];
        if let Some(part) = (node.asked - Parts::EFFECT).each().next() {
            return Err(Error::Undrawn { node: id, part });
        }
        let paints_children = node.draws.paints_children;
        let concerns = if paints_children { Changed::DRAWN } else { Changed::all() };
        let changed = node.changed & concerns;
        if !changed.is_empty() || node.inside.is_none() {
            let list = self.sources().inside(id)?;
            self.counts.written += 1;
            self.counts.kept += list.kept;
            let drawing = list.finish();
            // Where a part or something held is another, so is this, and reading it all again to find that out
            // would be done at every level above. An order or a placing may come to the same.
            let other = match &node.inside {
                Some(before) => changed != Changed::LISTED || *before != drawing,
                None => !drawing.is_empty(),
            };
            let node = &mut self.nodes[id];
            node.changed -= concerns;
            if other || node.inside.is_none() {
                node.inside = Some(drawing);
            }
            if other && !node.draws.parts.contains(Parts::EFFECT) {
                node.drawn_in = self.paint;
                self.laid_otherwise(id, Changed::HELD);
            } else if other {
                node.made_of_another(Parts::EFFECT);
            }
        }
        if !paints_children {
            self.sort_out(id);
        }
        Ok(())
    }
}
