//! What the bodies of a kept scene are made of: materials that each exist
//! once and are worn by as many bodies as like.

use std::collections::BTreeSet;

use super::{Changed, KeptScene, MaterialId, NodeId};
use crate::error::{Error, Result};
use crate::refusals::check_material;
use crate::scene::Material;

/// A material as a scene holds it.
#[derive(Debug)]
pub(super) struct Paint {
    pub(super) material: Material,
    pub(super) wearers: BTreeSet<NodeId>,
    /// Whether it was let go of by its name, and stays for its wearers alone.
    let_go: bool,
    /// Whether it is in the scene's list of those that changed.
    pub(super) changed: bool,
}

/// What a material asks of each body that wears it: of its mesh, of the
/// shadows that fall on it and of when it is drawn. The rest of it is told
/// the renderer once, for all of them.
fn asked(material: &Material) -> [bool; 5] {
    [
        material.oriented(),
        material.turned(),
        material.lit_from_behind(),
        material.shows_behind(),
        material.seen_through(),
    ]
}

impl KeptScene {
    /// Adds materials for bodies to wear, and answers a name for each. One
    /// that no body wears costs a frame nothing.
    pub fn add_materials(&mut self, materials: Vec<Material>) -> Result<Vec<MaterialId>> {
        for (place, material) in (1..).zip(&materials) {
            check_material(material, format_args!("material {place} of those added"))?;
        }
        let paints = materials.into_iter().map(|material| {
            self.materials.insert(Paint { material, wearers: BTreeSet::new(), let_go: false, changed: false })
        });
        Ok(paints.collect())
    }

    /// Makes materials others, in turn, on every body that wears them. One
    /// given what it is changes nothing.
    ///
    /// A name of a material that was let go is refused and stops no other: the
    /// answer is those that were. One that cannot be drawn refuses the batch.
    pub fn set_materials(&mut self, writes: Vec<(MaterialId, Material)>) -> Result<Vec<MaterialId>> {
        for (id, material) in &writes {
            check_material(material, format_args!("material {id}"))?;
        }
        let mut gone = Vec::new();
        for (id, material) in writes {
            let Some(paint) = self.materials.get_mut(id).filter(|paint| !paint.let_go) else {
                gone.push(id);
                continue;
            };
            if paint.material == material {
                continue;
            }
            let before = std::mem::replace(&mut paint.material, material);
            let paint = &self.materials[id];
            let asks_other = asked(&before) != asked(&paint.material);
            if !paint.wearers.is_empty() {
                self.revision += 1;
                if !before.wears_as(&paint.material) {
                    self.textures = None;
                }
            }
            self.note_paint(id, asks_other);
        }
        Ok(gone)
    }

    /// Lets go of materials. One that bodies wear stays as it is for as long
    /// as any does, and takes no writes and no other wearers.
    pub fn release_materials(&mut self, materials: &[MaterialId]) -> Result<()> {
        for id in materials {
            let _ = self.known_material(*id)?;
        }
        for id in materials {
            if let Some(paint) = self.materials.get_mut(*id) {
                paint.let_go = true;
                self.drop_unworn(*id);
            }
        }
        Ok(())
    }

    pub(crate) fn has_material(&self, id: MaterialId) -> bool {
        self.materials.contains_key(id)
    }

    /// A material there is, whoever wears it.
    pub(crate) fn material(&self, id: MaterialId) -> &Material {
        &self.materials[id].material
    }

    /// A material that was not let go of.
    pub(super) fn known_material(&self, id: MaterialId) -> Result<&Material> {
        let paint = self.materials.get(id).filter(|paint| !paint.let_go);
        Ok(&paint.ok_or(Error::UnknownMaterial(id))?.material)
    }

    /// The materials that bodies wear.
    pub(super) fn worn_materials(&self) -> impl Iterator<Item = &Material> {
        self.materials.values().filter(|paint| !paint.wearers.is_empty()).map(|paint| &paint.material)
    }

    pub(super) fn put_on(&mut self, id: MaterialId, body: NodeId) {
        let _ = self.materials[id].wearers.insert(body);
    }

    pub(super) fn take_off(&mut self, id: MaterialId, body: NodeId) {
        let _ = self.materials[id].wearers.remove(&body);
        self.drop_unworn(id);
    }

    fn drop_unworn(&mut self, id: MaterialId) {
        let paint = &self.materials[id];
        if paint.let_go && paint.wearers.is_empty() {
            let _ = self.materials.remove(id);
            self.changes.gone_material();
        }
    }

    /// Notes that a material became another, and with it those of its wearers
    /// that have something of their own by it: all of them where it `asks_other`
    /// of a body than it did, and else those with a colour of their own at each
    /// place, since each colour is a material made after this one.
    pub(super) fn note_paint(&mut self, id: MaterialId, asks_other: bool) {
        let paint = &mut self.materials[id];
        if !std::mem::replace(&mut paint.changed, true) {
            self.changes.painted(id);
        }
        let colored = |id: &NodeId| {
            let instances = self.nodes[*id].body().and_then(|body| body.instances.as_ref());
            instances.is_some_and(|instances| instances.colors().is_some())
        };
        let own: Vec<NodeId> = paint.wearers.iter().copied().filter(|id| asks_other || colored(id)).collect();
        for body in own {
            self.note(body, Changed::MATERIAL);
            if asks_other {
                self.note_sheer(body);
            }
        }
    }
}
