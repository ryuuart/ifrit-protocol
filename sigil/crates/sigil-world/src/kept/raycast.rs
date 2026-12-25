//! Which bodies of a scene a ray meets.
//!
//! The renderer's own picking goes over what a world last rendered, by meshes
//! that world keeps a copy of, where these are the device's alone. So a ray is
//! brought here into the space of each body and tried on the triangles that
//! are drawn of it, in numbers of twice the length, by which it misses nothing
//! between two of them.

use bevy::math::{DAffine3, DVec3};
use bevy::transform::components::GlobalTransform;

use super::measuring::flat;
use super::{Body, KeptScene, Kind, NodeId};
use crate::camera::View;
use crate::error::{Error, Result};
use crate::{Ray, mesh};

/// How far past a side of a triangle a ray still meets it, as a share of the
/// triangle: one that goes along where two meet is to meet either.
const SEAM: f64 = 1.0e-9;

/// Where a ray meets a body.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Intersection {
    /// How far along the ray it is, in units of the scene.
    pub distance: f32,
    /// Where it is in the scene.
    pub point: [f32; 3],
    /// Which way the surface that is seen faces there, one unit long, as it is
    /// shaded: over a round body it changes from point to point.
    pub normal: [f32; 3],
    pub body: NodeId,
    /// Which of its places the body is met at, counted from 0, where it has
    /// instances.
    pub instance: Option<usize>,
}

/// A ray, and how far along it what is met may be.
struct Cast {
    origin: DVec3,
    direction: DVec3,
    nearest: f64,
    furthest: f64,
}

/// Where a ray meets the triangles of a body.
struct Meeting {
    distance: f64,
    normal: DVec3,
}

impl KeptScene {
    /// The bodies a ray meets, the nearest first, each once where it is met
    /// first, and one with instances once for each of its places that is met.
    ///
    /// What is met is what would be seen from where the ray starts: a surface
    /// is met on its front, and on its back where its material is
    /// `double_sided`. One that a scale of 0 flattens is not met.
    pub fn raycast(&self, ray: &Ray) -> Result<Vec<Intersection>> {
        let (origin, direction) = (DVec3::from(ray.origin.map(f64::from)), DVec3::from(ray.direction.map(f64::from)));
        let Some(direction) = direction.try_normalize().filter(|_| origin.is_finite()) else {
            return Err(Error::Value("a ray starts at three finite numbers and goes some way, not all 0".to_owned()));
        };
        Ok(self.met(&Cast { origin, direction, nearest: 0.0, furthest: f64::INFINITY }))
    }

    /// The bodies that are at a point of a frame of a size, seen or behind
    /// another, as [`raycast`](Self::raycast) answers those on the ray
    /// through it. What the camera shows nothing of, nearer than its `near` or
    /// past the `far` of one with no perspective, is passed over.
    pub fn raycast_from(&self, at: [f32; 2], size: [f32; 2]) -> Result<Vec<Intersection>> {
        let (Ray { origin, direction }, [nearest, furthest]) = View::new(&self.seen_from()?, size)?.ray(at);
        Ok(self.met(&Cast {
            origin: DVec3::from(origin.map(f64::from)),
            direction: DVec3::from(direction.map(f64::from)).normalize(),
            nearest: nearest.into(),
            furthest: furthest.into(),
        }))
    }

    fn met(&self, cast: &Cast) -> Vec<Intersection> {
        let mut found = Vec::new();
        self.meet(&self.held, GlobalTransform::IDENTITY, cast, &mut found);
        // Those as far off as each other stay in the scene's order.
        found.sort_by(|one, other| one.distance.total_cmp(&other.distance));
        found
    }

    fn meet(&self, held: &[NodeId], space: GlobalTransform, cast: &Cast, found: &mut Vec<Intersection>) {
        for &id in held {
            let node = &self.nodes[id];
            let stands = || space * node.placing.transform();
            match &node.kind {
                Kind::Group(held) => self.meet(held, stands(), cast, found),
                Kind::Body(body) => self.meet_body(id, body, stands(), cast, found),
                Kind::Light(_) | Kind::Camera(_) => {}
            }
        }
    }

    fn meet_body(&self, id: NodeId, body: &Body, stands: GlobalTransform, cast: &Cast, found: &mut Vec<Intersection>) {
        let both = self.materials[body.material].material.double_sided;
        let reach = f64::from(mesh::radius(&body.mesh));
        let mut built = None;
        let mut meet = |instance: Option<usize>, stands: GlobalTransform| {
            if flat(stands.affine().matrix3.into()) {
                return;
            }
            let stands = stands.affine().as_daffine3();
            let within = Within::new(cast, &stands);
            if !within.passes(reach) {
                return;
            }
            let triangles = built.get_or_insert_with(|| mesh::triangles(&body.mesh));
            if let Some(Meeting { distance, normal }) = within.first(cast, triangles, both) {
                found.push(Intersection {
                    distance: distance as f32,
                    point: (cast.origin + cast.direction * distance).as_vec3().to_array(),
                    normal: normal.as_vec3().to_array(),
                    body: id,
                    instance,
                });
            }
        };
        match &body.instances {
            None => meet(None, stands),
            Some(instances) => {
                for (index, place) in instances.places().iter().enumerate() {
                    meet(Some(index), stands * place.transform());
                }
            }
        }
    }
}

/// A ray in the space of a body. Its way is as long there as one unit of the
/// scene is, so that how far along it something is, is the same in both.
struct Within {
    origin: DVec3,
    direction: DVec3,
    from_scene: DAffine3,
    /// Whether the body is mirrored, which has its front be its back.
    mirrored: bool,
}

impl Within {
    fn new(cast: &Cast, stands: &DAffine3) -> Self {
        let from_scene = stands.inverse();
        Self {
            origin: from_scene.transform_point3(cast.origin),
            direction: from_scene.transform_vector3(cast.direction),
            from_scene,
            mirrored: stands.matrix3.determinant() < 0.0,
        }
    }

    /// Whether the line of the ray comes as near to the body's origin as the
    /// body reaches, without which it meets none of it.
    fn passes(&self, reach: f64) -> bool {
        self.origin.cross(self.direction).length() <= reach * (1.0 + 1.0e-6) * self.direction.length()
    }

    /// Where it first meets a triangle, on the front or, with `both`, on
    /// either side.
    fn first(&self, cast: &Cast, triangles: &mesh::Triangles<'_>, both: bool) -> Option<Meeting> {
        let point = |index: u32| DVec3::from(triangles.positions[index as usize].map(f64::from));
        let mut distance = cast.furthest;
        let mut nearest = None;
        for triangle in triangles.indices.as_chunks::<3>().0 {
            let [corner, second, third] = triangle.map(point);
            let (along, up) = (second - corner, third - corner);
            // Möller and Trumbore's test, whose divisor is above 0 where the ray comes to the side that is wound
            // anticlockwise.
            let turned = self.direction.cross(up);
            let toward = along.dot(turned);
            if toward == 0.0 || (!both && (toward < 0.0) != self.mirrored) {
                continue;
            }
            let from = self.origin - corner;
            let second_share = from.dot(turned) / toward;
            let across = from.cross(along);
            let third_share = self.direction.dot(across) / toward;
            if second_share < -SEAM || third_share < -SEAM || second_share + third_share > 1.0 + SEAM {
                continue;
            }
            let at = up.dot(across) / toward;
            if (cast.nearest..=distance).contains(&at) && (at < distance || nearest.is_none()) {
                distance = at;
                nearest = Some((triangle, [1.0 - second_share - third_share, second_share, third_share], along.cross(up)));
            }
        }
        let (triangle, shares, facing) = nearest?;
        let normal = |index: u32| DVec3::from(triangles.normals[index as usize].map(f64::from));
        let shaded: DVec3 = triangle.iter().zip(shares).map(|(index, share)| normal(*index) * share).sum();
        // The way a surface faces is carried by the way back turned about, or one that leans would lean the wrong way.
        let carried = |way: DVec3| (self.from_scene.matrix3.transpose() * way).try_normalize();
        let normal = carried(shaded).or_else(|| carried(facing))?;
        // From behind, it is the back that is seen.
        Some(Meeting { distance, normal: if facing.dot(self.direction) > 0.0 { -normal } else { normal } })
    }
}
