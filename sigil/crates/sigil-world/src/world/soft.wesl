//! The shadow of a light that has a size: sharp where a body stands on what
//! it shades, and wider the further it falls.
//!
//! The renderer has soft shadows of its own, for a lamp, a spot and a sun,
//! and none for a rectangle of light. They are not as wide as the light is
//! large. `sample_shadow_cubemap_pcss` makes a lamp's `POINT_SHADOW_SCALE`
//! times `POINT_SHADOW_TEMPORAL_OFFSET_SCALE` times the lamp's distance of what
//! its size asks for, which is a small part of it at any distance in a room.
//! `sample_shadow_map_pcss` counts a spot's in texels of a map with a fixed
//! number of them to a unit, and divides a sun's by how far what is shaded is
//! from the far side of its map, where the light is infinitely far off. All of
//! them are eight samples, turned about from pixel to pixel for the frames
//! before to smooth, which leaves grain in a frame that is drawn once. The
//! functions under those two, which look for what is in the way and filter,
//! are told by whoever calls them how wide to look. They hold all eight places
//! against the one depth of the point that is shaded, where this holds each
//! against the plane of its surface. The renderer's shadow maps are what is
//! read here, and through its own bindings.
//!
//! A map says how far off the nearest body is, seen from the middle of the
//! light. What is seen from a point toward every part of the light is worked
//! out from that: first how far off what stands in the way is, by looking
//! for bodies in the cone from the point to the light, and then how much of
//! the light it covers, taken to be all that far off.
//!
//! A light with no size has the shadow the renderer gives it. A scene with no
//! light that has one is drawn by a shader that has none of the rest.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_view_bindings as view_bindings,
    mesh_view_types::{POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT, POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE, RectLight},
    shadows,
    utils::interleaved_gradient_noise,
};
import bevy_render::maths::{PI_2, orthonormalize};

/// What a light's own depth bias holds its number of samples as many times
/// too small for, which is 0 for a light with no size. A length that small
/// moves nothing the renderer uses it for.
const COUNTED: f32 = 1099511627776.0;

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
    /// Two directions at right angles that it lies along, and half its size
    /// each way.
    across: vec3<f32>,
    up: vec3<f32>,
    half: vec2<f32>,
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
    /// Whether the map tells anything of that direction, which one of a spot
    /// does of what it sees alone.
    known: bool,
    /// What the map holds: its near side over how far off a body is along the
    /// axis it tells depths by.
    held: vec4<f32>,
    /// How far along that axis the direction was given.
    far: f32,
    /// How much each counts, all of them 1 in all.
    weight: vec4<f32>,
    /// The ways the map runs one unit off, and how far along them the middle of
    /// each texel is.
    right: vec3<f32>,
    down: vec3<f32>,
    aside: vec4<f32>,
    below: vec4<f32>,
}

/// The texels round a place of a map from 0 to 1, in the order a gather
/// gives them.
fn texels_at(place: vec2<f32>, size: f32) -> Texels {
    let within = fract(place * size - 0.5);
    let rest = 1.0 - within;
    var texels: Texels;
    texels.known = true;
    texels.weight = vec4(rest.x * within.y, within.x * within.y, within.x * rest.y, rest.x * rest.y);
    texels.aside = (vec4(0.0, 1.0, 1.0, 0.0) - within.x) * (2.0 / size);
    texels.below = (vec4(1.0, 1.0, 0.0, 0.0) - within.y) * (2.0 / size);
    return texels;
}

/// How far along some direction the middle of each texel is, one unit off,
/// where `middle` is how far along it the place asked for is.
fn along(way: vec3<f32>, middle: f32, texels: Texels) -> vec4<f32> {
    return middle / texels.far + texels.aside * dot(way, texels.right) + texels.below * dot(way, texels.down);
}

/// Along which of its axes a map tells depths of a direction.
fn depth_along(map: Map, way: vec3<f32>) -> f32 {
    if map.spot {
        return -dot(way, map.turned[2]);
    }
    let size = abs(way);
    return max(size.x, max(size.y, size.z));
}

fn texels_a_side(map: Map) -> f32 {
    if map.spot {
        return f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    }
    return f32(textureDimensions(view_bindings::point_shadow_textures).x);
}

/// What a map has in some direction.
fn seen(map: Map, way: vec3<f32>, size: f32) -> Texels {
    var texels: Texels;
    if map.spot {
        let turned = way * map.turned;
        let far = max(-turned.z, 1.0e-30);
        let place = turned.xy / (map.tangent * far) * vec2(0.5, -0.5) + 0.5;
        texels = texels_at(place, size);
        texels.held = textureGather(
            view_bindings::directional_shadow_textures,
            view_bindings::directional_shadow_textures_linear_sampler,
            place,
            map.layer,
        );
        texels.known = all(abs(place - 0.5) <= vec2(0.5)) && turned.z < 0.0;
        texels.far = far;
        texels.right = map.turned[0] * map.tangent;
        texels.down = -map.turned[1] * map.tangent;
        return texels;
    }
    let length = abs(way);
    var far: f32;
    var right: vec3<f32>;
    var down = vec3(0.0, -1.0, 0.0);
    if length.x >= length.y && length.x >= length.z {
        far = length.x;
        right = vec3(0.0, 0.0, sign(way.x));
    } else if length.y >= length.z {
        far = length.y;
        right = vec3(1.0, 0.0, 0.0);
        down = vec3(0.0, 0.0, -sign(way.y));
    } else {
        far = length.z;
        right = vec3(-sign(way.z), 0.0, 0.0);
    }
    texels = texels_at(vec2(dot(way, right), dot(way, down)) / far * 0.5 + 0.5, size);
    // The renderer's cubes are left-handed.
    texels.held = textureGather(
        view_bindings::point_shadow_textures,
        view_bindings::point_shadow_textures_linear_sampler,
        way * vec3(1.0, 1.0, -1.0),
        map.layer,
    );
    texels.far = far;
    texels.right = right;
    texels.down = down;
    return texels;
}

/// Two chances for a pixel, from 0 to 1. Four pixels that share a corner go a
/// quarter further each, so that together they look where one of four times
/// the samples would, and what they come to is as even.
fn chances(frag_coord: vec2<f32>) -> vec2<f32> {
    let pixel = vec2<u32>(frag_coord);
    let block = vec2<f32>(pixel >> vec2(1u));
    let part = f32((pixel.x & 1u) + 2u * (pixel.y & 1u)) * 0.25;
    let order = f32(((pixel.x & 1u) * 2u) ^ ((pixel.y & 1u) * 3u)) * 0.25;
    return fract(vec2(interleaved_gradient_noise(block, 0u), order) + vec2(part, 0.0));
}

/// The turn from one sample to the next, which is the golden part of a whole
/// one: however many there are, they fill a disc without a row or a spoke.
const TURN: mat2x2<f32> = mat2x2(-0.73736887, 0.67549030, -0.67549030, -0.73736887);

/// How much of a light is seen from a point of a surface that faces `N`, as
/// what is nearest to the light tells. `lift` is how far over the surface a
/// body is at the least that shades it.
fn visible(source: Source, map: Map, P: vec3<f32>, N: vec3<f32>, lift: f32, count: u32, frag_coord: vec2<f32>) -> f32 {
    let chance = chances(frag_coord);
    let way = P - source.middle;
    let size = texels_a_side(map);
    // How high over the surface a place is, and how far from the plane of the
    // light, grow evenly along any direction.
    let height = dot(N, -way);
    let depth = dot(source.facing, way);
    let aside = vec2(dot(way, source.across), dot(way, source.up));
    let leans = vec2(dot(N, source.across), dot(N, source.up));

    let start = vec2(cos(chance.x * PI_2), sin(chance.x * PI_2));
    let looks = max(count / 4u, 4u);
    var looked = 0.0;
    var found = 0.0;
    var fraction = 0.0;
    var turn = start;
    for (var i = 0u; i < looks; i++) {
        let part = (f32(i) + chance.y) / f32(looks);
        let near_light = FURTHEST * part * part;
        turn = TURN * turn;
        var at = turn;
        if !source.round {
            at /= max(abs(at.x), abs(at.y));
        }
        at *= source.half * near_light / (1.0 - near_light);
        let asked = way + source.across * at.x + source.up * at.y;
        let texels = seen(map, asked, size);
        if !texels.known {
            continue;
        }
        looked += 1.0;
        let off = map.near / max(texels.held, vec4(1.0e-30));
        // A body that is there is `raised` over the surface and `passed` of
        // the way from it to the light.
        let raised = height + off * along(N, dot(at, leans) - height, texels);
        let passed = 1.0 - off * along(source.facing, depth, texels) / depth;
        // Seen from the point, it is before this place of the light.
        let before = 1.0 / max(passed, vec4(1.0e-6));
        let level = ((off * along(source.across, aside.x + at.x, texels) - aside.x) * before + aside.x) / source.half.x;
        let upright = ((off * along(source.up, aside.y + at.y, texels) - aside.y) * before + aside.y) / source.half.y;
        var within: vec4<bool>;
        if source.round {
            within = level * level + upright * upright <= vec4(1.1);
        } else {
            within = max(abs(level), abs(upright)) <= vec4(1.05);
        }
        let shades = select(vec4(0.0), vec4(1.0), (raised > vec4(lift)) & (passed > vec4(0.0)) & within);
        found += dot(shades, vec4(1.0));
        fraction += dot(shades, passed);
    }
    if found == 0.0 {
        return 1.0;
    }
    let between = min(fraction / found, 0.95);
    let texel = 2.0 / size * select(1.0, map.tangent, map.spot) * depth_along(map, way);
    let kernel = max(source.half * between / (1.0 - between), vec2(NARROWEST * texel));
    let leaning = kernel * leans;
    let under = source.half * leans;
    var lit = 0.0;
    var counted = 0.0;
    turn = start;
    for (var i = 0u; i < count; i++) {
        let out = sqrt((f32(i) + chance.y) / f32(count));
        turn = TURN * turn;
        var place = turn * out;
        if !source.round {
            place = onto_square(turn, out);
        }
        // What lies under the horizon of the surface gives it no light.
        if height + dot(place, under) <= 0.0 && height > 0.0 {
            continue;
        }
        let asked = way + source.across * (place.x * kernel.x) + source.up * (place.y * kernel.y);
        let texels = seen(map, asked, size);
        if !texels.known {
            continue;
        }
        counted += 1.0;
        let raised = (height - lift) * texels.held + map.near * along(N, dot(place, leaning) - height, texels);
        let passed = depth * texels.held - map.near * along(source.facing, depth, texels);
        lit += 1.0 - dot(select(vec4(0.0), vec4(1.0), (raised > vec4(0.0)) & (passed > vec4(0.0))), texels.weight);
    }
    if counted == 0.0 {
        return 1.0;
    }
    return mix(1.0, lit / counted, sure(found, looked));
}

/// A place of a disc, `out` from its middle in some direction, laid over a
/// square without crowding.
fn onto_square(direction: vec2<f32>, out: f32) -> vec2<f32> {
    let size = abs(direction);
    let level = size.x >= size.y;
    let part = atan2(select(size.x, size.y, level), select(size.y, size.x, level)) * (4.0 / 3.14159265);
    let place = out * select(vec2(part, 1.0), vec2(1.0, part), level);
    return place * sign(direction);
}

/// How much of the shadow a point is given that few of the looks for a body in
/// its way found one. There are such points along the outside of a shadow, and
/// beside each is one whose looks missed it all: the shadow is to have come
/// to nothing where that begins.
fn sure(found: f32, looks: f32) -> f32 {
    return saturate(found / (SURE * looks));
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
@if(SOFT) {
    let count = samples_of((*light).shadow_depth_bias);
    if count > 0u {
        let middle = (*light).position_radius.xyz;
        let radius = (*light).position_radius.w;
        let toward = normalize(middle - P);
        let beside = orthonormalize(toward);
        let map = map_of(light_id, spot);
        let source = Source(middle, beside[0], beside[1], vec2(radius), -toward, true);
        let lift = lifted((*light).shadow_normal_bias, N, toward) * depth_along(map, P - middle);
        return visible(source, map, P, N, lift, count, frag_coord);
    }
}
    if spot {
        return shadows::fetch_spot_shadow(light_id, vec4(P, 1.0), N, (*light).shadow_map_near_z, frag_coord);
    }
    return shadows::fetch_point_shadow(light_id, vec4(P, 1.0), N, frag_coord);
}

/// How much of a rectangle of light is seen from a point of a surface.
///
/// The renderer has no shadow map for a rectangle, so one that casts shadows
/// has a lamp in its middle that gives no light and has one. The two reach as
/// far to the last digit, by which those of another in the same place are told.
fn of_rectangle(
    rectangle: RectLight,
    ranges: clustering::ClusterableObjectIndexRanges,
    P: vec3<f32>,
    N: vec3<f32>,
    frag_coord: vec2<f32>,
) -> f32 {
    @if(SOFT)
    for (var i = ranges.first_point_light_index_offset; i < ranges.first_spot_light_index_offset; i++) {
        let light_id = clustering::get_clusterable_object_id(i);
        let light = &view_bindings::clustered_lights.data[light_id];
        if ((*light).flags & POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT) == 0u
            || any((*light).position_radius.xyz != rectangle.position)
            || (*light).range != rectangle.range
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
            rectangle.right,
            rectangle.up,
            vec2(rectangle.width, rectangle.height) * 0.5,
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
    let size = f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    let start = (into * vec4(P, 1.0)).xyz;
    if any(abs(start.xy) > vec2(1.0)) || start.z < 0.0 || start.z > 1.0 {
        return 1.0;
    }
    // A map holds depth evenly, from 1 at the side toward the sun.
    let deep = vec3(into[0].z, into[1].z, into[2].z);
    let unit = length(deep);
    let level = vec3(into[0].x, into[1].x, into[2].x);
    let upright = vec3(into[0].y, into[1].y, into[2].y);
    // How much of the map a unit is each way, and how high over the surface what
    // lies along either way, and toward the sun, comes to be for each unit.
    let scale = vec2(length(level), length(upright));
    let rises = vec3(dot(N, level) / scale.x, -dot(N, upright) / scale.y, dot(N, toward));
    let middle = start.xy * vec2(0.5, -0.5) + 0.5;
    // Half as wide as the sun is at one unit off.
    let spread = tan((*light).sun_disk_angular_size * 0.5);
    let lift = lifted((*light).shadow_normal_bias, N, toward) * texel;
    let furthest = (1.0 - start.z) / unit * spread;

    let chance = chances(frag_coord);
    let first = vec2(cos(chance.x * PI_2), sin(chance.x * PI_2));
    let looks = max(count / 4u, 4u);
    var turn = first;
    var found = 0.0;
    var distance = 0.0;
    for (var i = 0u; i < looks; i++) {
        let part = (f32(i) + chance.y) / f32(looks);
        turn = TURN * turn;
        let out = furthest * part * part;
        let at = turn * out;
        let place = middle + at * scale * 0.5;
        let texels = texels_at(place, size);
        let off = (gathered(place, layer) - start.z) / unit;
        let raised = dot(at, rises.xy) + texels.aside * (rises.x / scale.x) + texels.below * (rises.y / scale.y) + off * rises.z;
        let within = vec4(out) <= max(off * spread * 1.05, vec4(texel));
        let shades = select(vec4(0.0), vec4(1.0), (raised > vec4(lift)) & (off > vec4(0.0)) & within);
        found += dot(shades, vec4(1.0));
        distance += dot(shades, off);
    }
    if found == 0.0 {
        return 1.0;
    }
    let kernel = max(distance / found * spread, NARROWEST * texel);
    var lit = 0.0;
    turn = first;
    for (var i = 0u; i < count; i++) {
        turn = TURN * turn;
        let at = turn * (kernel * sqrt((f32(i) + chance.y) / f32(count)));
        let place = middle + at * scale * 0.5;
        let texels = texels_at(place, size);
        let off = (gathered(place, layer) - start.z) / unit;
        let raised = dot(at, rises.xy) + texels.aside * (rises.x / scale.x) + texels.below * (rises.y / scale.y) + off * rises.z;
        lit += 1.0 - dot(select(vec4(0.0), vec4(1.0), (raised > vec4(lift)) & (off > vec4(0.0))), texels.weight);
    }
    return mix(1.0, lit / f32(count), sure(found, f32(looks)));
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
    var count = 0u;
    @if(SOFT)
    count = samples_of((*light).shadow_depth_bias);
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
