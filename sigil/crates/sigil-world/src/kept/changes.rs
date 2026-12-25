//! What changed in a scene since a world last showed it.

use std::collections::HashSet;

use super::{Changed, KeptScene, Kind, MaterialId, Node, NodeId};
use crate::scene::Material;

/// What is noted for the world that shows a scene, until it takes it.
#[derive(Debug, Default)]
pub(crate) struct Changes {
    /// The things that changed, each once. One that was let go since may be
    /// among them.
    nodes: Vec<NodeId>,
    /// Those let go that the world has shown.
    gone: Vec<NodeId>,
    /// The materials that changed, each once. One that was let go since may be
    /// among them.
    materials: Vec<MaterialId>,
    /// Whether any material was let go.
    fewer_materials: bool,
    /// The bodies that show what is behind them, in no order.
    sheer: HashSet<NodeId>,
    /// Whether those, what they are drawn as, or their order may be others.
    turns: bool,
    /// The number of the world that took what changed last.
    shown_by: Option<u64>,
}

/// What a world makes of its renderer's things to have them be a scene's.
#[derive(Debug)]
pub(crate) struct Taken {
    /// Whether nothing the world holds is of this scene, and all of it is
    /// among the `nodes`.
    pub(crate) whole: bool,
    pub(crate) nodes: Vec<(NodeId, Changed)>,
    pub(crate) gone: Vec<NodeId>,
    /// The materials that are others, and whether any body wears them. One that
    /// is new is not among them, nor one that a body has come to wear.
    pub(crate) materials: Vec<(MaterialId, bool)>,
    /// Whether the world may have made some that are gone.
    pub(crate) fewer_materials: bool,
    /// The bodies that show what is behind them, in the scene's order, where
    /// anything about them may be another.
    pub(crate) sheer: Option<Vec<NodeId>>,
}

impl Changes {
    /// Notes that the bodies that show what is behind them may come in another
    /// order, or that others of them are there to see.
    pub(super) fn reordered(&mut self) {
        self.turns |= !self.sheer.is_empty();
    }

    pub(super) fn painted(&mut self, material: MaterialId) {
        self.materials.push(material);
    }

    pub(super) fn gone_material(&mut self) {
        self.fewer_materials = true;
    }

    /// A thing was let go that had `changed` so since a world showed it.
    pub(super) fn gone(&mut self, node: NodeId, changed: Changed) {
        if !changed.contains(Changed::NEW) {
            self.gone.push(node);
        }
        self.turns |= self.sheer.remove(&node);
    }
}

impl KeptScene {
    /// The number that tells this scene from others.
    pub(crate) fn number(&self) -> u64 {
        self.number
    }

    /// A thing that stands in the scene.
    pub(crate) fn node(&self, node: NodeId) -> &Node {
        &self.nodes[node]
    }

    /// Every body, whether it changed or not.
    pub(crate) fn bodies(&self) -> impl Iterator<Item = (NodeId, &super::Body)> {
        self.nodes.iter().filter_map(|(id, node)| Some((id, node.body()?)))
    }

    /// The materials that a body wears and that the world may not have seen,
    /// since they or the body changed after it showed the scene.
    pub(crate) fn unseen_materials(&self) -> impl Iterator<Item = &Material> {
        let of_bodies = self.changes.nodes.iter().filter_map(|id| self.nodes.get(*id)?.body());
        let of_bodies = of_bodies.map(|body| self.material(body.material));
        let changed = self.changes.materials.iter().filter_map(|id| self.materials.get(*id));
        of_bodies.chain(changed.filter(|paint| !paint.wearers.is_empty()).map(|paint| &paint.material))
    }

    /// Whether the world of a number, which `shows` the scene of another, has
    /// this scene standing but for what changed.
    pub(crate) fn shown_by(&self, world: u64, shows: Option<u64>) -> bool {
        shows == Some(self.number) && self.changes.shown_by == Some(world)
    }

    /// Notes that something of a thing became another.
    pub(super) fn note(&mut self, id: NodeId, how: Changed) {
        let node = &mut self.nodes[id];
        if node.changed.is_empty() {
            self.changes.nodes.push(id);
        }
        node.changed |= how;
    }

    /// Notes that a thing, and with a group each it holds, may have another
    /// part in the shadows. The renderer passes that down to none of them.
    pub(super) fn note_shaded(&mut self, id: NodeId) {
        let mut left = vec![id];
        while let Some(id) = left.pop() {
            self.note(id, Changed::SHADED);
            if let Kind::Group(held) = &self.nodes[id].kind {
                left.extend(held);
            }
        }
    }

    /// Notes whether a thing that was written to shows what is behind it.
    pub(super) fn note_sheer(&mut self, id: NodeId) {
        let sheer = self.nodes[id].body().is_some_and(|body| self.material(body.material).shows_behind());
        let was = if sheer { !self.changes.sheer.insert(id) } else { self.changes.sheer.remove(&id) };
        self.changes.turns |= sheer || was;
    }

    /// Has the materials that wear one of some textures made anew: a texture's
    /// name has come to stand for another.
    pub(crate) fn repaint(&mut self, textures: &HashSet<String>) {
        let mut wearing: Vec<MaterialId> = Vec::new();
        for (id, paint) in &self.materials {
            if paint.material.textures().any(|name| textures.contains(name)) {
                wearing.push(id);
            }
        }
        for id in wearing {
            self.note_paint(id, false);
        }
    }

    /// Hands over what changed since the world of a number showed the scene,
    /// or all of it where that world has not or shows another now.
    pub(crate) fn take(&mut self, world: u64, shows: Option<u64>) -> Taken {
        let whole = !self.shown_by(world, shows);
        let changes = &mut self.changes;
        changes.shown_by = Some(world);
        let (mut nodes, mut gone) = (std::mem::take(&mut changes.nodes), std::mem::take(&mut changes.gone));
        let fewer_materials = std::mem::take(&mut changes.fewer_materials);
        let painted = std::mem::take(&mut changes.materials);
        let materials = painted.into_iter().filter_map(|id| {
            let paint = self.materials.get_mut(id)?;
            paint.changed = false;
            Some((id, !paint.wearers.is_empty()))
        });
        let materials = materials.collect();
        if whole {
            gone.clear();
        }
        let turns = std::mem::take(&mut changes.turns) || whole;
        if whole {
            nodes = self.in_order();
        }
        let nodes = nodes.into_iter().filter_map(|id| {
            let changed = std::mem::take(&mut self.nodes.get_mut(id)?.changed);
            Some((id, if whole { Changed::NEW } else { changed }))
        });
        Taken { whole, nodes: nodes.collect(), gone, materials, fewer_materials, sheer: turns.then(|| self.sheer()) }
    }

    /// Every thing, a group before what it holds.
    fn in_order(&self) -> Vec<NodeId> {
        let mut order = Vec::with_capacity(self.nodes.len());
        let mut left: Vec<NodeId> = self.held.iter().rev().copied().collect();
        while let Some(id) = left.pop() {
            order.push(id);
            if let Kind::Group(held) = &self.nodes[id].kind {
                left.extend(held.iter().rev());
            }
        }
        order
    }

    /// The bodies that show what is behind them, in the scene's order: that
    /// of a walk that goes into each group as it comes to it.
    fn sheer(&self) -> Vec<NodeId> {
        let mut sheer: Vec<NodeId> = self.changes.sheer.iter().copied().collect();
        // Where a thing is among all of them is told by where it and what it is in stand, the outermost first.
        sheer.sort_by_cached_key(|id| {
            let mut stands: Vec<u32> = self.outwards(*id).map(|node| self.nodes[node].position).collect();
            stands.reverse();
            stands
        });
        sheer
    }
}
