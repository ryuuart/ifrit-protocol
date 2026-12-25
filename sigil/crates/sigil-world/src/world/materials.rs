//! What a surface is made of, made into the renderer's material.

use std::collections::HashMap;

use bevy::camera::Exposure;
use bevy::light::{NotShadowCaster, NotShadowReceiver, TransmittedShadowReceiver};
use bevy::prelude::*;

use super::finish::{Finish, finish};
use super::textures::Worn;
use super::view::color;
use crate::scene::{self, Alpha, Anisotropy, Clearcoat, Transmission};

/// The material of bodies in its colour or, `colored`, each in one of its own.
pub(super) fn build_material(material: &scene::Material, textures: &HashMap<String, Worn>, colored: bool) -> Finish {
    let texture = |name: &Option<String>| name.as_ref().and_then(|name| textures.get(name)).map(|worn| worn.handle.clone());
    // The renderer takes the light a surface gives off through the camera's
    // exposure; what it is given is what that leaves as stated at an
    // exposure of one.
    let [red, green, blue] = material.emissive.map(|part| part / Exposure::default().exposure());
    // A surface that is not lit shows its colour, and nothing through it.
    let transmission = material.transmission.clone().filter(|_| !material.unlit).unwrap_or(Transmission {
        factor: 0.0,
        ..Transmission::default()
    });
    let clearcoat = material.clearcoat.unwrap_or(Clearcoat {
        factor: 0.0,
        ..Clearcoat::default()
    });
    let anisotropy = material.anisotropy.unwrap_or(Anisotropy {
        strength: 0.0,
        rotation: 0.0,
    });
    let base = StandardMaterial {
        base_color: if colored { Color::WHITE } else { color(material.color) },
        base_color_texture: texture(&material.texture),
        emissive: LinearRgba::rgb(red, green, blue),
        emissive_exposure_weight: 1.0,
        emissive_texture: texture(&material.emissive_texture),
        metallic: material.metallic,
        perceptual_roughness: material.roughness,
        metallic_roughness_texture: texture(&material.surface_texture),
        normal_map_texture: texture(&material.normal_texture),
        reflectance: 1.0,
        specular_tint: head_on(material).into(),
        ior: material.ior,
        clearcoat: clearcoat.factor,
        clearcoat_perceptual_roughness: clearcoat.roughness,
        specular_transmission: transmission.factor,
        diffuse_transmission: transmission.diffuse,
        thickness: transmission.thickness,
        // Light that goes through no body takes on no colour, black included.
        attenuation_distance: if transmission.thickness > 0.0 { transmission.attenuation_distance } else { f32::INFINITY },
        attenuation_color: color(transmission.attenuation_color),
        anisotropy_strength: anisotropy.strength,
        // Twice where there is a drawing, which says each way at twice its angle.
        anisotropy_rotation: anisotropy.rotation * if material.anisotropy_texture.is_some() { 2.0 } else { 1.0 },
        anisotropy_texture: texture(&material.anisotropy_texture),
        unlit: material.unlit,
        double_sided: material.double_sided,
        cull_mode: if material.double_sided { None } else { Some(bevy::render::render_resource::Face::Back) },
        alpha_mode: match material.alpha {
            Alpha::Opaque => AlphaMode::Opaque,
            Alpha::Blend => AlphaMode::Blend,
            Alpha::Mask(threshold) => AlphaMode::Mask(threshold),
        },
        ..default()
    };
    finish(base, material, texture, colored)
}

/// What a surface that is not metal mirrors head on, as the renderer counts
/// it: the root of the share of the light it sends back, over the root of
/// the share it takes for a whole one.
fn head_on(material: &scene::Material) -> LinearRgba {
    const WHOLE: f32 = 0.4;
    let bent = (material.ior - 1.0) / (material.ior + 1.0);
    let tint = LinearRgba::from(color(material.specular_color));
    let part = |tint: f32| (tint.max(0.0).sqrt() * bent).min(1.0) * material.specular.sqrt() / WHOLE;
    LinearRgba::rgb(part(tint.red), part(tint.green), part(tint.blue))
}

/// The part a body has in the shadows of a scene.
#[derive(Clone, Copy)]
pub(super) struct Shaded {
    pub(super) casts: bool,
    pub(super) receives: bool,
    /// Whether what stands in the way of the light that comes through it from
    /// behind blocks that.
    pub(super) from_behind: bool,
}

/// Has a body the renderer draws be shaded so. The renderer passes none of it
/// down, so each body of an object that is drawn at many places is told.
pub(super) fn shade(world: &mut bevy::ecs::world::World, body: Entity, shaded: Shaded) {
    fn mark<M: Component + Default>(body: &mut EntityWorldMut<'_>, marked: bool) {
        if marked && !body.contains::<M>() {
            body.insert(M::default());
        } else if !marked && body.contains::<M>() {
            body.remove::<M>();
        }
    }
    let mut body = world.entity_mut(body);
    mark::<NotShadowCaster>(&mut body, !shaded.casts);
    mark::<NotShadowReceiver>(&mut body, !shaded.receives);
    mark::<TransmittedShadowReceiver>(&mut body, shaded.from_behind);
}
