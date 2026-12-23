//! A lit surface drawn with more than the renderer's material has.
//!
//! Only a material that asks for more is drawn with this; every other one
//! keeps the renderer's own shader. The stages are the renderer's, in its
//! order, with those that are added between its lighting and what it does to
//! a colour that is lit.

import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{alpha_discard, apply_pbr_lighting, main_pass_post_lighting_processing},
};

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

// workaround: the renderer lights a surface from a rectangle in axes it lays
// along the surface toward the viewer, and a surface seen straight on has no
// such direction: its light comes out as no number at all, over the whole of
// a sheet that faces an orthographic camera. Turned aside by a thousandth, a
// direction it is seen from always has one.
@if(RECTANGLES)
fn seen_aside(V: vec3<f32>, N: vec3<f32>) -> vec3<f32> {
    let across = V - N * dot(V, N);
    if dot(across, across) > 1.0e-6 {
        return V;
    }
    let along = cross(N, select(vec3(0.0, 1.0, 0.0), vec3(1.0, 0.0, 0.0), abs(N.y) > 0.9));
    return normalize(V + normalize(along) * 0.002);
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var surface = pbr_input_from_standard_material(in, is_front);
    surface.material.base_color = alpha_discard(
        surface.material.flags,
        surface.material.alpha_cutoff,
        surface.material.base_color,
    );

    @if(RECTANGLES)
    surface.V = seen_aside(surface.V, surface.N);
    @if(RECTANGLES && STANDARD_MATERIAL_CLEARCOAT)
    surface.V = seen_aside(surface.V, surface.clearcoat_N);

    var color = apply_pbr_lighting(surface);

    @if(SHEEN)
    color = sheen::cover(surface, in.instance_index, color);

    // The surface's own light is whole here: lit, exposed and not yet
    // brought into range. What is seen through it already is in range where
    // the frame is, so it is added after the curve, which a surface that is
    // seen through draws here and any other in the renderer's last stage.
    @if(THROUGH && THROUGH_IN_RANGE)
    color = tone_mapping(color, view.color_grading);
    @if(THROUGH) {
    let seen = through::seen(surface);
    let mode = surface.material.flags & STANDARD_MATERIAL_FLAGS_ALPHA_MODE_RESERVED_BITS;
    // One that is blended has its coverage from its own alpha.
    let whole = mode == STANDARD_MATERIAL_FLAGS_ALPHA_MODE_OPAQUE || mode == STANDARD_MATERIAL_FLAGS_ALPHA_MODE_MASK;
    color = vec4(color.rgb + seen.light, select(color.a, 1.0 - seen.open, whole));
    }

    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(surface, color);
    return out;
}
