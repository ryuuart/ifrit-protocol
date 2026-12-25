//! A scene described whole brought into one that is kept: what it says of
//! each object is compared with what stands there, and only what differs is
//! written.

use std::collections::{HashMap, HashSet};

use crate::error::{Error, Result};
use crate::kept::{Body, KeptScene, NodeId, Property, Thing};
use crate::placing::{Placing, Rotation};
use crate::refusals::{check_camera, check_light, check_material, check_mesh, check_setting, check_suns};
use crate::scene::{Object, Scene};

/// The scene a world was last handed whole.
#[derive(Default)]
pub(super) struct Described {
    pub(super) kept: KeptScene,
    pub(super) keys: Keys,
    /// The lights, in the order they are described in.
    lights: Vec<NodeId>,
    camera: Option<NodeId>,
}

/// The body each key names.
#[derive(Default)]
pub(super) struct Keys(HashMap<String, NodeId>);

impl Keys {
    /// How a body is named in what a render is refused with.
    pub(super) fn named(&self, node: NodeId) -> String {
        let key = self.0.iter().find(|(_, named)| **named == node).map(|(key, _)| named(key));
        key.unwrap_or_else(|| format!("node {node}"))
    }
}

impl Described {
    /// Makes the kept scene the one a description is of. One that cannot be
    /// shown is refused whole, before any of it is written.
    pub(super) fn describe(&mut self, scene: &Scene) -> Result<()> {
        self.check(scene)?;
        self.kept.set_setting(scene.setting())?;
        self.describe_sight(scene)?;

        let mut keys = HashMap::with_capacity(scene.objects.len());
        let mut nodes = Vec::with_capacity(1 + scene.lights.len() + scene.objects.len());
        nodes.extend(self.camera);
        nodes.extend(&self.lights);
        let (mut places, mut writes) = (Vec::new(), Vec::new());
        for object in &scene.objects {
            let (key, node) = match self.keys.0.remove_entry(&object.key) {
                Some((key, node)) => {
                    let body = self.body(node);
                    if body.mesh != object.mesh {
                        writes.push((node, Property::Mesh(object.mesh.clone())));
                    }
                    if body.material != object.material {
                        writes.push((node, Property::Material(object.material.clone())));
                    }
                    if body.instances != object.instances {
                        writes.push((node, Property::Instances(object.instances.clone())));
                    }
                    (key, node)
                }
                None => {
                    let body = Body {
                        mesh: object.mesh.clone(),
                        material: object.material.clone(),
                        instances: object.instances.clone(),
                    };
                    (object.key.clone(), self.kept.mount(None, vec![Thing::Body(Box::new(body))])?[0])
                }
            };
            places.push((node, placing(object)));
            nodes.push(node);
            let _ = keys.insert(key, node);
        }
        let gone: Vec<NodeId> = std::mem::replace(&mut self.keys.0, keys).into_values().collect();
        self.kept.release(&gone)?;
        let _ = self.kept.place(&places)?;
        let _ = self.kept.set(writes)?;
        self.kept.order(None, &nodes)
    }

    /// Has the camera and the lights be those described. A light goes by its
    /// place among the lights, so one that changes is the same light, changed.
    fn describe_sight(&mut self, scene: &Scene) -> Result<()> {
        let stay = scene.lights.len().min(self.lights.len());
        self.kept.release(&self.lights.split_off(stay))?;
        let (changed, come) = scene.lights.split_at(stay);
        let changed = self.lights.iter().zip(changed).map(|(node, light)| (*node, Property::Light(light.clone())));
        let mut writes: Vec<(NodeId, Property)> = changed.collect();
        let mut things: Vec<Thing> = come.iter().cloned().map(Thing::Light).collect();
        match self.camera {
            Some(node) => writes.push((node, Property::Camera(scene.camera.clone()))),
            None => things.push(Thing::Camera(scene.camera.clone())),
        }
        let _ = self.kept.set(writes)?;
        let mut named = self.kept.mount(None, things)?;
        if self.camera.is_none() {
            self.camera = named.pop();
        }
        self.lights.append(&mut named);
        Ok(())
    }

    fn body(&self, node: NodeId) -> &Body {
        self.kept.node(node).body().expect("a key names a body")
    }

    /// Refuses what cannot be shown: objects by their keys, and lights by their
    /// places among the lights, counted from 1.
    fn check(&self, scene: &Scene) -> Result<()> {
        let mut keys = HashSet::with_capacity(scene.objects.len());
        for object in &scene.objects {
            let key = object.key.as_str();
            if !keys.insert(key) {
                return Err(Error::Value(format!("two objects in the scene are keyed '{key}'")));
            }
            if let Some(what) = placing(object).wrong() {
                return Err(Error::Value(format!("the placing of {} takes {what}", named(key))));
            }
            // What the object is made of already was checked when it was.
            let body = self.keys.0.get(key).map(|node| self.body(*node));
            if body.is_none_or(|body| body.mesh != object.mesh) {
                check_mesh(&object.mesh, named(key))?;
            }
            if body.is_none_or(|body| body.material != object.material) {
                check_material(&object.material, named(key))?;
            }
        }
        check_setting(&scene.setting())?;
        check_camera(&scene.camera, "the scene's camera")?;
        check_suns(scene.lights.iter().filter(|light| light.is_sun()).count())?;
        for (place, light) in (1..).zip(&scene.lights) {
            check_light(light, format_args!("light {place} of the scene"))?;
        }
        Ok(())
    }
}

fn named(key: &str) -> String {
    format!("the object '{key}'")
}

fn placing(object: &Object) -> Placing {
    Placing {
        position: object.translation,
        rotation: Rotation::Quaternion(object.rotation),
        scale: object.scale,
    }
}
