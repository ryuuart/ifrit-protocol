use sigil_picture::Picture;

use super::list::{Given, Sources};
use super::{NodeId, Tree};
use crate::error::{Error, Result};
use crate::{Part, Parts};

/// A tree read with some of its parts drawn otherwise, of which the tree
/// keeps nothing.
///
/// Every other part is as the tree keeps it. An effect is made of what an
/// element draws, so where one of the parts in an element is given, the
/// effect of that element is to be given too.
#[derive(Debug)]
pub struct Redrawn<'a> {
    tree: &'a Tree,
    given: Given,
    /// Whether everything the tree keeps is as it was last written, whatever
    /// is to be asked for at the next paint.
    written: bool,
}

impl Tree {
    /// The tree with `drawings` in place of the parts it keeps.
    pub fn redrawn(&self, drawings: Vec<(NodeId, Part, Picture)>) -> Result<Redrawn<'_>> {
        let mut given = Given::default();
        for (node, part, picture) in drawings {
            if part == Part::Cut || !self.known(node)?.draws.parts.contains(part.into()) {
                return Err(Error::NoPart { node, part });
            }
            given.parts.insert((node, part), picture);
            for holds in self.outwards(node) {
                if !given.touched.insert(holds) {
                    break;
                }
            }
        }
        Ok(Redrawn { tree: self, given, written: false })
    }

    /// The whole as [`picture`](Self::picture) last answered it, with other
    /// pictures in place of what some elements and all they hold draw, each
    /// from its element's own corner. The tree keeps nothing of it.
    ///
    /// An element is refused where it is not laid down as it is kept: in one
    /// whose steps paint what they hold, or that has an effect.
    pub fn picture_with(&self, drawings: Vec<(NodeId, Picture)>) -> Result<Picture> {
        let mut given = Given::default();
        for (node, picture) in drawings {
            self.known(node)?;
            for holds in self.outwards(node).skip(1) {
                if self.nodes[holds].draws.paints_children {
                    return Err(Error::InSteps { node, steps: holds });
                }
                if !given.touched.insert(holds) {
                    break;
                }
            }
            given.insides.insert(node, picture);
        }
        let Some(root) = self.root else {
            return Ok(Picture::new());
        };
        let mut redrawn = Redrawn { tree: self, given, written: true };
        redrawn.write_other(root)?;
        Ok(self.nodes[root].placing.standing(redrawn.sources().whole(root)?))
    }
}

impl Redrawn<'_> {
    /// What [`Tree::inside`] answers of the tree so drawn.
    pub fn inside(&mut self, node: NodeId) -> Result<Picture> {
        self.tree.known(node)?;
        self.write(node)?;
        Ok(self.given.insides.get(&node).cloned().unwrap_or_default())
    }

    /// What [`Tree::whole_of`] answers of the tree so drawn.
    pub fn whole_of(&mut self, node: NodeId) -> Result<Picture> {
        self.tree.known(node)?;
        self.write_other(node)?;
        self.sources().whole(node).cloned()
    }

    /// What [`Tree::children`] answers of the tree so drawn.
    pub fn children(&mut self, node: NodeId) -> Result<Picture> {
        self.tree.known(node)?;
        for child in self.sources().shown_in(node) {
            self.write_other(child)?;
        }
        Ok(self.sources().held(node)?.finish())
    }

    /// What [`Tree::beneath`] answers of the tree so drawn.
    pub fn beneath(&mut self, node: NodeId, within: Option<NodeId>, over: Option<&Picture>) -> Result<Picture> {
        let earlier = self.tree.earlier(node, within)?;
        for child in earlier.iter().flat_map(|(_, before)| before) {
            self.write_other(*child)?;
        }
        self.sources().beneath(node, within, over, &earlier)
    }

    fn sources(&self) -> Sources<'_> {
        self.tree.sources().with(&self.given)
    }

    /// Whether what an element draws has to be written: it is not what the
    /// tree keeps of it, and it is what is laid down for the element.
    fn is_other(&self, id: NodeId) -> bool {
        let node = &self.tree.nodes[id];
        !node.draws.parts.contains(Parts::EFFECT)
            && !self.given.insides.contains_key(&id)
            && (self.given.touched.contains(&id) || !self.written && node.waits())
    }

    fn write_other(&mut self, id: NodeId) -> Result<()> {
        if self.is_other(id) { self.write(id) } else { Ok(()) }
    }

    /// Writes what an element draws, and first that of all in it that is
    /// drawn otherwise than the tree keeps it.
    fn write(&mut self, id: NodeId) -> Result<()> {
        let mut to_write = vec![(id, false)];
        while let Some((id, come_to)) = to_write.pop() {
            if come_to {
                let drawing = self.sources().inside(id)?.finish();
                self.given.insides.insert(id, drawing);
                continue;
            }
            to_write.push((id, true));
            if !self.tree.nodes[id].draws.paints_children {
                let shown = self.sources().shown_in(id);
                to_write.extend(shown.into_iter().filter(|child| self.is_other(*child)).map(|child| (child, false)));
            }
        }
        Ok(())
    }
}
