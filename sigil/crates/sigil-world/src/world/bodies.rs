//! The bodies of an object drawn at many places: entities under the
//! object's own that share its one mesh, and its one material but for
//! those with a colour of their own.
//!
//! The renderer draws every entity of one mesh and one material in a
//! single instanced draw, so bodies of one colour are one draw however
//! many there are. Its standard material has no colour an instance, so
//! each colour is a material, shared by every body of that colour.

use std::collections::HashMap;

use bevy::prelude::*;

use super::finish::Finish;
use super::materials::{build_material, shade_from_behind};
use super::textures::Worn;
use super::view::color;
use crate::scene;
use crate::{Instances, Place};

/// How a colour tells its material from the others: colours that a frame
/// of a byte a channel shows alike are one.
type Shade = [u8; 4];

#[derive(Default)]
pub(super) struct Bodies {
    entities: Vec<Entity>,
    /// The colour each entity was last given, where it has one of its own.
    shades: Vec<Option<Shade>>,
    materials: HashMap<Shade, Handle<Finish>>,
}

/// What every body of an object is made with.
pub(super) struct Within<'a> {
    /// The object's own entity, which the bodies stand under.
    pub(super) object: Entity,
    pub(super) mesh: &'a Handle<Mesh>,
    pub(super) material: &'a Handle<Finish>,
    pub(super) made_of: &'a scene::Material,
    pub(super) textures: &'a HashMap<String, Worn>,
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

    /// Has the bodies wear the object's material, and makes those of the ones
    /// with colours of their own again from it.
    pub(super) fn repaint(&mut self, world: &mut bevy::ecs::world::World, body: &Within<'_>) {
        let mut assets = world.resource_mut::<Assets<Finish>>();
        for (shade, handle) in &self.materials {
            let _ = assets.insert(handle.id(), material(*shade, body));
        }
        for (entity, shade) in self.entities.iter().zip(&self.shades) {
            if shade.is_none() {
                let worn = MeshMaterial3d(body.material.clone());
                if world.get::<MeshMaterial3d<Finish>>(*entity) != Some(&worn) {
                    let _ = world.entity_mut(*entity).insert(worn);
                }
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
        self.shades.truncate(places.len());

        let shades = instances.colors().map(|colors| colors.iter().map(|color| shade(*color)).collect::<Vec<_>>());
        let shades = |index: usize| shades.as_ref().map(|shades| shades[index]);
        let used: std::collections::HashSet<Shade> = (0..places.len()).filter_map(shades).collect();
        self.materials.retain(|shade, _| used.contains(shade));
        let mut assets = world.resource_mut::<Assets<Finish>>();
        for shade in used {
            self.materials.entry(shade).or_insert_with(|| assets.add(material(shade, body)));
        }

        for (index, place) in places.iter().enumerate() {
            let shade = shades(index);
            let worn = || MeshMaterial3d(shade.map_or(body.material, |shade| &self.materials[&shade]).clone());
            let Some(entity) = self.entities.get(index) else {
                let bundle = (Mesh3d(body.mesh.clone()), worn(), standing(place), ChildOf(body.object));
                let entity = world.spawn(bundle).id();
                shade_from_behind(world, entity, body.made_of);
                self.entities.push(entity);
                self.shades.push(shade);
                continue;
            };
            let mut entity = world.entity_mut(*entity);
            if let Some(mut transform) = entity.get_mut::<Transform>() {
                transform.set_if_neq(standing(place));
            }
            if self.shades[index] != shade {
                entity.insert(worn());
                self.shades[index] = shade;
            }
        }
    }
}

fn material(shade: Shade, body: &Within<'_>) -> Finish {
    let [red, green, blue, alpha] = shade.map(|part| f32::from(part) / 255.0);
    let mut finish = build_material(body.made_of, body.textures);
    finish.base.base_color = color(sigil_core::Color::rgba(red, green, blue, alpha));
    finish
}

fn shade(color: sigil_core::Color) -> Shade {
    [color.r, color.g, color.b, color.a].map(|part| (part.clamp(0.0, 1.0) * 255.0).round() as u8)
}

fn standing(place: &Place) -> Transform {
    Transform {
        translation: Vec3::from(place.translation),
        rotation: Quat::from_array(place.rotation).normalize(),
        scale: Vec3::from(place.scale),
    }
}
