//! What a body puts into the shadow map of a light: all of it but what lies
//! within a ball the light comes from, which is not in its way.
//!
//! The near side of a map would cut such a body off by itself, but it is a flat
//! one, and what lies just outside the ball at the corner of a map is nearer
//! along the map than what lies within it at the middle.

import bevy_pbr::{
    prepass::io::VertexOutput,
    render::{mesh_view_bindings::view, pbr_prepass_functions::prepass_sample_color_and_alpha_discard},
};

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
    prepass_sample_color_and_alpha_discard(in);
}
