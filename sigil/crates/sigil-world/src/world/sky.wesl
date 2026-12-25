// The surroundings seen where no object is: a sheet over the whole frame,
// as far off as a view goes, that shows at each point what the panorama has
// in the direction seen there.

import bevy_pbr::render::mesh_view_bindings::view;
@if(TONEMAP_IN_SHADER) import bevy_core_pipeline::tonemapping::tone_mapping;
@if(TONEMAP_IN_SHADER && DEBAND_DITHER) import bevy_core_pipeline::tonemapping::screen_space_dither;
@if(TONEMAP_IN_SHADER && DEBAND_DITHER) import bevy_render::maths::powsafe;

@if(ENCODED) import bevy_render::color_operations::linear_rgb_to_srgb;

struct Turned {
    // The cosine and the sine of how far the surroundings are turned.
    turn: vec2<f32>,
    brightness: f32,
}

@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> turned: Turned;
@group(constants::MATERIAL_BIND_GROUP) @binding(1) var surroundings: texture_cube<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(2) var surroundings_sampler: sampler;

struct Seen {
    @builtin(position) at: vec4<f32>,
    @location(0) direction: vec3<f32>,
}

@vertex
fn vertex(@location(0) corner: vec3<f32>) -> Seen {
    var direction = vec3<f32>(0.0, 0.0, -1.0);
    // A view with no perspective looks the same way at every point.
    if (view.clip_from_view[3].w != 1.0) {
        let near = view.view_from_clip * vec4<f32>(corner.xy, 1.0, 1.0);
        direction = near.xyz / near.w;
    }
    var seen: Seen;
    // Nothing is further off than a depth of 0.
    seen.at = vec4<f32>(corner.xy, 0.0, 1.0);
    seen.direction = (view.world_from_view * vec4<f32>(direction, 0.0)).xyz;
    return seen;
}

@fragment
fn fragment(seen: Seen) -> @location(0) vec4<f32> {
    let way = seen.direction;
    let turn = turned.turn;
    // The direction as it is before the surroundings are turned. The z of a
    // cube map points the other way from the scene's.
    let unturned = vec3<f32>(turn.x * way.x - turn.y * way.z, way.y, -(turn.y * way.x + turn.x * way.z));
    let light = textureSample(surroundings, surroundings_sampler, unturned).rgb;
    var shown = vec4<f32>(light * turned.brightness * view.exposure, 1.0);
@if(TONEMAP_IN_SHADER) {
    shown = tone_mapping(shown, view.color_grading);
}
@if(TONEMAP_IN_SHADER && DEBAND_DITHER) {
    // The noise is added to the colour as it is encoded.
    shown = vec4<f32>(powsafe(powsafe(shown.rgb, 1.0 / 2.2) + screen_space_dither(seen.at.xy), 2.2), 1.0);
}
@if(ENCODED)
    shown = vec4<f32>(linear_rgb_to_srgb(shown.rgb), shown.a);
    return shown;
}
