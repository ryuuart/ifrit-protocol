"""The ground of the desktop: the bed of a shallow, seen through water that bends the sun.

A few long waves cross each other. Where the surface is hollowed like a lens
it gathers the light that falls through it, and the bed is bright there: how
bright is worked out from how the surface curves, and is one over the area
that a small square of light has shrunk to. That gives the net of bright
lines, and it gives glass something fine to blur.
"""

import numpy as np

from sigil.compositor import shader

BEDS = {"Sand": "#f8efd8", "Rock": "#a3a19c"}
SKY, SUN = "#dff3ff", "#fff3d6"
# How much of red, green and blue a unit of depth takes out: water is blue because red goes first.
ABSORBED = 0.98, 0.20, 0.075
SHALLOW, DEEP = 0.08, 1.12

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
    let p = params.at + uv * params.size;
    let down = p.y / params.whole;
    let deep = mix(params.depth.x, params.depth.y, 0.62 * smoothstep(0.02, 0.50, down) + 0.38 * down);
    let throw_ = 92.0 * (0.9 + 0.10 * deep);
    // The waves do not run quite straight.
    let swum = p + 60.0 * (vec2(noise(p / 210.0), noise(p / 210.0 + 40.0)) - 0.5);
    // Which place of the surface sends its light here: it is looked for from here, back along the way the light was bent.
    var from_ = swum;
    for (var turn = 0; turn < 3; turn++) { from_ = mix(from_, swum - throw_ * surface(from_).slope, 0.7); }
    let bend = surface(from_).bend;
    let shrunk = (1.0 + throw_ * bend.x) * (1.0 + throw_ * bend.y) - throw_ * throw_ * bend.z * bend.z;
    // Past the place where it shrinks to nothing the light has crossed over, and lies there in more than one layer: the whole of a
    // fold is bright and not its two sides alone. The sun is a disc and not a point, so no line is brighter than its width allows.
    let gathered = 1.0 / (max(shrunk, 0.0) + 0.24 + 0.22 * deep);
    let here = surface(swum).slope;
    let bed = p + 30.0 * here;                      // and the eye's own line is bent as well
    let ripple = 0.5 + 0.5 * sin(bed.y / 9.0 + bed.x / 40.0 + 7.0 * noise(bed / 120.0) + 2.0 * noise(bed / vec2(50.0, 90.0)));
    var sand = params.sand.rgb * (0.86 + 0.10 * ripple + 0.08 * noise(bed / 1.7) + 0.18 * (noise(bed / 260.0) - 0.5));
    if (params.rock > 0.0) {
        // Cobbles, each as far as the half way to the next, its own grey and round toward the sun, with weed between them.
        let q = bed / 74.0 + 0.35 * vec2(noise(bed / 60.0), noise(bed / 60.0 + 31.0));
        var first = vec3(9.0, 0.0, 0.0);
        var second = 9.0;
        for (var index = 0; index < 9; index++) {
            let cell = floor(q) + vec2(f32(index % 3) - 1.0, f32(index / 3) - 1.0);
            let to = cell + 0.15 + 0.70 * vec2(chance(cell), chance(cell + 57.0)) - q;
            let far = length(to);
            if (far < first.x) { second = first.x; first = vec3(far, to); } else { second = min(second, far); }
        }
        let own = chance(floor(q + first.yz) + 13.0);
        let round_ = smoothstep(0.02, 0.34, second - first.x);
        let faces = dot(first.yz, vec2(0.55, 0.83));
        sand = params.sand.rgb * mix(vec3(0.72, 0.76, 0.80), vec3(1.10, 1.04, 0.94), own) * (0.66 + 0.34 * round_ + 0.34 * faces + 0.12 * noise(bed / 5.0));
        sand = mix(params.sand.rgb * vec3(0.34, 0.42, 0.30), sand, round_);
    }
    // What was gathered came straight from the sun and is as warm as it; the rest came down from the whole sky.
    let light = params.sky.rgb * 0.80 + params.sun.rgb * (0.36 - 0.16 * deep) * min(gathered, 3.4);
    var color = sand * light * exp(-params.absorbed.rgb * deep);
    // A shaft of gathered light is seen in the water too, on its way down, before much of its red is gone.
    color += params.sun.rgb * vec3(0.20, 0.10, 0.07) * clamp(gathered - 1.1, 0.0, 1.8);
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


def water(width: float, height: float, at=(0.0, 0.0), whole=None, bed: str = "Sand"):
    """The water over a bed. A piece of it stands ``at`` a place of the desktop, which is ``whole`` high, and goes on what lies round it."""
    return shader(WATER, size=(width, height), at=tuple(map(float, at)), whole=float(whole or height), waves=waves(), sand=BEDS[bed],
                  rock=float(bed == "Rock"), sky=SKY, sun=SUN, absorbed=(*ABSORBED,), depth=(SHALLOW, DEEP))
