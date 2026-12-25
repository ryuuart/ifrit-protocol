//! Which bodies of a scene a ray meets.
//!
//! Bevy has `ray_mesh_intersection` for this, in `bevy_picking`, a function of
//! a ray and of lists of points that asks for no world and no frame. It does
//! not serve. It tries a triangle in numbers of seven digits and allows
//! nothing past its sides, so a ray that goes where two triangles meet is now
//! and then met by neither, and one with sides of a few ten-thousandths meets
//! no ray at all (`determinant < f32::EPSILON`, which seen face on is the area
//! of two such triangles in the units of the body). It brings the ray
//! into the space of the body, which one that is flattened has none of, and
//! tells there which side is the front, which is the other one where the body
//! is mirrored. And it carries the way a surface faces as it carries a point,
//! so that the side of a stretched ball leans wrongly.
//!
//! Here a ray is brought into the space of a body too, or the triangles that
//! are drawn of a flattened one out into the scene, and tried on each of them
//! in numbers of twice the length and a hair past its sides, by which it
//! misses nothing between two.

use bevy::math::{DAffine3, DMat3, DVec3};
use bevy::transform::components::GlobalTransform;

use super::{Body, KeptScene, Kind, NodeId};
use crate::camera::View;
use crate::error::{Error, Result};
use crate::{Ray, mesh};

/// How far past a side of a triangle a ray still meets it, as a share of the
/// triangle: one that goes along where two meet is to meet either.
const SEAM: f64 = 1.0e-9;

/// How thin what is scaled may be, as a share of its longest side, before it
/// counts as a sheet, and one that is so two ways as a line. A place is said
/// in numbers of seven digits, so a group that turns what it flattens leaves
/// it about as thin as that and not of no depth.
const THIN: f64 = 1.0e-6;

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
    /// `double_sided`. One that a scale of 0 flattens to a sheet is seen, and
    /// is met as any other; one that is left a line or a point is neither, nor
    /// is one that is not visible, or is in a group that is not.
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
        let (Ray { origin, direction }, [nearest, furthest]) = View::new(&self.seen_from()?, size)?.ray(at)?;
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
            if !node.visible {
                continue;
            }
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
            let Some(within) = Within::new(cast, stands.affine().as_daffine3()).filter(|within| within.passes(reach)) else {
                return;
            };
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

/// A ray and the triangles of a body in one space: that of the body, or, where
/// it is so thin that a point of the scene is at no one place there, the
/// scene's. The way of the ray is as long in the body's as one unit of the
/// scene is, so that how far along it something is, is the same in both.
struct Within {
    origin: DVec3,
    direction: DVec3,
    /// How the triangles come to the scene, where that is what they are tried
    /// in.
    brought: Option<DAffine3>,
    /// How the way a surface of the body faces is carried to the scene. That
    /// is not how a point is, or one that leans would lean the wrong way.
    facing: DMat3,
    /// Whether the body is mirrored in the space it is tried in, which has its
    /// front be its back.
    mirrored: bool,
}

impl Within {
    /// Nothing for a body that has no more than a length left.
    fn new(cast: &Cast, stands: DAffine3) -> Option<Self> {
        let DMat3 { x_axis: x, y_axis: y, z_axis: z } = stands.matrix3;
        let facing = DMat3::from_cols(y.cross(z), z.cross(x), x.cross(y));
        let longest = |matrix: DMat3| matrix.x_axis.length().max(matrix.y_axis.length()).max(matrix.z_axis.length());
        let (length, volume) = (longest(stands.matrix3), x.dot(facing.x_axis));
        if !stands.is_finite() || longest(facing) <= THIN * length.powi(2) {
            return None;
        }
        Some(if volume.abs() <= THIN * length.powi(3) {
            Self { origin: cast.origin, direction: cast.direction, brought: Some(stands), facing, mirrored: false }
        } else {
            let from_scene = stands.inverse();
            Self {
                origin: from_scene.transform_point3(cast.origin),
                direction: from_scene.transform_vector3(cast.direction),
                brought: None,
                facing,
                mirrored: volume < 0.0,
            }
        })
    }

    /// Whether the line of the ray comes as near to where the body is as the
    /// body reaches, without which it meets none of it.
    fn passes(&self, reach: f64) -> bool {
        let (from, reach) = match &self.brought {
            None => (self.origin, reach),
            Some(DAffine3 { matrix3, translation }) => {
                let grown = [matrix3.x_axis, matrix3.y_axis, matrix3.z_axis].map(|axis| axis.length_squared()).iter().sum::<f64>();
                (self.origin - translation, reach * grown.sqrt())
            }
        };
        from.cross(self.direction).length() <= reach * (1.0 + 1.0e-6) * self.direction.length()
    }

    /// Where it first meets a triangle, on the front or, with `both`, on
    /// either side.
    fn first(&self, cast: &Cast, triangles: &mesh::Triangles<'_>, both: bool) -> Option<Meeting> {
        let corners = |triangle: &[u32; 3]| triangle.map(|index| DVec3::from(triangles.positions[index as usize].map(f64::from)));
        let (distance, triangle, shares) = match &self.brought {
            None => self.nearest(cast, triangles, both, |triangle| Some(corners(triangle))),
            Some(stands) => self.nearest(cast, triangles, both, |triangle| {
                let [corner, second, third] = corners(triangle).map(|corner| stands.transform_point3(corner));
                let (along, up) = (second - corner, third - corner);
                // A side that ran the way the body is flattened has no more than an edge left.
                let wide = along.cross(up).length() > SEAM * along.length() * up.length();
                wide.then_some([corner, second, third])
            }),
        }?;
        let [corner, second, third] = corners(triangle);
        let facing = self.facing * (second - corner).cross(third - corner);
        let shaded = || {
            let normal = |index: u32| DVec3::from(triangles.normals[index as usize].map(f64::from));
            let shaded: DVec3 = triangle.iter().zip(shares).map(|(index, share)| normal(*index) * share).sum();
            (self.facing * shaded).try_normalize()
        };
        // A sheet faces one way all over, whatever it was before it was flattened.
        let normal = if self.brought.is_some() { None } else { shaded() }.or_else(|| facing.try_normalize())?;
        // From behind, it is the back that is seen.
        Some(Meeting { distance, normal: if facing.dot(cast.direction) > 0.0 { -normal } else { normal } })
    }

    /// The triangle it meets first, how far along the ray, and what share each
    /// corner has in the point. `corners` says where a triangle is in the
    /// space it is tried in, or nothing for one that is not there.
    fn nearest<'triangles>(
        &self,
        cast: &Cast,
        triangles: &'triangles mesh::Triangles<'_>,
        both: bool,
        corners: impl Fn(&[u32; 3]) -> Option<[DVec3; 3]>,
    ) -> Option<(f64, &'triangles [u32; 3], [f64; 3])> {
        let mut distance = cast.furthest;
        let mut nearest = None;
        for triangle in triangles.indices.as_chunks::<3>().0 {
            let Some([corner, second, third]) = corners(triangle) else { continue };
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
                nearest = Some((triangle, [1.0 - second_share - third_share, second_share, third_share]));
            }
        }
        nearest.map(|(triangle, shares)| (distance, triangle, shares))
    }
}
