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

use super::describe::{color, shade_from_behind};
use super::materials::build_material;
use super::finish::Finish;
use super::textures::Worn;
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
pub(super) struct Body<'a> {
    /// The object's own entity, which the bodies stand under.
    pub(super) object: Entity,
    pub(super) mesh: &'a Handle<Mesh>,
    pub(super) material: &'a Handle<Finish>,
    pub(super) described: &'a scene::Material,
    pub(super) textures: &'a HashMap<String, Worn>,
    /// Whether a rectangle of light is among the scene's lights.
    pub(super) rectangles: bool,
}

impl Bodies {
    /// The bodies, in the order of their places.
    pub(super) fn entities(&self) -> &[Entity] {
        &self.entities
    }

    /// The materials of the colours the bodies have of their own.
    pub(super) fn materials(&self) -> impl Iterator<Item = &Handle<Finish>> {
        self.materials.values()
    }

    /// Makes the materials again from what the object is now made of.
    pub(super) fn repaint(&mut self, world: &mut bevy::ecs::world::World, body: &Body<'_>) {
        let mut assets = world.resource_mut::<Assets<Finish>>();
        for (shade, handle) in &self.materials {
            let _ = assets.insert(handle.id(), material(*shade, body));
        }
        for entity in &self.entities {
            shade_from_behind(world, *entity, body.described);
        }
    }

    /// Makes the bodies stand where `instances` says, in its colours.
    pub(super) fn place(&mut self, world: &mut bevy::ecs::world::World, instances: &Instances, body: &Body<'_>) {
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
                shade_from_behind(world, entity, body.described);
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

fn material(shade: Shade, body: &Body<'_>) -> Finish {
    let [red, green, blue, alpha] = shade.map(|part| f32::from(part) / 255.0);
    let mut finish = build_material(body.described, body.textures, body.rectangles);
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
