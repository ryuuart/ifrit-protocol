"""The reading stone, and how all of it is looked at.

The stone is a piece of a glass ball, ground flat. It is no body of the scene. For every point of the picture that lies on it the look
is followed: bent as it goes into the glass, down to the flat face, and through that to the page, or back up where it comes to the face
at too low a slant to leave it. That is why such a stone shows the print over one part of it and is silver over the rest. What is
found on the page is taken from the picture of the scene, and the print from a larger drawing of the page, so that it is sharp when
it is enlarged. Glass bends blue more than red, hence the coloured rims.

The other way round, the glass gathers the light of a lamp on the page. Where it goes is counted once from rays let fall on a
stone, for each height at which a lamp may stand over it, and is looked up from then on.
"""

from math import cos, sin

import numpy as np

from sigil import Image

INDEX = 1.52
LOW, HIGH, STEPS = 20.0, 90.0, 15                            # the heights of a lamp, in degrees, for which the light is counted
MOST = 12.0                                                  # how many times brighter than the page the brightest place may be

LOOK = """
struct Met { share: f32, light: vec3<f32> }
fn light(shown: vec3<f32>) -> vec3<f32> {
    return select(pow((shown + 0.055) / 1.055, vec3(2.4)), shown / 12.92, shown <= vec3(0.04045));
}
fn shown_at(place: vec3<f32>) -> vec2<f32> {
    let from_eye = place - params.eye;
    let deep = max(dot(from_eye, params.ahead), 0.001);
    return vec2(0.5 + 0.5 * dot(from_eye, params.across) / deep / params.opening.x, 0.5 - 0.5 * dot(from_eye, params.up) / deep / params.opening.y);
}
fn rooms(uv: vec2<f32>) -> vec3<f32> {
    let root = sample(input1, uv).rgb;
    return root * root * params.rooms;
}
fn table(uv: vec2<f32>) -> vec3<f32> { return light(sample(input0, uv).rgb) * params.table; }
// To the ways of the stone and back: along the page across it, out of the page, and along the page toward the reader.
fn own(way: vec3<f32>) -> vec3<f32> { return vec3(dot(way, params.lies), dot(way, params.stands), way.z); }
fn out_of(way: vec3<f32>) -> vec3<f32> { return params.lies * way.x + params.stands * way.y + vec3(0.0, 0.0, way.z); }
fn dusk(from_eye: vec3<f32>) -> vec3<f32> {
    // The room about the reader, by its measures: six walls, four of them of books, five shelves high, lit from the two lamps.
    let way = mat3x3<f32>(params.turned[0].xyz, params.turned[1].xyz, params.turned[2].xyz) * from_eye;
    let from_ = params.stands_in;
    var far = 100.0; var out = vec3(0.0); var free = false;
    for (var side = 0; side < 6; side++) {
        let turn = f32(side) * 1.0471976;
        let wall = vec3(sin(turn), 0.0, cos(turn));
        let goes = dot(way, wall);
        if goes > 0.0 {
            let reach = (params.room.x - dot(from_, wall)) / goes;
            if reach < far { far = reach; out = wall; free = side % 3 == 0; }
        }
    }
    let up = select(100.0, select(-from_.y, params.room.y - from_.y, way.y > 0.0) / way.y, abs(way.y) > 0.0001);
    let level = up < far;
    let place = from_ + way * min(up, far);
    if level { out = vec3(0.0, 1.0, 0.0); }
    var falls = 0.0;
    for (var lamp = 0; lamp < 2; lamp++) {
        let away = params.lamps_in[lamp].xyz - place;
        falls += abs(dot(normalize(away), out)) / max(dot(away, away), 0.05);
    }
    var color = vec3(0.30, 0.26, 0.19);
    if level { color = vec3(0.07, 0.058, 0.042); }
    else if free {
        if abs(place.x) < params.room.z { color = vec3(0.03); }
    } else {
        let rise = fract(place.y / params.room.w);
        let along = dot(place, vec3(out.z, 0.0, -out.x)) / 0.049;
        color = mix(vec3(0.16, 0.075, 0.035), vec3(0.42, 0.25, 0.10), step(0.84, abs(fract(rise * 6.5) * 2.0 - 1.0))) * (0.55 + 0.45 * sin(along * 6.2831853));
        color = mix(color, vec3(0.30, 0.05, 0.03), smoothstep(0.58, 0.60, rise) * smoothstep(0.72, 0.70, rise));
        color = mix(color, vec3(0.13, 0.08, 0.045), step(0.86, rise));
    }
    return color * falls * params.dusk;
}
fn around(way: vec3<f32>) -> vec3<f32> {
    let there = out_of(way);
    var seen = dusk(there);
    for (var index = 0u; index < params.lamps_count; index++) {
        let to_lamp = own(params.lamps[index].xyz) - vec3(0.0, 1.5, 0.0);
        let far = length(to_lamp);
        let off = acos(clamp(dot(way, to_lamp / far), -1.0, 1.0));
        seen += params.flame * (1.0 - smoothstep(0.8, 1.2, off * far / params.globe));
    }
    return seen;
}
// How many times as much light as without the stone comes to a place of the page beside or under it from a lamp.
fn gathered(at: vec2<f32>, lamp: vec3<f32>) -> f32 {
    let from_stone = own(lamp);
    let level = length(from_stone.xz);
    let turn = from_stone.xz / max(level, 0.001);
    let away = at + turn * params.lifted * level / max(from_stone.y, 1.0);
    let where_ = vec2(dot(away, turn), dot(away, vec2(-turn.y, turn.x))) / (2.0 * params.wide) + 0.5;
    if any(where_ < vec2(0.004)) || any(where_ > vec2(0.996)) { return 1.0; }
    let high = clamp((degrees(atan2(from_stone.y, level)) - params.heights.x) / (params.heights.y - params.heights.x), 0.0, 1.0) * (params.heights.z - 1.0);
    let one = floor(high);
    let two = min(one + 1.0, params.heights.z - 1.0);
    let roots = vec2(sample(input2, vec2(where_.x, (one + where_.y) / params.heights.z)).r, sample(input2, vec2(where_.x, (two + where_.y) / params.heights.z)).r);
    return mix(roots.x * roots.x, roots.y * roots.y, high - one) * params.heights.w;
}
fn lit(at: vec2<f32>) -> f32 {
    var sum = 0.0;
    for (var index = 0u; index < params.lamps_count; index++) { sum += params.lamps[index].w * gathered(at, params.lamps[index].xyz); }
    return sum + 1.0 - params.lamps_share;
}
// The page at a place counted from the middle of the stone.
fn page(at: vec2<f32>) -> vec3<f32> {
    let there = params.foot + params.lies * at.x + vec3(0.0, 0.0, at.y);
    let uv = shown_at(there);
    if params.close.z == 0.0 { return table(uv) * lit(at); }
    var broad = table(uv); var drawn = vec3(0.0);
    let paper = params.close.xy + at * 10.0;
    for (var step = 0; step < 8; step++) {
        let turn = f32(step) * 0.7853982;
        let by = vec2(cos(turn), sin(turn)) * 0.16;
        broad += table(shown_at(there + params.lies * by.x + vec3(0.0, 0.0, by.y)));
        drawn += light(sample(input3, (paper + by * 10.0) / params.sheet).rgb);
    }
    drawn += light(sample(input3, paper / params.sheet).rgb);
    return broad / max(drawn, vec3(0.05)) * light(sample(input3, paper / params.sheet).rgb) * lit(at);
}
fn mirrored(facing: f32, ratio: f32) -> f32 {
    let root = (1.0 - ratio) / (1.0 + ratio);
    return root * root + (1.0 - root * root) * pow(1.0 - facing, 5.0);
}
// The look through the glass, for light that it bends by one index.
fn through(from_: vec3<f32>, face: vec3<f32>, look: vec3<f32>, index: f32) -> vec3<f32> {
    let middle = vec3(0.0, params.ball.y, 0.0);
    let into = refract(look, face, 1.0 / index);
    let side = -2.0 * dot(from_ - middle, into);
    let down = select(1e6, -from_.y / into.y, into.y < -0.0001);
    if down < side {
        let at = from_ + into * down;
        let leaves = refract(into, vec3(0.0, 1.0, 0.0), index);
        if dot(leaves, leaves) > 0.5 {
            let lands = at.xz + leaves.xz * params.lifted / max(-leaves.y, 0.05);
            return page(lands) * (1.0 - mirrored(-leaves.y, 1.0 / index));
        }
        let back = vec3(into.x, -into.y, into.z);
        let goes = -2.0 * dot(at - middle, back) * 0.5;
        let run = goes + sqrt(max(goes * goes - dot(at - middle, at - middle) + params.ball.x * params.ball.x, 0.0));
        let top = at + back * run;
        let away = refract(back, -(top - middle) / params.ball.x, index);
        // Ground glass is never quite clean where it was ground, and sends a little of the page's light up all the same.
        let ground = 0.10 * page(at.xz);
        if dot(away, away) < 0.5 { return ground; }
        return ground + around(away) * 0.92;
    }
    let at = from_ + into * side;
    let away = refract(into, -(at - middle) / params.ball.x, index);
    if dot(away, away) < 0.5 { return vec3(0.0); }
    if away.y > -0.02 { return around(away); }
    let lands = at.xz - away.xz * (at.y + params.lifted) / away.y;
    if length(lands) > 14.0 { return around(away); }
    return table(shown_at(params.foot + params.lies * lands.x + vec3(0.0, 0.0, lands.y))) * lit(lands);
}
fn stone(uv: vec2<f32>) -> vec4<f32> {
    let look = own(normalize(params.ahead + params.across * (uv.x * 2.0 - 1.0) * params.opening.x + params.up * (1.0 - uv.y * 2.0) * params.opening.y));
    let from_ = own(params.eye - params.foot) - vec3(0.0, params.lifted, 0.0);
    let away = from_ - vec3(0.0, params.ball.y, 0.0);
    let half = dot(away, look);
    let under = half * half - dot(away, away) + params.ball.x * params.ball.x;
    if under <= 0.0 { return vec4(0.0); }
    let place = from_ + look * (-half - sqrt(under));
    if place.y < 0.0 { return vec4(0.0); }
    let face = (place - vec3(0.0, params.ball.y, 0.0)) / params.ball.x;
    let back = mirrored(max(-dot(look, face), 0.0), params.index);
    // By how much blue is bent more than red.
    let seen = vec3(through(place, face, look, params.index - 0.007).r, through(place, face, look, params.index).g, through(place, face, look, params.index + 0.010).b);
    return vec4(seen * (1.0 - back) + around(reflect(look, face)) * back, 1.0);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let over = sample(input0, uv);
    var seen = light(over.rgb / max(over.a, 0.001)) * params.table;
    seen = mix(rooms(uv), seen, over.a);
    // The page round the stone: its shadow, and the light it has gathered.
    let look = own(normalize(params.ahead + params.across * (uv.x * 2.0 - 1.0) * params.opening.x + params.up * (1.0 - uv.y * 2.0) * params.opening.y));
    let from_ = own(params.eye - params.foot);
    if look.y < -0.01 {
        let at = from_.xz - look.xz * from_.y / look.y;
        if max(abs(at.x), abs(at.y)) < params.wide + params.lifted {
            seen *= lit(at);
            let size = 0.25 / frame.resolution;
            var sum = vec4(0.0);
            for (var index = 0; index < 4; index++) { sum += stone(uv + size * vec2(f32(index % 2) * 2.0 - 1.0, f32(index / 2) * 2.0 - 1.0)); }
            seen = mix(seen, sum.rgb / max(sum.a, 1.0), sum.a / 4.0);
        }
    }
    // A glare about what is bright is in the eye, not in the room; here it is only that bright light is brought into range by a shoulder.
    let past = max(seen - 0.45, vec3(0.0));
    seen = select(0.45 + past / (1.0 + past * 1.45), seen, seen <= vec3(0.45));
    let color = select(1.055 * pow(seen, vec3(1.0 / 2.4)) - 0.055, seen * 12.92, seen <= vec3(0.0031308));
    let grain = fract(52.9829189 * fract(dot(floor(uv * frame.resolution), vec2(0.06711056, 0.00583715)))) - 0.5;
    return vec4(color + grain / 255.0, 1.0);
}
"""


def bent(way, face, ratio):
    """Where rays go that pass from one clear thing to another, by the law of sines; no number where they cannot."""
    into = -(way * face).sum(-1, keepdims=True)
    with np.errstate(invalid="ignore"):
        return ratio * way + (ratio * into - np.sqrt(1 - ratio**2 * (1 - into**2))) * face


def gathering(ball, sunk, wide, rays=260_000, cells=128):
    """How much light comes to each place about the stone, for each height of a lamp: rows of pictures, one under another, with the
    lamp to the right. ``sunk`` is how far under the page the middle of the ball is, and ``wide`` how far out is counted."""
    chance, made = np.random.default_rng(1), []
    middle = np.array([0, -sunk, 0])
    for high in np.radians(np.linspace(LOW, HIGH, STEPS)):
        aim = np.array([-cos(high), -sin(high), 0])
        one, other = np.array([-sin(high), cos(high), 0]), np.array([0, 0, 1.0])
        out, turn = np.sqrt(chance.uniform(0, 1, rays)) * ball, chance.uniform(0, 2 * np.pi, rays)
        start = middle + (np.cos(turn) * out)[:, None] * one + (np.sin(turn) * out)[:, None] * other - np.sqrt(np.maximum(ball**2 - out**2, 0))[:, None] * aim
        start = start[start[:, 1] > 0]
        light = bent(np.broadcast_to(aim, start.shape), (start - middle) / ball, 1 / INDEX)
        straight = start - aim * (start[:, 1] / aim[1])[:, None]
        chord = -2 * ((start - middle) * light).sum(-1)
        leaves = start + light * chord[:, None]
        down = leaves[:, 1] <= 0                             # it comes to the flat face, and leaves that if not too slant
        lands = start - light * (start[:, 1] / np.minimum(light[:, 1], -1e-6))[:, None]
        down_out = down & (1 - light[:, 1]**2 < 1 / INDEX**2)
        out_ = bent(light, -(leaves - middle) / ball, INDEX)
        aside = ~down & (np.nan_to_num(out_[:, 1]) < -0.05)
        lands[aside] = (leaves - out_ * (leaves[:, 1] / np.minimum(out_[:, 1], -0.05))[:, None])[aside]
        count = lambda places: np.histogram2d(places[:, 2], places[:, 0], bins=cells, range=[[-wide, wide]] * 2)[0]
        even = rays / (np.pi * ball**2) * (2 * wide / cells)**2 * sin(high)
        gain = 1 + (0.92 * count(lands[down_out | aside]) - count(straight)) / even
        for _ in range(3):                                   # the lamp is no point, and few rays are uneven
            for axis in (0, 1):
                gain = (np.roll(gain, -1, axis) + 2 * gain + np.roll(gain, 1, axis)) / 4
        made.append(gain)
    gain = np.sqrt(np.clip(np.vstack(made) / MOST, 0, 1))
    shades = (gain * 255 + 0.5).astype(np.uint8)
    return Image.from_rgba8(cells, cells * STEPS, np.dstack([shades, shades, shades, np.full(shades.shape, 255, np.uint8)]).tobytes())


class Stone:
    """The size of the stone, and what of it does not change as it is carried."""

    def __init__(self, across, tall):
        """A stone so many centimetres ``across`` its flat face, and so ``tall``."""
        foot = across / 2
        self.foot, self.tall = foot, tall
        self.ball = (foot**2 + tall**2) / (2 * tall)
        self.sunk = self.ball - tall
        self.wide = foot * 2.6
        self.light = gathering(self.ball, self.sunk, self.wide)

    @property
    def said(self):
        return dict(ball=(self.ball, -self.sunk), index=INDEX, wide=self.wide, heights=(LOW, HIGH, STEPS, MOST))

    def stands_for(self, eye, wanted, slope):
        """How far from a place of the page the middle of the stone has to be, across and toward the reader, for the place to be seen
        in the middle of what the stone shows of the page. ``wanted`` is that place and ``eye`` where the eye is."""
        lies, stands = np.array([cos(slope), sin(slope), 0]), np.array([-sin(slope), cos(slope), 0])
        away = np.asarray(eye) - wanted
        look = -np.array([away @ lies, away @ stands, away[2]])
        look /= np.linalg.norm(look)
        # Of the looks that all go one way, those that come through to the page, and where they come to it.
        x, z = (each.ravel() for each in np.meshgrid(*[np.linspace(-1, 1, 81) * self.foot * 0.99] * 2))
        inside = x**2 + z**2 < (self.foot * 0.98)**2
        x, z = x[inside], z[inside]
        face = np.column_stack([x, np.sqrt(self.ball**2 - x**2 - z**2), z]) / self.ball
        into = bent(np.broadcast_to(look, face.shape), face, 1 / INDEX)
        up = face[:, 1] * self.ball - self.sunk
        comes = (into[:, 1] < 0) & ((face @ look) < 0) & (1 - into[:, 1]**2 < 1 / INDEX**2)
        lands = np.column_stack([x, z]) - into[:, ::2] * (up / np.minimum(into[:, 1], -1e-6))[:, None]
        lands = lands[comes & (np.hypot(*lands.T) < self.foot)]
        return -lands.mean(0) if len(lands) else np.zeros(2)
