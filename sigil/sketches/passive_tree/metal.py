"""The frames of the skills as they are struck, how high metal stands, and the light that falls on it.

A drawing has three layers: its colours, its heights, and what of it is dressed in light. ``lit`` makes one picture of them.
"""

from functools import cache
from math import cos, radians, sin, sqrt, tau

import numpy as np
from sigil.compositor import layer, shader, stack

from sigil import Graphics, Path, paths

from .tree import ATTRIBUTE, GATE, GREATER, LESSER, MARK, NAMED, PILLAR, SETTING, SMALL

# Each kind of frame: how wide its well is, and what stands round that. A bar is its radius, its width, and how high its edge
# and its back are. Leaves are how many, the bearing of the first, where they stand and reach to, half their width, and height.
# Beads are the radius they lie on, how many, their size and height.
FRAMES = {
    SMALL: (34, [("bar", 45.5, 11, 0.12, 0.62), ("bar", 36.5, 4, 0.05, 0.36)]),
    NAMED: (48, [("leaves", 4, 45, 58, 76, 14, 0.5), ("leaves", 4, 0, 58, 73, 11, 0.45), ("bar", 61.5, 13, 0.2, 0.82), ("bar", 51, 5, 0.05, 0.45)]),
    SETTING: (57, [("bar", 68, 16, 0.12, 0.78), ("leaves", 4, 45, 76, 32, 10, 0.9), ("bar", 55, 4, 0.05, 0.35)]),
    PILLAR: (66, [("leaves", 4, 45, 86, 101, 13, 0.4), ("leaves", 4, 0, 82, 126, 21, 0.85), ("bar", 87.5, 14, 0.3, 0.95),
                  ("beads", 76, 36, 3.7, 0.7), ("bar", 68.5, 6, 0.1, 0.62)]),
    GATE: (40, [("leaves", 8, 0, 62, 80, 12, 0.5), ("bar", 60, 16, 0.2, 0.8), ("bar", 44, 6, 0.1, 0.5)]),
    LESSER: (52, [("bar", 70, 20, 0.2, 0.8), ("bar", 56, 5, 0.08, 0.5), ("beads", 70, 12, 5, 1.0)]),
    GREATER: (64, [("leaves", 6, 0, 80, 103, 17, 0.62), ("leaves", 6, 30, 80, 95, 10, 0.5), ("bar", 82, 16, 0.25, 0.9), ("bar", 68, 6, 0.1, 0.6)]),
    MARK: (20, [("bar", 34, 22, 0.2, 0.9)]),
}
FRAMES[ATTRIBUTE] = FRAMES[SMALL]


def reach_of(kind):
    """How far out the whole frame of a kind goes."""
    return max(sizes[3] if what == "leaves" else sizes[0] + sizes[1] / 2 if what == "bar" else sizes[0] + sizes[2]
               for what, *sizes in FRAMES[kind][1])


def turned(path, angle, scale=1.0, x=0.0, y=0.0):
    turn = radians(angle)
    return path.transformed((cos(turn) * scale, sin(turn) * scale, -sin(turn) * scale, cos(turn) * scale, x, y))


def leaf(turn, near, far, half):
    """A pointed leaf that stands on a ring, from ``near`` out of the middle to ``far``, or into it."""
    waist = near + (far - near) * 0.35
    return turned(Path.from_svg(f"M0 {-far}C{half * 0.25} {-(far + waist) / 2} {half} {-waist * 1.02} {half} {-near}H{-half}"
                                f"C{-half} {-waist * 1.02} {-half * 0.25} {-(far + waist) / 2} 0 {-far}Z"), turn)


def height(high):
    """What is written for metal that stands so high: its height, and that it is metal."""
    return min(high, 1.0), 1.0, 0.0


# `surface.height` rounds the edge of what is drawn by a blur, one shoulder for all of a drawing. A frame is a wide bar with a
# narrow one inside it, each round across its own width, so the height is drawn.
def bar(pen, path, width, low, high, levels=6):
    """A round bar along a path, as strokes laid one on another, each narrower and higher than the one beneath."""
    shares = [(at + 0.5) / levels for at in range(levels)]
    pen.no_fill()
    pen.stroke([(height(low + (high - low) * sqrt(1 - share * share)), width * (share + 0.5 / levels)) for share in shares])
    pen.path(path)


def raise_frame(pen, kind):
    """The parts of a frame as heights, a leaf being laid in five steps from its edge to its ridge and a bead in four."""
    for what, *sizes in FRAMES[kind][1]:
        if what == "bar":
            reach, width, low, high = sizes
            bar(pen, Path.circle(0, 0, reach), width, low, high)
            continue
        pen.no_stroke()
        if what == "beads":
            reach, count, size, high = sizes
            around = np.arange(count) * tau / count
            places = np.column_stack([np.sin(around), -np.cos(around)]) * reach
            for share in (1, 0.8, 0.6, 0.35):
                pen.fill(height(high * sqrt(1.06 - share * share)))
                pen.instances(Path.circle(0, 0, size * share), places)
            continue
        count, first, near, far, half, high = sizes
        for at in range(count):
            whole = leaf(first + 360 * at / count, near, far, half)
            for inset in (0, 0.16, 0.32, 0.5, 0.7):
                pen.fill(height(high * (0.35 + 0.95 * inset)))
                pen.path(paths.offset(whole, -half * inset) if inset else whole)


def silhouette(pen, kind, color, well="#070606"):
    """The same parts laid flat in one colour, and the well they stand round."""
    reach, parts = FRAMES[kind]
    pen.no_stroke()
    if well:
        pen.fill(well)
        pen.circle(0, 0, reach + 3)
    for what, *sizes in parts:
        if what == "bar":
            pen.no_fill()
            pen.stroke(color)
            pen.stroke_width(sizes[1])
            pen.circle(0, 0, sizes[0])
            continue
        pen.no_stroke()
        pen.fill(color)
        for at in range(sizes[1] if what == "beads" else sizes[0]):
            if what == "beads":
                pen.circle(sizes[0] * sin(tau * at / sizes[1]), -sizes[0] * cos(tau * at / sizes[1]), sizes[2])
            else:
                pen.path(leaf(sizes[1] + 360 * at / sizes[0], *sizes[2:5]))


@cache
def struck(kind, how):
    """A frame as a mark: ``"raised"`` as heights, ``"flat"`` in white with its well, or ``"bare"`` without."""
    pen = Graphics(400, 400)
    if how == "raised":
        raise_frame(pen, kind)
    else:
        silhouette(pen, kind, "#ffffff", "#070606" if how == "flat" else None)
    return pen


# How the metal leans, and how much of it lies in the shade of what stands round it. `surface.normal` works out the first
# from the same heights, but not the second, and what wears it is lit by the lights of a world: here the light is the
# drawing of what is taken, which falls on the flat page from every line of it at once.
RELIEF = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = 1.0 / frame.resolution;
    var wide = 0.0;
    for (var step = 0; step < 8; step++) {
        let turn = f32(step) * 0.7853982;
        wide += sample(input0, uv + vec2<f32>(cos(turn), sin(turn)) * unit * 6.0).r;
    }
    let here = sample(input0, uv);
    let right = vec2<f32>(unit.x, 0.0);
    let down = vec2<f32>(0.0, unit.y);
    let lean = vec2<f32>(sample(input0, uv + right).r - sample(input0, uv - right).r,
                         sample(input0, uv + down).r - sample(input0, uv - down).r) * 1.6;
    // How it leans, how much of the sky is kept from it by what stands round it, and that it is metal.
    return vec4<f32>(clamp(lean, vec2<f32>(-1.0), vec2<f32>(1.0)) * 0.5 + 0.5, clamp(0.5 + (here.r - wide / 8.0) * 0.8, 0.0, 1.0), 1.0);
}
"""

LIGHT = """
fn light_of(color: vec4<f32>) -> f32 { return dot(color.rgb, vec3<f32>(0.4, 0.45, 0.15)); }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = 1.0 / frame.resolution;
    let cold = sample(input0, uv);
    let relief = sample(input1, uv);
    let metal = sample(input2, uv).g;
    let dress = sample(input3, uv);
    let close = sample(input4, uv);
    let about = sample(input5, uv);
    let lean = (relief.rg - 0.5) * 2.0;
    let normal = normalize(vec3<f32>(-lean * 1.7, 1.0));
    let sunk = relief.b;

    // One cold light for the whole table, high to the upper left.
    let key = normalize(vec3<f32>(-0.55, -0.72, 0.62));
    let falls = max(dot(normal, key), 0.0);
    let glance = pow(max(dot(normal, normalize(key + vec3<f32>(0.0, 0.0, 1.0))), 0.0), 22.0);
    // What is taken gives light, and it falls on whatever is near from the side where it is brighter.
    let far = 9.0 * unit;
    let toward = vec2<f32>(light_of(sample(input5, uv + vec2<f32>(far.x, 0.0))) - light_of(sample(input5, uv - vec2<f32>(far.x, 0.0))),
                           light_of(sample(input5, uv + vec2<f32>(0.0, far.y))) - light_of(sample(input5, uv - vec2<f32>(0.0, far.y))));
    let side = toward / (length(toward) + 0.012);
    let warmed = max(dot(normal, normalize(vec3<f32>(side, 0.45))), 0.0);

    let bright = clamp(dress.a, 0.0, 1.0);
    let paint = dress.rgb / max(dress.a, 0.001);
    let iron = cold.rgb / max(cold.a, 0.001);
    let open = 0.45 + 1.1 * sunk;
    var metal_color = iron * (0.16 + 1.0 * falls * open) + (iron * 1.2 + 0.12) * glance * 0.8 * smoothstep(0.02, 0.2, light_of(vec4<f32>(iron, 1.0)));
    metal_color += iron * about.rgb * warmed * 3.2 + about.rgb * pow(warmed, 12.0) * 0.35;
    let lit_metal = paint * (0.36 + 0.95 * falls * open) + (paint * 0.5 + 0.5 * light_of(vec4<f32>(paint, 1.0))) * glance * 0.75;
    metal_color = mix(metal_color, lit_metal, bright);
    var flat_color = mix(iron * (1.0 + about.rgb * 3.0) + iron * close.rgb * 1.2, paint, bright);
    var color = mix(flat_color, metal_color, metal);
    color += close.rgb * 0.34 * (1.0 - 0.55 * metal) + about.rgb * 0.30;
    let most = max(color.r, max(color.g, color.b));
    color = mix(color, color / max(most, 1.0) + (most - 1.0) * 0.25, step(1.0, most));
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0);
}
"""


def relief(stands):
    """How a drawing of heights leans, for ``lit``. It is worked out once for a drawing that does not change."""
    return shader(RELIEF, stands)


def lit(cold, leaning, stands, dress, glow, size):
    """The picture of what is there and untaken, dressed in what is lit, with the light of that falling on the rest."""
    return shader(LIGHT, cold, leaning, stands, dress, stack(layer(glow, blur=2.2)), stack(layer(glow, blur=13)), size=size)
