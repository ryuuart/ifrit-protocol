//! What a scene is refused for before any of it is shown.

use std::fmt::Display;

use bevy::pbr::MAX_DIRECTIONAL_LIGHTS;
use sigil_core::Color;

use crate::error::{Error, Result};
use crate::scene::{self, Light, Setting};

/// Refuses a setting nothing can be shown in.
pub(crate) fn check_setting(setting: &Setting) -> Result<()> {
    let Setting { exposure, .. } = *setting;
    if !(exposure > 0.0 && exposure.is_finite()) {
        return Err(Error::Value(format!("a scene's exposure is more than 0, not {exposure}")));
    }
    check_depth(&setting.camera)?;
    check_lights(&setting.lights)
}

/// Refuses a camera whose near and far do not hold a depth between them. One
/// with no perspective may see what is beside it and behind.
fn check_depth(camera: &scene::Camera) -> Result<()> {
    let scene::Camera { near, far, .. } = *camera;
    if !(far > 0.0 && far.is_finite()) {
        return Err(Error::Value(format!("a camera's far is a finite number of more than 0, not {far}")));
    }
    if !(near.is_finite() && (near > 0.0 || camera.orthographic.is_some())) {
        return Err(Error::Value(format!("a camera's near is a finite number of more than 0, not {near}")));
    }
    if near >= far {
        return Err(Error::Value(format!("a camera's near is less than its far, and {near} is not less than {far}")));
    }
    Ok(())
}

/// Refuses the mesh of a thing, which `whose` names, whose lists do not
/// describe whole triangles.
pub(crate) fn check_mesh(mesh: &scene::Mesh, whose: impl Display) -> Result<()> {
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
        return Err(Error::Value(format!(
            "the mesh of {whose} has {count} positions, {} normals and {} texture coordinates: \
             there is one of each a point",
            normals.len(),
            uvs.len()
        )));
    }
    if indices.len() % 3 != 0 || indices.iter().any(|index| *index as usize >= count) {
        return Err(Error::Value(format!(
            "the mesh of {whose} has indices that are not whole triangles over its {count} points"
        )));
    }
    Ok(())
}

/// Refuses the material of a thing, which `whose` names, that is measured in
/// what measures nothing.
pub(crate) fn check_material(material: &scene::Material, whose: impl Display) -> Result<()> {
    let shares = [
        ("roughness", Some(material.roughness)),
        ("metallic", Some(material.metallic)),
        ("specular", Some(material.specular)),
        ("clearcoat's factor", material.clearcoat.map(|clearcoat| clearcoat.factor)),
        ("clearcoat's roughness", material.clearcoat.map(|clearcoat| clearcoat.roughness)),
        ("transmission's factor", material.transmission.as_ref().map(|transmission| transmission.factor)),
        ("transmission's diffuse", material.transmission.as_ref().map(|transmission| transmission.diffuse)),
        ("anisotropy's strength", material.anisotropy.map(|anisotropy| anisotropy.strength)),
        ("sheen's roughness", material.sheen.map(|sheen| sheen.roughness)),
    ];
    for (what, share) in shares {
        if let Some(share) = share.filter(|share| !(0.0..=1.0).contains(share)) {
            return Err(Error::Value(format!("{whose} has a {what} of {share}: it is a number from 0 to 1")));
        }
    }
    let colors = [
        ("colour", Some(material.color)),
        ("specular colour", Some(material.specular_color)),
        ("sheen's colour", material.sheen.map(|sheen| sheen.color)),
        ("transmission's attenuation colour", material.transmission.as_ref().map(|through| through.attenuation_color)),
    ];
    for (what, color) in colors {
        if let Some(Color { r, g, b, a }) = color
            && let Some(part) = [r, g, b, a].into_iter().find(|part| !(0.0..=1.0).contains(part))
        {
            return Err(Error::Value(format!(
                "{whose} has a {what} with a part of {part}: each part is a number from 0 to 1"
            )));
        }
    }
    if let Some(part) = material.emissive.into_iter().find(|part| !(*part >= 0.0 && part.is_finite())) {
        return Err(Error::Value(format!(
            "{whose} gives off light with a part of {part}: each part is a finite number of 0 or more"
        )));
    }
    let scene::Material { ior, .. } = *material;
    if !(ior >= 1.0 && ior.is_finite()) {
        return Err(Error::Value(format!(
            "{whose} has an ior of {ior}: it is a finite number of at least 1, which is air's"
        )));
    }
    if let Some(scene::Anisotropy { rotation, .. }) = material.anisotropy
        && !rotation.is_finite()
    {
        return Err(Error::Value(format!(
            "{whose} has an anisotropy's rotation of {rotation}: it is a finite number of radians"
        )));
    }
    if let Some(scene::Transmission { thickness, attenuation_distance, .. }) = material.transmission {
        if !(thickness >= 0.0 && thickness.is_finite()) {
            return Err(Error::Value(format!(
                "{whose} has a transmission's thickness of {thickness}: it is a finite number of 0 or more"
            )));
        }
        if attenuation_distance.is_nan() || attenuation_distance <= 0.0 {
            return Err(Error::Value(format!(
                "{whose} has a transmission's attenuation distance of {attenuation_distance}: it is more \
                 than 0, and infinite where the body colours nothing"
            )));
        }
    }
    Ok(())
}

/// Refuses lights the renderer would leave out, and one whose own size is
/// none.
fn check_lights(lights: &[Light]) -> Result<()> {
    let suns = lights.iter().filter(|light| matches!(light, Light::Directional { .. })).count();
    if suns > MAX_DIRECTIONAL_LIGHTS {
        return Err(Error::Value(format!(
            "the scene has {suns} suns, lights that come from one direction: it can have {MAX_DIRECTIONAL_LIGHTS}"
        )));
    }
    lights.iter().enumerate().try_for_each(|(index, light)| check_light(light, index + 1))
}

/// Refuses a light, the `place`th of its scene, whose own size is none.
fn check_light(light: &Light, place: usize) -> Result<()> {
    match *light {
        Light::Directional { .. } => Ok(()),
        Light::Point { radius, .. } | Light::Spot { radius, .. } => {
            if radius >= 0.0 && radius.is_finite() {
                return Ok(());
            }
            Err(Error::Value(format!(
                "light {place} of the scene has a radius of {radius}: it is a finite number of 0 or more"
            )))
        }
        Light::Rect { width, height, .. } => {
            for (what, size) in [("width", width), ("height", height)] {
                if !(size > 0.0 && size.is_finite()) {
                    return Err(Error::Value(format!(
                        "light {place} of the scene is a rectangle with a {what} of {size}: it is a finite number of \
                         more than 0"
                    )));
                }
            }
            Ok(())
        }
    }
}
