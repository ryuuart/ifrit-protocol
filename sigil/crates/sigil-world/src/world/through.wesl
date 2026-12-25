//! What is seen through a surface that lets light through: the frame behind
//! it, bent and blurred by the body of the surface and coloured by it.
//!
//! workaround: the frame behind is one the renderer copies before it draws the
//! surface. Where the frame has no bloom, that copy is already in the range of a
//! display and must not be brought into range twice: the renderer's own
//! stage undoes the tone curve and draws it again, which has no answer for
//! black and changes the colour of what is not lit. So what is seen through
//! is kept apart from the surface's own light, and added after the curve.

import bevy_pbr::{
    render::{
        mesh_view_bindings as view_bindings,
        pbr_functions::calculate_F0_dielectric,
        pbr_lighting as lighting,
        pbr_types::{PbrInput, STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT},
    },
    transmission::{
        fetch_transmissive_background, fetch_transmissive_background_non_rough, ior_corrected_roughness,
    },
};

@if(ENCODED)
import bevy_render::color_operations::{linear_rgb_to_srgb, srgb_to_linear_rgb};

/// workaround: how deep in the view a rough surface is taken to be when what
/// is behind it is blurred. The renderer divides by how deep it is, in the scene's
/// units, and one scene in metres and in centimetres would not look alike.
const DEPTH: f32 = -4.0;

struct Through {
    /// The light that comes through, in the range of the frame.
    light: vec3<f32>,
    /// How see-through the frame is left by a background that is.
    open: f32,
}

/// Where in the frame the light that leaves the surface toward the viewer
/// went into the body behind it.
fn entered(surface: PbrInput) -> vec2<f32> {
    let size = vec2<f32>(textureDimensions(view_bindings::view_transmission_texture));
    if surface.material.thickness == 0.0 {
        return surface.frag_coord.xy / size;
    }
    let bent = refract(-surface.V, surface.N, 1.0 / surface.material.ior);
    let place = surface.world_position.xyz + bent * surface.material.thickness;
    let clip = view_bindings::view.clip_from_world * vec4(place, 1.0);
    let viewport = view_bindings::view.viewport;
    return ((clip.xy / clip.w * vec2(0.5, -0.5) + 0.5) * viewport.zw + viewport.xy) / size;
}

/// How much of the light behind the surface comes through it.
fn share(surface: PbrInput) -> vec3<f32> {
    let material = surface.material;
    let NdotV = saturate(dot(surface.N, surface.V));
    var share = material.specular_transmission * (1.0 - material.metallic) * material.base_color.rgb
        * (1.0 - lighting::fresnel(calculate_F0_dielectric(material.reflectance), NdotV));
    @if(STANDARD_MATERIAL_CLEARCOAT)
    share *= 1.0 - material.clearcoat * lighting::F_Schlick(0.04, 1.0, saturate(dot(surface.clearcoat_N, surface.V)));
    if (material.flags & STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT) != 0u {
        share *= pow(material.attenuation_color.rgb, vec3(material.thickness / material.attenuation_distance));
    }
    return share;
}

/// What is seen through a surface, of which what lies over it leaves `under`.
fn seen(surface: PbrInput, under: f32) -> Through {
    let roughness = ior_corrected_roughness(surface.material.perceptual_roughness, surface.material.ior);
    let place = entered(surface);
    var behind: vec4<f32>;
    if roughness == 0.0 {
        behind = fetch_transmissive_background_non_rough(place, surface.frag_coord.xyz);
        // Each point of the frame holds encoded colour multiplied by its
        // coverage, and is read decoded; what is wanted is light multiplied
        // by it. What rough glass sees is of many points, nearly all of them
        // covered whole or not at all, where the two are one.
@if(ENCODED) {
        if behind.a > 0.0 && behind.a < 1.0 {
            behind = vec4(srgb_to_linear_rgb(linear_rgb_to_srgb(behind.rgb) / behind.a) * behind.a, behind.a);
        }
}
    } else {
        behind = fetch_transmissive_background(place, surface.frag_coord.xyz, DEPTH, roughness);
    }
    let share = share(surface) * under;
    // A frame has one coverage for all of its colours.
    return Through(share * behind.rgb, dot(share, vec3(1.0 / 3.0)) * (1.0 - behind.a));
}
