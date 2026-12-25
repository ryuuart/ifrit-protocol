//! Where a camera stands and what it takes in, as the renderer's own words,
//! and what follows from them: which point of a frame shows a point of the
//! scene, and what lies behind a point of a frame.
//!
//! The renderer's camera answers both, by what it holds of a frame and by where
//! it is told that it stands. The one in its world holds those of the frame it
//! last drew, so one is made here of the camera as it is, and no world is asked.

use bevy::camera::{
    ComputedCameraValues, OrthographicProjection, PerspectiveProjection, Projection, RenderTargetInfo, ScalingMode,
};
use bevy::math::{UVec2, Vec2, Vec3};
use bevy::prelude::{GlobalTransform, Ray3d};
use bevy::transform::components::Transform;

use crate::error::{Error, Result};
use crate::scene::Camera;

/// Where a point of a scene comes to in a frame.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Projected {
    /// Counted from the frame's upper left corner, across and down. It is
    /// past the edges where the point is seen beside the frame, and where it
    /// is beside the camera, and says nothing else of one that is not in front.
    pub at: [f32; 2],
    /// Whether the point is before the camera, and no nearer than its `near`.
    pub in_front: bool,
}

/// All that lies one way from a point of a scene.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ray {
    pub origin: [f32; 3],
    /// Which way it goes, one unit long.
    pub direction: [f32; 3],
}

/// What a frame of a size shows through a camera.
pub(crate) struct View {
    /// The renderer's camera, with a frame of one by one.
    sees: bevy::camera::Camera,
    stands: GlobalTransform,
    size: Vec2,
    near: f32,
    /// How far off what is furthest may be to be seen, which a camera with a
    /// perspective says nothing of.
    far: Option<f32>,
}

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

impl View {
    /// What a frame `size` units wide and high shows through a camera that is
    /// where it says in the scene.
    pub(crate) fn new(camera: &Camera, size: [f32; 2]) -> Result<Self> {
        let [width, height] = size;
        if !(width > 0.0 && height > 0.0 && (width / height).is_finite() && height.is_finite()) {
            return Err(Error::Value(format!("a frame of {width} by {height} shows no scene: both are more than 0")));
        }
        let mut projection = camera.projection();
        projection.update(width, height);
        // A frame of one by one, so that a point of it is told in shares of
        // the frame, whose own size is no whole number.
        let frame = RenderTargetInfo { physical_size: UVec2::ONE, scale_factor: 1.0 };
        let computed = ComputedCameraValues {
            clip_from_view: projection.get_clip_from_view(),
            target_info: Some(frame),
            ..ComputedCameraValues::default()
        };
        Ok(Self {
            sees: bevy::camera::Camera { computed, ..bevy::camera::Camera::default() },
            stands: GlobalTransform::from(camera.transform()),
            size: Vec2::from(size),
            near: camera.near,
            far: camera.orthographic.map(|_| camera.far),
        })
    }

    pub(crate) fn project(&self, point: [f32; 3]) -> Projected {
        let point = Vec3::from(point);
        let before = self.stands.affine().inverse().transform_point3(point);
        // One just before or behind the camera is seen further off than there
        // are numbers for, and one beside it nowhere: the renderer has no answer
        // for one that is level with it or straight above, which is told as past
        // the frame too, on the side it is on.
        let beside = || Vec3::INFINITY.copysign(before);
        let seen = self.sees.world_to_ndc(&self.stands, point).unwrap_or_else(beside);
        let at = (Vec2::new(seen.x, -seen.y) + 1.0) / 2.0 * self.size;
        let at = at.clamp(Vec2::splat(f32::MIN), Vec2::splat(f32::MAX));
        Projected { at: at.to_array(), in_front: -before.z >= self.near }
    }

    /// The ray through a point of the frame, from the camera with a
    /// perspective, and with none from the plane the camera is on, or from
    /// what is nearest where that is behind it. With it, how far along it is
    /// what is nearest and what is furthest of all that is seen.
    pub(crate) fn ray(&self, at: [f32; 2]) -> Result<(Ray, [f32; 2])> {
        let Ok(Ray3d { origin: nearest, direction }) = self.sees.viewport_to_world(&self.stands, Vec2::from(at) / self.size)
        else {
            let [across, down] = at;
            return Err(Error::Value(format!("no ray goes through {across}, {down} of a frame: both are numbers")));
        };
        let (origin, seen) = match self.far {
            // The renderer's ray begins at what is nearest, which it finds the
            // less exactly the further off what is furthest is. It is right
            // across the frame, and how far along it is to begin is known.
            Some(far) => {
                let begins = self.near.min(0.0);
                let along = direction.dot(nearest - self.stands.translation());
                (nearest + direction * (begins - along), [self.near - begins, far - begins])
            }
            None => {
                let ahead = direction.dot(*self.stands.forward());
                (self.stands.translation(), [self.near / ahead, f32::INFINITY])
            }
        };
        Ok((Ray { origin: origin.to_array(), direction: direction.to_array() }, seen))
    }
}
