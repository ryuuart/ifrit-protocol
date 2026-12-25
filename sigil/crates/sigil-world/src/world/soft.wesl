//! The shadow of a light that has a size: sharp where a body stands on what
//! it shades, and wider the further it falls.
//!
//! The renderer has soft shadows of its own, for a lamp, a spot and a sun,
//! and none for a rectangle of light. Theirs did not serve. How wide they
//! are follows from the texels of a map and not from the size of the light
//! in the scene's units, so that a lamp as large as a head has a shadow as
//! sharp as a point's; and eight samples, turned about from pixel to pixel,
//! are to be smoothed by the frames before, which leaves grain in a frame
//! that is drawn once. Its shadow maps are what is read here, and through its
//! own bindings.
//!
//! A map says how far off the nearest body is, seen from the middle of the
//! light. What is seen from a point toward every part of the light is worked
//! out from that: first how far off what stands in the way is, by looking
//! for bodies in the cone from the point to the light, and then how much of
//! the light it covers, taken to be all that far off.
//!
//! The renderer lights a surface in one function that cannot be handed a
//! shadow, so what it gave with its own shadow is exchanged for what it gives
//! with this one.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_types::{MESH_FLAGS_SHADOW_RECEIVER_BIT, MESH_FLAGS_TRANSMITTED_SHADOW_RECEIVER_BIT},
    mesh_view_bindings as view_bindings,
    mesh_view_types::{
        DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT, POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT,
        POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE, RectLight,
    },
    pbr_lighting as lighting,
    pbr_types::{PbrInput, STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT},
    shadows,
    utils::interleaved_gradient_noise,
};
import bevy_render::maths::{PI_2, orthonormalize};
import package::world::mirrored;

/// What a light's own depth bias holds its number of samples as many times
/// too small for, which is 0 for a light with no size. A length that small
/// moves nothing the renderer uses it for.
const COUNTED: f32 = 1099511627776.0;

/// The part of a turn from one sample to the next by which they fill a disc
/// evenly.
const GOLDEN: f32 = 0.38196601;

/// The step from one look for a body to the next by which they are spread over
/// how far off it may be. It has nothing in common with the turn, or the looks
/// would lie along one spiral and miss what is between its arms.
const DEEPER: f32 = 0.41421356;

/// How far in from the middle of the kernel its edge is at the least, in
/// texels of the map, so that a shadow no wider than a texel has no stairs.
const NARROWEST: f32 = 1.5;

/// How near to the light bodies are looked for, of the way from what is
/// shaded.
const FURTHEST: f32 = 0.75;

/// How many texels with a body in the way, for each look, leave no doubt.
const SURE: f32 = 0.35;

fn samples_of(depth_bias: f32) -> u32 {
    return u32(round(depth_bias * COUNTED));
}

/// A light as it is seen from what it lights: a disc that faces it, or a
/// rectangle.
struct Source {
    middle: vec3<f32>,
    /// Half its size each way, along two directions at right angles.
    across: vec3<f32>,
    up: vec3<f32>,
    /// The way the plane it lies in faces, to what is lit.
    facing: vec3<f32>,
    round: bool,
}

/// The shadow map of a light that shines from one place.
struct Map {
    layer: i32,
    /// The near side of its projection.
    near: f32,
    spot: bool,
    /// The space a spot sees in, and how much of it.
    turned: mat3x3<f32>,
    tangent: f32,
}

/// The four texels of a map round where a direction meets it. The middle of
/// each is known, and not only its depth, so that a flat surface that leans
/// is found to lie in its own plane.
struct Texels {
    /// How far off, along the axis its map tells depths by, each has a body.
    depth: vec4<f32>,
    /// How much each counts, all of them 1 in all.
    weight: vec4<f32>,
    /// Where the direction is one unit off along that axis, and the ways its
    /// map runs there.
    middle: vec3<f32>,
    right: vec3<f32>,
    down: vec3<f32>,
    /// How far along those ways the middle of each texel is.
    aside: vec4<f32>,
    below: vec4<f32>,
}

/// The texels round a place of a map from 0 to 1, in the order a gather
/// gives them.
fn texels_at(place: vec2<f32>, size: f32) -> Texels {
    let within = fract(place * size - 0.5);
    let rest = 1.0 - within;
    var texels: Texels;
    texels.weight = vec4(rest.x * within.y, within.x * within.y, within.x * rest.y, rest.x * rest.y);
    texels.aside = (vec4(0.0, 1.0, 1.0, 0.0) - within.x) * 2.0 / size;
    texels.below = (vec4(1.0, 1.0, 0.0, 0.0) - within.y) * 2.0 / size;
    return texels;
}

/// How far along a direction the body each texel has is, from the light.
fn along(way: vec3<f32>, texels: Texels) -> vec4<f32> {
    return texels.depth
        * (dot(way, texels.middle) + texels.aside * dot(way, texels.right) + texels.below * dot(way, texels.down));
}

/// Along which of its axes a map tells depths of a direction.
fn depth_along(map: Map, way: vec3<f32>) -> f32 {
    if map.spot {
        return -(way * map.turned).z;
    }
    let size = abs(way);
    return max(size.x, max(size.y, size.z));
}

/// Whether a map has anything there, and what.
fn seen(map: Map, way: vec3<f32>, texels: ptr<function, Texels>) -> bool {
    let far = depth_along(map, way);
    var depths: vec4<f32>;
    var right: vec3<f32>;
    var down: vec3<f32>;
    if map.spot {
        if far <= 0.0 {
            return false;
        }
        let place = (way * map.turned).xy / (map.tangent * far) * vec2(0.5, -0.5) + 0.5;
        if any(place < vec2(0.0)) || any(place > vec2(1.0)) {
            return false;
        }
        depths = textureGather(
            view_bindings::directional_shadow_textures,
            view_bindings::directional_shadow_textures_linear_sampler,
            place,
            map.layer,
        );
        *texels = texels_at(place, f32(textureDimensions(view_bindings::directional_shadow_textures).x));
        right = map.turned[0] * map.tangent;
        down = -map.turned[1] * map.tangent;
    } else {
        // The renderer's cubes are left-handed.
        depths = textureGather(
            view_bindings::point_shadow_textures,
            view_bindings::point_shadow_textures_linear_sampler,
            way * vec3(1.0, 1.0, -1.0),
            map.layer,
        );
        let size = abs(way);
        if size.x >= size.y && size.x >= size.z {
            right = vec3(0.0, 0.0, sign(way.x));
            down = vec3(0.0, -1.0, 0.0);
        } else if size.y >= size.z {
            right = vec3(1.0, 0.0, 0.0);
            down = vec3(0.0, 0.0, -sign(way.y));
        } else {
            right = vec3(-sign(way.z), 0.0, 0.0);
            down = vec3(0.0, -1.0, 0.0);
        }
        *texels = texels_at(
            vec2(dot(way, right), dot(way, down)) / far * 0.5 + 0.5,
            f32(textureDimensions(view_bindings::point_shadow_textures).x),
        );
    }
    // A map holds the near side over the depth.
    (*texels).depth = map.near / max(depths, vec4(1.0e-30));
    (*texels).middle = way / far;
    (*texels).right = right;
    (*texels).down = down;
    return true;
}

/// Where a sample lies on a disc or on a square, both from -1 to 1, which they
/// fill evenly. `chance` turns them all, by as much as a whole turn.
fn placed(index: u32, count: u32, round: bool, chance: f32) -> vec2<f32> {
    let out = sqrt((f32(index) + 0.5) / f32(count));
    let turn = fract(f32(index) * GOLDEN + chance);
    if round {
        return out * vec2(cos(turn * PI_2), sin(turn * PI_2));
    }
    // The disc laid over the square a quarter at a time, without crowding.
    let quarter = floor(turn * 4.0);
    let place = out * vec2(1.0, (turn * 4.0 - quarter) * 2.0 - 1.0);
    let half = select(place, vec2(-place.y, place.x), (u32(quarter) & 1u) != 0u);
    return select(half, -half, quarter >= 2.0);
}

/// How much of the shadow a point is given that few of the looks for a body in
/// its way found one. There are such points along the outside of a shadow, and
/// beside each is one whose looks missed it all: the shadow is to have come
/// to nothing where that begins.
fn sure(found: f32, looks: u32) -> f32 {
    return saturate(found / (SURE * f32(looks)));
}

/// How much of a light is seen from a point of a surface that faces `N`, as
/// what is nearest to the light tells. `lift` is how far over the surface a
/// body is at the least that shades it.
fn visible(source: Source, map: Map, P: vec3<f32>, N: vec3<f32>, lift: f32, count: u32, frag_coord: vec2<f32>) -> f32 {
    let chance = interleaved_gradient_noise(frag_coord, 0u);
    let other = interleaved_gradient_noise(frag_coord.yx + 47.0, 0u);
    let way = P - source.middle;
    // How high a point is over the surface, and how far toward the light, is
    // told by one product each: both grow evenly along a direction.
    let height = dot(N, -way);
    let depth = dot(source.facing, way);
    let half = vec2(length(source.across), length(source.up));
    let across = source.across / half.x;
    let up = source.up / half.y;
    let aside = vec2(dot(way, across), dot(way, up));

    var texels: Texels;
    var found = 0.0;
    var fraction = 0.0;
    for (var i = 0u; i < count; i++) {
        let spread = fract(f32(i) * DEEPER + chance + other);
        let near_light = FURTHEST * spread * spread;
        let at = placed(i, count, source.round, chance) * half * near_light / (1.0 - near_light);
        if !seen(map, way + across * at.x + up * at.y, &texels) {
            continue;
        }
        // A body that is there is `raised` over the surface and `passed` of
        // the way from it to the light.
        let raised = height + along(N, texels);
        let passed = 1.0 - along(source.facing, texels) / depth;
        // Seen from the point, it is before this place of the light.
        let before = max(passed, vec4(1.0e-6));
        let part_x = abs((along(across, texels) - aside.x) / before + aside.x) / half.x;
        let part_y = abs((along(up, texels) - aside.y) / before + aside.y) / half.y;
        let out = select(max(part_x, part_y), sqrt(part_x * part_x + part_y * part_y), source.round);
        let shades = vec4<f32>(raised > vec4(lift)) * vec4<f32>(passed > vec4(0.0)) * vec4<f32>(out <= vec4(1.05));
        found += dot(shades, vec4(1.0));
        fraction += dot(shades, passed);
    }
    if found == 0.0 {
        return 1.0;
    }
    let between = min(fraction / found, 0.95);

    var size: f32;
    if map.spot {
        size = map.tangent / f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    } else {
        size = 1.0 / f32(textureDimensions(view_bindings::point_shadow_textures).x);
    }
    let texel = 2.0 * size * depth_along(map, way);
    let kernel = max(half * between / (1.0 - between), vec2(NARROWEST * texel));
    var lit = 0.0;
    var counted = 0.0;
    for (var i = 0u; i < count; i++) {
        let place = placed(i, count, source.round, chance);
        // What lies under the horizon of the surface gives it no light.
        let over = height + dot(N, source.across * place.x + source.up * place.y);
        if over <= 0.0 && height > 0.0 {
            continue;
        }
        counted += 1.0;
        if !seen(map, way + across * (place.x * kernel.x) + up * (place.y * kernel.y), &texels) {
            lit += 1.0;
            continue;
        }
        let raised = height + along(N, texels);
        let passed = 1.0 - along(source.facing, texels) / depth;
        lit += 1.0 - dot(vec4<f32>(raised > vec4(lift)) * vec4<f32>(passed > vec4(0.0)), texels.weight);
    }
    if counted == 0.0 {
        return 1.0;
    }
    return mix(1.0, lit / counted, sure(found, count));
}

/// How far a surface is lifted off itself before it is looked for in a map: as
/// far as a texel reaches over a surface that leans that much.
fn lifted(normal_bias: f32, N: vec3<f32>, toward: vec3<f32>) -> f32 {
    let facing = dot(N, toward);
    return normal_bias * max(sqrt(saturate(1.0 - facing * facing)), 0.1);
}

/// The map of a lamp or of a spot.
fn map_of(light_id: u32, spot: bool) -> Map {
    let light = &view_bindings::clustered_lights.data[light_id];
    var map: Map;
    map.layer = i32(light_id);
    map.near = (*light).shadow_map_near_z;
    map.spot = spot;
    if spot {
        let level = (*light).light_custom_data.xy;
        var along = vec3(level.x, sqrt(max(0.0, 1.0 - dot(level, level))), level.y);
        if ((*light).flags & POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE) != 0u {
            along.y = -along.y;
        }
        map.turned = orthonormalize(-along);
        map.tangent = (*light).spot_light_tan_angle;
        map.layer += view_bindings::lights.spot_light_shadowmap_offset;
    }
    return map;
}

/// How much of a lamp or of a spot is seen from a point of a surface.
fn of_lamp(light_id: u32, spot: bool, P: vec3<f32>, N: vec3<f32>, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::clustered_lights.data[light_id];
    let count = samples_of((*light).shadow_depth_bias);
    if count == 0u {
        if spot {
            return shadows::fetch_spot_shadow(light_id, vec4(P, 1.0), N, (*light).shadow_map_near_z, frag_coord);
        }
        return shadows::fetch_point_shadow(light_id, vec4(P, 1.0), N, frag_coord);
    }
    let toward = normalize((*light).position_radius.xyz - P);
    let beside = orthonormalize(toward);
    let radius = (*light).position_radius.w;
    let map = map_of(light_id, spot);
    let source = Source((*light).position_radius.xyz, beside[0] * radius, beside[1] * radius, -toward, true);
    let lift = lifted((*light).shadow_normal_bias, N, toward) * depth_along(map, P - source.middle);
    return visible(source, map, P, N, lift, count, frag_coord);
}

/// How much of a rectangle of light is seen from a point of a surface.
///
/// The renderer has no shadow map for a rectangle, so one that casts shadows
/// has a lamp in its middle that gives no light and has one.
fn of_rectangle(
    rectangle: RectLight,
    ranges: clustering::ClusterableObjectIndexRanges,
    P: vec3<f32>,
    N: vec3<f32>,
    frag_coord: vec2<f32>,
) -> f32 {
    for (var i = ranges.first_point_light_index_offset; i < ranges.first_spot_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        let light = &view_bindings::clustered_lights.data[light_id];
        if ((*light).flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) == 0u
            || any((*light).position_radius.xyz != rectangle.position)
            || any((*light).color_inverse_square_range.rgb != vec3(0.0))
        {
            continue;
        }
        let facing = cross(rectangle.up, rectangle.right);
        let way = P - rectangle.position;
        if dot(facing, way) <= 0.0 {
            return 1.0;
        }
        let map = map_of(light_id, false);
        let source = Source(
            rectangle.position,
            rectangle.right * rectangle.width * 0.5,
            rectangle.up * rectangle.height * 0.5,
            facing,
            false,
        );
        let lift = lifted((*light).shadow_normal_bias, N, normalize(-way)) * depth_along(map, way);
        return visible(source, map, P, N, lift, samples_of((*light).shadow_depth_bias), frag_coord);
    }
    return 1.0;
}

/// How much of a sun is seen from a point of a surface, by one of its maps.
fn of_sun_in(light_id: u32, cascade: u32, P: vec3<f32>, N: vec3<f32>, count: u32, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::lights.directional_lights[light_id];
    let texel = (*light).cascades[cascade].texel_size;
    let into = (*light).cascades[cascade].clip_from_world;
    let layer = i32((*light).depth_texture_base_index + cascade);
    let toward = (*light).direction_to_light;
    let beside = orthonormalize(toward);
    let size = f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    // Half as wide as the sun is at one unit off.
    let spread = tan((*light).sun_disk_angular_size * 0.5);
    let lift = lifted((*light).shadow_normal_bias, N, toward) * texel;
    let chance = interleaved_gradient_noise(frag_coord, 0u);
    let other = interleaved_gradient_noise(frag_coord.yx + 47.0, 0u);

    let start = (into * vec4(P, 1.0)).xyz;
    if any(abs(start.xy) > vec2(1.0)) || start.z < 0.0 || start.z > 1.0 {
        return 1.0;
    }
    // A map holds depth evenly, from 1 at the side toward the sun.
    let deep = vec3(into[0].z, into[1].z, into[2].z);
    let unit = length(deep);
    let furthest = (1.0 - start.z) / unit;
    let level = vec3(into[0].x, into[1].x, into[2].x);
    let upright = vec3(into[0].y, into[1].y, into[2].y);
    let right = level / dot(level, level);
    let down = -upright / dot(upright, upright);
    var found = 0.0;
    var distance = 0.0;
    for (var i = 0u; i < count; i++) {
        let part = fract(f32(i) * DEEPER + chance + other);
        let at = placed(i, count, true, chance) * spread * furthest * part * part;
        let aside = beside[0] * at.x + beside[1] * at.y;
        let place = (into * vec4(P + aside, 1.0)).xy * vec2(0.5, -0.5) + 0.5;
        let texels = texels_at(place, size);
        let off = (gathered(place, layer) - start.z) / unit;
        let raised = dot(N, aside) + texels.aside * dot(N, right) + texels.below * dot(N, down) + off * dot(N, toward);
        let shades = vec4<f32>(raised > vec4(lift)) * vec4<f32>(off > vec4(0.0))
            * vec4<f32>(vec4(length(at)) <= max(off * spread * 1.05, vec4(texel)));
        found += dot(shades, vec4(1.0));
        distance += dot(shades, off);
    }
    if found == 0.0 {
        return 1.0;
    }
    let kernel = max(distance / found * spread, NARROWEST * texel);
    var lit = 0.0;
    for (var i = 0u; i < count; i++) {
        let at = placed(i, count, true, chance) * kernel;
        let aside = beside[0] * at.x + beside[1] * at.y;
        let place = (into * vec4(P + aside, 1.0)).xy * vec2(0.5, -0.5) + 0.5;
        let texels = texels_at(place, size);
        let off = (gathered(place, layer) - start.z) / unit;
        let raised = dot(N, aside) + texels.aside * dot(N, right) + texels.below * dot(N, down) + off * dot(N, toward);
        lit += 1.0 - dot(vec4<f32>(raised > vec4(lift)) * vec4<f32>(off > vec4(0.0)), texels.weight);
    }
    return mix(1.0, lit / f32(count), sure(found, count));
}

/// The depths of the texels round a place of one of the suns' maps.
fn gathered(place: vec2<f32>, layer: i32) -> vec4<f32> {
    return textureGather(
        view_bindings::directional_shadow_textures,
        view_bindings::directional_shadow_textures_linear_sampler,
        place,
        layer,
    );
}

/// How much of a sun is seen from a point of a surface.
fn of_sun(light_id: u32, P: vec3<f32>, N: vec3<f32>, view_z: f32, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::lights.directional_lights[light_id];
    let count = samples_of((*light).shadow_depth_bias);
    if count == 0u {
        return shadows::fetch_directional_shadow(light_id, vec4(P, 1.0), N, view_z, frag_coord);
    }
    let cascade = shadows::get_cascade_index(light_id, view_z);
    if cascade >= (*light).num_cascades {
        return 1.0;
    }
    let seen_here = of_sun_in(light_id, cascade, P, N, count, frag_coord);
    // One map goes over into the next where the renderer has them do.
    let far = (*light).cascades[cascade].far_bound;
    let near = (1.0 - (*light).cascades_overlap_proportion) * far;
    if cascade + 1u >= (*light).num_cascades || -view_z < near {
        return seen_here;
    }
    let seen_there = of_sun_in(light_id, cascade + 1u, P, N, count, frag_coord);
    return mix(seen_here, seen_there, (-view_z - near) / (far - near));
}

/// What a surface gets of the lights with a size more, or less, than the
/// renderer gave it: `lamps` is the surface as the renderer was handed it for
/// its lamps, its spots and its suns, and `surface` as it is.
fn exchanged(lamps: PbrInput, surface: PbrInput) -> vec3<f32> {
    if (surface.flags & MESH_FLAGS_SHADOW_RECEIVER_BIT) == 0u {
        return vec3(0.0);
    }
    var input = mirrored::described(lamps);
    var light = from_lights(lamps, surface, &input, surface.world_position.xyz, surface.world_normal, false);
@if(STANDARD_MATERIAL_DIFFUSE_TRANSMISSION) {
    if (surface.flags & MESH_FLAGS_TRANSMITTED_SHADOW_RECEIVER_BIT) != 0u {
        var behind = mirrored::described_behind(lamps);
        var through = from_lights(lamps, surface, &behind, behind.P, -surface.world_normal, true);
@if(STANDARD_MATERIAL_SPECULAR_TRANSMISSION) {
        let material = surface.material;
        if (material.flags & STANDARD_MATERIAL_FLAGS_ATTENUATION_ENABLED_BIT) != 0u && material.attenuation_distance != 0.0 {
            through *= pow(material.attenuation_color.rgb, vec3(material.thickness / material.attenuation_distance));
        }
}
        light += through;
    }
}
    return light * view_bindings::view.exposure;
}

fn from_lights(
    lamps: PbrInput,
    surface: PbrInput,
    input: ptr<function, lighting::LightingInput>,
    P: vec3<f32>,
    N: vec3<f32>,
    behind: bool,
) -> vec3<f32> {
    let at = vec4(P, 1.0);
    let frag_coord = surface.frag_coord.xy;
    let ranges = mirrored::reaching(surface);
    var light = vec3(0.0);
    for (var i = ranges.first_point_light_index_offset; i < ranges.first_rect_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        let lamp = &view_bindings::clustered_lights.data[light_id];
        if ((*lamp).flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) == 0u
            || samples_of((*lamp).shadow_depth_bias) == 0u
        {
            continue;
        }
        let spot = i >= ranges.first_spot_light_index_offset;
        var given: vec3<f32>;
        if spot {
            given = lighting::spot_light(light_id, input, true);
        } else {
            given = lighting::point_light(light_id, input, true, true);
        }
        if all(given == vec3(0.0)) {
            continue;
        }
        var theirs: f32;
        if spot {
            theirs = shadows::fetch_spot_shadow(light_id, at, N, (*lamp).shadow_map_near_z, frag_coord);
        } else {
            theirs = shadows::fetch_point_shadow(light_id, at, N, frag_coord);
        }
        light += given * (of_lamp(light_id, spot, P, N, frag_coord) - theirs);
    }

    let view_z = (view_bindings::view.view_from_world * surface.world_position).z;
    for (var i = 0u; i < view_bindings::lights.n_directional_lights; i++) {
        let sun = &view_bindings::lights.directional_lights[i];
        if ((*sun).flags & DIRECTIONAL_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) == 0u
            || samples_of((*sun).shadow_depth_bias) == 0u
        {
            continue;
        }
        let given = lighting::directional_light(i, input, true);
        if all(given == vec3(0.0)) {
            continue;
        }
        let theirs = shadows::fetch_directional_shadow(i, at, N, view_z, frag_coord);
        light += given * (of_sun(i, P, N, view_z, frag_coord) - theirs);
    }

@if(AREA_LIGHT_LUTS) {
    for (var i = ranges.first_rect_light_index_offset; i < ranges.first_reflection_probe_index_offset; i++) {
        var rectangle = lighting::unpack_clustered_rect_light(clustering::get_clusterable_object_id(i));
        let seen = of_rectangle(rectangle, ranges, P, N, frag_coord);
        if seen >= 1.0 {
            continue;
        }
        var given: vec3<f32>;
        if behind {
            given = lighting::rect_light(&rectangle, input, true);
        } else {
            given = mirrored::from_rectangle(surface, rectangle);
        }
        light -= given * (1.0 - seen);
    }
}
    return light;
}
