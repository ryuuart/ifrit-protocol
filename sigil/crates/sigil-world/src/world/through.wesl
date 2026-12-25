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
        pbr_lighting as lighting,
        pbr_types::{PbrInput, STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT},
    },
    transmission::{
        fetch_transmissive_background, fetch_transmissive_background_non_rough, ior_corrected_roughness,
    },
};

@if(DISPERSED)
import package::world::layers;

@if(DEPTH_PREPASS)
import bevy_pbr::prepass::utils::prepass_depth;

@if(DEPTH_PREPASS)
import bevy_render::maths::PI;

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

fn size() -> vec2<f32> {
    return vec2<f32>(textureDimensions(view_bindings::view_transmission_texture));
}

/// Where in the frame the surface itself is.
fn straight(surface: PbrInput) -> vec2<f32> {
    return surface.frag_coord.xy / size();
}

/// Where in the frame the light that leaves the surface toward the viewer
/// went into the body behind it, which bends it by an index of refraction.
fn entered(surface: PbrInput, ior: f32) -> vec2<f32> {
    if surface.material.thickness == 0.0 {
        return straight(surface);
    }
    let bent = refract(-surface.V, surface.N, 1.0 / ior);
    let place = surface.world_position.xyz + bent * surface.material.thickness;
    let clip = view_bindings::view.clip_from_world * vec4(place, 1.0);
    let viewport = view_bindings::view.viewport;
    return ((clip.xy / clip.w * vec2(0.5, -0.5) + 0.5) * viewport.zw + viewport.xy) / size();
}

/// Whether something nearer than `depth` is in what is read of the frame at a
/// place: any of the four points it is mixed from, in any of their samples. The
/// renderer looks at one sample of one of them, by which the edge of what stands
/// before glass would be drawn in it as a thin line.
@if(DEPTH_PREPASS)
fn hidden(place: vec2<f32>, depth: f32) -> bool {
    @if(MULTISAMPLED)
    let samples = 4u;
    @if(!MULTISAMPLED)
    let samples = 1u;
    let first = place * size() - 0.5;
    var nearest = 0.0;
    for (var which = 0u; which < 4u * samples; which++) {
        let point = first + vec2(f32(which & 1u), f32((which >> 1u) & 1u));
        // Past an edge of the frame its last points are read.
        let within = clamp(point, vec2(0.0), size() - 1.0);
        nearest = max(nearest, prepass_depth(vec4(within, 0.0, 0.0), which >> 2u));
    }
    return nearest > depth;
}

/// Where in the frame the surface itself is, or as near to it as nothing stands
/// before the surface. A pixel that what stands there covers in part is of both,
/// and seen through the surface it would be drawn a second time.
@if(DEPTH_PREPASS)
fn uncovered(surface: PbrInput) -> vec2<f32> {
    let place = straight(surface);
    let depth = surface.frag_coord.z;
    if hidden(place, depth) {
        // An edge goes through the pixel, so one of eight ways leads off it.
        for (var which = 0u; which < 8u; which++) {
            let turn = f32(which) * PI / 4.0;
            let near = place + 2.0 * round(vec2(cos(turn), sin(turn))) / size();
            if all(near == saturate(near)) && !hidden(near, depth) {
                return near;
            }
        }
    }
    return place;
}

/// How much of the light behind the surface comes through it, where it is not
/// a metal and mirrors so much `head_on`.
fn share(surface: PbrInput, head_on: vec3<f32>) -> vec3<f32> {
    let material = surface.material;
    let NdotV = saturate(dot(surface.N, surface.V));
    var share = material.specular_transmission * (1.0 - material.metallic) * material.base_color.rgb
        * (1.0 - lighting::fresnel(head_on, NdotV));
    @if(STANDARD_MATERIAL_CLEARCOAT)
    share *= 1.0 - material.clearcoat * lighting::F_Schlick(0.04, 1.0, saturate(dot(surface.clearcoat_N, surface.V)));
    if (material.flags & STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT) != 0u {
        share *= pow(material.attenuation_color.rgb, vec3(material.thickness / material.attenuation_distance));
    }
    return share;
}

/// What of the frame is seen through a surface that bends it by an index of
/// refraction, and how far it is covered there.
///
/// What stands before the surface is in the frame too. Light bent to a place
/// where something does comes from what that hides, which the frame does not
/// have, and what is straight behind the surface, or beside what hides that at
/// its edge, is seen there instead.
fn found(surface: PbrInput, ior: f32) -> vec4<f32> {
    let roughness = ior_corrected_roughness(surface.material.perceptual_roughness, ior);
    let at = surface.frag_coord.xyz;
    var place = entered(surface, ior);
    var behind: vec4<f32>;
    if roughness == 0.0 {
@if(DEPTH_PREPASS) {
        if hidden(place, at.z) {
            place = uncovered(surface);
        }
}
        behind = fetch_transmissive_background_non_rough(place, at);
        // The renderer takes the coverage from what it finds hidden by its own
        // look, and the frame is covered whole wherever it says how deep it is.
        @if(DEPTH_PREPASS)
        behind.a = 1.0;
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
        // The renderer finds nothing nearer past an edge of the frame, where it
        // reads the last points of it all the same.
@if(DEPTH_PREPASS) {
        if any(place != saturate(place)) && hidden(place, at.z) {
            place = uncovered(surface);
        }
}
        behind = fetch_transmissive_background(place, at, DEPTH, roughness);
        // The renderer passes over the points where something stands before the
        // surface, and they are missing from the coverage of what it gives: the
        // frame itself is covered whole wherever it says how deep it is.
@if(DEPTH_PREPASS) {
        if behind.a < 1.0 {
            let beside = uncovered(surface);
            var past = fetch_transmissive_background(beside, at, DEPTH, roughness);
            if past.a == 0.0 {
                past = vec4(fetch_transmissive_background_non_rough(beside, at).rgb, 1.0);
            }
            behind += (1.0 - behind.a) * vec4(past.rgb / max(past.a, 1.0e-4), 1.0);
        }
}
    }
    return behind;
}

/// What is seen through a surface that mirrors so much `head_on` where it is not
/// a metal, and of which what lies over it leaves `under`.
fn seen(surface: PbrInput, head_on: vec3<f32>, under: f32, instance: u32) -> Through {
    let ior = surface.material.ior;
    let behind = found(surface, ior);
    let share = share(surface, head_on) * under;
@if(DISPERSED) {
    // Glass bends blue further than red. Of a whole spectrum three colours are
    // looked for, as far apart as the measure says.
    let apart = (ior - 1.0) * 0.025 * layers::given_of(instance).film.w;
    let red = found(surface, max(ior - apart, 1.0));
    let blue = found(surface, ior + apart);
    let covered = vec3(red.a, behind.a, blue.a);
    return Through(share * vec3(red.r, behind.g, blue.b), dot(share, 1.0 - covered) / 3.0);
}
    // A frame has one coverage for all of its colours.
    return Through(share * behind.rgb, dot(share, vec3(1.0 / 3.0)) * (1.0 - behind.a));
}
