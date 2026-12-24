//! Sheen: the soft shine of fibres that stand on a surface, seen along it.
//!
//! The lobe is Charlie's distribution, of fibres spread about the direction
//! they stand in, with the shadowing that was made with it. The Khronos
//! sample renderer has the same two. three.js and Filament's cloth put a
//! cheaper visibility with the distribution, Neubelt's, and that sends back
//! more light than it is given wherever a surface of middling roughness is
//! seen along itself; this one does so only for the smoothest, where the
//! lobe is brought down to what it was given.
//!
//! How much a sheen sends back in all is what the surface under it does not
//! get. Khronos and Filament read that from a texture and three.js from a
//! short fit. A texture is one more thing for every material to have a place
//! for, sheen or none, and a fit this short is off by more than an eye
//! allows a white cloth, so here it is a small table in the shader.
//!
//! Filament dims what is under the sheen by where it is seen from alone.
//! Light that comes in along the surface is then sent back by both. Khronos
//! goes by whichever sends back more of where the light is seen from and
//! where it came from, and so does this for the light a surface scatters.
//! What a surface mirrors leaves as far off its normal as it came in, and
//! for that the two are one.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_bindings::mesh,
    mesh_types::MESH_FLAGS_SHADOW_RECEIVER_BIT,
    mesh_view_bindings as view_bindings,
    mesh_view_types::{
        DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT, POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT,
        POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE, RectLight,
    },
    pbr_functions,
    pbr_lighting as lighting,
    pbr_lighting::LAYER_BASE,
    pbr_types::PbrInput,
    shadows,
};
import bevy_render::maths::{PI, orthonormalize};

@if(ENVIRONMENT_MAP)
import bevy_pbr::light_probe::environment_map;

@if(STANDARD_MATERIAL_CLEARCOAT)
import bevy_pbr::render::pbr_lighting::LAYER_CLEARCOAT;

/// Red, green and blue, and how rough the sheen is.
struct Sheen {
    color_roughness: vec4<f32>,
}

@if(BINDLESS) {
@group(constants::MATERIAL_BIND_GROUP) @binding(100) var<storage> sheen_places: array<u32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(101) var<storage> sheens: array<Sheen>;
}
@else {
@group(constants::MATERIAL_BIND_GROUP) @binding(50) var<uniform> sheen: Sheen;
}

fn sheen_of(instance: u32) -> Sheen {
@if(BINDLESS) {
    let slot = mesh[instance].material_and_lightmap_bind_group_slot & 0xffffu;
    return sheens[sheen_places[slot]];
}
@else {
    return sheen;
}
}

/// The least rough a sheen is drawn. Under it the lobe is a line along the
/// edge of a body thinner than a pixel of one.
const SMOOTHEST: f32 = 0.1;

/// How much of the light that comes to a white sheen from every side it
/// sends one way: the lobe times the cosine of the light's angle, summed
/// over every direction of the light. There is a row of two for each tenth
/// of roughness from the first, and along it the square root of the cosine
/// of the angle seen from goes from 0 to 1 in sevenths.
const SENT: array<vec4<f32>, 20> = array(
    vec4(2.128, 1.615, 0.667, 0.170), vec4(0.020, 0.001, 0.000, 0.000),
    vec4(1.183, 1.048, 0.638, 0.318), vec4(0.122, 0.031, 0.003, 0.000),
    vec4(0.902, 0.849, 0.594, 0.366), vec4(0.196, 0.083, 0.023, 0.001),
    vec4(0.800, 0.779, 0.585, 0.401), vec4(0.250, 0.134, 0.055, 0.009),
    vec4(0.775, 0.772, 0.603, 0.440), vec4(0.300, 0.183, 0.094, 0.027),
    vec4(0.793, 0.799, 0.640, 0.484), vec4(0.348, 0.229, 0.134, 0.054),
    vec4(0.833, 0.844, 0.686, 0.531), vec4(0.394, 0.273, 0.172, 0.085),
    vec4(0.879, 0.891, 0.730, 0.572), vec4(0.434, 0.310, 0.207, 0.116),
    vec4(0.909, 0.921, 0.757, 0.599), vec4(0.461, 0.337, 0.234, 0.143),
    vec4(0.901, 0.914, 0.755, 0.602), vec4(0.470, 0.351, 0.251, 0.164),
);

fn sent_at(row: u32, column: u32) -> f32 {
    return SENT[row * 2u + column / 4u][column % 4u];
}

/// How much of the light from every side a white sheen sends toward a
/// direction whose cosine is `cosine`. By the lobe's symmetry it is also how
/// much it sends every way of the light that comes from there.
fn sent(roughness: f32, cosine: f32) -> f32 {
    let row = clamp(roughness * 10.0 - 1.0, 0.0, 9.0);
    let column = sqrt(saturate(cosine)) * 7.0;
    let upper = min(u32(row), 8u);
    let left = min(u32(column), 6u);
    let across = column - f32(left);
    return mix(
        mix(sent_at(upper, left), sent_at(upper, left + 1u), across),
        mix(sent_at(upper + 1u, left), sent_at(upper + 1u, left + 1u), across),
        row - f32(upper),
    );
}

/// Charlie's distribution: how many of the fibres stand so that they send
/// light from one direction to the other, whose middle `NdotH` is of.
fn distribution(alpha: f32, NdotH: f32) -> f32 {
    let sine_squared = max(1.0 - NdotH * NdotH, 0.0078125);
    return (2.0 + 1.0 / alpha) * pow(sine_squared, 0.5 / alpha) / (2.0 * PI);
}

/// How far fibres stand in the way of a direction, as a logarithm. The five
/// are the coefficients of the published fit, under the letters it gives them.
fn shadowing_curve(smoothness_squared: f32, cosine: f32) -> f32 {
    let a = mix(21.5473, 25.3245, smoothness_squared);
    let b = mix(3.82987, 3.32435, smoothness_squared);
    let c = mix(0.19823, 0.16801, smoothness_squared);
    let d = mix(-1.97760, -1.27393, smoothness_squared);
    let e = mix(-4.32054, -4.85967, smoothness_squared);
    return a / (1.0 + b * pow(cosine, c)) + d * cosine + e;
}

fn shadowing(alpha: f32, cosine: f32) -> f32 {
    let smoothness_squared = (1.0 - alpha) * (1.0 - alpha);
    if cosine < 0.5 {
        return exp(shadowing_curve(smoothness_squared, cosine));
    }
    return exp(2.0 * shadowing_curve(smoothness_squared, 0.5) - shadowing_curve(smoothness_squared, 1.0 - cosine));
}

/// A sheen at one point of a surface, seen from one direction.
struct Cloth {
    N: vec3<f32>,
    V: vec3<f32>,
    NdotV: f32,
    roughness: f32,
    /// How far the fibres stand in the way of the direction seen from.
    shadowed: f32,
    /// How much of the light from every side is sent there.
    sent: f32,
}

/// What a white sheen does with light from one direction.
struct Response {
    /// The light it sends to where it is seen from, for each unit that
    /// falls on the surface.
    shine: f32,
    /// How much more it takes from what is under it than it takes of light
    /// from every side.
    taken: f32,
}

fn respond(cloth: Cloth, L: vec3<f32>) -> Response {
    let NdotL = max(dot(cloth.N, L), 0.0001);
    let NdotH = saturate(dot(cloth.N, normalize(L + cloth.V)));
    let alpha = cloth.roughness * cloth.roughness;
    let visible = 1.0 / ((1.0 + shadowing(alpha, NdotL) + cloth.shadowed) * 4.0 * NdotL * cloth.NdotV);
    let sent_of_light = sent(cloth.roughness, NdotL);
    // A sheen that would send back more than all of the light is brought down
    // to all of it, by the same whichever way the light goes.
    let whole = max(1.0, max(sent_of_light, cloth.sent));
    return Response(
        distribution(alpha, NdotH) * visible / whole,
        max(min(sent_of_light, 1.0) - min(cloth.sent, 1.0), 0.0),
    );
}

/// The light a surface scatters and its sheen shines with, gathered over the
/// lights.
struct Gathered {
    shine: vec3<f32>,
    /// What is taken from the light the surface scatters.
    taken: vec3<f32>,
}

/// The light that falls on the surface from a lamp or a spot, on a unit that
/// faces it.
fn light_of_lamp(light_id: u32, to_light: vec3<f32>) -> vec3<f32> {
    let light = &view_bindings::clustered_lights.data[light_id];
    return (*light).color_inverse_square_range.rgb
        * lighting::getDistanceAttenuation(dot(to_light, to_light), (*light).color_inverse_square_range.w);
}

/// How much of a spot's light goes along `L`, which is toward the spot.
fn share_of_spot(light_id: u32, L: vec3<f32>) -> f32 {
    let light = &view_bindings::clustered_lights.data[light_id];
    let level = (*light).light_custom_data.xy;
    var along = vec3(level.x, sqrt(max(0.0, 1.0 - dot(level, level))), level.y);
    if ((*light).flags & POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE) != 0u {
        along.y = -along.y;
    }
    let share = saturate(dot(-along, L) * (*light).light_custom_data.z + (*light).light_custom_data.w);
    return share * share;
}

/// Gathers light of one direction: `light` is what falls on a unit that
/// faces it, after its shadows.
fn gather(
    gathered: ptr<function, Gathered>,
    cloth: Cloth,
    base: ptr<function, lighting::LightingInput>,
    coat: f32,
    L: vec3<f32>,
    light: vec3<f32>,
) {
    let facing = dot(cloth.N, L);
    if facing <= 0.0 {
        return;
    }
    let response = respond(cloth, L);
    var derived = lighting::derive_lighting_input(cloth.N, cloth.V, L);
    let through_coat = 1.0 - coat * lighting::F_Schlick(0.04, 1.0, derived.LdotH);
    (*gathered).shine += response.shine * facing * light;
    (*gathered).taken += response.taken * facing * light * through_coat
        * (*base).diffuse_color * lighting::Fd_Burley(base, &derived);
}

/// How many points along each side of a rectangle of light its light is
/// taken to come from.
const POINTS: u32 = 4u;

/// Gathers the light of a rectangle.
///
/// The renderer has the whole of what a rectangle gives a matte surface, and
/// tables for what one mirrors that are of another lobe than this. So the
/// amount is the renderer's, and what a sheen does with it is the mean of
/// what it does with light from points spread over the rectangle, each
/// counted by the light it gives.
fn gather_rectangle(
    gathered: ptr<function, Gathered>,
    cloth: Cloth,
    base: ptr<function, lighting::LightingInput>,
    coat: f32,
    P: vec3<f32>,
    light: RectLight,
) {
    let across = light.right * light.width * 0.5;
    let up = light.up * light.height * 0.5;
    let forward = cross(light.up, light.right);
    if dot(forward, P - light.position) <= 0.0 {
        return;
    }
    var shine = 0.0;
    var taken = 0.0;
    var total = 0.0;
    for (var i = 0u; i < POINTS * POINTS; i++) {
        let place = (vec2(f32(i % POINTS), f32(i / POINTS)) + 0.5) * 2.0 / f32(POINTS) - 1.0;
        let to_point = light.position + across * place.x + up * place.y - P;
        let L = normalize(to_point);
        let given = max(dot(cloth.N, L), 0.0) * max(dot(forward, -L), 0.0) / max(dot(to_point, to_point), 0.0001);
        if given > 0.0 {
            let response = respond(cloth, L);
            shine += response.shine * given;
            taken += response.taken * given;
            total += given;
        }
    }
    if total <= 0.0 {
        return;
    }
    let corners = array(
        light.position + across - up,
        light.position - across - up,
        light.position - across + up,
        light.position + across + up,
    );
    // The part of all a surface faces that the rectangle fills. It is the
    // same turned any way about the normal, and the renderer is given a way
    // that is never along it.
    let matte = mat3x3(1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0);
    let beside = orthonormalize(cloth.N)[0];
    let filled = max(lighting::ltc_integrate_quad(cloth.N, beside, P, matte, corners), 0.0);
    let to_middle = light.position - P;
    let falloff = lighting::getRangeFalloff(
        dot(to_middle, to_middle),
        1.0 / max(light.range * light.range, 0.0001),
    );
    let given = light.color.rgb * filled * falloff;
    (*gathered).shine += shine / total * PI * given;
    (*gathered).taken += taken / total * given * (*base).diffuse_color * (1.0 - coat * 0.04);
}

/// The light a white sheen sends to where it is seen from out of the
/// surroundings.
@if(ENVIRONMENT_MAP)
fn from_surroundings(
    surface: PbrInput,
    cloth: Cloth,
    ranges: ptr<function, clustering::ClusterableObjectIndexRanges>,
) -> vec3<f32> {
    // The renderer is asked what a perfect mirror as rough as the sheen
    // would show, which is the surroundings as it has blurred them for that.
    var mirror: lighting::LightingInput;
    mirror.P = surface.world_position.xyz;
    mirror.V = cloth.V;
    mirror.F0_dielectric = vec3(1.0);
    mirror.F0_metallic = vec3(1.0);
    mirror.F_ab = vec2(1.0, 0.0);
    mirror.layers[LAYER_BASE].N = cloth.N;
    mirror.layers[LAYER_BASE].R = reflect(-cloth.V, cloth.N);
    mirror.layers[LAYER_BASE].NdotV = cloth.NdotV;
    mirror.layers[LAYER_BASE].perceptual_roughness = cloth.roughness;
    mirror.layers[LAYER_BASE].roughness = cloth.roughness * cloth.roughness;
    @if(STANDARD_MATERIAL_CLEARCOAT)
    mirror.layers[LAYER_CLEARCOAT] = mirror.layers[LAYER_BASE];
    return environment_map::environment_map_light(&mirror, ranges, true).specular
        * min(cloth.sent, 1.0) * surface.specular_occlusion;
}

/// How rough a sheen is drawn.
fn drawn_roughness(sheen: Sheen) -> f32 {
    return clamp(sheen.color_roughness.w, SMOOTHEST, 1.0);
}

/// How strong a sheen is over what is under it. Each colour of that is dimmed
/// alike, so a coloured sheen leaves the colour of what is under it.
fn strength_of(sheen: Sheen) -> f32 {
    let color = sheen.color_roughness.rgb;
    return max(color.r, max(color.g, color.b));
}

/// How much a sheen leaves of the light from every side to what is under it.
fn left_under(surface: PbrInput, instance: u32) -> f32 {
    let sheen = sheen_of(instance);
    return 1.0 - strength_of(sheen) * min(sent(drawn_roughness(sheen), dot(surface.N, surface.V)), 1.0);
}

/// A lit surface with its sheen over it: `lit` is what the surface sends
/// with none.
fn cover(surface: PbrInput, instance: u32, lit: vec4<f32>) -> vec4<f32> {
    let sheen = sheen_of(instance);
    let color = sheen.color_roughness.rgb;
    let strength = strength_of(sheen);

    var cloth: Cloth;
    cloth.N = surface.N;
    cloth.V = surface.V;
    cloth.NdotV = clamp(dot(surface.N, surface.V), 0.0001, 1.0);
    cloth.roughness = drawn_roughness(sheen);
    cloth.shadowed = shadowing(cloth.roughness * cloth.roughness, cloth.NdotV);
    cloth.sent = sent(cloth.roughness, cloth.NdotV);

    // As much of the renderer's description of the surface as its scattering
    // of light goes by.
    let material = surface.material;
    var base: lighting::LightingInput;
    base.diffuse_color = pbr_functions::calculate_diffuse_color(
        material.base_color.rgb,
        material.metallic,
        material.specular_transmission,
        material.diffuse_transmission,
    );
    base.layers[LAYER_BASE].NdotV = cloth.NdotV;
    base.layers[LAYER_BASE].roughness = lighting::perceptualRoughnessToRoughness(material.perceptual_roughness);

    @if(STANDARD_MATERIAL_CLEARCOAT)
    let coat = material.clearcoat;
    @else
    let coat = 0.0;

    let P = surface.world_position;
    let shadowed = (surface.flags & MESH_FLAGS_SHADOW_RECEIVER_BIT) != 0u;
    let view_z = (view_bindings::view.view_from_world * P).z;
    let cluster = clustering::view_fragment_cluster_index(surface.frag_coord.xy, view_z, surface.is_orthographic);
    var ranges = clustering::unpack_clusterable_object_index_ranges(cluster);
    var gathered: Gathered;

    for (var i = ranges.first_point_light_index_offset; i < ranges.first_rect_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        let light = &view_bindings::clustered_lights.data[light_id];
        let is_spot = i >= ranges.first_spot_light_index_offset;
        let to_light = (*light).position_radius.xyz - P.xyz;
        let L = normalize(to_light);
        // A lamp that is a ball shines on a sheen as its middle does: the
        // lobe is wider than any ball that is not nearly touching.
        var given = light_of_lamp(light_id, to_light);
        if is_spot {
            given *= share_of_spot(light_id, L);
        }
        if shadowed && ((*light).flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) != 0u {
            if is_spot {
                given *= shadows::fetch_spot_shadow(
                    light_id,
                    P,
                    surface.world_normal,
                    (*light).shadow_map_near_z,
                    surface.frag_coord.xy,
                );
            } else {
                given *= shadows::fetch_point_shadow(light_id, P, surface.world_normal, surface.frag_coord.xy);
            }
        }
        gather(&gathered, cloth, &base, coat, L, given);
    }

    for (var i = 0u; i < view_bindings::lights.n_directional_lights; i++) {
        let light = &view_bindings::lights.directional_lights[i];
        var given = (*light).color.rgb;
        if shadowed && ((*light).flags & DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) != 0u {
            given *= shadows::fetch_directional_shadow(
                i,
                P,
                surface.world_normal,
                view_z,
                surface.frag_coord.xy,
            );
        }
        gather(&gathered, cloth, &base, coat, (*light).direction_to_light, given);
    }

    @if(AREA_LIGHT_LUTS)
    for (var i = ranges.first_rect_light_index_offset; i < ranges.first_reflection_probe_index_offset; i++) {
        let light = lighting::unpack_clustered_rect_light(clustering::get_clusterable_object_id(i));
        gather_rectangle(&gathered, cloth, &base, coat, P.xyz, light);
    }

    @if(ENVIRONMENT_MAP)
    gathered.shine += from_surroundings(surface, cloth, &ranges);

    var under = lit.rgb;
    var over = vec3(0.0);
    var through_coat = 1.0;
@if(STANDARD_MATERIAL_CLEARCOAT) {
    // A clear coat lies over the sheen. What it mirrors is found by lighting
    // it over a surface that sends nothing back, and is not dimmed.
    var bare = surface;
    bare.material.base_color = vec4(0.0, 0.0, 0.0, material.base_color.a);
    bare.material.metallic = 0.0;
    bare.material.reflectance = vec3(0.0);
    bare.material.emissive = vec4(0.0);
    bare.material.specular_transmission = 0.0;
    bare.material.diffuse_transmission = 0.0;
    over = pbr_functions::apply_pbr_lighting(bare).rgb;
    under -= over;
    let coat_NdotV = max(dot(surface.clearcoat_N, surface.V), 0.0001);
    through_coat -= coat * lighting::F_Schlick(0.04, 1.0, coat_NdotV);
}
    let exposure = view_bindings::view.exposure;
    under = under * (1.0 - strength * min(cloth.sent, 1.0)) - strength * gathered.taken * exposure;
    return vec4(
        max(under, vec3(0.0)) + color * gathered.shine * exposure * through_coat + over,
        lit.a,
    );
}
