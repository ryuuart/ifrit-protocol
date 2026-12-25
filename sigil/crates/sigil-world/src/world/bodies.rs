//! The bodies of an object drawn at many places: entities under the
//! object's own that share its one mesh and its one material.
//!
//! The renderer draws every entity of one mesh and one material in a
//! single instanced draw, so they are one draw however many there are. A
//! colour of its own is the `MeshTag` of an entity, a number the renderer
//! hands the shader and has no use for itself, so it splits nothing.

use bevy::mesh::MeshTag;
use bevy::prelude::*;

use super::finish::Finish;
use super::materials::shade_from_behind;
use crate::scene;
use crate::Instances;

#[derive(Default)]
pub(super) struct Bodies {
    entities: Vec<Entity>,
}

/// What every body of an object is made with.
pub(super) struct Within<'a> {
    /// The object's own entity, which the bodies stand under.
    pub(super) object: Entity,
    pub(super) mesh: &'a Handle<Mesh>,
    /// One for bodies in colours of their own where they have any.
    pub(super) material: &'a Handle<Finish>,
    pub(super) made_of: &'a scene::Material,
}

impl Bodies {
    /// The bodies, in the order of their places.
    pub(super) fn entities(&self) -> &[Entity] {
        &self.entities
    }

    /// Has every body be of another mesh.
    pub(super) fn wear(&self, world: &mut bevy::ecs::world::World, mesh: &Handle<Mesh>) {
        for entity in &self.entities {
            world.entity_mut(*entity).insert(Mesh3d(mesh.clone()));
        }
    }

    /// Has every body wear another material, or what the one it wears became.
    pub(super) fn repaint(&self, world: &mut bevy::ecs::world::World, body: &Within<'_>) {
        for entity in &self.entities {
            let worn = MeshMaterial3d(body.material.clone());
            if world.get::<MeshMaterial3d<Finish>>(*entity) != Some(&worn) {
                let _ = world.entity_mut(*entity).insert(worn);
            }
            shade_from_behind(world, *entity, body.made_of);
        }
    }

    /// Makes the bodies stand where `instances` says, in its colours.
    pub(super) fn place(&mut self, world: &mut bevy::ecs::world::World, instances: &Instances, body: &Within<'_>) {
        let places = instances.places();
        for gone in self.entities.drain(places.len().min(self.entities.len())..) {
            world.despawn(gone);
        }
        let tag = |index: usize| instances.colors().map_or_else(MeshTag::default, |colors| tag(colors[index]));
        for (index, place) in places.iter().enumerate() {
            let Some(entity) = self.entities.get(index) else {
                let worn = (Mesh3d(body.mesh.clone()), MeshMaterial3d(body.material.clone()), tag(index));
                let entity = world.spawn((worn, place.transform(), ChildOf(body.object))).id();
                shade_from_behind(world, entity, body.made_of);
                self.entities.push(entity);
                continue;
            };
            let mut entity = world.entity_mut(*entity);
            if let Some(mut transform) = entity.get_mut::<Transform>() {
                transform.set_if_neq(place.transform());
            }
            if let Some(mut worn) = entity.get_mut::<MeshTag>() {
                worn.set_if_neq(tag(index));
            }
        }
    }
}

/// A colour as the shader takes it apart, in as many bytes as a frame shows.
fn tag(color: sigil_core::Color) -> MeshTag {
    let bytes = [color.r, color.g, color.b, color.a].map(|part| (part.clamp(0.0, 1.0) * 255.0).round() as u8);
    MeshTag::new(u32::from_le_bytes(bytes))
}
