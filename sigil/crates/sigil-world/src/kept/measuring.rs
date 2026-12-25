//! Where the things of a scene are in it, worked out for whoever asks.

use bevy::math::{Mat3, Vec3};
use bevy::transform::components::GlobalTransform;

use super::{Body, KeptScene, Kind, NodeId};
use crate::error::{Error, Result};
use crate::mesh;
use crate::scene::Mesh;

/// An upright box in a scene, by its least and its greatest corner.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Bounds {
    pub min: [f32; 3],
    pub max: [f32; 3],
}

impl KeptScene {
    /// A point of a body's or a group's own space, in the scene's.
    ///
    /// It holds what was placed before the call: nothing is rendered, and no
    /// world has to show the scene. A body with instances is asked by its own
    /// space, in which each of their places is.
    pub fn to_global(&self, node: NodeId, point: [f32; 3]) -> Result<[f32; 3]> {
        Ok(self.stands(node)?.transform_point(Vec3::from(point)).to_array())
    }

    /// A point of the scene in a body's or a group's own space, the way back
    /// from [`to_global`](Self::to_global). It is refused of a thing that a
    /// scale of 0, its own or of a group round it, flattens.
    pub fn to_local(&self, node: NodeId, point: [f32; 3]) -> Result<[f32; 3]> {
        let stands = self.stands(node)?.affine();
        if flat(stands.matrix3.into()) {
            return Err(Error::Flattened(node));
        }
        Ok(stands.inverse().transform_point3(Vec3::from(point)).to_array())
    }

    /// The upright box round a body, or round every body a group holds,
    /// however deep, as they are placed. One with instances takes up what its
    /// body does at each of their places. Lights and cameras take up no room;
    /// where there is nothing that does, the box is a point, where the thing
    /// itself is.
    pub fn bounds(&self, node: NodeId) -> Result<Bounds> {
        let stands = self.stands(node)?;
        let mut whole = None;
        self.take_in(node, stands, &mut whole);
        let (min, max) = whole.unwrap_or((stands.translation(), stands.translation()));
        Ok(Bounds { min: min.to_array(), max: max.to_array() })
    }

    /// Makes a box larger by all of a thing that stands somewhere.
    fn take_in(&self, node: NodeId, stands: GlobalTransform, whole: &mut Option<(Vec3, Vec3)>) {
        let mut take = |mesh: &Mesh, stands: GlobalTransform| {
            if let Some((least, most)) = mesh::extent(mesh, &stands.affine()) {
                *whole = Some(whole.map_or((least, most), |(min, max)| (min.min(least), max.max(most))));
            }
        };
        match &self.nodes[node].kind {
            Kind::Body(Body { mesh, instances: None, .. }) => take(mesh, stands),
            Kind::Body(Body { mesh, instances: Some(instances), .. }) => {
                instances.places().iter().for_each(|place| take(mesh, stands * place.transform()));
            }
            Kind::Group(held) => {
                for child in held {
                    self.take_in(*child, stands * self.nodes[*child].placing.transform(), whole);
                }
            }
            Kind::Light(_) | Kind::Camera(_) => {}
        }
    }

    /// The space of a body or a group, in the scene's.
    fn stands(&self, node: NodeId) -> Result<GlobalTransform> {
        match &self.known(node)?.kind {
            Kind::Group(_) | Kind::Body(_) => Ok(self.space(Some(node))),
            other => Err(Error::NoSpace { node, is: other.is() }),
        }
    }
}

/// Whether what is transformed so is left with no room to be in.
pub(super) fn flat(matrix: Mat3) -> bool {
    let turned = matrix.determinant();
    turned == 0.0 || !turned.is_finite() || !matrix.inverse().is_finite()
}
