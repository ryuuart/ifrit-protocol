//! A scene described whole brought into one that is kept: what it says of
//! each object is compared with what stands there, and only what differs is
//! written.

use std::collections::{HashMap, HashSet};

use crate::error::{Error, Result};
use crate::kept::{Body, KeptScene, NodeId, Property, Thing};
use crate::placing::{Placing, Rotation};
use crate::refusals::{check_material, check_mesh};
use crate::scene::{Object, Scene};

/// The scene a world was last handed whole.
#[derive(Default)]
pub(super) struct Described {
    pub(super) kept: KeptScene,
    pub(super) keys: Keys,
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

        let mut keys = HashMap::with_capacity(scene.objects.len());
        let mut nodes = Vec::with_capacity(scene.objects.len());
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

    fn body(&self, node: NodeId) -> &Body {
        self.kept.node(node).body().expect("a key names a body")
    }

    /// Refuses objects that cannot be shown, by their keys.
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
