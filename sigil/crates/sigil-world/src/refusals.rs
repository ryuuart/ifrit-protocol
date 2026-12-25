//! What a scene is refused for before any of it is shown.

use std::f32::consts::PI;
use std::fmt::Display;

use bevy::pbr::{MAX_CASCADES_PER_LIGHT, MAX_DIRECTIONAL_LIGHTS};
use sigil_core::Color;

use crate::error::{Error, Result};
use crate::scene::{self, Light, Setting, Shadows};

/// Refuses a setting nothing can be shown in.
pub(crate) fn check_setting(setting: &Setting) -> Result<()> {
    let Setting { exposure, .. } = *setting;
    if !(exposure > 0.0 && exposure.is_finite()) {
        return Err(Error::Value(format!("a scene's exposure is more than 0, not {exposure}")));
    }
    Ok(())
}

/// Refuses a camera, which `whose` names, that sees nothing or is nowhere. One
/// with no perspective may see what is beside it and behind.
pub(crate) fn check_camera(camera: &scene::Camera, whose: impl Display) -> Result<()> {
    let scene::Camera { position, target, up, fov, near, far, orthographic } = *camera;
    check_points([("position", position), ("target", target), ("way up", up)], &whose)?;
    if !(far > 0.0 && far.is_finite()) {
        return Err(Error::Value(format!("{whose} has a far of {far}: it is a finite number of more than 0")));
    }
    if !(near.is_finite() && (near > 0.0 || orthographic.is_some())) {
        return Err(Error::Value(format!("{whose} has a near of {near}: it is a finite number of more than 0")));
    }
    if near >= far {
        return Err(Error::Value(format!("{whose} has a near of {near}, which is not less than its far of {far}")));
    }
    if !(orthographic.is_some() || (fov > 0.0 && fov < std::f32::consts::PI)) {
        return Err(Error::Value(format!(
            "{whose} has a fov of {fov}: it is an angle in radians of more than 0 and less than pi"
        )));
    }
    Ok(())
}

/// Refuses points and directions, each with what it is, that are no numbers.
fn check_points<const COUNT: usize>(points: [(&str, [f32; 3]); COUNT], whose: impl Display) -> Result<()> {
    for (what, point) in points {
        if let Some(part) = point.into_iter().find(|part| !part.is_finite()) {
            return Err(Error::Value(format!("{whose} has a {what} with a part of {part}: each is a finite number")));
        }
    }
    Ok(())
}

/// Refuses the mesh of a thing, which `whose` names, whose lists do not
/// describe whole triangles, or whose edges are rounded by no radius.
pub(crate) fn check_mesh(mesh: &scene::Mesh, whose: impl Display) -> Result<()> {
    if let scene::Mesh::Box { radius, .. } = mesh
        && !(0.0..f32::INFINITY).contains(radius)
    {
        return Err(Error::Value(format!("{whose} is a box with a radius of {radius}: it is 0 or more, 0 for sharp edges")));
    }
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
        ("iridescence's factor", material.iridescence.map(|film| film.factor)),
    ];
    for (what, share) in shares {
        if let Some(share) = share.filter(|share| !(0.0..=1.0).contains(share)) {
            let a = if what.starts_with(['a', 'i']) { "an" } else { "a" };
            return Err(Error::Value(format!("{whose} has {a} {what} of {share}: it is a number from 0 to 1")));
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
    for (what, ior) in [("ior", Some(material.ior)), ("iridescence's ior", material.iridescence.map(|film| film.ior))] {
        if let Some(ior) = ior.filter(|ior| !(*ior >= 1.0 && ior.is_finite())) {
            return Err(Error::Value(format!(
                "{whose} has an {what} of {ior}: it is a finite number of at least 1, which is air's"
            )));
        }
    }
    if let Some(scene::Iridescence { thickness, .. }) = material.iridescence
        && !(thickness >= 0.0 && thickness.is_finite())
    {
        return Err(Error::Value(format!(
            "{whose} has an iridescence's thickness of {thickness}: it is a finite number of nanometres, 0 or more"
        )));
    }
    if let Some(scene::Anisotropy { rotation, .. }) = material.anisotropy
        && !rotation.is_finite()
    {
        return Err(Error::Value(format!(
            "{whose} has an anisotropy's rotation of {rotation}: it is a finite number of radians"
        )));
    }
    if let Some(scene::Transmission { thickness, attenuation_distance, dispersion, .. }) = material.transmission {
        if !(thickness >= 0.0 && thickness.is_finite()) {
            return Err(Error::Value(format!(
                "{whose} has a transmission's thickness of {thickness}: it is a finite number of 0 or more"
            )));
        }
        if !(dispersion >= 0.0 && dispersion.is_finite()) {
            return Err(Error::Value(format!(
                "{whose} has a transmission's dispersion of {dispersion}: it is a finite number of 0 or more, 20 \
                 over the glass's Abbe number"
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

/// Refuses more suns that are not hidden than the renderer draws, which would
/// leave some out.
pub(crate) fn check_suns(suns: usize) -> Result<()> {
    if suns > MAX_DIRECTIONAL_LIGHTS {
        return Err(Error::Value(format!(
            "the scene has {suns} suns, lights that come from one direction: it can have \
             {MAX_DIRECTIONAL_LIGHTS}. A soft shadow takes one, with an angular size, and light from all round an \
             environment"
        )));
    }
    Ok(())
}

/// Refuses more lights that cast shadows and are not hidden than a device has
/// shadow maps for, of which the renderer would leave some without. The device
/// keeps the maps in the layers of a texture and says how many of those one may
/// have: a sun takes one for each part of the scene's depth, a spot one, and a
/// lamp or a rectangle six in a texture of their own, one a way it shines.
pub(crate) fn check_shadowed<'a>(lights: impl Iterator<Item = &'a Light>, layers: u32) -> Result<()> {
    let (mut suns, mut spots, mut lamps) = (0, 0, 0);
    for light in lights.filter(|light| light.shadows().is_some()) {
        match light {
            Light::Directional { .. } => suns += 1,
            Light::Spot { .. } => spots += 1,
            Light::Point { .. } | Light::Rect { .. } | Light::Disk { .. } => lamps += 1,
        }
    }
    let most = layers as usize / 6;
    if lamps > most {
        return Err(Error::Value(format!(
            "the scene has {lamps} point lights, rectangles and discs of light that cast shadows: this graphics device has \
             shadow maps for {most}, so leave shadows off the others"
        )));
    }
    let of_suns = suns * MAX_CASCADES_PER_LIGHT;
    let most = (layers as usize).saturating_sub(of_suns);
    if of_suns > layers as usize || spots > most {
        return Err(Error::Value(format!(
            "the scene has {spots} spot lights and {suns} suns that cast shadows: beside those suns this graphics \
             device has shadow maps for {most} spot lights, so leave shadows off the others"
        )));
    }
    Ok(())
}

/// Refuses a light, which `whose` names, that is nowhere or whose own size is
/// none.
pub(crate) fn check_light(light: &Light, whose: impl Display) -> Result<()> {
    if let Some(Shadows { samples, normal_bias }) = light.shadows() {
        if !(1..=Shadows::MOST_SAMPLES).contains(&samples) {
            return Err(Error::Value(format!(
                "{whose} casts shadows of {samples} samples: they have from 1 to {}",
                Shadows::MOST_SAMPLES
            )));
        }
        if let Some(normal_bias) = normal_bias.filter(|bias| !(*bias >= 0.0 && bias.is_finite())) {
            return Err(Error::Value(format!(
                "{whose} casts shadows with a normal bias of {normal_bias}: it is a finite number of 0 or more"
            )));
        }
    }
    match *light {
        Light::Directional { direction, .. } => check_points([("direction", direction)], &whose)?,
        Light::Point { position, .. } => check_points([("position", position)], &whose)?,
        Light::Spot { position, target, .. }
        | Light::Rect { position, target, .. }
        | Light::Disk { position, target, .. } => {
            check_points([("position", position), ("target", target)], &whose)?;
        }
    }
    match *light {
        Light::Directional { angular_size, .. } if !(0.0..PI).contains(&angular_size) => Err(Error::Value(format!(
            "{whose} has an angular size of {angular_size}: it is an angle in radians from 0 to less than pi"
        ))),
        Light::Point { radius, .. } | Light::Spot { radius, .. } if !(radius >= 0.0 && radius.is_finite()) => {
            Err(Error::Value(format!("{whose} has a radius of {radius}: it is a finite number of 0 or more")))
        }
        Light::Disk { radius, .. } if !(radius > 0.0 && radius.is_finite()) => Err(Error::Value(format!(
            "{whose} is a disc with a radius of {radius}: it is a finite number of more than 0"
        ))),
        Light::Rect { width, height, .. } => {
            for (what, size) in [("width", width), ("height", height)] {
                if !(size > 0.0 && size.is_finite()) {
                    return Err(Error::Value(format!(
                        "{whose} is a rectangle with a {what} of {size}: it is a finite number of more than 0"
                    )));
                }
            }
            Ok(())
        }
        _ => Ok(()),
    }
}
