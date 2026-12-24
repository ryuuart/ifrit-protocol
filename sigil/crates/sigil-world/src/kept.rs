//! A scene that is kept from frame to frame and changed by what is written
//! to it.

use std::collections::{HashMap, HashSet};
use std::sync::atomic::{AtomicU64, Ordering};

use slotmap::SlotMap;

use crate::error::{Error, Result};
use crate::refusals::{check_material, check_mesh, check_setting};
use crate::scene::{Setting, worn};
use crate::{Placing, Texel};

mod changes;
mod node;

pub(crate) use changes::Changes;
pub(crate) use node::{Changed, Kind, Node};
pub use node::{Body, NodeId, Property, Thing};

/// Numbers for scenes and for the worlds that show them, no two alike.
static NUMBERED: AtomicU64 = AtomicU64::new(1);

pub(crate) fn number() -> u64 {
    NUMBERED.fetch_add(1, Ordering::Relaxed)
}

/// A scene whose things exist: each is mounted once, goes by the name it was
/// given then, and stays as it is until something is written to it.
///
/// A frame goes so: what comes is [`mount`](Self::mount)ed, what goes is
/// [`release`](Self::release)d, what moved is [`place`](Self::place)d in one
/// batch and everything else that became another is [`set`](Self::set) in
/// one list. [`World::render_kept`](crate::World::render_kept) then shows the
/// scene, and what that costs is told by what was written and by what the
/// renderer does for every frame, not by how much stands in the scene.
///
/// It holds what was written and nothing of a device. What changed is noted
/// for the world that shows it; shown in another world, or after that world
/// showed another scene, it is stood up whole.
#[derive(Debug)]
pub struct KeptScene {
    number: u64,
    nodes: SlotMap<NodeId, Node>,
    /// What the scene itself holds, in order.
    held: Vec<NodeId>,
    setting: Setting,
    /// How many times anything in the scene became another.
    revision: u64,
    changes: Changes,
    /// The textures the scene wears, until a write has it wear others.
    textures: Option<HashMap<String, Texel>>,
}

impl Default for KeptScene {
    fn default() -> Self {
        Self::new()
    }
}

impl KeptScene {
    /// A scene in which nothing stands, in the setting a described scene has
    /// that says nothing of it.
    pub fn new() -> Self {
        Self {
            number: number(),
            nodes: SlotMap::with_key(),
            held: Vec::new(),
            setting: Setting::default(),
            revision: 0,
            changes: Changes::default(),
            textures: None,
        }
    }

    /// How many things stand in the scene.
    pub fn len(&self) -> usize {
        self.nodes.len()
    }

    pub fn is_empty(&self) -> bool {
        self.nodes.is_empty()
    }

    /// A number that goes up with every write that changed something, and
    /// stays while the scene would be drawn as it was.
    pub fn revision(&self) -> u64 {
        self.revision
    }

    /// From where the scene is seen, how, and by what light.
    pub fn setting(&self) -> &Setting {
        &self.setting
    }

    /// States the setting anew. The one the scene has changes nothing.
    pub fn set_setting(&mut self, setting: Setting) -> Result<()> {
        if self.setting == setting {
            return Ok(());
        }
        check_setting(&setting)?;
        if self.setting.environment != setting.environment {
            self.textures = None;
        }
        self.setting = setting;
        self.revision += 1;
        Ok(())
    }

    /// Adds things, the last of those `parent` holds or of those the scene
    /// itself does, each on the origin of what holds it. Answers a name for
    /// every one, a group's before those of what it holds.
    pub fn mount(&mut self, parent: Option<NodeId>, things: Vec<Thing>) -> Result<Vec<NodeId>> {
        let _ = self.held_by(parent)?;
        let mut count = 0;
        for thing in &things {
            check(thing, &mut count)?;
        }
        let mut named = Vec::with_capacity(count);
        for thing in things {
            self.stand(parent, thing, &mut named);
        }
        self.textures = None;
        self.revision += u64::from(!named.is_empty());
        Ok(named)
    }

    fn stand(&mut self, parent: Option<NodeId>, thing: Thing, named: &mut Vec<NodeId>) {
        let position = self.held(parent).last().map_or(0, |last| self.nodes[*last].position + 1);
        let (kind, things) = match thing {
            Thing::Group(things) => (Kind::Group(Vec::with_capacity(things.len())), things),
            Thing::Body(body) => (Kind::Body(body), Vec::new()),
        };
        let node = self.nodes.insert(Node {
            parent,
            position,
            placing: Placing::default(),
            kind,
            changed: Changed::empty(),
        });
        self.held_mut(parent).push(node);
        named.push(node);
        self.note(node, Changed::NEW);
        self.note_sheer(node);
        for thing in things {
            self.stand(Some(node), thing, named);
        }
    }

    /// States the whole of what a group holds, or the scene itself, in
    /// order. One that another held goes over to this one, with all it holds
    /// and the placing it has. None that was held here may be left out: let
    /// go of it first.
    pub fn order(&mut self, parent: Option<NodeId>, children: &[NodeId]) -> Result<()> {
        let held = self.held_by(parent)?;
        if held == children {
            return Ok(());
        }
        let mut listed = HashSet::with_capacity(children.len());
        let mut coming = Vec::new();
        for &child in children {
            if self.known(child)?.parent != parent {
                coming.push(child);
            }
            if !listed.insert(child) {
                return Err(Error::Twice(child));
            }
        }
        if let Some(&child) = held.iter().find(|child| !listed.contains(child)) {
            return Err(Error::LeftOut(child));
        }
        if let Some(holds) = parent.filter(|_| !coming.is_empty()) {
            let outwards: HashSet<NodeId> = self.outwards(holds).collect();
            if let Some(&node) = coming.iter().find(|child| outwards.contains(child)) {
                return Err(Error::Inside { node, holds });
            }
        }
        for &child in &coming {
            let before = self.nodes[child].parent;
            self.held_mut(before).retain(|other| *other != child);
            self.nodes[child].parent = parent;
            self.note(child, Changed::HELD);
        }
        for (position, child) in (0..).zip(children) {
            self.nodes[*child].position = position;
        }
        *self.held_mut(parent) = children.to_vec();
        self.changes.reordered();
        self.revision += 1;
        Ok(())
    }

    /// Lets go of things, each with all it holds.
    pub fn release(&mut self, nodes: &[NodeId]) -> Result<()> {
        for node in nodes {
            let _ = self.known(*node)?;
        }
        let mut last = nodes.to_vec();
        let mut holding = HashSet::new();
        // What is let go of goes before those that held it are looked through, each once.
        while let Some(id) = last.pop() {
            let Some(gone) = self.nodes.remove(id) else { continue };
            let _ = holding.insert(gone.parent);
            self.changes.gone(id, gone.changed);
            if let Kind::Group(held) = gone.kind {
                last.extend(held);
            }
        }
        for parent in holding {
            if parent.is_none_or(|parent| self.nodes.contains_key(parent)) {
                let mut held = std::mem::take(self.held_mut(parent));
                held.retain(|child| self.nodes.contains_key(*child));
                *self.held_mut(parent) = held;
            }
        }
        self.textures = None;
        self.revision += u64::from(!nodes.is_empty());
        Ok(())
    }

    /// Says where things stand in what holds them. One given the placing it
    /// has changes nothing.
    ///
    /// A name of a thing that was let go is refused and stops no other: the
    /// answer is those that were, and the rest are placed. A placing with a
    /// number it cannot have refuses the batch.
    pub fn place(&mut self, placings: &[(NodeId, Placing)]) -> Result<Vec<NodeId>> {
        if let Some((node, what)) = placings.iter().find_map(|(node, placing)| Some((*node, placing.wrong()?))) {
            return Err(Error::Placing { node, what });
        }
        let mut gone = Vec::new();
        for (id, placing) in placings {
            let Some(node) = self.nodes.get_mut(*id) else {
                gone.push(*id);
                continue;
            };
            if node.placing != *placing {
                node.placing = *placing;
                self.note(*id, Changed::PLACED);
                self.revision += 1;
            }
        }
        Ok(gone)
    }

    /// Writes properties of bodies, in turn. One given what it has changes
    /// nothing.
    ///
    /// A name of a thing that was let go is refused as [`place`](Self::place)
    /// refuses one. A value that is wrong, or is given to a group, refuses the
    /// batch.
    pub fn set(&mut self, writes: Vec<(NodeId, Property)>) -> Result<Vec<NodeId>> {
        for (id, property) in &writes {
            let Some(node) = self.nodes.get(*id) else { continue };
            let body = node.body().ok_or(Error::Group(*id))?;
            let whose = format_args!("node {id}");
            match property {
                Property::Mesh(mesh) if *mesh != body.mesh => check_mesh(mesh, whose)?,
                Property::Material(material) => check_material(material, whose)?,
                Property::Mesh(_) | Property::Instances(_) => {}
            }
        }
        let mut gone = Vec::new();
        for (id, property) in writes {
            let Some(Kind::Body(body)) = self.nodes.get_mut(id).map(|node| &mut node.kind) else {
                gone.push(id);
                continue;
            };
            let changed = match property {
                Property::Mesh(mesh) => written(&mut body.mesh, mesh, Changed::MESH),
                Property::Instances(instances) => written(&mut body.instances, instances, Changed::INSTANCES),
                Property::Material(material) => {
                    let before = &body.material;
                    if !(before.colors().eq(material.colors()) && before.data().eq(material.data())) {
                        self.textures = None;
                    }
                    written(&mut body.material, material, Changed::MATERIAL)
                }
            };
            if !changed.is_empty() {
                self.note(id, changed);
                self.note_sheer(id);
                self.revision += 1;
            }
        }
        Ok(gone)
    }

    /// The name of every texture the scene wears, and what it is read as.
    pub fn textures(&mut self) -> Result<&HashMap<String, Texel>> {
        let textures = match self.textures.take() {
            Some(textures) => textures,
            None => {
                let materials = self.nodes.values().filter_map(Node::body).map(|body| &body.material);
                worn(materials, self.setting.environment.as_ref())?
            }
        };
        Ok(self.textures.insert(textures))
    }

    fn known(&self, node: NodeId) -> Result<&Node> {
        self.nodes.get(node).ok_or(Error::Unknown(node))
    }

    /// What a group holds, or the scene itself.
    fn held_by(&self, parent: Option<NodeId>) -> Result<&Vec<NodeId>> {
        match parent {
            None => Ok(&self.held),
            Some(parent) => match &self.known(parent)?.kind {
                Kind::Group(held) => Ok(held),
                Kind::Body(_) => Err(Error::Body(parent)),
            },
        }
    }

    fn held(&self, parent: Option<NodeId>) -> &[NodeId] {
        self.held_by(parent).expect("what holds a thing is a group that stands")
    }

    fn held_mut(&mut self, parent: Option<NodeId>) -> &mut Vec<NodeId> {
        match parent.map(|parent| &mut self.nodes[parent].kind) {
            None => &mut self.held,
            Some(Kind::Group(held)) => held,
            Some(Kind::Body(_)) => unreachable!("what holds a thing is a group"),
        }
    }

    /// The groups a thing is in, itself first.
    fn outwards(&self, node: NodeId) -> impl Iterator<Item = NodeId> {
        std::iter::successors(Some(node), |node| self.nodes[*node].parent)
    }
}

/// Writes a value, and says what changed by that.
fn written<T: PartialEq>(kept: &mut T, value: T, how: Changed) -> Changed {
    if *kept == value {
        return Changed::empty();
    }
    *kept = value;
    how
}

/// Refuses a thing that cannot stand in a scene, by its place among all that
/// are mounted with it, counted from 1.
fn check(thing: &Thing, count: &mut usize) -> Result<()> {
    *count += 1;
    match thing {
        Thing::Group(things) => things.iter().try_for_each(|thing| check(thing, count)),
        Thing::Body(body) => {
            let whose = format_args!("thing {count} of those mounted");
            check_mesh(&body.mesh, whose)?;
            check_material(&body.material, whose)
        }
    }
}
