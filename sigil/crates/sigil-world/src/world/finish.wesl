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

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var surface = pbr_input_from_standard_material(in, is_front);
    surface.material.base_color = alpha_discard(
        surface.material.flags,
        surface.material.alpha_cutoff,
        surface.material.base_color,
    );
    var color = apply_pbr_lighting(surface);

    @if(SHEEN)
    color = sheen::cover(surface, in.instance_index, color);

    // The surface's own light is whole here: lit, exposed and not yet
    // brought into range. A stage that adds what is not the surface's own
    // goes between this line and the next.

    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(surface, color);
    return out;
}
