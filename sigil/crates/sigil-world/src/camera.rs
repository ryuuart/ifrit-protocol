//! Where a camera stands and what it takes in, as the renderer's own words.

use bevy::camera::{OrthographicProjection, PerspectiveProjection, Projection, ScalingMode};
use bevy::math::Vec3;
use bevy::transform::components::Transform;

use crate::scene::Camera;

impl Camera {
    /// Where it is and how it is turned.
    pub(crate) fn transform(&self) -> Transform {
        Transform::from_translation(Vec3::from(self.position)).looking_at(Vec3::from(self.target), Vec3::from(self.up))
    }

    /// How what is before it comes to a frame, whose size is still to be told
    /// to it.
    pub(crate) fn projection(&self) -> Projection {
        match self.orthographic {
            Some(height) => Projection::Orthographic(OrthographicProjection {
                near: self.near,
                far: self.far,
                scaling_mode: ScalingMode::FixedVertical { viewport_height: height },
                ..OrthographicProjection::default_3d()
            }),
            None => Projection::Perspective(PerspectiveProjection {
                fov: self.fov,
                near: self.near,
                far: self.far,
                ..PerspectiveProjection::default()
            }),
        }
    }
}
