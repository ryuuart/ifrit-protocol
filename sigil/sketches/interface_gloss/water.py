"""The ground of the desktop: the bed of a shallow, seen through water that bends the sun.

A few long waves cross each other. Where the surface is hollowed like a lens
it gathers the light that falls through it, and the bed is bright there: how
bright is worked out from how the surface curves, and is one over the area
that a small square of light has shrunk to. That gives the net of bright
lines, and it gives glass something fine to blur.
"""

import numpy as np

from sigil.compositor import shader

SAND, SKY = "#e9e2c4", "#dff3ff"
# How much of red, green and blue a unit of depth takes out: water is blue because red goes first.
ABSORBED = 0.92, 0.215, 0.085
SHALLOW, DEEP = 0.62, 1.9

WATER = """
struct Surface { slope: vec2<f32>, bend: vec3<f32> }
// How the surface leans at a place, and how that changes across, down and athwart.
fn surface(p: vec2<f32>) -> Surface {
    var found = Surface(vec2(0.0), vec3(0.0));
    for (var index = 0u; index < params.waves_count; index++) {
        let wave = params.waves[index];
        let at = dot(wave.xy, p) + wave.z * frame.time + 2.4 * f32(index * index);
        found.slope += wave.w * wave.xy * cos(at);
        found.bend -= wave.w * vec3(wave.x * wave.x, wave.y * wave.y, wave.x * wave.y) * sin(at);
    }
    return found;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * params.size;
    let deep = mix(params.depth.x, params.depth.y, 0.8 * smoothstep(0.42, 0.68, uv.y) + 0.2 * uv.y);
    let throw_ = 92.0 * (0.9 + 0.10 * deep);
    // The waves do not run quite straight.
    let swum = p + 60.0 * (vec2(noise(p / 210.0), noise(p / 210.0 + 40.0)) - 0.5);
    // Which place of the surface sends its light here: it is looked for from here, back along the way the light was bent.
    var from_ = swum;
    for (var turn = 0; turn < 3; turn++) { from_ = mix(from_, swum - throw_ * surface(from_).slope, 0.7); }
    let bend = surface(from_).bend;
    let shrunk = abs((1.0 + throw_ * bend.x) * (1.0 + throw_ * bend.y) - throw_ * throw_ * bend.z * bend.z);
    // The sun is a disc and not a point, so no line is brighter than its width allows, and the deeper the bed the wider.
    let gathered = 1.0 / (shrunk + 0.15 + 0.16 * deep);
    let here = surface(swum).slope;
    let bed = p + 30.0 * here;                      // and the eye's own line is bent as well
    let ripple = 0.5 + 0.5 * sin(bed.y / 9.0 + bed.x / 40.0 + 7.0 * noise(bed / 120.0) + 2.0 * noise(bed / vec2(50.0, 90.0)));
    let sand = params.sand.rgb * (0.84 + 0.10 * ripple + 0.08 * noise(bed / 1.7) + 0.16 * (noise(bed / 260.0) - 0.5));
    let light = 0.80 + (0.40 - 0.09 * deep) * min(gathered, 4.0);
    var color = sand * light * exp(-params.absorbed.rgb * deep);
    // What the surface itself turns back to the eye, where it leans toward the bright part of the sky.
    color = mix(color, params.sky.rgb, 0.10 * smoothstep(-0.10, 0.50, dot(here, vec2(-0.6, -0.8))));
    return vec4(clamp(color, vec3(0.0), vec3(1.0)), 1.0);
}
"""


def waves(count: int = 9, seed: int = 5) -> np.ndarray:
    """Each wave as how fast its height turns across, down and in time, and how high it is."""
    chance = np.random.default_rng(seed)
    length = np.geomspace(96, 420, count)
    way = np.arange(count) * 2.39996 + chance.uniform(-0.4, 0.4, count)
    turning = 2 * np.pi / length
    return np.column_stack([turning * np.cos(way), turning * np.sin(way), 0.55 * np.sqrt(turning * 9), 0.0076 * length ** 1.3])


def water(width: float, height: float):
    return shader(WATER, size=(width, height), waves=waves(), sand=SAND, sky=SKY, absorbed=(*ABSORBED,), depth=(SHALLOW, DEEP))
