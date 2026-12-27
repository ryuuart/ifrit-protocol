//! What stands in a kept scene made into the renderer's entities, meshes and
//! materials, with only what changed of it written.

use bevy::core_pipeline::prepass::DepthPrepass;
use bevy::pbr::{ScreenSpaceTransmission, ScreenSpaceTransmissionQuality};
use bevy::prelude::*;
use sigil_core::{Error, Result};
use slotmap::SecondaryMap;

use super::World;
use super::bodies::{Bodies, Within};
use super::finish::Finish;
use super::lights::{aimed, light_up, of_kind};
use super::materials::{Shaded, build_material, shade};
use super::meshes::{Shape, Worn};
use super::shadows::{Reach, keep_maps};
use super::turns::Turns;
use crate::refusals::{check_shadowed, check_suns};
use crate::kept::{Changed, KeptScene, Kind, MaterialId, NodeId};
use crate::scene::{Light, Material, Setting};
use crate::Body;

/// How many times at most the frame is copied for what is seen through a
/// surface. Bodies seen through are drawn from the farthest to the nearest,
/// and those drawn from one copy are not seen through each other.
const LAYERS: usize = 4;

/// What the things of the scene a world shows are to the renderer, by the
/// names the scene has for them. One is made when its thing is first shown
/// and let go with it.
pub(super) type Standing = SecondaryMap<NodeId, Stands>;

/// What the materials of the scene a world shows are to the renderer. They are
/// written when one becomes another, and let go with the material, or when it
/// becomes another that no body wears.
pub(super) type Painted = SecondaryMap<MaterialId, Coats>;

/// A material as two assets of the renderer's however many bodies wear it, each
/// made when a body first does: one for bodies in its own colour, and one for
/// those that have a colour of their own at each place.
#[derive(Default)]
pub(super) struct Coats {
    plain: Option<Handle<Finish>>,
    colored: Option<Handle<Finish>>,
}

pub(super) struct Stands {
    entity: Entity,
    /// What a body is drawn in. A group is only where things stand, and a
    /// light is all in its entity.
    dress: Option<Dress>,
}

struct Dress {
    mesh: Worn,
    /// The asset of its material, which others may wear too.
    material: Handle<Finish>,
    /// The bodies it is drawn as, where it is drawn at many places.
    bodies: Option<Bodies>,
}

/// Where a thing is in what holds it, and whether it is there to see with that.
type Placed = (Transform, Visibility);

/// What the renderer passes down to all that is held in what has it: a thing is
/// there to see where what holds it is, or nothing of it is.
fn seen(visible: bool) -> Visibility {
    if visible { Visibility::Inherited } else { Visibility::Hidden }
}

/// Writes what changed of how a thing that stood already does, and counts
/// those that are elsewhere.
fn put(entity: &mut EntityWorldMut<'_>, (transform, visibility): Placed, changed: Changed, placed: &mut u64) {
    if changed.contains(Changed::PLACED) {
        *placed += 1;
        entity.insert(transform);
    }
    if changed.contains(Changed::VISIBLE) {
        entity.insert(visibility);
    }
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
        // The renderer takes up a hidden light no more than one that is not there.
        let shining = || kept.lights().filter(|(id, _)| kept.shown(*id)).map(|(_, light)| light);
        check_suns(shining().filter(|light| light.is_sun()).count())?;
        check_shadowed(shining(), self.device.limits().max_texture_array_layers)?;
        let camera = kept.seen_from()?;
        self.see(kept.setting());
        // A sun that casts no shadows asks nothing of how deep the scene is.
        let deep = |(id, light): (NodeId, &Light)| !matches!(light, Light::Directional { shadows: None, .. }) && kept.shown(id);
        // It is the whole scene that a sun lights, and every other only what is in its reach.
        let reaching = |(id, light): (NodeId, &Light)| !light.is_sun() && kept.shown(id);
        self.look(camera, kept.lights().any(deep), kept.lights().any(reaching));
        // A hidden light counts, so that no pipeline is built when it is shown.
        self.soften(kept.lights().any(|(_, light)| light.is_soft()));
        // And no map is made then.
        keep_maps(self.apps.main.world_mut(), kept.lights().map(|(_, light)| light));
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

        self.paint(kept, &taken.materials, taken.whole, taken.fewer_materials);

        let mut carried = false;
        for (id, changed) in &taken.nodes {
            let node = kept.node(*id);
            match &node.kind {
                Kind::Body(body) => {
                    let material = kept.material(body.material);
                    let (casts, receives) = kept.shaded(*id);
                    let shaded = Shaded { casts, receives, from_behind: material.lit_from_behind() };
                    self.stand_body(*id, body, (material, shaded), (node.placing.transform(), seen(node.visible)), *changed);
                }
                Kind::Group(_) => {
                    carried |= changed.intersects(Changed::PLACED | Changed::HELD | Changed::VISIBLE);
                    self.stand_group(*id, (node.placing.transform(), seen(node.visible)), *changed);
                }
                Kind::Light(light) => {
                    let stands = (aimed(light, &kept.space(node.parent)), seen(kept.shown(*id)));
                    self.stand_light(*id, light, stands, *changed);
                }
                // The world has one camera and looks through the scene's by turns.
                Kind::Camera(_) => {}
            }
        }
        // A light in a group is where the group takes it. It is no child of the
        // group's to the renderer, which would have it scaled as the group is,
        // and so it is not hidden with the group by the renderer either.
        if carried {
            for (id, light) in kept.lights() {
                if let Some(parent) = kept.node(id).parent {
                    let stands = (aimed(light, &kept.space(Some(parent))), seen(kept.shown(id)));
                    self.stand_light(id, light, stands, Changed::PLACED);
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
        self.meshes.forget();
        if let Some(sheer) = taken.sheer {
            self.take_turns(kept, &sheer);
        }
        let Setting { background, environment, .. } = kept.setting();
        let panorama = environment.as_ref().is_some_and(|environment| environment.shown);
        self.tell_what_stands_before_glass(background.a == 1.0 || panorama);
        Ok(())
    }

    /// Refuses a scene that wears a texture given no pixels.
    fn check_worn(&mut self, kept: &KeptScene, named: &dyn Fn(NodeId) -> String) -> Result<()> {
        let missing = |material: &Material| {
            material.textures().find(|name| !self.textures.contains_key(*name)).map(str::to_owned)
        };
        // What a thing wears that did not change was there when it was shown,
        // and is unless some texture was forgotten since.
        let all = self.forgot || !kept.shown_by(self.number, self.shows);
        if (all || kept.unseen_materials().any(|material| missing(material).is_some()))
            && let Some((id, name)) = kept.bodies().find_map(|(id, body)| Some((id, missing(kept.material(body.material))?)))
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

    /// Writes the materials that became others, once each for all the bodies
    /// that wear them.
    fn paint(&mut self, kept: &KeptScene, others: &[(MaterialId, bool)], whole: bool, fewer: bool) {
        if whole {
            self.painted.clear();
        } else if fewer {
            self.painted.retain(|id, _| kept.has_material(id));
        }
        for (id, worn) in others {
            if !worn {
                let _ = self.painted.remove(*id);
            } else if let Some(Coats { plain, colored }) = self.painted.get(*id) {
                for (coat, colored) in [(plain, false), (colored, true)] {
                    let Some(handle) = coat else { continue };
                    self.counts.painted += 1;
                    let made = build_material(kept.material(*id), &self.textures, colored);
                    let _ = self.apps.main.world_mut().resource_mut::<Assets<Finish>>().insert(handle.id(), made);
                }
            }
        }
    }

    fn stand_group(&mut self, id: NodeId, stands: Placed, changed: Changed) {
        let world = self.apps.main.world_mut();
        if changed.contains(Changed::NEW) {
            let entity = world.spawn(stands).id();
            let _ = self.standing.insert(id, Stands { entity, dress: None });
        } else {
            put(&mut world.entity_mut(self.standing[id].entity), stands, changed, &mut self.counts.placed);
        }
    }

    fn stand_light(&mut self, id: NodeId, light: &Light, stands: Placed, changed: Changed) {
        let (transform, visibility) = stands;
        let world = self.apps.main.world_mut();
        let written = changed.intersects(Changed::NEW | Changed::LIGHT);
        self.counts.lights += u64::from(written);
        let finer = self.fine.is_some();
        let stood = self.standing.get(id).map(|stands| stands.entity);
        if let Some(mut entity) = stood.and_then(|entity| world.get_entity_mut(entity).ok()) {
            // The renderer keeps what a light needs by its entity, so a light
            // keeps it for as long as it is of its kind.
            if of_kind(&entity, light) {
                if entity.get::<Transform>() != Some(&transform) {
                    self.counts.placed += 1;
                    entity.insert(transform);
                }
                if entity.get::<Visibility>() != Some(&visibility) {
                    entity.insert(visibility);
                }
                if written {
                    light_up(&mut entity, light, finer);
                }
                return;
            }
            entity.despawn();
        }
        let mut entity = world.spawn(stands);
        light_up(&mut entity, light, finer);
        let entity = entity.id();
        let _ = self.standing.insert(id, Stands { entity, dress: None });
    }

    fn stand_body(&mut self, id: NodeId, body: &Body, (of, shaded): (&Material, Shaded), stands: Placed, changed: Changed) {
        let Self { apps, standing, painted, meshes, textures, counts, .. } = self;
        let world = apps.main.world_mut();
        let colored = body.instances.as_ref().is_some_and(|instances| instances.colors().is_some());
        if !painted.contains_key(body.material) {
            let _ = painted.insert(body.material, Coats::default());
        }
        let coats = &mut painted[body.material];
        let coat = if colored { &mut coats.colored } else { &mut coats.plain };
        let material = coat.get_or_insert_with(|| {
            counts.painted += 1;
            world.resource_mut::<Assets<Finish>>().add(build_material(of, textures, colored))
        });
        let material = material.clone();
        let mut repainted = changed.intersects(Changed::NEW | Changed::MATERIAL | Changed::SHADED);

        let (stood, mut dress) = match standing.remove(id) {
            Some(Stands { entity, dress: Some(dress) }) => (Some(entity), dress),
            _ => {
                let mesh = meshes.wear(&mut world.resource_mut(), Shape::of(&body.mesh, of));
                (None, Dress { mesh, material: material.clone(), bodies: None })
            }
        };
        // The material says whether the mesh is to tell which way its texture runs.
        if let Some(entity) = stood
            && changed.intersects(Changed::MESH | Changed::MATERIAL)
        {
            let was = dress.mesh.handle.id();
            meshes.reshape(&mut world.resource_mut(), &mut dress.mesh, Shape::of(&body.mesh, of), self.shown);
            if dress.mesh.handle.id() != was {
                match &dress.bodies {
                    Some(bodies) => bodies.wear(world, &dress.mesh.handle),
                    None => {
                        world.entity_mut(entity).insert(Mesh3d(dress.mesh.handle.clone()));
                    }
                }
            }
        }
        if dress.material != material {
            if let Some(entity) = stood.filter(|_| dress.bodies.is_none()) {
                world.entity_mut(entity).insert(MeshMaterial3d(material.clone()));
            }
            dress.material = material;
            repainted = true;
        }

        // A body drawn at many places has none of its own, so one that comes
        // to be or ceases to be is another entity.
        let reach = Reach::of(dress.mesh.radius, body.instances.as_ref());
        let entity = match stood.filter(|_| dress.bodies.is_some() == body.instances.is_some()) {
            Some(entity) => {
                let mut entity = world.entity_mut(entity);
                put(&mut entity, stands, changed, &mut counts.placed);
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
                    world.spawn((stands, reach)).id()
                } else {
                    let worn = (Mesh3d(dress.mesh.handle.clone()), MeshMaterial3d(dress.material.clone()));
                    world.spawn((worn, stands, reach)).id()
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
                    shaded,
                };
                if repainted {
                    bodies.repaint(world, &within);
                }
                if respawned || changed.contains(Changed::INSTANCES) {
                    bodies.place(world, instances, &within);
                }
            }
            _ if repainted || respawned => shade(world, entity, shaded),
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
        }
    }

    /// Tells the renderer the bodies that show what is behind them, and how
    /// many times the frame is to be copied for those it is seen through.
    fn take_turns(&mut self, kept: &KeptScene, sheer: &[NodeId]) {
        let world = self.apps.main.world_mut();
        let drawn = sheer.iter().flat_map(|id| self.standing[*id].drawn()).copied();
        world.insert_resource(Turns(drawn.collect()));
        let glasses = sheer.iter().filter(|id| {
            kept.node(**id).body().is_some_and(|body| kept.material(body.material).seen_through()) && kept.shown(**id)
        });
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

    /// Has the renderer draw how deep the scene is ahead of it where something
    /// is seen through, which tells the shader what stands before that. Every
    /// opaque body is then drawn twice.
    ///
    /// Not over a background that is see-through, unless a panorama that is shown
    /// has the frame `covered` all the same: there the shader could not tell a
    /// place it is to pass over from one with nothing in it.
    fn tell_what_stands_before_glass(&mut self, covered: bool) {
        let mut camera = self.apps.main.world_mut().entity_mut(self.camera);
        let told = covered && camera.contains::<ScreenSpaceTransmission>();
        if told == camera.contains::<DepthPrepass>() {
            return;
        }
        if told {
            camera.insert(DepthPrepass);
        } else {
            camera.remove::<DepthPrepass>();
        }
    }
}

#[cfg(test)]
mod tests {
    use bevy::app::AppLabel;
    use bevy::core_pipeline::prepass::DepthPrepass;
    use bevy::light::{NotShadowCaster, NotShadowReceiver};
    use bevy::render::RenderApp;
    use bevy::render::render_resource::PipelineCache;
    use sigil_core::Color;

    use crate::world::{Counts, World, on_a_device};
    use crate::{Body, Camera, Instances, KeptScene, Light, Material, Mesh, Place, Property, Setting, Shadows, Thing, Transmission};

    /// What was made since a world started, and how many pipelines it has.
    fn made(world: &World) -> (Counts, usize) {
        let cache = world.apps.sub_apps.get(&RenderApp.intern()).expect("the renderer runs");
        (Counts { measured: 0, ..world.counts() }, cache.world().resource::<PipelineCache>().pipelines().count())
    }

    #[test]
    fn how_deep_a_scene_is_is_drawn_ahead_of_it_only_for_glass_before_a_background_that_covers() {
        let Some(mut world) = on_a_device() else { return };
        let mut scene = KeptScene::new();
        let glass = Material { transmission: Some(Transmission::default()), ..Material::default() };
        let materials = scene.add_materials(vec![Material::default(), glass]).unwrap();
        let body = |material| Thing::Body(Body { mesh: Mesh::Sphere { radius: 0.5 }, material, instances: None });
        let nodes = scene.mount(None, materials.into_iter().map(body).collect()).unwrap();
        for (seen, background, ahead) in [
            (false, Color::BLACK, false),
            (true, Color::BLACK, true),
            (true, Color::TRANSPARENT, false),
            (true, Color::BLACK, true),
            (false, Color::BLACK, false),
        ] {
            let _ = scene.set(vec![(nodes[1], Property::Visible(seen))]).unwrap();
            scene.set_setting(Setting { background, ..Setting::default() }).unwrap();
            let _ = world.render_kept(&mut scene).unwrap();
            let camera = world.apps.main.world().entity(world.camera);
            assert_eq!(camera.contains::<DepthPrepass>(), ahead, "{seen} {background:?}");
        }
    }

    #[test]
    fn what_is_hidden_and_shown_again_has_nothing_made_for_it() {
        let Some(mut world) = on_a_device() else { return };
        let mut scene = KeptScene::new();
        let glass = Material { transmission: Some(Transmission::default()), ..Material::default() };
        let materials = scene.add_materials(vec![Material::default(), glass]).unwrap();
        let place = Place { translation: [0.0; 3], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
        let many = Instances::new(vec![place; 2], Some(vec![Color::WHITE; 2])).unwrap();
        let body = |material: usize, instances: Option<Instances>| {
            Thing::Body(Body { mesh: Mesh::Sphere { radius: 0.5 }, material: materials[material], instances })
        };
        let (color, shadows) = (Color::WHITE, Some(Shadows::default()));
        let point = Light::Point { position: [1.0, 3.0, 2.0], color, intensity: 90_000.0, range: None, radius: 0.3, shadows };
        let sun = Light::Directional { direction: [-1.0, -2.0, -1.0], color, illuminance: 2_000.0, angular_size: 0.0, shadows };
        let things = vec![
            Thing::Camera(Camera::default()),
            body(0, None),
            body(0, Some(many)),
            body(1, None),
            Thing::Light(point),
            Thing::Group(vec![body(0, None), Thing::Light(sun)]),
        ];
        let nodes = scene.mount(None, things).unwrap();
        let first = world.render_kept(&mut scene).unwrap();
        let mut set = |world: &mut World, visible: bool| {
            let writes = nodes[1..6].iter().map(|node| (*node, Property::Visible(visible))).collect();
            assert_eq!(scene.set(writes).unwrap(), []);
            world.render_kept(&mut scene).unwrap()
        };
        assert!(set(&mut world, false) != first);
        let hidden = made(&world);
        assert!(set(&mut world, true) == first);
        assert_eq!(made(&world), hidden);
        let _ = set(&mut world, false);
        assert_eq!(made(&world), hidden);
    }

    #[test]
    fn what_casts_no_shadow_and_takes_none_has_nothing_made_for_it() {
        let Some(mut world) = on_a_device() else { return };
        let mut scene = KeptScene::new();
        let glow = Material { transmission: Some(Transmission { factor: 0.0, diffuse: 0.5, ..Transmission::default() }), ..Material::default() };
        let materials = scene.add_materials(vec![Material::default(), glow]).unwrap();
        let place = |x: f32| Place { translation: [x, 0.0, 0.0], rotation: [0.0, 0.0, 0.0, 1.0], scale: [1.0; 3] };
        let many = || Instances::new(vec![place(-1.0), place(1.0)], None).unwrap();
        let body = |material: usize, instances: Option<Instances>| {
            Thing::Body(Body { mesh: Mesh::Sphere { radius: 0.5 }, material: materials[material], instances })
        };
        let sun = Light::Directional {
            direction: [-1.0, -2.0, -1.0],
            color: Color::WHITE,
            illuminance: 2_000.0,
            angular_size: 0.1,
            shadows: Some(Shadows::default()),
        };
        let things = vec![Thing::Camera(Camera::default()), Thing::Light(sun), Thing::Group(vec![body(0, None), body(1, Some(many()))]), body(0, None)];
        let nodes = scene.mount(None, things).unwrap();
        let _ = world.render_kept(&mut scene).unwrap();
        let first = made(&world);
        let whole = [(nodes[3], 1), (nodes[4], 2), (nodes[5], 1)];
        let marked = |world: &World| {
            let has = |entity: &bevy::prelude::Entity| {
                let entity = world.apps.main.world().entity(*entity);
                (entity.contains::<NotShadowCaster>(), entity.contains::<NotShadowReceiver>())
            };
            whole.map(|(node, count)| {
                let drawn = world.standing[node].drawn();
                assert_eq!(drawn.len(), count);
                assert!(drawn.iter().all(|entity| has(entity) == has(&drawn[0])));
                has(&drawn[0])
            })
        };
        let none = (false, false);
        for (node, property, says) in [
            (nodes[2], Property::CastShadow(Some(false)), [(true, false), (true, false), none]),
            (nodes[4], Property::CastShadow(Some(true)), [(true, false), none, none]),
            (nodes[5], Property::ReceiveShadow(Some(false)), [(true, false), none, (false, true)]),
            (nodes[2], Property::ReceiveShadow(Some(false)), [(true, true), (false, true), (false, true)]),
            (nodes[2], Property::CastShadow(None), [(false, true), (false, true), (false, true)]),
        ] {
            let _ = scene.set(vec![(node, property)]).unwrap();
            let _ = world.render_kept(&mut scene).unwrap();
            assert_eq!(marked(&world), says);
            assert_eq!(made(&world), first);
        }
        // A body that is drawn at one more place is told the same there.
        let more = Instances::new(vec![place(-1.0), place(0.0), place(1.0)], None).unwrap();
        let _ = scene.set(vec![(nodes[4], Property::Instances(Some(more)))]).unwrap();
        let _ = world.render_kept(&mut scene).unwrap();
        let drawn = world.standing[nodes[4]].drawn();
        assert_eq!(drawn.len(), 3);
        assert!(drawn.iter().all(|entity| world.apps.main.world().entity(*entity).contains::<NotShadowReceiver>()));
    }
}
