//! What stands in a kept scene made into the renderer's entities, meshes and
//! materials, with only what changed of it written.

use bevy::pbr::{ScreenSpaceTransmission, ScreenSpaceTransmissionQuality};
use bevy::prelude::*;
use sigil_core::{Error, Result};
use slotmap::SecondaryMap;

use super::World;
use super::bodies::{Bodies, Within};
use super::finish::Finish;
use super::lights::{aimed, light_up, of_kind};
use super::materials::{build_material, shade_from_behind};
use super::meshes::{Shape, Worn};
use super::shadows::Reach;
use super::turns::Turns;
use crate::kept::{Changed, KeptScene, Kind, NodeId};
use crate::scene::Light;
use crate::Body;

/// How many times at most the frame is copied for what is seen through a
/// surface. Bodies seen through are drawn from the farthest to the nearest,
/// and those drawn from one copy are not seen through each other.
const LAYERS: usize = 4;

/// What the things of the scene a world shows are to the renderer, by the
/// names the scene has for them. One is made when its thing is first shown
/// and let go with it.
pub(super) type Standing = SecondaryMap<NodeId, Stands>;

pub(super) struct Stands {
    entity: Entity,
    /// What a body is drawn in. A group is only where things stand, and a
    /// light is all in its entity.
    dress: Option<Dress>,
}

struct Dress {
    mesh: Worn,
    material: Handle<Finish>,
    /// The bodies it is drawn as, where it is drawn at many places.
    bodies: Option<Bodies>,
}

impl Stands {
    /// Every entity the thing is drawn as.
    fn drawn(&self) -> &[Entity] {
        let bodies = self.dress.as_ref().and_then(|dress| dress.bodies.as_ref());
        bodies.map_or(std::slice::from_ref(&self.entity), Bodies::entities)
    }
}

impl World {
    /// Makes what the renderer has match a kept scene. A scene that is seen
    /// through no camera, or wears a texture there is not, is refused before
    /// anything is written, by the name `named` gives the thing that does.
    pub(super) fn stand(&mut self, kept: &mut KeptScene, named: &dyn Fn(NodeId) -> String) -> Result<()> {
        self.check_worn(kept, named)?;
        let camera = kept.seen_from()?;
        self.see(kept.setting());
        // A sun that casts no shadows asks nothing of how deep the scene is.
        self.look(camera, kept.lights().any(|(_, light)| !matches!(light, Light::Directional { shadows: false, .. })));
        let anew = std::mem::take(&mut self.anew);
        if !anew.is_empty() {
            kept.repaint(&anew);
        }
        self.shown += 1;
        let taken = kept.take(self.number, self.shows);
        self.shows = Some(kept.number());
        // Taken out before anything new is put in: a new name may stand where
        // one that is gone did, and would push it out unseen.
        let gone: Vec<Stands> = if taken.whole {
            self.standing.drain().map(|(_, stands)| stands).collect()
        } else {
            taken.gone.iter().filter_map(|id| self.standing.remove(*id)).collect()
        };

        let mut carried = false;
        for (id, changed) in &taken.nodes {
            let node = kept.node(*id);
            match &node.kind {
                Kind::Body(body) => self.stand_body(*id, body, node.placing.transform(), *changed),
                Kind::Group(_) => {
                    carried |= changed.intersects(Changed::PLACED | Changed::HELD);
                    self.stand_group(*id, node.placing.transform(), *changed);
                }
                Kind::Light(light) => self.stand_light(*id, light, aimed(light, &kept.space(node.parent)), *changed),
                // The world has one camera and looks through the scene's by turns.
                Kind::Camera(_) => {}
            }
        }
        // A light in a group is where the group takes it. It is no child of the
        // group's to the renderer, which would have it scaled as the group is.
        if carried {
            for (id, light) in kept.lights() {
                if let Some(parent) = kept.node(id).parent {
                    self.stand_light(id, light, aimed(light, &kept.space(Some(parent))), Changed::PLACED);
                }
            }
        }
        // A thing may be held by one that came after it, so each is given to
        // what holds it once all of them stand; and before those that are gone
        // are let go of, since the renderer lets go of what is in them too.
        for (id, changed) in &taken.nodes {
            if changed.intersects(Changed::NEW | Changed::HELD | Changed::INSTANCES)
                && matches!(kept.node(*id).kind, Kind::Body(_) | Kind::Group(_))
            {
                let holds = kept.node(*id).parent.map(|parent| self.standing[parent].entity);
                let mut entity = self.apps.main.world_mut().entity_mut(self.standing[*id].entity);
                match holds {
                    Some(holds) => {
                        if entity.get::<ChildOf>().is_none_or(|child| child.parent() != holds) {
                            entity.insert(ChildOf(holds));
                        }
                    }
                    None => {
                        entity.remove::<ChildOf>();
                    }
                }
            }
        }
        self.fell(gone);
        if let Some(sheer) = taken.sheer {
            self.take_turns(kept, &sheer);
        }
        Ok(())
    }

    /// Refuses a scene that wears a texture given no pixels.
    fn check_worn(&mut self, kept: &KeptScene, named: &dyn Fn(NodeId) -> String) -> Result<()> {
        let missing = |body: &Body| body.material.textures().find(|name| !self.textures.contains_key(*name)).map(str::to_owned);
        // What a thing wears that did not change was there when it was shown,
        // and is unless some texture was forgotten since.
        let all = self.forgot || !kept.shown_by(self.number, self.shows);
        if (all || kept.changed().any(|body| missing(body).is_some()))
            && let Some((id, name)) = kept.bodies().find_map(|(id, body)| Some((id, missing(body)?)))
        {
            return Err(Error::new(format!(
                "{} is textured with '{name}', which has been given no pixels",
                named(id)
            )));
        }
        if let Some(environment) = &kept.setting().environment
            && !self.textures.contains_key(&environment.texture)
        {
            return Err(Error::new(format!(
                "the scene's environment is the texture '{}', which has been given no pixels",
                environment.texture
            )));
        }
        self.forgot = false;
        Ok(())
    }

    fn stand_group(&mut self, id: NodeId, transform: Transform, changed: Changed) {
        let world = self.apps.main.world_mut();
        if changed.contains(Changed::NEW) {
            let entity = world.spawn((transform, Visibility::default())).id();
            let _ = self.standing.insert(id, Stands { entity, dress: None });
        } else if changed.contains(Changed::PLACED) {
            self.counts.placed += 1;
            world.entity_mut(self.standing[id].entity).insert(transform);
        }
    }

    fn stand_light(&mut self, id: NodeId, light: &Light, transform: Transform, changed: Changed) {
        let world = self.apps.main.world_mut();
        let written = changed.intersects(Changed::NEW | Changed::LIGHT);
        self.counts.lights += u64::from(written);
        let stood = self.standing.get(id).map(|stands| stands.entity);
        if let Some(mut entity) = stood.and_then(|entity| world.get_entity_mut(entity).ok()) {
            // The renderer keeps what a light needs by its entity, so a light
            // keeps it for as long as it is of its kind.
            if of_kind(&entity, light) {
                if entity.get::<Transform>() != Some(&transform) {
                    self.counts.placed += 1;
                    entity.insert(transform);
                }
                if written {
                    light_up(&mut entity, light);
                }
                return;
            }
            entity.despawn();
        }
        let mut entity = world.spawn(transform);
        light_up(&mut entity, light);
        let entity = entity.id();
        let _ = self.standing.insert(id, Stands { entity, dress: None });
    }

    fn stand_body(&mut self, id: NodeId, body: &Body, transform: Transform, changed: Changed) {
        let Self { apps, standing, meshes, textures, counts, .. } = self;
        let world = apps.main.world_mut();
        let new = changed.contains(Changed::NEW);

        // The material says whether the mesh is to tell which way its texture runs.
        let shape = changed.intersects(Changed::NEW | Changed::MESH | Changed::MATERIAL).then(|| Shape::of(body));
        let painted = changed.intersects(Changed::NEW | Changed::MATERIAL);
        let material = painted.then(|| {
            counts.painted += 1;
            build_material(&body.material, textures)
        });

        let before = standing.remove(id);
        let (stood, mut dress) = match before {
            Some(Stands { entity, dress: Some(dress) }) => (Some(entity), dress),
            _ => {
                let shape = shape.clone().unwrap_or_else(|| Shape::of(body));
                let mesh = meshes.wear(&mut world.resource_mut(), shape);
                let made = material.clone().unwrap_or_else(|| build_material(&body.material, textures));
                let material = world.resource_mut::<Assets<Finish>>().add(made);
                (None, Dress { mesh, material, bodies: None })
            }
        };
        if !new {
            let was = dress.mesh.handle.id();
            if let Some(shape) = shape {
                meshes.reshape(&mut world.resource_mut(), &mut dress.mesh, shape, self.shown);
            }
            if let Some(material) = material {
                let _ = world.resource_mut::<Assets<Finish>>().insert(dress.material.id(), material);
            }
            if let Some(entity) = stood
                && dress.mesh.handle.id() != was
            {
                match &dress.bodies {
                    Some(bodies) => bodies.wear(world, &dress.mesh.handle),
                    None => {
                        world.entity_mut(entity).insert(Mesh3d(dress.mesh.handle.clone()));
                    }
                }
            }
        }

        // A body drawn at many places has none of its own, so one that comes
        // to be or ceases to be is another entity.
        let reach = Reach::of(dress.mesh.radius, body.instances.as_ref());
        let entity = match stood.filter(|_| dress.bodies.is_some() == body.instances.is_some()) {
            Some(entity) => {
                let mut entity = world.entity_mut(entity);
                if changed.contains(Changed::PLACED) {
                    counts.placed += 1;
                    entity.insert(transform);
                }
                if entity.get::<Reach>() != Some(&reach) {
                    entity.insert(reach);
                }
                entity.id()
            }
            None => {
                if let Some(entity) = stood {
                    world.despawn(entity);
                }
                dress.bodies = body.instances.is_some().then(Bodies::default);
                if body.instances.is_some() {
                    world.spawn((transform, Visibility::default(), reach)).id()
                } else {
                    let worn = (Mesh3d(dress.mesh.handle.clone()), MeshMaterial3d(dress.material.clone()));
                    world.spawn((worn, transform, reach)).id()
                }
            }
        };
        let respawned = stood != Some(entity);
        match (&mut dress.bodies, &body.instances) {
            (Some(bodies), Some(instances)) => {
                let within = Within {
                    object: entity,
                    mesh: &dress.mesh.handle,
                    material: &dress.material,
                    made_of: &body.material,
                    textures,
                };
                if painted {
                    bodies.repaint(world, &within);
                }
                if respawned || changed.contains(Changed::INSTANCES) {
                    bodies.place(world, instances, &within);
                }
            }
            _ if painted || respawned => shade_from_behind(world, entity, &body.material),
            _ => {}
        }
        let _ = standing.insert(id, Stands { entity, dress: Some(dress) });
    }

    /// Lets go of things that no longer stand.
    fn fell(&mut self, gone: Vec<Stands>) {
        let world = self.apps.main.world_mut();
        for fallen in gone {
            // One that was in a group went with it.
            if let Ok(entity) = world.get_entity_mut(fallen.entity) {
                entity.despawn();
            }
            if let Some(dress) = fallen.dress {
                self.meshes.undress(&dress.mesh);
            }
        }
    }

    /// Tells the renderer the bodies that show what is behind them, and how
    /// many times the frame is to be copied for those it is seen through.
    fn take_turns(&mut self, kept: &KeptScene, sheer: &[NodeId]) {
        let world = self.apps.main.world_mut();
        let drawn = sheer.iter().flat_map(|id| self.standing[*id].drawn()).copied();
        world.insert_resource(Turns(drawn.collect()));
        let glasses = sheer.iter().filter(|id| kept.node(**id).body().is_some_and(|body| body.material.seen_through()));
        let steps = glasses.map(|id| self.standing[*id].drawn().len()).sum::<usize>().min(LAYERS);
        let mut camera = world.entity_mut(self.camera);
        if steps == camera.get::<ScreenSpaceTransmission>().map_or(0, |through| through.steps) {
            return;
        }
        if steps == 0 {
            camera.remove::<ScreenSpaceTransmission>();
        } else {
            camera.insert(ScreenSpaceTransmission { steps, quality: ScreenSpaceTransmissionQuality::High });
        }
    }
}
