//! Where an element stands among the rest: what is painted before it, and
//! the transform it is drawn under.

use kurbo::Affine;
use sigil_picture::Picture;

use super::list::{List, Sources};
use super::{NodeId, Tree};
use crate::Parts;
use crate::error::{Error, Result};

impl Tree {
    /// All that is painted before an element, every layer it stands in
    /// closed over what it holds so far.
    ///
    /// It is of the whole surface, as it stands there, or of the element
    /// `within`, from that one's corner. The parts that one draws before
    /// what it holds are in it, but for steps that paint what it holds:
    /// what those drew so far only they know. An element between the two
    /// that has an effect is read as it is before that.
    ///
    /// `over` is painted last of all, from the element's own corner and laid
    /// down as the element is: what its steps drew so far, for a reading of
    /// what lies beneath something they paint.
    pub fn beneath(&mut self, node: NodeId, within: Option<NodeId>, over: Option<&Picture>) -> Result<Picture> {
        let earlier = self.earlier(node, within)?;
        for &child in earlier.iter().flat_map(|(_, before)| before) {
            if self.nodes[child].waits() {
                self.settle(child)?;
            }
        }
        self.sources().beneath(node, within, over, &earlier)
    }

    /// The transform an element is drawn under on the surface, or from the
    /// corner of the element `within`: its own, and then that of each it is
    /// in from the innermost out.
    pub fn placement(&self, node: NodeId, within: Option<NodeId>) -> Result<Affine> {
        let holding = self.between(node, within)?;
        let placed = std::iter::once(node).chain(holding.into_iter().filter(|holds| Some(*holds) != within));
        Ok(placed.fold(Affine::IDENTITY, |placed, node| self.nodes[node].placing.transform * placed))
    }

    /// The elements an element is in, the innermost first, up to `within`
    /// or the root.
    fn between(&self, node: NodeId, within: Option<NodeId>) -> Result<Vec<NodeId>> {
        self.known(node)?;
        let mut holding = Vec::new();
        for holds in self.outwards(node).skip(1) {
            holding.push(holds);
            if Some(holds) == within {
                return Ok(holding);
            }
        }
        match within {
            Some(within) => {
                self.known(within)?;
                Err(Error::Apart { node, within })
            }
            None => Ok(holding),
        }
    }

    /// Those elements, each with what it holds that is painted before the
    /// one that was come from.
    pub(super) fn earlier(&self, node: NodeId, within: Option<NodeId>) -> Result<Vec<(NodeId, Vec<NodeId>)>> {
        let mut from = node;
        let mut earlier = Vec::new();
        for holds in self.between(node, within)? {
            if self.nodes[holds].draws.paints_children && Some(holds) != within {
                return Err(Error::InSteps { node, steps: holds });
            }
            let mut before = self.sources().shown_in(holds);
            before.retain(|child| self.nodes[*child].before(&self.nodes[from]).is_lt());
            earlier.push((holds, before));
            from = holds;
        }
        Ok(earlier)
    }
}

impl Sources<'_> {
    /// What is painted before `node` by those it is in, each with the
    /// others it holds that are, the innermost first, and `over` in place
    /// of the element.
    pub(super) fn beneath(
        self,
        node: NodeId,
        within: Option<NodeId>,
        over: Option<&Picture>,
        earlier: &[(NodeId, Vec<NodeId>)],
    ) -> Result<Picture> {
        let mut from = node;
        let mut beneath = over.cloned().unwrap_or_default();
        for (holds, before) in earlier {
            let mut list = List::default();
            if !self.nodes[*holds].draws.paints_children {
                self.draw(*holds, Parts::UNDER, &mut list)?;
            }
            self.hold(*holds, before, Some((&self.nodes[from].placing, &beneath)), &mut list)?;
            beneath = list.finish();
            from = *holds;
        }
        let placing = &self.nodes[from].placing;
        if within.is_some() || (from == node && over.is_none()) || placing.lays_nothing(&beneath) {
            return Ok(beneath);
        }
        Ok(placing.standing(&beneath))
    }
}
