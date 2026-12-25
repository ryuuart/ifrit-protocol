//! What drawings say of the layers of a surface: how much there is of each at
//! every point, which way its clear coat faces, and the colour of its sheen.

import bevy_pbr::render::{
    forward_io::VertexOutput,
    mesh_bindings::mesh,
    mesh_view_bindings::view,
    pbr_functions,
    pbr_types::{PbrInput, STANDARD_MATERIAL_FLAGS_DOUBLE_SIDED_BIT},
};

@if(BINDLESS)
import bevy_render::bindless::{bindless_samplers_filtering, bindless_textures_2d};

/// Where what is added to a material is kept, in the order of the numbers it
/// is bound at.
struct Places {
    sheen: u32,
    amounts: u32,
    read_as: u32,
    coat_facing: u32,
    sheen_colors: u32,
}

@if(BINDLESS) {
@group(constants::MATERIAL_BIND_GROUP) @binding(100) var<storage> places: array<Places>;
}
@else {
@group(constants::MATERIAL_BIND_GROUP) @binding(51) var amounts_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(52) var read_as: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(53) var coat_facing_texture: texture_2d<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(54) var sheen_colors_texture: texture_2d<f32>;
}

@if(BINDLESS)
fn places_of(instance: u32) -> Places {
    return places[mesh[instance].material_and_lightmap_bind_group_slot & 0xffffu];
}

/// A surface with as much of its coat, as rough, and with as much let through
/// as is drawn at this point of it.
@if(AMOUNTS)
fn weighed(given: PbrInput, in: VertexOutput) -> PbrInput {
    @if(BINDLESS)
    let places = places_of(in.instance_index);
    @if(BINDLESS)
    let drawn = textureSampleBias(
        bindless_textures_2d[places.amounts], bindless_samplers_filtering[places.read_as], in.uv, view.mip_bias,
    );
    @else
    let drawn = textureSampleBias(amounts_texture, read_as, in.uv, view.mip_bias);
    var surface = given;
    surface.material.clearcoat *= drawn.r;
    surface.material.clearcoat_perceptual_roughness *= drawn.g;
    surface.material.specular_transmission *= drawn.b;
    return surface;
}

/// The way the clear coat of a surface faces, as it is drawn, on the side it
/// is seen from.
@if(COAT_FACING && VERTEX_TANGENTS)
fn coat_facing(surface: PbrInput, in: VertexOutput, is_front: bool) -> vec3<f32> {
    @if(BINDLESS)
    let places = places_of(in.instance_index);
    @if(BINDLESS)
    let drawn = textureSampleBias(
        bindless_textures_2d[places.coat_facing], bindless_samplers_filtering[places.read_as], in.uv, view.mip_bias,
    );
    @else
    let drawn = textureSampleBias(coat_facing_texture, read_as, in.uv, view.mip_bias);
    return pbr_functions::apply_normal_mapping(
        surface.material.flags,
        pbr_functions::calculate_tbn_mikktspace(in.world_normal, in.world_tangent),
        (surface.material.flags & STANDARD_MATERIAL_FLAGS_DOUBLE_SIDED_BIT) != 0u,
        pbr_functions::winding_corrected_front_facing(surface.flags, is_front),
        drawn.rgb,
    );
}

/// The colour of a sheen at a point of its drawing. Where nothing is drawn
/// there is none.
@if(SHEEN_COLORS)
fn sheen_color(instance: u32, uv: vec2<f32>) -> vec3<f32> {
    @if(BINDLESS)
    let places = places_of(instance);
    @if(BINDLESS)
    let drawn = textureSampleBias(
        bindless_textures_2d[places.sheen_colors], bindless_samplers_filtering[places.read_as], uv, view.mip_bias,
    );
    @else
    let drawn = textureSampleBias(sheen_colors_texture, read_as, uv, view.mip_bias);
    return drawn.rgb * drawn.a;
}
