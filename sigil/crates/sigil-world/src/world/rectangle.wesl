//! What a surface is given by a rectangle of light or by a disc of light: what
//! it scatters and what it mirrors of the whole of it.
//!
//! The way is the renderer's own, linearly transformed cosines by Heitz and
//! others, read from its tables and gone round by its `ltc_integrate_edge`. Its
//! `rect_light` does not serve, since it has every surface mirror all of what
//! comes along it, one that is described as mirroring nothing too. Nor does
//! `ltc_integrate_quad` under that, which gives what `filled` does: it keeps the
//! corners, and those that are above the surface, in arrays that it goes through
//! by a number worked out on the way. A graphics device keeps such arrays in
//! memory and not in registers. Here each side is gone round by name, and no
//! corner is kept.
//!
//! The renderer has no disc of light. One is handed over as the square round it,
//! which says that it is round by a height less than nothing, and is gone
//! round as a shape of many sides that is as large as it.

import bevy_pbr::render::{
    mesh_view_bindings as view_bindings,
    mesh_view_types::RectLight,
    pbr_lighting as lighting,
    pbr_lighting::LAYER_BASE,
};

import bevy_render::maths::PI;

@if(STANDARD_MATERIAL_CLEARCOAT)
import bevy_pbr::render::pbr_lighting::LAYER_CLEARCOAT;

/// What a rectangle gives a surface, before the frame's exposure. `along` is
/// how much the surface mirrors of what comes along it.
fn given(rectangle: RectLight, input: lighting::LightingInput, along: f32) -> vec3<f32> {
    let way = rectangle.position - input.P;
    // It lights from one face.
    if dot(cross(rectangle.up, rectangle.right), way) >= 0.0 {
        return vec3(0.0);
    }
    let across = rectangle.right * rectangle.width * 0.5;
    let up = rectangle.up * rectangle.height * 0.5;
    let corners = mat4x3(way + across - up, way - across - up, way - across + up, way + across + up);
    let falloff = lighting::getRangeFalloff(dot(way, way), 1.0 / max(rectangle.range * rectangle.range, 0.0001));

    let layer = input.layers[LAYER_BASE];
    let weights = lobe(layer.perceptual_roughness, layer.NdotV, 1);
    let F0 = mix(input.F0_dielectric, input.F0_metallic, input.metallic);
    let mirrored = filled(corners, is_round(rectangle), layer.N, input.V, lobe(layer.perceptual_roughness, layer.NdotV, 0))
        * (F0 * weights.x + (1.0 - F0) * weights.y * along);
    let scattered = input.diffuse_color * filled(corners, is_round(rectangle), layer.N, input.V, vec4(1.0, 0.0, 0.0, 1.0));
    var light = mirrored + scattered;
@if(STANDARD_MATERIAL_CLEARCOAT) {
    let coat = input.layers[LAYER_CLEARCOAT];
    let coat_weights = lobe(coat.perceptual_roughness, coat.NdotV, 1);
    let weight = input.clearcoat_strength * (0.04 * coat_weights.x + 0.96 * coat_weights.y);
    let coated = filled(corners, is_round(rectangle), coat.N, input.V, lobe(coat.perceptual_roughness, coat.NdotV, 0)) * weight;
    light = (mirrored * (1.0 - weight) + scattered) * (1.0 - weight) + coated;
}
    return light * rectangle.color.rgb * falloff;
}

/// What a layer of a surface does with the light of a rectangle, from one of
/// two tables: how its lobe is drawn out, and how much it mirrors head on and
/// along itself.
fn lobe(perceptual_roughness: f32, NdotV: f32, table: i32) -> vec4<f32> {
    let place = vec2(perceptual_roughness, sqrt(1.0 - NdotV)) * (63.0 / 64.0) + 0.5 / 64.0;
    return textureSampleLevel(view_bindings::area_light_luts, view_bindings::area_light_luts_sampler, place, table, 0.0);
}

/// The sides of a rectangle gone round so far: what they come to, and where
/// one went under the surface and one came up.
struct Round {
    sum: f32,
    under: vec3<f32>,
    out: vec3<f32>,
}

fn is_round(light: RectLight) -> bool {
    return light.height < 0.0;
}

/// How much of what is above a surface a light fills, as a lobe weighs it: a
/// rectangle with these `corners`, or if it `is_round` the disc within them.
fn filled(corners: mat4x3<f32>, is_round: bool, N: vec3<f32>, V: vec3<f32>, drawn_out: vec4<f32>) -> f32 {
    let along = normalize(V - N * dot(V, N));
    let straight = mat3x3(vec3(drawn_out.x, 0.0, drawn_out.y), vec3(0.0, 1.0, 0.0), vec3(drawn_out.z, 0.0, drawn_out.w));
    let turned = straight * transpose(mat3x3(along, -cross(N, along), N)) * corners;
    if is_round {
        return filled_round((turned[0] + turned[2]) * 0.5, (turned[0] - turned[1]) * 0.5, (turned[3] - turned[0]) * 0.5);
    }
    let lowest = min(min(turned[0].z, turned[1].z), min(turned[2].z, turned[3].z));
    if lowest >= 0.0 {
        let a = normalize(turned[0]);
        let b = normalize(turned[1]);
        let c = normalize(turned[2]);
        let d = normalize(turned[3]);
        return lighting::ltc_integrate_edge(a, b) + lighting::ltc_integrate_edge(b, c)
            + lighting::ltc_integrate_edge(c, d) + lighting::ltc_integrate_edge(d, a);
    }
    if max(max(turned[0].z, turned[1].z), max(turned[2].z, turned[3].z)) < 0.0 {
        return 0.0;
    }
    var round: Round;
    side(turned[0], turned[1], &round);
    side(turned[1], turned[2], &round);
    side(turned[2], turned[3], &round);
    side(turned[3], turned[0], &round);
    return round.sum + lighting::ltc_integrate_edge(round.under, round.out);
}

/// How many sides a disc of light is gone round by. With as many a mirror shows
/// it round.
const SIDES: u32 = 48;
/// How far a corner of a shape of so many sides is from its middle, where the
/// disc that is as large reaches one.
const CORNER: f32 = 1.0014303;

/// As `filled`, for a disc by its middle and by how far it reaches from there two ways.
fn filled_round(middle: vec3<f32>, across: vec3<f32>, up: vec3<f32>) -> f32 {
    var round: Round;
    var last = middle + across * CORNER;
    for (var i = 1u; i <= SIDES; i++) {
        let turn = f32(i) * (2.0 * PI / f32(SIDES));
        // `up` points down, by the height that is less than nothing.
        let next = middle + (across * cos(turn) + up * sin(turn)) * CORNER;
        side(last, next, &round);
        last = next;
    }
    return round.sum + lighting::ltc_integrate_edge(round.under, round.out);
}

fn side(a: vec3<f32>, b: vec3<f32>, round: ptr<function, Round>) {
    if a.z < 0.0 && b.z < 0.0 {
        return;
    }
    var start = normalize(a);
    var end = normalize(b);
    if a.z < 0.0 || b.z < 0.0 {
        let met = normalize(mix(a, b, a.z / (a.z - b.z)));
        if a.z < 0.0 {
            start = met;
            (*round).out = met;
        } else {
            end = met;
            (*round).under = met;
        }
    }
    (*round).sum += lighting::ltc_integrate_edge(start, end);
}
