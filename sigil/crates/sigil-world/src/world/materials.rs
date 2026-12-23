//! What a surface is made of, made into the renderer's material.

use std::collections::HashMap;

use bevy::camera::Exposure;
use bevy::prelude::*;

use super::describe::color;
use super::finish::{Curve, Finish};
use super::textures::Worn;
use crate::scene::{self, Alpha};

pub(super) fn build_material(material: &scene::Material, textures: &HashMap<String, Worn>) -> Finish {
    let texture = |name: &Option<String>| name.as_ref().and_then(|name| textures.get(name)).map(|worn| worn.handle.clone());
    // The renderer takes the light a surface gives off through the camera's
    // exposure; what it is given is what that leaves as stated at an
    // exposure of one.
    let [red, green, blue] = material.emissive.map(|part| part / Exposure::default().exposure());
    let base = StandardMaterial {
        base_color: color(material.color),
        base_color_texture: texture(&material.texture),
        emissive: LinearRgba::rgb(red, green, blue),
        emissive_exposure_weight: 1.0,
        emissive_texture: texture(&material.emissive_texture),
        metallic: material.metallic,
        perceptual_roughness: material.roughness,
        metallic_roughness_texture: texture(&material.surface_texture),
        normal_map_texture: texture(&material.normal_texture),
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
    Finish {
        base,
        extension: Curve { drawn: !material.unlit },
    }
}
