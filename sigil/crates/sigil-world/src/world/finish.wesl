//! A lit surface drawn with what the renderer's material leaves out, and
//! with what its lighting has wrong put right.
//!
//! The stages are the renderer's, in its order, with those that are added
//! between its lighting and what it does to a colour that is lit.

import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{
        alpha_discard, apply_pbr_lighting, main_pass_post_lighting_processing, winding_corrected_front_facing,
    },
    pbr_types::{PbrInput, STANDARD_MATERIAL_FLAGS_DOUBLE_SIDED_BIT},
};
import package::world::mirrored;
import package::world::soft;

@if(SHEEN)
import package::world::sheen;

@if(THROUGH)
import package::world::through;
@if(THROUGH)
import bevy_pbr::render::pbr_types::{
    STANDARD_MATERIAL_FLAGS_ALPHA_MODE_MASK, STANDARD_MATERIAL_FLAGS_ALPHA_MODE_OPAQUE,
    STANDARD_MATERIAL_FLAGS_ALPHA_MODE_RESERVED_BITS,
};
@if(THROUGH && THROUGH_IN_RANGE)
import bevy_core_pipeline::tonemapping::tone_mapping;
@if(THROUGH && THROUGH_IN_RANGE)
import bevy_pbr::render::mesh_view_bindings::view;

// workaround: the back of a double sided surface faces the other way from its
// front, and the renderer turns it round only where the mesh says nothing of
// which way its texture runs. Where it does, the renderer turns what a normal
// map says, and nothing else: with no such map the back is lit as the front
// is, and a clear coat is whichever there is.
@if(VERTEX_TANGENTS || STANDARD_MATERIAL_NORMAL_MAP)
fn turned_round(given: PbrInput, is_front: bool) -> PbrInput {
    var surface = given;
    let double_sided = (surface.material.flags & STANDARD_MATERIAL_FLAGS_DOUBLE_SIDED_BIT) != 0u;
    if double_sided && !winding_corrected_front_facing(surface.flags, is_front) {
        surface.world_normal = -surface.world_normal;
        surface.clearcoat_N = -surface.clearcoat_N;
        @if(!VERTEX_TANGENTS || !STANDARD_MATERIAL_NORMAL_MAP)
        surface.N = -surface.N;
    }
    return surface;
}

/// The way a surface faces, or as near to it as is seen from `V`. At the edge
/// of what is seen of a body, the way it faces between the points of its mesh
/// is carried past what can be seen, and a surface that faced away would
/// mirror what is on the wrong side of it: a mirror ball would be edged with
/// specks. `side` is the way the triangle itself faces, and a surface that is
/// described as facing the other way from it is left as it is described.
fn toward(V: vec3<f32>, N: vec3<f32>, side: vec3<f32>) -> vec3<f32> {
    let facing = dot(N, V);
    if facing >= 0.0 || dot(N, side) <= 0.0 {
        return N;
    }
    return normalize(N - V * facing);
}

// workaround: the renderer lights a surface from a rectangle in axes it lays
// along the surface toward the viewer, and a surface seen straight on has no
// such direction: its light comes out as no number at all, over the whole of
// a sheet that faces an orthographic camera. Turned aside by a hair, less
// than what is mirrored in it moves by, a direction it is seen from always
// has one.
fn seen_aside(V: vec3<f32>, N: vec3<f32>) -> vec3<f32> {
    let across = V - N * dot(V, N);
    if dot(across, across) > 1.0e-10 {
        return V;
    }
    let along = cross(N, select(vec3(0.0, 1.0, 0.0), vec3(1.0, 0.0, 0.0), abs(N.y) > 0.9));
    return normalize(V + normalize(along) * 2.0e-5);
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var surface = pbr_input_from_standard_material(in, is_front);
    let across = cross(dpdx(in.world_position.xyz), dpdy(in.world_position.xyz));
    let side = across * sign(dot(across, surface.V));
    surface.material.base_color = alpha_discard(
        surface.material.flags,
        surface.material.alpha_cutoff,
        surface.material.base_color,
    );

    @if(VERTEX_TANGENTS || STANDARD_MATERIAL_NORMAL_MAP)
    surface = turned_round(surface, is_front);
    surface.N = toward(surface.V, surface.N, side);
    surface.V = seen_aside(surface.V, surface.N);
@if(STANDARD_MATERIAL_CLEARCOAT) {
    surface.clearcoat_N = toward(surface.V, surface.clearcoat_N, side);
    surface.V = seen_aside(surface.V, surface.clearcoat_N);
}

    var color: vec4<f32>;
    @if(STANDARD_MATERIAL_ANISOTROPY)
    var drawn_out = surface;
@if(STANDARD_MATERIAL_ANISOTROPY) {
    // workaround: the renderer squares a roughness into the width of a shine,
    // and squares it once more where the shine is drawn out, which leaves it a
    // hair wide. The root takes one square back for the lights whose shine is
    // drawn out. What surrounds the scene is left out with them, and added as
    // rough as the surface is.
    drawn_out.material.perceptual_roughness = sqrt(surface.material.perceptual_roughness);
    drawn_out.diffuse_occlusion = vec3(0.0);
    drawn_out.specular_occlusion = 0.0;
    color = apply_pbr_lighting(drawn_out);
    color += vec4(mirrored::surroundings(surface), 0.0);
    color += vec4(mirrored::rectangles_as_rough(surface, drawn_out), 0.0);
}
@else {
    color = apply_pbr_lighting(surface);
}
    var lit = color.rgb - mirrored::beyond_specular(surface);
@if(STANDARD_MATERIAL_ANISOTROPY) {
    lit += soft::exchanged(drawn_out, surface);
}
@else {
    lit += soft::exchanged(surface, surface);
}
    color = vec4(max(lit, vec3(0.0)), color.a);

    @if(SHEEN)
    color = sheen::cover(surface, in.instance_index, color);

    // The surface's own light is whole here: lit, exposed and not yet
    // brought into range. What is seen through it already is in range where
    // the frame is, so it is added after the curve, which a surface that is
    // seen through draws here and any other in the renderer's last stage.
    @if(THROUGH && THROUGH_IN_RANGE)
    color = tone_mapping(color, view.color_grading);
@if(THROUGH) {
    var under = 1.0;
    @if(SHEEN)
    under = sheen::left_under(surface, in.instance_index);
    let seen = through::seen(surface, under);
    let mode = surface.material.flags & STANDARD_MATERIAL_FLAGS_ALPHA_MODE_RESERVED_BITS;
    // One that is blended has its coverage from its own alpha.
    let whole = mode == STANDARD_MATERIAL_FLAGS_ALPHA_MODE_OPAQUE || mode == STANDARD_MATERIAL_FLAGS_ALPHA_MODE_MASK;
    color = vec4(color.rgb + seen.light, select(color.a, 1.0 - seen.open, whole));
}

    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(surface, color);
    return out;
}
