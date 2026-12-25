//! A scene that is kept from frame to frame and changed by what is written
//! to it.

use std::collections::{BTreeSet, HashMap, HashSet};
use std::sync::atomic::{AtomicU64, Ordering};

use slotmap::SlotMap;

use crate::error::{Error, Result};
use crate::refusals::{check_camera, check_light, check_mesh, check_setting};
use crate::scene::{Setting, worn};
use crate::{Placing, Texel};

mod changes;
mod materials;
mod measuring;
mod node;
mod raycast;
mod sight;

use materials::Paint;

pub(crate) use changes::Changes;
pub(crate) use node::{Changed, Kind, Node};
pub use measuring::Bounds;
pub use node::{Body, MaterialId, NodeId, Property, Thing};
pub use raycast::Intersection;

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
    materials: SlotMap<MaterialId, Paint>,
    lights: BTreeSet<NodeId>,
    cameras: BTreeSet<NodeId>,
    /// The camera that is named to see the scene through.
    through: Option<NodeId>,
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
    /// that says nothing of it, and seen as such a one is until a camera is
    /// mounted.
    pub fn new() -> Self {
        Self {
            number: number(),
            nodes: SlotMap::with_key(),
            held: Vec::new(),
            materials: SlotMap::with_key(),
            lights: BTreeSet::new(),
            cameras: BTreeSet::new(),
            through: None,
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

    /// What surrounds the scene and how it is shown.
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
    /// itself does, a body and a group on the origin of what holds it. Answers
    /// a name for every one, a group's before those of what it holds.
    pub fn mount(&mut self, parent: Option<NodeId>, things: Vec<Thing>) -> Result<Vec<NodeId>> {
        let _ = self.held_by(parent)?;
        if things.is_empty() {
            return Ok(Vec::new());
        }
        let mut count = 0;
        for thing in &things {
            self.check(thing, &mut count)?;
        }
        let mut named = Vec::with_capacity(count);
        for thing in things {
            self.stand(parent, thing, &mut named);
        }
        self.textures = None;
        self.revision += 1;
        Ok(named)
    }

    fn stand(&mut self, parent: Option<NodeId>, thing: Thing, named: &mut Vec<NodeId>) {
        let position = self.held(parent).last().map_or(0, |last| self.nodes[*last].position + 1);
        let (kind, things) = match thing {
            Thing::Group(things) => (Kind::Group(Vec::with_capacity(things.len())), things),
            Thing::Body(body) => (Kind::Body(body), Vec::new()),
            Thing::Light(light) => (Kind::Light(light), Vec::new()),
            Thing::Camera(camera) => (Kind::Camera(camera), Vec::new()),
        };
        let node = self.nodes.insert(Node {
            parent,
            position,
            placing: Placing::default(),
            visible: true,
            casts: None,
            receives: None,
            kind,
            changed: Changed::empty(),
        });
        self.held_mut(parent).push(node);
        named.push(node);
        match self.nodes[node].kind {
            Kind::Body(Body { material, .. }) => self.put_on(material, node),
            Kind::Light(_) => _ = self.lights.insert(node),
            Kind::Camera(_) => _ = self.cameras.insert(node),
            Kind::Group(_) => {}
        }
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
            self.note_shaded(child);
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
        if nodes.is_empty() {
            return Ok(());
        }
        let mut last = nodes.to_vec();
        let mut holding = HashSet::new();
        // What is let go of goes before those that held it are looked through, each once.
        while let Some(id) = last.pop() {
            let Some(gone) = self.nodes.remove(id) else { continue };
            let _ = holding.insert(gone.parent);
            self.changes.gone(id, gone.changed);
            match gone.kind {
                Kind::Group(held) => last.extend(held),
                Kind::Light(_) => _ = self.lights.remove(&id),
                Kind::Camera(_) => {
                    let _ = self.cameras.remove(&id);
                    self.through = self.through.filter(|through| *through != id);
                }
                Kind::Body(body) => self.take_off(body.material, id),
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
        self.revision += 1;
        Ok(())
    }

    /// Says where bodies and groups stand in what holds them. One given the
    /// placing it has changes nothing.
    ///
    /// A name of a thing that was let go is refused and stops no other: the
    /// answer is those that were, and the rest are placed. A placing with a
    /// number it cannot have refuses the batch, and so does one of a light or
    /// a camera, which says itself where it is.
    pub fn place(&mut self, placings: &[(NodeId, Placing)]) -> Result<Vec<NodeId>> {
        if let Some((node, what)) = placings.iter().find_map(|(node, placing)| Some((*node, placing.wrong()?))) {
            return Err(Error::Placing { node, what });
        }
        for (id, _) in placings {
            if let Some(Node { kind: kind @ (Kind::Light(_) | Kind::Camera(_)), .. }) = self.nodes.get(*id) {
                return Err(Error::Unfit { node: *id, is: kind.is(), what: "a placing" });
            }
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

    /// Writes properties of things, in turn. One given what it has changes
    /// nothing.
    ///
    /// A name of a thing that was let go is refused as [`place`](Self::place)
    /// refuses one. A value that is wrong, or is given to a thing of another
    /// kind, refuses the batch.
    pub fn set(&mut self, writes: Vec<(NodeId, Property)>) -> Result<Vec<NodeId>> {
        for (id, property) in &writes {
            let Some(node) = self.nodes.get(*id) else { continue };
            let whose = format_args!("node {id}");
            match (&node.kind, property) {
                (Kind::Body(body), Property::Mesh(mesh)) if *mesh == body.mesh => {}
                (Kind::Body(_), Property::Mesh(mesh)) => check_mesh(mesh, whose)?,
                (Kind::Body(_), Property::Material(material)) => _ = self.known_material(*material)?,
                (Kind::Body(_), Property::Instances(_)) => {}
                (Kind::Light(_), Property::Light(light)) => check_light(light, whose)?,
                (Kind::Camera(_), Property::Camera(camera)) => check_camera(camera, whose)?,
                (Kind::Group(_) | Kind::Body(_) | Kind::Light(_), Property::Visible(_)) => {}
                (Kind::Group(_) | Kind::Body(_), Property::CastShadow(_) | Property::ReceiveShadow(_)) => {}
                (kind, property) => {
                    return Err(Error::Unfit { node: *id, is: kind.is(), what: property.what() });
                }
            }
        }
        let mut gone = Vec::new();
        for (id, property) in writes {
            let Some(node) = self.nodes.get_mut(id) else {
                gone.push(id);
                continue;
            };
            let changed = match (&mut node.kind, property) {
                (Kind::Body(body), Property::Mesh(mesh)) => written(&mut body.mesh, mesh, Changed::MESH),
                (Kind::Body(body), Property::Instances(instances)) => {
                    written(&mut body.instances, instances, Changed::INSTANCES)
                }
                (Kind::Light(kept), Property::Light(light)) => written(kept, light, Changed::LIGHT),
                (Kind::Camera(kept), Property::Camera(camera)) => written(kept, camera, Changed::CAMERA),
                (_, Property::Visible(visible)) => written(&mut node.visible, visible, Changed::VISIBLE),
                (_, Property::CastShadow(casts)) => written(&mut node.casts, casts, Changed::SHADED),
                (_, Property::ReceiveShadow(receives)) => written(&mut node.receives, receives, Changed::SHADED),
                (Kind::Body(body), Property::Material(material)) => {
                    let before = body.material;
                    let changed = written(&mut body.material, material, Changed::MATERIAL);
                    if !changed.is_empty() {
                        self.take_off(before, id);
                        self.put_on(material, id);
                        self.textures = None;
                    }
                    changed
                }
                _ => unreachable!("each was looked at before any was written"),
            };
            if !changed.is_empty() {
                self.note(id, changed);
                self.note_sheer(id);
                if changed == Changed::VISIBLE {
                    self.changes.reordered();
                }
                if changed == Changed::SHADED {
                    self.note_shaded(id);
                }
                self.revision += 1;
            }
        }
        Ok(gone)
    }

    /// The name of every texture the scene wears, and what it is read as. What
    /// a material wears that no body does is not among them.
    pub fn textures(&mut self) -> Result<&HashMap<String, Texel>> {
        let textures = match self.textures.take() {
            Some(textures) => textures,
            None => worn(self.worn_materials(), self.setting.environment.as_ref())?,
        };
        Ok(self.textures.insert(textures))
    }

    /// Refuses a thing that cannot stand in the scene, by its place among all
    /// that are mounted with it, counted from 1.
    fn check(&self, thing: &Thing, count: &mut usize) -> Result<()> {
        *count += 1;
        let whose = format_args!("thing {count} of those mounted");
        match thing {
            Thing::Group(things) => things.iter().try_for_each(|thing| self.check(thing, count)),
            Thing::Body(body) => {
                check_mesh(&body.mesh, whose)?;
                self.known_material(body.material).map(|_| ())
            }
            Thing::Light(light) => check_light(light, whose),
            Thing::Camera(camera) => check_camera(camera, whose),
        }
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
                other => Err(Error::HoldsNothing { node: parent, is: other.is() }),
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
            Some(_) => unreachable!("what holds a thing is a group"),
        }
    }

    /// Whether a thing is there to see: it is visible, and so is all it is in.
    pub(crate) fn shown(&self, node: NodeId) -> bool {
        self.outwards(node).all(|node| self.nodes[node].visible)
    }

    /// Whether a body casts shadows, and whether they fall on it: as it says,
    /// or else as the nearest group it is in that does.
    pub(crate) fn shaded(&self, node: NodeId) -> (bool, bool) {
        let said = |of: fn(&Node) -> Option<bool>| self.outwards(node).find_map(|node| of(&self.nodes[node])).unwrap_or(true);
        (said(|node| node.casts), said(|node| node.receives))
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
