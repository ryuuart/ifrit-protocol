//! A surface that is not lit: the stages the renderer has for one, with the
//! colour a body has of its own, and encoded where the frame holds that.

import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{alpha_discard, main_pass_post_lighting_processing},
};
@if(COLORED)
import package::world::colored;
@if(ENCODED)
import bevy_render::color_operations::linear_rgb_to_srgb;

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var surface = pbr_input_from_standard_material(in, is_front);
    @if(COLORED)
    surface.material.base_color *= colored::color_of(in.instance_index);
    surface.material.base_color = alpha_discard(
        surface.material.flags,
        surface.material.alpha_cutoff,
        surface.material.base_color,
    );
    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(surface, surface.material.base_color);
    @if(ENCODED)
    out.color = vec4(linear_rgb_to_srgb(out.color.rgb), out.color.a);
    return out;
}
