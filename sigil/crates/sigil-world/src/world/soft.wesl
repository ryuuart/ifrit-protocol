//! The shadow of a light that has a size: sharp where a body stands on what
//! it shades, and wider the further it falls.
//!
//! The renderer has soft shadows of its own, for a lamp, a spot and a sun,
//! and none for a rectangle of light. The finished ones are not as wide as the
//! light is large. `sample_shadow_cubemap_pcss` makes a lamp's
//! `POINT_SHADOW_SCALE` times `POINT_SHADOW_TEMPORAL_OFFSET_SCALE` times the
//! lamp's distance of what its size asks for, which is a small part of it at any
//! distance in a room. `sample_shadow_map_pcss` counts a spot's in texels of a
//! map with a fixed number of them to a unit, and divides a sun's by how far what
//! is shaded is from the far side of its map, where the light is infinitely far
//! off. The functions under those two, which look for what is in the way and
//! filter, are told by whoever calls them how wide to look, and they are what the
//! shadow of a lamp, a spot and a sun is made of here. Each looks in eight places
//! that lie on a disc and holds all of them against one depth, so they are asked
//! many times over: the one that looks for what is in the way on discs each wider
//! than the last, and the one that filters on small discs that lie all over the
//! large one, each held against the plane of the surface where it is. A rectangle
//! is no disc, and a disc of light has one face, so both are looked at in places
//! of their own, each held against that plane.
//!
//! A map says how far off the nearest body is, seen from the middle of the
//! light. What is seen from a point toward every part of the light is worked
//! out from that: first how far off what stands in the way is, by looking
//! for bodies in the cone from the point to the light, and then how much of
//! the light it covers, taken to be all that far off. Where some of it is much
//! lower than the rest, as at the foot of a body, the two are filtered apart.
//!
//! The renderer darkens the foot of a body in one more way, `ContactShadows`,
//! which walks from a surface toward a light over the depths of the frame. It
//! walks to the middle of the light alone, so what it adds to a soft shadow has a
//! hard edge. It takes every body to be as thick, by one length. And of a pixel
//! that is lit at several places it knows the depth at one, which on a surface
//! seen aslant is nearer than some of the others, so that a lit floor shades
//! itself in dark points.
//!
//! A light with no size has the shadow the renderer gives it. A scene with no
//! light that has one is drawn by a shader that has none of the rest.

import bevy_pbr::render::{
    clustered_forward as clustering,
    mesh_view_bindings as view_bindings,
    mesh_view_types::{POINT_LIGHT_FLAGS_SHADOWS_ENABLED_BIT, POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE, RectLight},
    shadow_sampling,
    shadows,
    utils::interleaved_gradient_noise,
};
import bevy_render::maths::{PI_2, orthonormalize};
import package::world::rectangle::is_round;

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

/// How near to the light what is in the way of it is taken to be at the most,
/// of the same way.
const NEAREST: f32 = 0.95;

fn samples_of(depth_bias: f32) -> u32 {
    return u32(round(depth_bias * COUNTED));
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

/// How far a surface is lifted off itself before it is looked for in a map: as
/// far as a texel reaches over a surface that leans that much.
fn lifted(normal_bias: f32, N: vec3<f32>, toward: vec3<f32>) -> f32 {
    let facing = dot(N, toward);
    return normal_bias * max(sqrt(saturate(1.0 - facing * facing)), 0.1);
}

/// How many times what is in the way of a round light is looked for, each time
/// in eight places on a disc wider than the last. With fewer the foot of a body
/// has gaps in its shadow, which lie between one disc and the next.
const LOOKS: u32 = 16;

/// How wide a disc of eight places is to the light's cone, where what was found
/// on it is, at the most. The places lie from two fifths of the way out to a
/// little past its rim.
const WITHIN: f32 = 0.7;

/// How many of the looks no wider than the cone is at what is in the way find it,
/// as a share, where there is no doubt. The looks all go the same eight ways, so
/// those that find the last of a body stop at a line, and the shadow is to have
/// come to nothing there.
const CERTAIN: f32 = 0.4;

/// How much wider than an even disc the eight places of a filter are laid, which
/// lie at one eighth of the way out, at two and so on to the rim, and so crowd its
/// middle: that far out they are as far from it, by the mean of the squares.
const SPREAD: f32 = 1.12;

/// The turn from one sample to the next, which is the golden part of a whole
/// one: however many there are, they fill a disc or a square without a row or a
/// spoke.
const TURN: mat2x2<f32> = mat2x2(-0.73736887, 0.67549030, -0.67549030, -0.73736887);

/// The cone from a point of a surface to the whole of a round light, as a shadow
/// map sees it. How far something is on the way to the light is a share of it for
/// a lamp and a spot, and a length for a sun, which is infinitely far off.
struct Cone {
    sun: bool,
    /// Whether the map is one of the cubes the lamps have, or a flat one.
    cube: bool,
    layer: i32,
    /// The way from a lamp or a spot to the point, and where a flat map sees it,
    /// from 0 to 1.
    way: vec3<f32>,
    place: vec2<f32>,
    /// The ways aside: the two a flat map runs along, or two across the way from a
    /// lamp.
    across: vec3<f32>,
    up: vec3<f32>,
    /// How far the point is from a lamp, and how much of a flat map one unit is
    /// where the point is.
    distance: f32,
    scale: f32,
    /// What a flat map would hold of the point, or a cube of what is one unit deep
    /// in it, and how much more a sun's holds for each unit toward it.
    held: f32,
    unit: f32,
    /// Half as wide as the light is, for a sun at one unit off.
    size: f32,
    /// Which way the surface faces, and how far the point is from the light along
    /// that, for a sun at one unit off. It is under 0.
    N: vec3<f32>,
    height: f32,
    /// How far on the way to the light the surface may come to be for each unit
    /// aside.
    leans: f32,
    /// How wide a texel is where the point is.
    texel: f32,
    /// How far on the way to the light bodies are looked for.
    furthest: f32,
}

/// Somewhere beside the point, as far from the light as it is.
struct Beside {
    way: vec3<f32>,
    place: vec2<f32>,
    /// What the map would hold of it, and how much more for a body a little on the
    /// way to the light, for each part of the way.
    held: f32,
    more: f32,
    /// What it would hold of the surface there, or of the place itself where the
    /// surface is behind it.
    surface: f32,
}

fn beside(cone: Cone, aside: vec2<f32>) -> Beside {
    let off = cone.across * aside.x + cone.up * aside.y;
    var there: Beside;
    there.way = cone.way + off;
    there.place = cone.place + vec2(aside.x, -aside.y) * cone.scale;
    there.held = cone.held;
    if cone.cube {
        there.held /= dot(there.way, side_of(there.way));
    }
    there.more = select(there.held, cone.unit, cone.sun);
    there.surface = there.held + there.more * max(dot(cone.N, off) / cone.height, 0.0);
    return there;
}

/// How wide the cone is so far on the way to the light, carried back to the
/// point: as wide as the edge is of a shadow cast from there.
fn width(cone: Cone, passed: f32) -> f32 {
    return cone.size * select(passed / (1.0 - passed), passed, cone.sun);
}

/// What the map holds of a body so far on the way to the light, and how far on
/// it a body is of which the map holds that.
fn holds(cone: Cone, there: Beside, passed: f32) -> f32 {
    if cone.sun {
        return there.held + passed * there.more;
    }
    return there.held / (1.0 - min(passed, NEAREST));
}

fn passed(cone: Cone, there: Beside, held: f32) -> f32 {
    if cone.sun {
        return (held - there.held) / there.more;
    }
    return min(1.0 - there.held / held, NEAREST);
}

/// What the map holds on average of what is nearer to the light than `held`, in
/// eight places so `wide` about a place, and 0 where nothing is.
fn blocked(cone: Cone, there: Beside, held: f32, wide: f32) -> f32 {
    if cone.cube {
        return shadow_sampling::search_for_blockers_in_shadow_cubemap(
            in_cube(there.way), held, wide / cone.distance, cone.distance, u32(cone.layer),
        );
    }
    let size = f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    return shadow_sampling::search_for_blockers_in_shadow_map(
        there.place, held, cone.layer, 1.0, wide * cone.scale * size,
    );
}

/// How many of eight places so `wide` about a place have nothing nearer to the
/// light than `held`, as a share, turned by `turn` of a whole turn.
fn open(cone: Cone, there: Beside, held: f32, wide: f32, turn: f32) -> f32 {
    // The renderer turns the eight by the noise of a pixel. This is the
    // place in a frame whose noise is `turn`.
    let noisy = vec2(turn / (52.9829189 * 0.06711056), 0.0) - 5.588238;
    if cone.cube {
        let scale = wide / (cone.distance * shadow_sampling::POINT_SHADOW_TEMPORAL_OFFSET_SCALE);
        return shadow_sampling::sample_shadow_cubemap_jittered(
            in_cube(there.way), held, noisy, scale, cone.distance, u32(cone.layer), false,
        );
    }
    // Any texel serves that its function has a width for, since that is undone.
    let texel = 0.00390625;
    let blur = wide * cone.scale / shadow_sampling::calculate_uv_offset_scale_jimenez_fourteen(texel, 1.0).x;
    return shadow_sampling::sample_shadow_map_jimenez_fourteen(
        there.place, held, cone.layer, noisy, texel, blur, false,
    );
}

/// How much of the light is hidden, as a share, by what is `above` some part of the
/// way to it and `below` another, which is 0 for all there is. It is taken to be
/// `blocker` of the way, and is looked at in as many times eight places as `times`,
/// on discs that lie all over the cone there. What of the surface is on such a disc
/// is let be as near to the light as it comes to be within it, but no nearer than
/// halfway to what is in the way, which would be lost from its shadow.
fn hidden(cone: Cone, above: f32, below: f32, blocker: f32, times: u32, chance: vec2<f32>) -> f32 {
    let wide = max(width(cone, blocker), NARROWEST * cone.texel);
    // Discs so wide, so far about the middle, are as wide as one in all.
    let small = SPREAD * wide / sqrt(f32(times));
    let about = wide * sqrt(1.0 - 1.0 / f32(times));
    let over = min(small * cone.leans, 0.5 * blocker);
    var turn = vec2(cos(chance.x * PI_2), sin(chance.x * PI_2));
    var hides = 0.0;
    for (var i = 0u; i < times; i++) {
        turn = TURN * turn;
        let there = beside(cone, turn * about * sqrt((f32(i) + chance.y) / f32(times)));
        let turned = fract(chance.y + f32(i) * 0.618034);
        let clear = there.surface + over * there.more;
        hides -= open(cone, there, max(clear, holds(cone, there, above)), small, turned);
        if below == 0.0 {
            hides += 1.0;
        } else {
            hides += open(cone, there, max(clear, holds(cone, there, below)), small, turned);
        }
    }
    return hides / f32(times);
}

/// How much of a round light is seen from a point, as what is nearest to the
/// light tells, in eight places at a time till there are `count`.
fn seen_through(cone: Cone, count: u32, frag_coord: vec2<f32>) -> f32 {
    let chance = chances(frag_coord);
    let middle = beside(cone, vec2(0.0));
    var found = 0.0;
    var sum = 0.0;
    var nearest = 0.0;
    for (var i = 0u; i < LOOKS; i++) {
        let part = (f32(i) + chance.y) / f32(LOOKS);
        let wide = max(width(cone, cone.furthest * part * part), NARROWEST * cone.texel);
        let held = blocked(cone, middle, holds(cone, middle, wide * cone.leans), wide);
        if held == 0.0 {
            continue;
        }
        let here = passed(cone, middle, held);
        // What is beside the cone there is not in the way of the light.
        if WITHIN * wide <= max(width(cone, here), NARROWEST * cone.texel) {
            found += 1.0;
            sum += here;
            nearest += pow(max(here / cone.furthest, 1.0e-6), -4.0);
        }
    }
    if found == 0.0 {
        return 1.0;
    }
    let mean = sum / found;
    // The mean of a high power is all but the lowest of them, and is less moved by
    // one: at the outline of a body its depth is mixed with that of what lies
    // behind it, and may be found anywhere between the two.
    let low = cone.furthest * pow(nearest / found, -0.25);
    // What is lower than most has a narrower shadow, which is lost from that of the
    // rest: the foot of a body under the wide shadow of its top.
    let apart = saturate(3.0 - 3.0 * low / mean);
    let between = apart * sqrt(low * mean);
    let times = (count + 7u) / 8u;
    var hides = hidden(cone, between, 0.0, mean, times, chance);
    if apart > 0.0 {
        hides += hidden(cone, 0.0, between, low, max(times / 2u, 1u), chance);
    }
    let could = max(f32(LOOKS) * sqrt(mean / cone.furthest), 1.0);
    return 1.0 - saturate(hides) * saturate(found / (CERTAIN * could));
}

/// How much of a lamp or of a spot is seen from a point of a surface.
fn of_lamp(light_id: u32, spot: bool, P: vec3<f32>, N: vec3<f32>, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::clustered_lights.data[light_id];
@if(SOFT) {
    let count = samples_of((*light).shadow_depth_bias);
    if count > 0u {
        return seen_through(cone_to_lamp(light_id, spot, P, N), count, frag_coord);
    }
}
    if spot {
        return shadows::fetch_spot_shadow(light_id, vec4(P, 1.0), N, (*light).shadow_map_near_z, frag_coord);
    }
    return shadows::fetch_point_shadow(light_id, vec4(P, 1.0), N, frag_coord);
}

fn cone_to_lamp(light_id: u32, spot: bool, P: vec3<f32>, N: vec3<f32>) -> Cone {
    let light = &view_bindings::clustered_lights.data[light_id];
    let middle = (*light).position_radius.xyz;
    var cone: Cone;
    cone.cube = !spot;
    cone.layer = i32(light_id);
    cone.size = (*light).position_radius.w;
    cone.furthest = FURTHEST;
    var tangent = 1.0;
    var turned = mat3x3(vec3(0.0), vec3(0.0), vec3(0.0));
    var size = f32(textureDimensions(view_bindings::point_shadow_textures).x);
    if spot {
        let level = (*light).light_custom_data.xy;
        var along = vec3(level.x, sqrt(max(0.0, 1.0 - dot(level, level))), level.y);
        if ((*light).flags & POINT_LIGHT_FLAGS_SPOT_LIGHT_Y_NEGATIVE) != 0u {
            along.y = -along.y;
        }
        turned = orthonormalize(-along);
        tangent = (*light).spot_light_tan_angle;
        cone.layer += view_bindings::lights.spot_light_shadowmap_offset;
        size = f32(textureDimensions(view_bindings::directional_shadow_textures).x);
    }

    // The way a map tells depths along: its own, or the side of its cube.
    let toward = normalize(middle - P);
    let bare = P - middle;
    let axis = select(side_of(bare), -turned[2], spot);
    let way = bare + N * lifted((*light).shadow_normal_bias, N, toward) * dot(bare, axis);
    let deep = dot(way, axis);
    cone.way = way;
    cone.distance = length(way);
    cone.held = (*light).shadow_map_near_z / select(1.0, deep, spot);
    cone.N = N;
    cone.height = min(dot(N, way), -0.05 * cone.distance);
    cone.texel = 2.0 * tangent * deep / size;
    let ways = orthonormalize(way / cone.distance);
    cone.across = select(ways[0], turned[0], spot);
    cone.up = select(ways[1], turned[1], spot);
    let within = way * turned;
    cone.place = within.xy / (tangent * deep) * vec2(0.5, -0.5) + 0.5;
    cone.scale = 0.5 / (tangent * deep);
    // How deep the plane of the surface is changes along what is looked over:
    // the sheet a spot's map is, or one that faces the lamp.
    var changes = axis / deep - N / cone.height;
    let faced = select(way / cone.distance, axis, spot);
    changes -= faced * dot(changes, faced);
    cone.leans = length(changes);
    return cone;
}

/// A direction as the renderer's cubes have it, which are left-handed.
fn in_cube(way: vec3<f32>) -> vec3<f32> {
    return way * vec3(1.0, 1.0, -1.0);
}

/// Which way the side of a cube faces that a direction from its middle meets.
fn side_of(way: vec3<f32>) -> vec3<f32> {
    let size = abs(way);
    if size.x >= size.y && size.x >= size.z {
        return vec3(sign(way.x), 0.0, 0.0);
    }
    if size.y >= size.z {
        return vec3(0.0, sign(way.y), 0.0);
    }
    return vec3(0.0, 0.0, sign(way.z));
}

/// How much of a sun is seen from a point of a surface, by one of its maps.
fn of_sun_in(light_id: u32, cascade: u32, P: vec3<f32>, N: vec3<f32>, count: u32, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::lights.directional_lights[light_id];
    let into = (*light).cascades[cascade].clip_from_world;
    let toward = (*light).direction_to_light;
    var cone: Cone;
    cone.sun = true;
    cone.layer = i32((*light).depth_texture_base_index + cascade);
    cone.texel = (*light).cascades[cascade].texel_size;
    let lift = lifted((*light).shadow_normal_bias, N, toward) * cone.texel;
    let start = (into * vec4(P + N * lift, 1.0)).xyz;
    if any(abs(start.xy) > vec2(1.0)) || start.z < 0.0 || start.z > 1.0 {
        return 1.0;
    }
    cone.place = start.xy * vec2(0.5, -0.5) + 0.5;
    // A map is as wide as it is high.
    cone.scale = 0.5 * length(vec3(into[0].x, into[1].x, into[2].x));
    // A map holds depth evenly, from 1 at the side toward the sun.
    cone.held = start.z;
    cone.unit = length(vec3(into[0].z, into[1].z, into[2].z));
    cone.furthest = (1.0 - start.z) / cone.unit;
    cone.size = tan((*light).sun_disk_angular_size * 0.5);
    cone.across = normalize(vec3(into[0].x, into[1].x, into[2].x));
    cone.up = normalize(vec3(into[0].y, into[1].y, into[2].y));
    let facing = saturate(dot(N, toward));
    cone.N = N;
    cone.height = -max(facing, 0.05);
    cone.leans = sqrt(1.0 - facing * facing) / max(facing, 0.05);
    return seen_through(cone, count, frag_coord);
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

/// How many texels with a body in the way, for each look, leave no doubt.
const SURE: f32 = 0.35;

/// The four texels of a lamp's map round where a direction meets it. The middle
/// of each is known, and not only its depth, so that a flat surface that leans
/// is found to lie in its own plane.
struct Texels {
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

/// How far along some direction the middle of each texel is, one unit off,
/// where `middle` is how far along it the place asked for is.
fn along(way: vec3<f32>, middle: f32, texels: Texels) -> vec4<f32> {
    return middle / texels.far + texels.aside * dot(way, texels.right) + texels.below * dot(way, texels.down);
}

/// What the map of a lamp has in some direction.
fn seen(layer: i32, way: vec3<f32>, size: f32) -> Texels {
    let side = side_of(way);
    var texels: Texels;
    texels.far = dot(way, side);
    texels.right = vec3(1.0, 0.0, 0.0);
    texels.down = vec3(0.0, -1.0, 0.0);
    if side.x != 0.0 {
        texels.right = vec3(0.0, 0.0, side.x);
    } else if side.y != 0.0 {
        texels.down = vec3(0.0, 0.0, -side.y);
    } else {
        texels.right = vec3(-side.z, 0.0, 0.0);
    }
    let place = vec2(dot(way, texels.right), dot(way, texels.down)) / texels.far * 0.5 + 0.5;
    // In the order a gather gives them.
    let within = fract(place * size - 0.5);
    let rest = 1.0 - within;
    texels.weight = vec4(rest.x * within.y, within.x * within.y, within.x * rest.y, rest.x * rest.y);
    texels.aside = (vec4(0.0, 1.0, 1.0, 0.0) - within.x) * (2.0 / size);
    texels.below = (vec4(1.0, 1.0, 0.0, 0.0) - within.y) * (2.0 / size);
    texels.held = textureGather(
        view_bindings::point_shadow_textures,
        view_bindings::point_shadow_textures_linear_sampler,
        in_cube(way),
        layer,
    );
    return texels;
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
        return seen_past(rectangle, light_id, P, N, frag_coord);
    }
    return 1.0;
}

/// How much of a rectangle is seen from a point of a surface that faces `N`, as
/// what is nearest to the light tells by the map of the lamp in its middle.
@if(SOFT)
fn seen_past(rectangle: RectLight, light_id: u32, P: vec3<f32>, N: vec3<f32>, frag_coord: vec2<f32>) -> f32 {
    let light = &view_bindings::clustered_lights.data[light_id];
    let count = samples_of((*light).shadow_depth_bias);
    let near = (*light).shadow_map_near_z;
    let layer = i32(light_id);
    let across = rectangle.right;
    let up = rectangle.up;
    let facing = cross(up, across);
    let half = vec2(rectangle.width, abs(rectangle.height)) * 0.5;
    let is_round = is_round(rectangle);
    let chance = chances(frag_coord);
    let way = P - rectangle.position;
    let size = f32(textureDimensions(view_bindings::point_shadow_textures).x);
    let deep = dot(way, side_of(way));
    // How far over the surface a body is at the least that shades it.
    let lift = lifted((*light).shadow_normal_bias, N, normalize(-way)) * deep;
    // How high over the surface a place is, and how far from the plane of the
    // light, grow evenly along any direction.
    let height = dot(N, -way);
    let depth = dot(facing, way);
    let aside = vec2(dot(way, across), dot(way, up));
    let leans = vec2(dot(N, across), dot(N, up));

    let start = vec2(cos(chance.x * PI_2), sin(chance.x * PI_2));
    let looks = max(count / 4u, 4u);
    var found = 0.0;
    var fraction = 0.0;
    var turn = start;
    for (var i = 0u; i < looks; i++) {
        let part = (f32(i) + chance.y) / f32(looks);
        let near_light = FURTHEST * part * part;
        turn = TURN * turn;
        let edge = select(turn / max(abs(turn.x), abs(turn.y)), turn, is_round);
        let at = edge * half * near_light / (1.0 - near_light);
        let texels = seen(layer, way + across * at.x + up * at.y, size);
        let off = near / max(texels.held, vec4(1.0e-30));
        // A body that is there is `raised` over the surface and `passed` of
        // the way from it to the light.
        let raised = height + off * along(N, dot(at, leans) - height, texels);
        let passed = 1.0 - off * along(facing, depth, texels) / depth;
        // Seen from the point, it is before this place of the light.
        let before = 1.0 / max(passed, vec4(1.0e-6));
        let level = ((off * along(across, aside.x + at.x, texels) - aside.x) * before + aside.x) / half.x;
        let upright = ((off * along(up, aside.y + at.y, texels) - aside.y) * before + aside.y) / half.y;
        let reached = select(max(abs(level), abs(upright)), sqrt(level * level + upright * upright), is_round);
        let within = reached <= vec4(1.05);
        let shades = select(vec4(0.0), vec4(1.0), (raised > vec4(lift)) & (passed > vec4(0.0)) & within);
        found += dot(shades, vec4(1.0));
        fraction += dot(shades, passed);
    }
    if found == 0.0 {
        return 1.0;
    }
    let between = min(fraction / found, NEAREST);
    let kernel = max(half * between / (1.0 - between), vec2(NARROWEST * 2.0 / size * deep));
    let leaning = kernel * leans;
    let under = half * leans;
    var lit = 0.0;
    var counted = 0.0;
    turn = start;
    for (var i = 0u; i < count; i++) {
        let out = sqrt((f32(i) + chance.y) / f32(count));
        turn = TURN * turn;
        let place = select(onto_square(turn, out), turn * out, is_round);
        // What lies under the horizon of the surface gives it no light.
        if height + dot(place, under) <= 0.0 && height > 0.0 {
            continue;
        }
        counted += 1.0;
        let texels = seen(layer, way + across * (place.x * kernel.x) + up * (place.y * kernel.y), size);
        let raised = (height - lift) * texels.held + near * along(N, dot(place, leaning) - height, texels);
        let passed = depth * texels.held - near * along(facing, depth, texels);
        lit += 1.0 - dot(select(vec4(0.0), vec4(1.0), (raised > vec4(0.0)) & (passed > vec4(0.0))), texels.weight);
    }
    if counted == 0.0 {
        return 1.0;
    }
    // There are points along the outside of a shadow where few of the looks for a
    // body in the way found one, and beside each is one whose looks missed it all:
    // the shadow is to have come to nothing where that begins.
    return mix(1.0, lit / counted, saturate(found / (SURE * f32(looks))));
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

/// A place of a square laid over a disc without crowding.
fn onto_disc(square: vec2<f32>) -> vec2<f32> {
    let size = abs(square);
    let level = size.x >= size.y;
    let out = max(size.x, size.y);
    if out == 0.0 {
        return vec2(0.0);
    }
    let turn = min(size.x, size.y) / out * (3.14159265 / 4.0);
    return out * select(vec2(sin(turn), cos(turn)), vec2(cos(turn), sin(turn)), level) * sign(square);
}
