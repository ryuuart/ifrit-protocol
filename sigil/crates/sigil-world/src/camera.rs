//! Where a camera stands and what it takes in, as the renderer's own words,
//! and what follows from them: which point of a frame shows a point of the
//! scene, and what lies behind a point of a frame.
//!
//! The renderer's camera has both, but answers by what it worked out as it last
//! rendered, so they are one frame late and need a world. Here they are worked
//! out with the renderer's own matrices from the camera as it is.

use bevy::camera::{OrthographicProjection, PerspectiveProjection, Projection, ScalingMode};
use bevy::math::{Affine3A, Mat4, Vec2, Vec3};
use bevy::transform::components::Transform;

use crate::error::{Error, Result};
use crate::scene::Camera;

/// How far before or behind a camera a point is at the least, for one beside it to be seen at a number.
const BESIDE: f32 = 1.0e-6;

/// Where a point of a scene comes to in a frame.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Projected {
    /// Counted from the frame's upper left corner, across and down. It is
    /// past the edges where the point is seen beside the frame, and says
    /// nothing of one that is not in front.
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
    stands: Affine3A,
    clip_from_view: Mat4,
    size: Vec2,
    near: f32,
    /// How far off what is furthest may be to be seen.
    far: f32,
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
        Ok(Self {
            stands: camera.transform().compute_affine(),
            clip_from_view: projection.get_clip_from_view(),
            size: Vec2::from(size),
            near: camera.near,
            far: if camera.orthographic.is_some() { camera.far } else { f32::INFINITY },
        })
    }

    pub(crate) fn project(&self, point: [f32; 3]) -> Projected {
        let before = self.stands.inverse().transform_point3(Vec3::from(point));
        let clip = self.clip_from_view * before.extend(1.0);
        let depth = if clip.w.abs() < BESIDE { BESIDE.copysign(clip.w) } else { clip.w };
        let across = Vec2::new(clip.x, -clip.y) / depth;
        Projected { at: ((across + 1.0) / 2.0 * self.size).to_array(), in_front: -before.z >= self.near }
    }

    /// The ray through a point of the frame, from the camera with a
    /// perspective, and with none from the plane the camera is on, or from
    /// what is nearest where that is behind it. With it, how far along it is
    /// what is nearest and what is furthest of all that is seen.
    pub(crate) fn ray(&self, at: [f32; 2]) -> (Ray, [f32; 2]) {
        let across = Vec2::from(at) / self.size * 2.0 - 1.0;
        // What is nearest is at a depth of 1 to the renderer.
        let nearest = self.clip_from_view.inverse().project_point3(Vec3::new(across.x, -across.y, 1.0));
        let (from, toward) = if self.far.is_finite() {
            (nearest.with_z((-self.near).max(0.0)), Vec3::NEG_Z)
        } else {
            (Vec3::ZERO, nearest)
        };
        let ray = Ray {
            origin: self.stands.transform_point3(from).to_array(),
            direction: self.stands.transform_vector3(toward).normalize().to_array(),
        };
        (ray, [from.distance(nearest), self.far + from.z])
    }
}
