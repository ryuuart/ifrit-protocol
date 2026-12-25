//! What a surface mirrors, where the renderer's lighting does not have it as
//! the surface is described: the surroundings and the rectangles of light in
//! one whose shine is drawn out, and the rectangles in one that mirrors
//! little or nothing.
//!
//! The renderer lights a surface in one function that cannot be asked for a
//! part of it. Its parts can each be asked for, so what is wrong is worked
//! out here with them and exchanged for what is right.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_view_bindings as view_bindings,
    mesh_view_types::RectLight,
    pbr_functions,
    pbr_lighting as lighting,
    pbr_lighting::LAYER_BASE,
    pbr_types::PbrInput,
};

@if(ENVIRONMENT_MAP)
import bevy_pbr::light_probe::environment_map;

@if(STANDARD_MATERIAL_CLEARCOAT)
import bevy_pbr::render::pbr_lighting::LAYER_CLEARCOAT;

/// A surface as the renderer's lights are told of it.
fn described(surface: PbrInput) -> lighting::LightingInput {
    let material = surface.material;
    var input: lighting::LightingInput;
    input.P = surface.world_position.xyz;
    input.V = surface.V;
    input.diffuse_color = pbr_functions::calculate_diffuse_color(
        material.base_color.rgb,
        material.metallic,
        material.specular_transmission,
        material.diffuse_transmission,
    );
    input.metallic = material.metallic;
    input.F0_dielectric = pbr_functions::calculate_F0_dielectric(material.reflectance);
    input.F0_metallic = material.base_color.rgb;
    let NdotV = max(dot(surface.N, surface.V), 0.0001);
    input.F_ab = lighting::F_AB(material.perceptual_roughness, NdotV);
    input.layers[LAYER_BASE].N = surface.N;
    input.layers[LAYER_BASE].R = reflect(-surface.V, surface.N);
    input.layers[LAYER_BASE].NdotV = NdotV;
    input.layers[LAYER_BASE].perceptual_roughness = material.perceptual_roughness;
    input.layers[LAYER_BASE].roughness = lighting::perceptualRoughnessToRoughness(material.perceptual_roughness);
@if(STANDARD_MATERIAL_CLEARCOAT) {
    let rough = material.clearcoat_perceptual_roughness;
    input.layers[LAYER_CLEARCOAT].N = surface.clearcoat_N;
    input.layers[LAYER_CLEARCOAT].R = reflect(-surface.V, surface.clearcoat_N);
    input.layers[LAYER_CLEARCOAT].NdotV = max(dot(surface.clearcoat_N, surface.V), 0.0001);
    input.layers[LAYER_CLEARCOAT].perceptual_roughness = rough;
    input.layers[LAYER_CLEARCOAT].roughness = lighting::perceptualRoughnessToRoughness(rough);
    input.clearcoat_strength = material.clearcoat;
}
@if(STANDARD_MATERIAL_ANISOTROPY) {
    input.anisotropy = surface.anisotropy_strength;
    input.Ta = surface.anisotropy_T;
    input.Ba = surface.anisotropy_B;
}
    return input;
}

/// The far side of a surface that light comes through, as the renderer's
/// lights are told of it: matte, and as far behind as the surface is thick.
@if(STANDARD_MATERIAL_DIFFUSE_TRANSMISSION)
fn described_behind(surface: PbrInput) -> lighting::LightingInput {
    let material = surface.material;
    var input: lighting::LightingInput;
    input.P = surface.world_position.xyz - surface.world_normal * material.thickness;
    input.V = -surface.V;
    input.diffuse_color = material.base_color.rgb * (1.0 - material.metallic)
        * (1.0 - material.specular_transmission) * material.diffuse_transmission;
    input.F_ab = vec2(0.1);
    input.layers[LAYER_BASE].N = -surface.N;
    input.layers[LAYER_BASE].NdotV = 1.0;
    input.layers[LAYER_BASE].perceptual_roughness = 1.0;
    input.layers[LAYER_BASE].roughness = 1.0;
    return input;
}

/// Which lights reach the part of the frame a surface is seen in.
fn reaching(surface: PbrInput) -> clustering::ClusterableObjectIndexRanges {
    let view_z = (view_bindings::view.view_from_world * surface.world_position).z;
    let cluster = clustering::view_fragment_cluster_index(surface.frag_coord.xy, view_z, surface.is_orthographic);
    return clustering::unpack_clusterable_object_index_ranges(cluster);
}

/// The light of the surroundings on a surface whose shine is drawn out, what
/// it scatters and what it mirrors.
@if(STANDARD_MATERIAL_ANISOTROPY)
fn surroundings(surface: PbrInput) -> vec3<f32> {
    var light = vec3(0.0);
@if(ENVIRONMENT_MAP) {
    var input = described(surface);
    pbr_functions::bend_normal_for_anisotropy(&input);
    var ranges = reaching(surface);
    let around = environment_map::environment_map_light(&input, &ranges, false);
    light = around.diffuse * surface.diffuse_occlusion + around.specular * surface.specular_occlusion;
}
    return light * view_bindings::view.exposure;
}

/// The light every rectangle gives a surface.
fn rectangles(surface: PbrInput, given: lighting::LightingInput) -> vec3<f32> {
    var input = given;
    var light = vec3(0.0);
@if(AREA_LIGHT_LUTS) {
    let ranges = reaching(surface);
    for (var i = ranges.first_rect_light_index_offset; i < ranges.first_reflection_probe_index_offset; i++) {
        var rectangle = lighting::unpack_clustered_rect_light(clustering::get_clusterable_object_id(i));
        light += lighting::rect_light(&rectangle, &input, true);
    }
}
    return light * view_bindings::view.exposure;
}

/// What the rectangles give a surface as rough as `surface` more than they
/// gave it as rough as `lit`.
@if(STANDARD_MATERIAL_ANISOTROPY)
fn rectangles_as_rough(surface: PbrInput, lit: PbrInput) -> vec3<f32> {
    return rectangles(surface, described(surface)) - rectangles(lit, described(lit));
}

/// What a surface was given of the rectangles that it does not mirror.
fn beyond_specular(surface: PbrInput) -> vec3<f32> {
    let beyond = beyond(surface);
    if beyond.share <= 0.0 {
        return vec3(0.0);
    }
    return rectangles(surface, beyond.input) * beyond.share;
}

/// A surface that only mirrors, and how much of what it would is not there.
struct Beyond {
    input: lighting::LightingInput,
    share: f32,
}

/// workaround: every surface mirrors all of the light that comes along it,
/// but for one that is described as mirroring next to nothing. The renderer
/// takes that light from it under every light but a rectangle.
fn beyond(surface: PbrInput) -> Beyond {
    let material = surface.material;
    let dielectric = pbr_functions::calculate_F0_dielectric(material.reflectance);
    let head_on = mix(dielectric, material.base_color.rgb, material.metallic);
    // As the renderer has it for the other lights.
    let along = saturate(dot(head_on, vec3(50.0 * 0.33)));
    var input = described(surface);
    input.diffuse_color = vec3(0.0);
    input.metallic = 0.0;
    input.F0_dielectric = vec3(0.0);
    var through_coat = 1.0;
@if(STANDARD_MATERIAL_CLEARCOAT) {
    through_coat -= input.clearcoat_strength
        * lighting::F_Schlick(0.04, 1.0, input.layers[LAYER_CLEARCOAT].NdotV);
    input.clearcoat_strength = 0.0;
}
    return Beyond(input, (1.0 - along) * through_coat * through_coat);
}

/// What one rectangle gives a surface before the frame's exposure, with what
/// the surface does not mirror left out.
@if(AREA_LIGHT_LUTS)
fn from_rectangle(surface: PbrInput, given: RectLight) -> vec3<f32> {
    var rectangle = given;
    var input = described(surface);
    var light = lighting::rect_light(&rectangle, &input, true);
    var beyond = beyond(surface);
    if beyond.share > 0.0 {
        light -= lighting::rect_light(&rectangle, &beyond.input, true) * beyond.share;
    }
    return light;
}
