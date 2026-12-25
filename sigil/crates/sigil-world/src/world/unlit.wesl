//! A surface that is not lit, of a body in a colour of its own: the stages
//! the renderer has for one that is not lit, with that colour.

import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{alpha_discard, main_pass_post_lighting_processing},
};
import package::world::colored;

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var surface = pbr_input_from_standard_material(in, is_front);
    surface.material.base_color = alpha_discard(
        surface.material.flags,
        surface.material.alpha_cutoff,
        surface.material.base_color * colored::color_of(in.instance_index),
    );
    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(surface, surface.material.base_color);
    return out;
}
