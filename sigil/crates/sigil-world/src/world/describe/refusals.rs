//! What a scene is refused for before any of it is shown.

use sigil_core::{Error, Result};

use crate::scene;

/// Refuses a camera whose near and far do not hold a depth between them. One
/// with no perspective may see what is beside it and behind.
pub(super) fn check_depth(camera: &scene::Camera) -> Result<()> {
    let scene::Camera { near, far, .. } = *camera;
    if !(far > 0.0 && far.is_finite()) {
        return Err(Error::new(format!("a camera's far is a finite number of more than 0, not {far}")));
    }
    if !(near.is_finite() && (near > 0.0 || camera.orthographic.is_some())) {
        return Err(Error::new(format!("a camera's near is a finite number of more than 0, not {near}")));
    }
    if near >= far {
        return Err(Error::new(format!("a camera's near is less than its far, and {near} is not less than {far}")));
    }
    Ok(())
}

/// Refuses a mesh whose lists do not describe whole triangles.
pub(super) fn check_mesh(mesh: &scene::Mesh, key: &str) -> Result<()> {
    let scene::Mesh::Triangles {
        positions,
        normals,
        uvs,
        indices,
    } = mesh
    else {
        return Ok(());
    };
    let count = positions.len();
    if normals.len() != count || uvs.len() != count {
        return Err(Error::new(format!(
            "the mesh of '{key}' has {count} positions, {} normals and {} texture coordinates: \
             there is one of each a point",
            normals.len(),
            uvs.len()
        )));
    }
    if indices.len() % 3 != 0 || indices.iter().any(|index| *index as usize >= count) {
        return Err(Error::new(format!(
            "the mesh of '{key}' has indices that are not whole triangles over its {count} points"
        )));
    }
    Ok(())
}
