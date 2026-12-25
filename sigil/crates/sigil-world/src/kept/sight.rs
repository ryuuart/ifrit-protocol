//! What a scene is seen through and lit by, and where that is in the scene.

use std::collections::HashMap;

use bevy::math::Vec3;
use bevy::transform::components::GlobalTransform;

use super::{KeptScene, Kind, NodeId, Property};
use crate::camera::{Projected, Ray, View};
use crate::error::{Error, Result};
use crate::scene::{Camera, Light};

impl KeptScene {
    /// Names the camera the scene is seen through, or none. A scene with one
    /// camera is seen through that one and needs none named. The name goes
    /// with the camera, once that is let go.
    pub fn look_through(&mut self, camera: Option<NodeId>) -> Result<()> {
        if let Some(node) = camera {
            let kind = &self.known(node)?.kind;
            if !matches!(kind, Kind::Camera(_)) {
                return Err(Error::NoCamera { node, is: kind.is() });
            }
        }
        if self.through != camera {
            self.through = camera;
            self.revision += 1;
        }
        Ok(())
    }

    /// The camera the scene is seen through: the one that is named, or the
    /// only one there is. A scene with no camera is seen as
    /// [`Camera::default`] sees it, and one with several and none named is
    /// refused.
    pub fn camera(&self) -> Result<Option<NodeId>> {
        match (self.through, self.cameras.len()) {
            (Some(camera), _) => Ok(Some(camera)),
            (None, 0 | 1) => Ok(self.cameras.first().copied()),
            (None, count) => Err(Error::Cameras(count)),
        }
    }

    /// What the scene is seen through, where it is in the scene itself.
    pub(crate) fn seen_from(&self) -> Result<Camera> {
        let Some(id) = self.camera()? else { return Ok(Camera::default()) };
        let node = &self.nodes[id];
        let Kind::Camera(camera) = &node.kind else { unreachable!("a scene is seen through a camera") };
        let space = self.space(node.parent);
        let point = |point: [f32; 3]| space.transform_point(Vec3::from(point)).to_array();
        Ok(Camera {
            position: point(camera.position),
            target: point(camera.target),
            up: space.affine().transform_vector3(Vec3::from(camera.up)).to_array(),
            ..camera.clone()
        })
    }

    /// Where a frame of a size shows a point of the scene, through the camera
    /// it is seen through as that is now. The size is in whatever units the
    /// answer is to be in.
    pub fn project(&self, point: [f32; 3], size: [f32; 2]) -> Result<Projected> {
        Ok(View::new(&self.seen_from()?, size)?.project(point))
    }

    /// The ray through a point of a frame of a size: all that may be seen
    /// there. With a perspective it starts at the camera, and with none on the
    /// plane the camera is on.
    pub fn ray(&self, at: [f32; 2], size: [f32; 2]) -> Result<Ray> {
        Ok(View::new(&self.seen_from()?, size)?.ray(at)?.0)
    }

    /// Every light, whether it changed or not.
    pub(crate) fn lights(&self) -> impl Iterator<Item = (NodeId, &Light)> {
        self.lights.iter().map(|id| match &self.nodes[*id].kind {
            Kind::Light(light) => (*id, light),
            _ => unreachable!("among the lights are lights alone"),
        })
    }

    /// The space of what holds a thing, or the thing's own where it is given
    /// itself, in the scene's.
    ///
    /// The renderer works out where a body is by the same steps, and its
    /// `TransformHelper` tells that at any time, but of the entities of a world,
    /// and a kept scene has things and no world. A light and a camera take
    /// neither the scale nor the lean of a group, which the renderer would hand
    /// on, so where they are is told by this.
    pub(crate) fn space(&self, parent: Option<NodeId>) -> GlobalTransform {
        let Some(parent) = parent else { return GlobalTransform::IDENTITY };
        let inwards = self.outwards(parent).map(|node| self.nodes[node].placing.transform());
        inwards.fold(GlobalTransform::IDENTITY, |inner, outer| GlobalTransform::from(outer) * inner)
    }

    /// How many suns stand in the scene.
    pub(super) fn suns(&self) -> usize {
        self.lights().filter(|(_, light)| light.is_sun()).count()
    }

    /// How many suns there will be once some writes are made.
    pub(super) fn suns_after(&self, writes: &[(NodeId, Property)]) -> usize {
        let lights = writes.iter().filter_map(|(id, property)| match property {
            Property::Light(light) => Some((*id, light)),
            _ => None,
        });
        let written: HashMap<NodeId, &Light> = lights.collect();
        if !written.values().any(|light| light.is_sun()) {
            return 0;
        }
        self.lights().filter(|(id, light)| written.get(id).unwrap_or(light).is_sun()).count()
    }
}
