"""The sky at dusk, with a layer of cloud that is gone through step by step."""

from math import atan2, cos, hypot, radians, sin, tan

import numpy as np

from sigil.compositor import shader
from sigil.signals import computed

from .blocks import HAZE
from .display import HEIGHT, WIDTH
from .land import EYE, SUN, TOWARD

SKY = """
fn chance(p: vec3<f32>) -> f32 {
    let q = fract(p * vec3<f32>(0.1031, 0.1030, 0.0973));
    let r = q + dot(q, q.yxz + 33.33);
    return fract((r.x + r.y) * r.z);
}
fn noise(p: vec3<f32>) -> f32 {
    let i = floor(p);
    let u = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    let e = vec2<f32>(0.0, 1.0);
    let low = mix(mix(chance(i), chance(i + e.yxx), u.x), mix(chance(i + e.xyx), chance(i + e.yyx), u.x), u.y);
    let high = mix(mix(chance(i + e.xxy), chance(i + e.yxy), u.x), mix(chance(i + e.xyy), chance(i + e.yyy), u.x), u.y);
    return mix(low, high, u.z);
}
// How thick the cloud is at a place in its layer, which is 1 deep: billows over a flat foot, drawn out by the wind.
fn cloud(p: vec3<f32>) -> f32 {
    let drift = vec3<f32>(frame.time * 0.012, 0.0, 0.0);
    let q = p * vec3<f32>(0.8, 1.0, 1.0) + drift;
    let body = noise(q * 0.9) * 0.55 + noise(q * 2.1) * 0.27 + noise(q * 4.7 + drift) * 0.12 + noise(q * 10.0) * 0.06;
    let shape = smoothstep(0.0, 0.12, p.y) * (1.0 - smoothstep(0.35, 1.0, p.y));
    return clamp((body - 0.63 + 0.06 * shape) * 7.0, 0.0, 1.0) * shape;
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let across = (uv.x - 0.5) * 2.0 * params.half_view.x;
    let up = (0.5 - uv.y) * 2.0 * params.half_view.y;
    let way = normalize(params.ahead + params.right * across + params.above * up);
    let rise = max(way.y, 0.0);
    // The air is thickest along the ground, where it scatters the last warm light, and thin overhead.
    var color = mix(params.zenith.rgb, params.dusk.rgb, exp(-rise * 7.5));
    color = mix(color, params.glow.rgb, 0.55 * exp(-pow((rise - 0.10) * 13.0, 2.0)));
    color = mix(color, params.haze.rgb, exp(-rise * 22.0));
    if rise > 0.015 {
        let star = floor(way * 190.0);
        let seen = step(0.9985, chance(star)) * smoothstep(0.25, 0.6, rise);
        color += seen * 0.35;
        // Into the layer by steps, with a look from each toward the sun for how much cloud stands before it.
        var left = 1.0;
        var light = vec3<f32>(0.0);
        for (var index = 0; index < 14; index++) {
            let high = (f32(index) + 0.5) / 14.0;
            let p = vec3<f32>(way.x, 0.0, way.z) / way.y * (1.5 + 0.5 * high) + vec3<f32>(3.1, high, 7.7);
            let thick = cloud(p);
            if thick > 0.01 {
                let toward = params.sun * 0.22;
                let before = cloud(p + toward) + cloud(p + toward * 2.4);
                let lit = mix(params.shade.rgb, params.lit.rgb, exp(-before * 1.5));
                let taken = 1.0 - exp(-thick * 0.75);
                light += left * taken * lit;
                left *= 1.0 - taken;
            }
        }
        let near = smoothstep(0.02, 0.16, rise);
        color = mix(color, color * left + light, near);
    }
    return vec4<f32>(color, 1.0);
}
"""


def sky(turned):
    pitch = atan2(TOWARD[1] - EYE[1], hypot(TOWARD[0] - EYE[0], TOWARD[2] - EYE[2]))
    high = tan(radians(23))
    toward = tuple((-np.array(SUN) / np.linalg.norm(SUN)).tolist())

    def seen():
        turn = turned()
        return shader(SKY, ahead=(sin(turn) * cos(pitch), sin(pitch), -cos(turn) * cos(pitch)), right=(cos(turn), 0.0, sin(turn)),
                      above=(-sin(turn) * sin(pitch), cos(pitch), cos(turn) * sin(pitch)), half_view=(high * WIDTH / HEIGHT, high), sun=toward,
                      zenith="#24405f", dusk="#6f7fa0", glow="#d9a48e", haze=HAZE, lit="#ffe0bd", shade="#7a7391")

    return computed(seen)
