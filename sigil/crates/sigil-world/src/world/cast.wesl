//! What a body puts into the shadow map of a light: all of it but what lies
//! within a ball the light comes from, which is not in its way.
//!
//! The near side of a map would cut such a body off by itself, but it is a flat
//! one, and what lies just outside the ball at the corner of a map is nearer
//! along the map than what lies within it at the middle. The renderer's
//! `RenderLayers` leave a body out of the map of a light whole or not at all, when
//! it looks for what each light sees, before any of it is drawn. What holds a bulb
//! and reaches into the light lies partly within the ball: left in, it would shade
//! all that is behind the part within, and left out, the part outside would cast
//! no shadow.
//!
//! Where glass asks how deep the frame is, the camera's view of the bodies comes
//! this way too. It is then without what lies as near to the camera as the corners
//! of its near side do.

import bevy_pbr::{
    prepass::io::VertexOutput,
    render::{mesh_view_bindings::view, pbr_prepass_functions::prepass_sample_color_and_alpha_discard},
};

@if(COLORED && MAY_DISCARD)
import bevy_pbr::render::{
    mesh_bindings::mesh, pbr_bindings, pbr_prepass_functions::prepass_alpha_discard,
    pbr_types::STANDARD_MATERIAL_FLAGS_BASE_COLOR_TEXTURE_BIT,
};
@if(COLORED && MAY_DISCARD)
import package::world::colored;
@if(COLORED && MAY_DISCARD && BINDLESS)
import bevy_pbr::render::pbr_bindings::material_indices;
@if(COLORED && MAY_DISCARD && BINDLESS)
import bevy_render::bindless::{bindless_samplers_filtering, bindless_textures_2d};

/// Leaves out what is not there of a body in a colour of its own. The
/// renderer's function for this starts from the colour of the material and ends
/// with the choice, so what stands between, the texture, is read here.
@if(COLORED && MAY_DISCARD)
fn leave_out(in: VertexOutput) {
@if(BINDLESS)
    let slot = mesh[in.instance_index].material_and_lightmap_bind_group_slot & 0xffffu;
@if(BINDLESS)
    let material = pbr_bindings::material_array[material_indices[slot].material];
@if(!BINDLESS)
    let material = pbr_bindings::material;
    var color = colored::color_of(in.instance_index);
@if(VERTEX_UVS) {
    if (material.flags & STANDARD_MATERIAL_FLAGS_BASE_COLOR_TEXTURE_BIT) != 0u {
        let uv = (material.uv_transform * vec3(in.uv, 1.0)).xy;
@if(BINDLESS)
        color *= textureSampleBias(
            bindless_textures_2d[material_indices[slot].base_color_texture],
            bindless_samplers_filtering[material_indices[slot].base_color_sampler],
            uv,
            view.mip_bias,
        );
@if(!BINDLESS)
        color *= textureSampleBias(pbr_bindings::base_color_texture, pbr_bindings::base_color_sampler, uv, view.mip_bias);
    }
}
    prepass_alpha_discard(material.flags, material.alpha_cutoff, color);
}

@fragment
fn fragment(in: VertexOutput) {
    let projection = view.clip_from_view;
    // A sun, whose maps have no perspective, is no ball.
    if projection[2].w != 0.0 {
        // The near side is as far off as the corners of a map that size lie on
        // the ball.
        let corner = vec3(1.0 / projection[0].x, 1.0 / projection[1].y, 1.0);
        if distance(in.world_position.xyz, view.world_position) < projection[3].z * length(corner) {
            discard;
        }
    }
@if(COLORED && MAY_DISCARD)
    leave_out(in);
@else
    prepass_sample_color_and_alpha_discard(in);
}
