//! A surface lit by all the lights of a scene, by what surrounds it and by
//! itself.
//!
//! The renderer does this in one function, which cannot be asked for a part
//! of it nor handed a shadow. Its parts can each be asked for, and what this
//! gives is what they give, but where one has it wrong or lacks it: the
//! shadow of a light that has a size, the light of a rectangle, and a shine
//! that is drawn out.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_types::{MESH_FLAGS_SHADOW_RECEIVER_BIT, MESH_FLAGS_TRANSMITTED_SHADOW_RECEIVER_BIT},
    mesh_view_bindings as view_bindings,
    mesh_view_types::{DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT, POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT},
    pbr_functions,
    pbr_lighting as lighting,
    pbr_lighting::LAYER_BASE,
    pbr_types::PbrInput,
};
import package::world::{rectangle, soft};

@if(ENVIRONMENT_MAP)
import bevy_pbr::light_probe::environment_map;

@if(STANDARD_MATERIAL_CLEARCOAT)
import bevy_pbr::render::pbr_lighting::LAYER_CLEARCOAT;

/// The light a surface mirrors head on, as a dielectric and as a metal: it is
/// so much of the one and the other as it is metallic.
struct HeadOn {
    dielectric: vec3<f32>,
    metallic: vec3<f32>,
}

fn head_on(surface: PbrInput) -> HeadOn {
    return HeadOn(pbr_functions::calculate_F0_dielectric(surface.material.reflectance), surface.material.base_color.rgb);
}

/// Which lights reach the part of the frame a surface is seen in.
fn reaching(surface: PbrInput) -> clustering::ClusterableObjectIndexRanges {
    let view_z = (view_bindings::view.view_from_world * surface.world_position).z;
    let cluster = clustering::view_fragment_cluster_index(surface.frag_coord.xy, view_z, surface.is_orthographic);
    return clustering::unpack_clusterable_object_index_ranges(cluster);
}

/// A surface that mirrors so much `head_on` as the renderer's lights are told
/// of it, as rough as is said.
fn described(surface: PbrInput, head_on: HeadOn, perceptual_roughness: f32) -> lighting::LightingInput {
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
    input.F0_dielectric = head_on.dielectric;
    input.F0_metallic = head_on.metallic;
    let NdotV = max(dot(surface.N, surface.V), 0.0001);
    input.F_ab = lighting::F_AB(perceptual_roughness, NdotV);
    input.layers[LAYER_BASE].N = surface.N;
    input.layers[LAYER_BASE].R = reflect(-surface.V, surface.N);
    input.layers[LAYER_BASE].NdotV = NdotV;
    input.layers[LAYER_BASE].perceptual_roughness = perceptual_roughness;
    input.layers[LAYER_BASE].roughness = lighting::perceptualRoughnessToRoughness(perceptual_roughness);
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

/// What the lamps, the spots and the suns give a surface described as `input`
/// that faces `N` and is in their shadows if it `takes` any.
fn from_lamps(
    surface: PbrInput,
    ranges: clustering::ClusterableObjectIndexRanges,
    input: ptr<function, lighting::LightingInput>,
    N: vec3<f32>,
    takes: bool,
) -> vec3<f32> {
    let P = (*input).P;
    var light = vec3(0.0);
    for (var i = ranges.first_point_light_index_offset; i < ranges.first_spot_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        // Black is a lamp that only has a shadow map, for a rectangle.
        if all(view_bindings::clustered_lights.data[light_id].color_inverse_square_range.rgb == vec3(0.0)) {
            continue;
        }
        var given = lighting::point_light(light_id, input, true, true);
        let casts = (view_bindings::clustered_lights.data[light_id].flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) != 0u;
        if takes && casts && any(given > vec3(0.0)) {
            given *= soft::of_lamp(light_id, false, P, N, surface.frag_coord.xy);
        }
        light += given;
    }
    for (var i = ranges.first_spot_light_index_offset; i < ranges.first_rect_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        var given = lighting::spot_light(light_id, input, true);
        let casts = (view_bindings::clustered_lights.data[light_id].flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) != 0u;
        if takes && casts && any(given > vec3(0.0)) {
            given *= soft::of_lamp(light_id, true, P, N, surface.frag_coord.xy);
        }
        light += given;
    }
    let view_z = (view_bindings::view.view_from_world * surface.world_position).z;
    for (var i = 0u; i < view_bindings::lights.n_directional_lights; i++) {
        var given = lighting::directional_light(i, input, true);
        let casts = (view_bindings::lights.directional_lights[i].flags & DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) != 0u;
        if takes && casts && any(given > vec3(0.0)) {
            given *= soft::of_sun(i, P, N, view_z, surface.frag_coord.xy);
        }
        light += given;
    }
    return light;
}

/// What the rectangles give a surface as `from_lamps` is told of it, which
/// mirrors so much of what comes `along` it.
fn from_rectangles(
    surface: PbrInput,
    ranges: clustering::ClusterableObjectIndexRanges,
    input: lighting::LightingInput,
    N: vec3<f32>,
    takes: bool,
    along: f32,
) -> vec3<f32> {
    var light = vec3(0.0);
@if(AREA_LIGHT_LUTS)
    for (var i = ranges.first_rect_light_index_offset; i < ranges.first_reflection_probe_index_offset; i++) {
        let shape = lighting::unpack_clustered_rect_light(clustering::get_clusterable_object_id(i));
        var given = rectangle::given(shape, input, along);
        if takes && any(given > vec3(0.0)) {
            given *= soft::of_rectangle(shape, ranges, input.P, N, surface.frag_coord.xy);
        }
        light += given;
    }
    return light;
}

/// How much a surface mirrors of the light that comes along it: all, but for
/// one that is described as mirroring next to nothing.
fn mirrored_along(surface: PbrInput, head_on: HeadOn) -> f32 {
    let mirrored = mix(head_on.dielectric, head_on.metallic, surface.material.metallic);
    // As the renderer has it for every light but a rectangle.
    return saturate(dot(mirrored, vec3(50.0 * 0.33)));
}

/// What a surface gets of its surroundings, with what it scatters and what it
/// mirrors each weighed as the scene says. The renderer hands the two weights
/// over as the colour of its own ambient light, which nothing here adds. A
/// weight of one is not multiplied by, for that rounds the sum anew. With
/// `mirrored_alone` what it scatters is left out.
@if(ENVIRONMENT_MAP)
fn surroundings(
    input: ptr<function, lighting::LightingInput>,
    ranges: ptr<function, clustering::ClusterableObjectIndexRanges>,
    mirrored_alone: bool,
) -> environment_map::EnvironmentMapLight {
    var around = environment_map::environment_map_light(input, ranges, mirrored_alone);
    let weights = view_bindings::lights.ambient_color.rg;
    if any(weights != vec2(1.0)) {
        around.diffuse *= weights.x;
        around.specular *= weights.y;
    }
    return around;
}

/// What surrounds the scene, as a surface scatters it and mirrors it.
fn from_surroundings(
    surface: PbrInput,
    given: clustering::ClusterableObjectIndexRanges,
    described: lighting::LightingInput,
) -> vec3<f32> {
    var light = vec3(0.0);
@if(ENVIRONMENT_MAP) {
    var input = described;
    var ranges = given;
    @if(STANDARD_MATERIAL_ANISOTROPY)
    pbr_functions::bend_normal_for_anisotropy(&input);
    let around = surroundings(&input, &ranges, false);
    light = around.diffuse * surface.diffuse_occlusion + around.specular * surface.specular_occlusion;
@if(STANDARD_MATERIAL_DIFFUSE_TRANSMISSION) {
    var behind = described_behind(surface);
    let color = behind.diffuse_color;
    behind.diffuse_color = vec3(1.0);
    behind.F0_dielectric = vec3(1.0);
    behind.layers[LAYER_BASE].R = -surface.V;
    light += surroundings(&behind, &ranges, false).diffuse * color;
}
}
    return light;
}

/// The light a surface that mirrors so much `head_on` sends to the viewer,
/// exposed as the frame is, and how much it covers.
fn lit(surface: PbrInput, head_on: HeadOn) -> vec4<f32> {
    let material = surface.material;
    let ranges = reaching(surface);
    let takes = (surface.flags & MESH_FLAGS_SHADOW_RECEIVER_BIT) != 0u;
    var input = described(surface, head_on, material.perceptual_roughness);

    var light = from_surroundings(surface, ranges, input);
    light += from_rectangles(surface, ranges, input, surface.world_normal, takes, mirrored_along(surface, head_on));
    // workaround: the renderer squares a roughness into the width of a shine,
    // and squares it once more where the shine is drawn out, which leaves it a
    // hair wide. The root takes one square back for the lights whose shine is
    // drawn out, which what surrounds the scene and a rectangle are not among.
    @if(STANDARD_MATERIAL_ANISOTROPY)
    input = described(surface, head_on, sqrt(material.perceptual_roughness));
    light += from_lamps(surface, ranges, &input, surface.world_normal, takes);

@if(STANDARD_MATERIAL_DIFFUSE_TRANSMISSION) {
    let takes_behind = takes && (surface.flags & MESH_FLAGS_TRANSMITTED_SHADOW_RECEIVER_BIT) != 0u;
    var behind = described_behind(surface);
    light += from_lamps(surface, ranges, &behind, -surface.world_normal, takes_behind);
    light += from_rectangles(surface, ranges, behind, -surface.world_normal, takes_behind, 1.0);
}

    var own = material.emissive.rgb * material.base_color.a;
    @if(STANDARD_MATERIAL_CLEARCOAT)
    own *= 1.0 - material.clearcoat * lighting::F_Schlick(0.04, 1.0, input.layers[LAYER_CLEARCOAT].NdotV);
    own *= mix(1.0, view_bindings::view.exposure, material.emissive.a);
    return vec4(light * view_bindings::view.exposure + own, material.base_color.a);
}
