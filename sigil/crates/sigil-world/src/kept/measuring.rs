//! Where the things of a scene are in it, worked out for whoever asks.

use bevy::math::{Mat3, Vec3};
use bevy::transform::components::GlobalTransform;

use super::{KeptScene, Kind, NodeId};
use crate::error::{Error, Result};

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
