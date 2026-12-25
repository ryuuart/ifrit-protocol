//! The colour of a body that is one of many at places with colours of their
//! own, which its material leaves white. It is the body's mesh tag: a byte
//! each of red, green, blue and alpha, encoded as sRGB is.

import bevy_pbr::render::mesh_functions::get_tag;
import bevy_render::color_operations::srgb_to_linear_rgb;

fn color_of(instance: u32) -> vec4<f32> {
    let color = unpack4x8unorm(get_tag(instance));
    return vec4(srgb_to_linear_rgb(color.rgb), color.a);
}
