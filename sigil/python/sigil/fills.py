"""Generated and repeating fills: each function answers a paint a graphics device works out pixel by pixel.

A fill is what :func:`sigil.compositor.shader` answers, so it goes
wherever that does: the pen's ``fill`` and ``stroke``, for shapes,
outlines and text; ``graphics.image``; the ``fill`` of an element; a layer
of a ``stack``, where a see-through fill lies over another; and the input
of a shader of the sketch's own::

    canvas.fill(stripes("gold", "navy", size=8, angle="45deg"))
    canvas.fill(turbulence("#0b1e26", "#8bd0bd", type="fractalNoise", base_frequency=0.01, num_octaves=4))
    canvas.fill(tile(leaf, size=24))

:func:`region` and :func:`frame` answer an image, cut from another, which
needs no device and goes wherever an image does.

Every length is in units, or text such as ``"8px"``, and every fill looks
the same at any scale. A fill is laid from ``(x, y)``, in the units of what it fills, so moving
that point moves the fill and not the shape. Angles are read as
:func:`sigil.elements.linear` reads them: radians, or text such as
``"45deg"``, clockwise from straight up.

A colour is any the package reads, ``"transparent"`` among them, and
colours are mixed in sRGB with each multiplied by its alpha. An edge
between two colours is softened by the pixel it falls in and no more, so
a pattern finer than the pixels turns into its mean colour.

A program's text depends only on how many colours it is given and all
else is a uniform, so a fill whose numbers move with the clock is one
program and one composition from frame to frame.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from collections.abc import Sequence
from functools import lru_cache
from typing import Literal, TypeAlias

from ._angle import read as _radians
from ._checked import count as read_count
from ._checked import number, numbers
from ._checked import seed as read_seed
from ._drawn import Drawing, node, tiled
from ._length import read as _units
from ._native import Image, Path
from ._position import distance as _length
from ._position import origin as _point
from ._stops import _stops as _read_stops
from .color import Color, rgba
from .compositor import Node, Shader, Shown, is_maker, shader
from .motion.chance import OCTAVES, _key

__all__ = ["checker", "distance", "dots", "frame", "grain", "rays", "region", "rings", "stripes", "tile", "turbulence"]

#: A colour and how wide its run is, or a colour alone, whose width is the pattern's own.
Run: TypeAlias = Color | tuple[Color, float | str]
#: A colour and where it stands, or a colour alone, which stands evenly between those beside it.
Stop: TypeAlias = Color | tuple[Color, float | str]
#: How a tile repeats along one axis: CSS's words for a background, and ``reflect``, which turns every other one over.
Way: TypeAlias = Literal["repeat", "no-repeat", "space", "round", "reflect"]
#: A length in units, text such as ``"50%"`` of the room there is, or ``None`` for what the other side makes it.
Side: TypeAlias = float | str | None


# What the programs are written from.

#: Where a pixel is, in units from the fill's origin, and half the width of a pixel in units.
PLACE = """
fn place(uv: vec2<f32>) -> vec2<f32> { return uv * frame.resolution / frame.scale - params.origin; }
fn half_pixel() -> f32 { return 0.5 / frame.scale; }
"""

#: Three random numbers of 32 bits for three whole numbers.
CHANCE = """
fn chance(x: i32, y: i32, z: i32) -> vec3<u32> {
    var drawn = vec3<u32>(bitcast<u32>(x), bitcast<u32>(y), bitcast<u32>(z)) * 1664525u + 1013904223u;
    drawn.x += drawn.y * drawn.z; drawn.y += drawn.z * drawn.x; drawn.z += drawn.x * drawn.y;
    drawn = drawn ^ (drawn >> vec3<u32>(16u));
    drawn.x += drawn.y * drawn.z; drawn.y += drawn.z * drawn.x; drawn.z += drawn.x * drawn.y;
    return drawn;
}
"""


@lru_cache(maxsize=None)
def _runs(count: int, program: str) -> str:
    """``program`` with ``runs(start, end)``, the mean colour between two places of ``count`` runs that repeat.

    ``laid`` is the colours summed from the start of the first run, which
    is what makes the mean exact however many runs the stretch crosses.
    """
    laid = " + ".join(
        f"params.color{index} * clamp(t - {begins}, 0.0, params.end{index} - {begins})"
        for index in range(count) for begins in [f"params.end{index - 1}" if index else "0.0"])
    return f"""
fn laid(t: f32) -> vec4<f32> {{ return {laid}; }}
fn runs(start: f32, end: f32) -> vec4<f32> {{
    let period = params.end{count - 1};
    let first = start - floor(start / period) * period;
    let last = first + end - start;
    let turns = floor(last / period);
    return (laid(last - turns * period) + turns * laid(period) - laid(first)) / (end - start);
}}
""" + program


@lru_cache(maxsize=None)
def _stops(count: int, program: str) -> str:
    """``program`` with ``stops(start, end)``, the mean colour between two places of a gradient of ``count`` stops.

    The gradient holds its end colours past its ends; that of ``stops_repeating`` begins again there.
    """
    last = count - 1
    spans = "".join(
        f"\n        + span(t, params.color{index}, params.color{after}, params.place{index}, params.place{after})"
        for index, after in zip(range(last), range(1, count)))
    return f"""
fn span(t: f32, first: vec4<f32>, second: vec4<f32>, start: f32, end: f32) -> vec4<f32> {{
    let along = clamp(t - start, 0.0, end - start);
    return first * along + (second - first) * (along * along / (2.0 * max(end - start, 0.000001)));
}}
fn laid(t: f32) -> vec4<f32> {{
    return params.color0 * min(t - params.place0, 0.0) + params.color{last} * max(t - params.place{last}, 0.0){spans};
}}
fn stops(start: f32, end: f32) -> vec4<f32> {{ return (laid(end) - laid(start)) / (end - start); }}
fn stops_repeating(start: f32, end: f32) -> vec4<f32> {{
    let period = params.place{last} - params.place0;
    let first = start - floor((start - params.place0) / period) * period;
    let last = first + end - start;
    let turns = floor((last - params.place0) / period);
    return (laid(last - turns * period) + turns * laid(params.place{last}) - laid(first)) / (end - start);
}}
""" + program


STRIPES = PLACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = dot(place(uv), params.toward);
    let reach = max(half_pixel(), params.soft * 0.5);
    return runs(along - reach, along + reach);
}
"""

RINGS = PLACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let out = length(place(uv));
    let reach = max(half_pixel(), params.soft * 0.5);
    return runs(max(out - reach, 0.0), out + reach);
}
"""

RAYS = PLACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let point = place(uv);
    let shares = params.shares / 6.283185307179586;
    let along = (atan2(point.x, -point.y) - params.start) * shares;
    let reach = max(half_pixel() / max(length(point), half_pixel()) * shares, params.soft * 0.5);
    return runs(along - reach, along + reach);
}
"""

CHECKER = PLACE + """
fn even(t: f32) -> f32 { let pair = floor(t * 0.5); return pair + min(t - 2.0 * pair, 1.0); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let point = place(uv);
    let reach = half_pixel() / params.size;
    let across = vec2<f32>(dot(point, params.turn), dot(point, vec2<f32>(-params.turn.y, params.turn.x))) / params.size;
    let share = vec2<f32>(even(across.x + reach) - even(across.x - reach),
                          even(across.y + reach) - even(across.y - reach)) / (2.0 * reach);
    return mix(params.second, params.first, share.x * share.y + (1.0 - share.x) * (1.0 - share.y));
}
"""


@lru_cache(maxsize=None)
def _dots(count: int) -> str:
    """Round dots, one to each cell of a square lattice, each with the colour chance gives it of ``count``."""
    chosen = "".join(f"\n    if (pick >= {index}u) {{ color = params.color{index}; }}" for index in range(1, count))
    return PLACE + CHANCE + f"""
fn color_of(pick: u32) -> vec4<f32> {{
    var color = params.color0;{chosen}
    return color;
}}
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    let point = place(uv);
    let across = vec2<f32>(dot(point, params.turn), dot(point, vec2<f32>(-params.turn.y, params.turn.x)))
        / params.spacing;
    let cell = vec2<i32>(floor(across));
    // A dot that keeps to its own cell is drawn there alone; any other reaches into the cells beside it.
    let beside = i32(params.beside);
    var painted = params.background;
    for (var row = -beside; row <= beside; row++) {{
        for (var column = -beside; column <= beside; column++) {{
            let home = cell + vec2<i32>(column, row);
            let drawn = chance(home.x, home.y, i32(params.seed));
            let strayed = vec2<f32>(drawn.xy >> vec2<u32>(16u)) / 65536.0 - 0.5;
            let center = vec2<f32>(home) + 0.5 + strayed * params.jitter;
            let radius = mix(params.radius.x, params.radius.y, f32(drawn.z >> 16u) / 65535.0);
            let outside = length(center - across) * params.spacing - radius;
            // A dot smaller than a pixel covers its share of one.
            let covered = min(4.0 * radius * radius * frame.scale * frame.scale, 1.0)
                * clamp(0.5 - outside / max(params.soft, 2.0 * half_pixel()), 0.0, 1.0);
            let ink = color_of(((drawn.z & 65535u) * {count}u) >> 16u) * covered;
            painted = ink + painted * (1.0 - ink.a);
        }}
    }}
    return painted;
}}
"""


#: Gradient noise summed over octaves. ``Noise`` is one number, or four that are independent of one another,
#: each from its own part of the one draw a lattice corner makes. Every gradient turns a whole number of times
#: as the evolution goes from 0 to 1, so the noise there is the noise at 0.
TURBULENCE = PLACE + CHANCE + """
fn corner(cell: vec2<i32>, away: vec2<i32>, inside: vec2<f32>, octave: i32) -> Noise {
    let drawn = chance(cell.x + away.x, cell.y + away.y, i32(params.seed) * 64 + octave);
    let whole = f32((drawn.z >> 16u) & 1u) + 1.0;
    let turns = select(-whole, whole, (drawn.z >> 31u) == 1u) * params.evolution;
    let angle = (heading(drawn) + turns) * 6.283185307179586;
    let reach = inside - vec2<f32>(away);
    return cos(angle) * reach.x + sin(angle) * reach.y;
}
fn noise(point: vec2<f32>, octave: i32) -> Noise {
    let cell = vec2<i32>(floor(point));
    let inside = fract(point);
    let eased = inside * inside * (3.0 - 2.0 * inside);
    let above = mix(corner(cell, vec2<i32>(0, 0), inside, octave),
                    corner(cell, vec2<i32>(1, 0), inside, octave), eased.x);
    let below = mix(corner(cell, vec2<i32>(0, 1), inside, octave),
                    corner(cell, vec2<i32>(1, 1), inside, octave), eased.x);
    return mix(above, below, eased.y);
}
fn turbulence(uv: vec2<f32>) -> Noise {
    var point = place(uv) * params.base_frequency;
    var weight = 1.0;
    var total = Noise();
    for (var octave = 0; octave < i32(params.num_octaves); octave++) {
        let layer = noise(point, octave);
        total += select(layer, abs(layer), params.folded > 0.5) * weight;
        point *= 2.0;
        weight *= 0.5;
    }
    return select(total * 0.5 + 0.5, total, params.folded > 0.5);
}
"""

TURBULENCE_CHANNELS = """
alias Noise = vec4<f32>;
fn heading(drawn: vec3<u32>) -> Noise {
    return vec4<f32>(vec4<u32>(drawn.x & 65535u, drawn.x >> 16u, drawn.y & 65535u, drawn.y >> 16u)) / 65536.0;
}
""" + TURBULENCE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let channels = clamp(turbulence(uv), vec4<f32>(0.0), vec4<f32>(1.0));
    return vec4<f32>(channels.rgb * channels.a, channels.a);
}
"""

TURBULENCE_COLORS = """
alias Noise = f32;
fn heading(drawn: vec3<u32>) -> Noise { return f32(drawn.x >> 8u) / 16777216.0; }
""" + TURBULENCE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let level = turbulence(uv);
    let reach = max(fwidth(level) * 0.5, 0.001);
    return stops(level - reach, level + reach);
}
"""

GRAIN = PLACE + CHANCE + """
fn light(cell: vec2<i32>) -> f32 { return f32(chance(cell.x, cell.y, i32(params.seed)).x >> 8u) / 8388608.0 - 1.0; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // Each grain is centred on a cell, so grains a pixel across keep all their light.
    let point = place(uv) / params.size - 0.5;
    let cell = vec2<i32>(floor(point));
    let inside = fract(point);
    let eased = inside * inside * (3.0 - 2.0 * inside);
    let lit = mix(mix(light(cell), light(cell + vec2<i32>(1, 0)), eased.x),
                  mix(light(cell + vec2<i32>(0, 1)), light(cell + vec2<i32>(1, 1)), eased.x), eased.y);
    let drawn = DRAWN;
    return vec4<f32>(clamp(drawn.rgb + lit * params.amount * drawn.a, vec3<f32>(0.0), vec3<f32>(drawn.a)), drawn.a);
}
"""
GRAIN_OVER_COLOR = GRAIN.replace("DRAWN", "params.color")
GRAIN_OVER_PICTURE = GRAIN.replace("DRAWN", "sample(input0, uv)")

#: How far a pixel is from an outline, less than nothing inside it. ``input0`` holds the outline's points as
#: :class:`Outline` writes them.
DISTANCE = PLACE + """
fn read(texel: vec4<f32>) -> f32 { return (texel.r * 256.0 + texel.g) * 255.0 / 65535.0; }
fn outline_distance(point: vec2<f32>) -> f32 {
    var nearest = 1e30;
    var winding = 0;
    var before = vec2<f32>(0.0);
    let width = i32(textureDimensions(input0).x);
    for (var index = 0; index < i32(params.count); index++) {
        let across = textureLoad(input0, vec2<i32>(index % width, index / width * 2), 0);
        let down = textureLoad(input0, vec2<i32>(index % width, index / width * 2 + 1), 0);
        let after = params.corner + vec2<f32>(read(across), read(down)) * params.extent;
        // Blue says how the outline comes to the point: not at all, by a line, or by a line of a closed outline.
        if (across.b > 0.25) {
            let line = after - before;
            let from_start = point - before;
            let apart = from_start - line * clamp(dot(from_start, line) / max(dot(line, line), 1e-12), 0.0, 1.0);
            nearest = min(nearest, dot(apart, apart));
            let side = line.x * from_start.y - line.y * from_start.x;
            if (across.b > 0.75 && (before.y <= point.y) != (after.y <= point.y)) {
                if (after.y > before.y && side > 0.0) { winding += 1; }
                if (after.y < before.y && side < 0.0) { winding -= 1; }
            }
        }
        before = after;
    }
    return select(sqrt(nearest), -sqrt(nearest), winding != 0);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let away = outline_distance(place(uv));
    return STOPS(away - half_pixel(), away + half_pixel());
}
"""
DISTANCE_ONCE = DISTANCE.replace("STOPS", "stops")
DISTANCE_REPEATING = DISTANCE.replace("STOPS", "stops_repeating")

#: A drawing repeated over the room there is. ``input0`` holds the tile alone, ``extent`` units of it.
TILE = """
const ONCE = 0.0; const REPEAT = 1.0; const MIRROR = 2.0; const SPACE = 3.0; const ROUND = 4.0;
// How large a tile is in the room, before any is rounded.
fn sized(room: vec2<f32>) -> vec2<f32> {
    let share = room / params.natural;
    if (params.fit == 1.0) { return params.natural * min(share.x, share.y); }
    if (params.fit == 2.0) { return params.natural * max(share.x, share.y); }
    let said = params.size + params.size_share * room;
    if (said.x > 0.0 && said.y > 0.0) { return said; }
    if (said.x > 0.0) { return vec2<f32>(said.x, said.x * params.natural.y / params.natural.x); }
    if (said.y > 0.0) { return vec2<f32>(said.y * params.natural.x / params.natural.y, said.y); }
    return params.natural;
}
fn rounded(room: f32, size: f32, way: f32) -> f32 {
    return select(size, room / max(floor(room / size + 0.5), 1.0), way == ROUND);
}
// Along one axis, where in a tile a point is, and how much of the pixel there a tile covers.
fn laid(point: f32, room: f32, size: f32, start: f32, way: f32) -> vec2<f32> {
    let across = point - start;
    if (way == REPEAT || way == ROUND) { return vec2<f32>(across - floor(across / size) * size, 1.0); }
    if (way == MIRROR) {
        let turned = across - floor(across / (2.0 * size)) * 2.0 * size;
        return vec2<f32>(min(turned, 2.0 * size - turned), 1.0);
    }
    var inside = across;
    let count = floor(room / size + 0.0001);
    if (way == SPACE && count > 1.5) {
        // The first and the last touch the edges, wherever one alone would be placed.
        let period = (room - size) / (count - 1.0);
        inside = point - clamp(floor(point / period + (1.0 - size / period) * 0.5), 0.0, count - 1.0) * period;
    }
    let reach = 0.5 / frame.scale;
    return vec2<f32>(inside, clamp((min(inside + reach, size) - max(inside - reach, 0.0)) / (2.0 * reach), 0.0, 1.0));
}
fn texel(at: vec2<f32>, texels: vec2<f32>) -> vec4<f32> {
    let ways = params.ways;
    let within = select(clamp(at, vec2<f32>(0.0), texels - 1.0), at - floor(at / texels) * texels,
                        (ways == vec2<f32>(REPEAT)) | (ways == vec2<f32>(ROUND)));
    return textureLoad(input0, vec2<i32>(within), 0);
}
fn smoothed(at: vec2<f32>, texels: vec2<f32>) -> vec4<f32> {
    let corner = floor(at - 0.5);
    let share = at - 0.5 - corner;
    return mix(mix(texel(corner, texels), texel(corner + vec2<f32>(1.0, 0.0), texels), share.x),
               mix(texel(corner + vec2<f32>(0.0, 1.0), texels), texel(corner + 1.0, texels), share.x), share.y);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let whole = frame.resolution / frame.scale;
    let room = select(whole, params.room, params.room.x > 0.0);
    let first = sized(room);
    var size = vec2<f32>(rounded(room.x, first.x, params.ways.x), rounded(room.y, first.y, params.ways.y));
    // A side that follows the other goes on following it when that one is rounded.
    if (params.follows.x == 1.0 && params.ways.x != ROUND) { size.x = first.x * size.y / first.y; }
    if (params.follows.y == 1.0 && params.ways.y != ROUND) { size.y = first.y * size.x / first.x; }
    let start = params.position + params.position_share * (room - size);
    let point = uv * whole;
    let across = laid(point.x, room.x, size.x, start.x, params.ways.x);
    let down = laid(point.y, room.y, size.y, start.y, params.ways.y);
    let covered = across.y * down.y;
    if (covered <= 0.0) { return vec4<f32>(0.0); }
    // A tile that ends inside a pixel of its own ends at the last whole one.
    let texels = clamp(floor(params.extent * frame.scale + 0.01), vec2<f32>(1.0), vec2<f32>(textureDimensions(input0)));
    let at = vec2<f32>(across.x, down.x) / size * texels;
    // Where many of the tile's pixels fall in one of these, it is read often enough to be their mean.
    let step = texels / size / frame.scale;
    let reads = clamp(ceil(step * 0.5), vec2<f32>(1.0), vec2<f32>(8.0));
    var total = vec4<f32>(0.0);
    for (var row = 0.5; row < reads.y; row += 1.0) {
        for (var column = 0.5; column < reads.x; column += 1.0) {
            let read = at + (vec2<f32>(column, row) / reads - 0.5) * step;
            if (params.pixelated > 0.5) { total += texel(floor(read), texels); } else { total += smoothed(read, texels); }
        }
    }
    return total / (reads.x * reads.y) * covered;
}
"""


# What the functions read their options with.


def _ink(color: Color) -> tuple[float, float, float, float]:
    """A colour as a program takes it, multiplied by its alpha."""
    red, green, blue, alpha = rgba(color)
    return (red * alpha, green * alpha, blue * alpha, alpha)


def _length_of(name: str, value: float | str) -> float:
    """A length in units: a number, or text such as ``"8px"``."""
    return _units(name, value, relative=False)


def _reach(name: str, value: float | str) -> float:
    """A length that is 0 or more."""
    return number(name, _length_of(name, value), "a length, 0 or more", least=0.0)


def _above_zero(name: str, value: float | str) -> float:
    read = _length_of(name, value)
    if not read > 0.0:
        raise ValueError(f"'{name}' is more than 0, not {value}")
    return read


def _enlarged(scale: float) -> float:
    """How many times as large a fill is as its lengths say."""
    if not number("scale", scale) > 0.0:
        raise ValueError(f"'scale' is more than 0, not {scale}")
    return float(scale)


def _origin(x: float | str, y: float | str) -> tuple[float, float]:
    return _length_of("x", x), _length_of("y", y)


def _paired(name: str, value: Run | Stop) -> tuple[Color, float | None]:
    """A colour with the length written beside it, if there is one."""
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return (value[0], _length_of(name, value[1]))
    return (value, None)


def _run_uniforms(name: str, runs: Sequence[Run], size: float | str, scale: float = 1.0) -> dict[str, object]:
    """Each run's colour, and where it ends when it is ``scale`` times as wide as it says."""
    if not runs:
        raise ValueError(f"{name} takes at least one colour")
    size = _length_of("size", size)
    uniforms: dict[str, object] = {}
    end = 0.0
    for index, run in enumerate(runs):
        color, width = _paired(name, run)
        width = size if width is None else width
        if width < 0.0:
            raise ValueError(f"a run of {name} is 0 or more wide, not {width}")
        end += width * scale
        uniforms[f"color{index}"] = _ink(color)
        uniforms[f"end{index}"] = end
    if not end > 0.0:
        raise ValueError(f"the runs of {name} are more than 0 wide together, not {end}")
    return uniforms


def _stop_uniforms(name: str, stops: Sequence[Stop], placed: bool) -> dict[str, object]:
    """Each stop's colour and place: a length where each is ``placed``, else a gradient's, from 0 to 1."""
    if len(stops) < 2:
        raise ValueError(f"{name} takes at least two colours")
    if placed:
        read = [_paired(name, stop)[::-1] for stop in stops]
        if any(place is None for place, _ in read):
            raise ValueError(f"{name} takes each colour with its place in units, (colour, place)")
    else:
        read = _read_stops(stops)
    uniforms: dict[str, object] = {}
    furthest = -math.inf
    for index, (place, color) in enumerate(read):
        # A stop placed before the one ahead of it stands where that one does, as in CSS.
        furthest = max(furthest, place)
        uniforms[f"color{index}"] = _ink(color)
        uniforms[f"place{index}"] = furthest
    return uniforms


def _seeded(seed: int | str) -> float:
    """A seed as a program takes it: a whole number single precision holds."""
    seed = read_seed(seed)
    return float((_key("fill", seed) if isinstance(seed, str) else seed) & 0xFFFFFF)


# The fills.


def stripes(*runs: Run, size: float | str = 8.0, angle: float | str = "180deg", soft: float | str = 0.0,
            scale: float = 1.0, x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another, over and over, along a line at ``angle``: down, when it is not said.

    A run is a colour ``size`` wide, or ``(colour, width)``. ``soft`` is
    how wide the blend at each edge is; at 0 the edges are hard. ``scale``
    enlarges the whole, every run and blend, about ``(x, y)``.
    """
    scale = _enlarged(scale)
    uniforms = _run_uniforms("stripes", runs, size, scale)
    turned = _radians("angle", angle)
    return shader(_runs(len(runs), STRIPES), **uniforms, origin=_origin(x, y),
                  toward=(math.sin(turned), -math.cos(turned)), soft=_reach("soft", soft) * scale)


def rings(*runs: Run, size: float | str = 8.0, soft: float | str = 0.0, scale: float = 1.0,
          x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another, over and over, outward from ``(x, y)``; they are said as :func:`stripes`'."""
    scale = _enlarged(scale)
    return shader(_runs(len(runs), RINGS), **_run_uniforms("rings", runs, size, scale), origin=_origin(x, y),
                  soft=_reach("soft", soft) * scale)


def rays(*runs: Run, count: int = 12, start: float | str = 0.0, soft: float = 0.0,
         x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another round ``(x, y)``, clockwise from ``start``, ``count`` times in the turn.

    A run is a colour, or ``(colour, share)`` for one wider or narrower
    than another; ``soft`` is the blend at each edge, in the same shares.
    """
    count = read_count("count", count, least=1)
    uniforms = _run_uniforms("rays", runs, 1.0)
    return shader(_runs(len(runs), RAYS), **uniforms, origin=_origin(x, y), start=_radians("start", start),
                  soft=number("soft", soft, "a number, 0 or more", least=0.0),
                  shares=count * uniforms[f"end{len(runs) - 1}"])


def checker(first: Color, second: Color, *, size: float | str = 8.0, angle: float | str = 0.0,
            x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Squares ``size`` a side in two colours by turns, the first at ``(x, y)``, turned by ``angle``."""
    turned = _radians("angle", angle)
    return shader(CHECKER, first=_ink(first), second=_ink(second), size=_above_zero("size", size),
                  origin=_origin(x, y),                  turn=(math.cos(turned), math.sin(turned)))


def dots(*colors: Color, spacing: float | str = 12.0, radius: float | str | tuple[float | str, float | str] = 2.0,
         jitter: float = 0.0, angle: float | str = 0.0, background: Color = "transparent", soft: float | str = 0.0,
         seed: int | str = 0, scale: float = 1.0, x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Round dots, one to each square of a lattice ``spacing`` apart, turned by ``angle``, over a ``background``.

    ``jitter`` is how far each may stray from the middle of its square: 0
    is a grid and 1 is a speckle. A ``radius`` of two numbers is the
    smallest and the largest, up to the spacing; each dot takes a radius
    between them, and one of ``colors``, by chance. ``soft`` is how wide
    the blend at a dot's edge is. ``scale`` enlarges the whole, the
    lattice and its dots, about ``(x, y)``.
    """
    if not colors:
        raise ValueError("dots takes at least one colour")
    smallest, largest = (_length_of("radius", side)
                         for side in (radius if isinstance(radius, (tuple, list)) else (radius, radius)))
    soft = _reach("soft", soft)
    spacing = _above_zero("spacing", spacing)
    if not 0.0 <= smallest <= largest <= spacing:
        raise ValueError(f"the radius of a dot is from 0 to its spacing, {spacing:g}, not {radius}")
    numbers(jitter=jitter)
    if not 0.0 <= jitter <= 1.0:
        raise ValueError(f"'jitter' is from 0 to 1, not {jitter}")
    scale = _enlarged(scale)
    spacing, smallest, largest, soft = (length * scale for length in (spacing, smallest, largest, soft))
    turned = _radians("angle", angle)
    kept = spacing * (1.0 - jitter) >= 2.0 * largest + soft + 2.0
    return shader(_dots(len(colors)), **{f"color{index}": _ink(color) for index, color in enumerate(colors)},
                  background=_ink(background), origin=_origin(x, y), turn=(math.cos(turned), math.sin(turned)),
                  spacing=spacing, radius=(smallest, largest), jitter=jitter, soft=soft, seed=_seeded(seed),
                  beside=0 if kept else 1)


def turbulence(*stops: Stop, type: Literal["turbulence", "fractalNoise"] = "turbulence",
               base_frequency: float | tuple[float, float] = 0.02, num_octaves: int = 1,
               seed: int | str = 0, evolution: float = 0.0, x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Noise in the words of SVG's ``feTurbulence``, as the colours of a gradient or, with none, as four channels.

    ``base_frequency`` is how many features there are to a unit, one
    number or one across and one down; each octave past the first adds
    detail twice as fine and half as strong. ``"fractalNoise"`` lies about
    0.5 like cloud, and ``"turbulence"`` rises from 0 along its creases
    like marble. A stop is a colour, or ``(colour, place)`` with the place
    the noise it stands at, 0 to 1 or ``"60%"``; two at one place cut the
    noise there. The pattern a ``seed`` makes is this function's own, and
    not the one a browser makes of it.
    ``evolution`` changes the noise where it stands, and comes back to
    where it began at every whole number.
    """
    if type not in ("turbulence", "fractalNoise"):
        raise ValueError(f"'{type}' is not a type of turbulence: use turbulence or fractalNoise")
    num_octaves = read_count("num_octaves", num_octaves, least=1, most=OCTAVES)
    numbers(evolution=evolution)
    across, down = base_frequency if isinstance(base_frequency, (tuple, list)) else (base_frequency, base_frequency)
    frequency = number("base_frequency", across), number("base_frequency", down)
    program, uniforms = TURBULENCE_CHANNELS, {}
    if stops:
        program, uniforms = _stops(len(stops), TURBULENCE_COLORS), _stop_uniforms("turbulence", stops, False)
    return shader(program, **uniforms, origin=_origin(x, y), base_frequency=frequency, num_octaves=num_octaves,
                  folded=1 if type == "turbulence" else 0, seed=_seeded(seed), evolution=evolution % 1.0)


def grain(drawing: Color | Drawing, *, amount: float = 0.06, size: float | str = 1.0, seed: int | str = 0,
          x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """A ``drawing`` with grain in it: each grain, ``size`` across, lightens or darkens it by ``amount`` at most.

    The drawing may be a colour, an image or another fill. Where it is
    see-through the grain is too. A ``seed`` that changes with each frame
    makes the grain of film.
    """
    options = dict(amount=number("amount", amount), size=_above_zero("size", size), seed=_seeded(seed),
                   origin=_origin(x, y))
    if isinstance(drawing, (Node, Image)) or is_maker(drawing):
        return shader(GRAIN_OVER_PICTURE, node(drawing), **options)
    return shader(GRAIN_OVER_COLOR, color=_ink(drawing), **options)


def distance(path: Path, *stops: Stop, repeat: bool = False, scale: float = 1.0, x: float | str = 0.0,
             y: float | str = 0.0) -> Shader:
    """Colours by how far from the outline of ``path`` they stand: soft edges, borders, glows and contours.

    A stop is ``(colour, place)`` with the place in units from the
    outline, less than 0 inside it. The first and last colours hold past
    their places, or with ``repeat`` begin again there. A path drawn from
    another point is moved to ``(x, y)``; one left open is a line, and has
    no inside. ``scale`` enlarges the whole, the path and the places,
    about ``(x, y)``.
    """
    scale = _enlarged(scale)
    uniforms = _stop_uniforms("distance", stops, True)
    uniforms.update((name, place * scale) for name, place in uniforms.items() if name.startswith("place"))
    outline = _outline(path.to_svg())
    if repeat and uniforms["place0"] == uniforms[f"place{len(stops) - 1}"]:
        raise ValueError("a distance that repeats has its last place past its first")
    return shader(_stops(len(stops), DISTANCE_REPEATING if repeat else DISTANCE_ONCE), outline, **uniforms,
                  origin=_origin(x, y), corner=tuple(side * scale for side in outline.maker.corner),
                  extent=tuple(side * scale for side in outline.maker.extent),
                  count=outline.maker.count)


def tile(drawing: Drawing, *,
         repeat: Literal["repeat", "repeat-x", "repeat-y", "no-repeat", "space", "round", "reflect"]
         | tuple[Way, Way] = "repeat",
         size: Side | Literal["contain", "cover"] | tuple[Side, Side] = None,
         position: str | tuple[float | str, float | str] = (0.0, 0.0),
         room: tuple[float, float] | None = None, image_rendering: Literal["auto", "pixelated"] = "auto") -> Shader:
    """A drawing or an image over and over, as CSS repeats the image of a background.

    ``repeat`` is a word of ``background-repeat``, or two, across then
    down: ``space`` fits whole tiles with even gaps, ``round`` stretches
    them until they fit, and ``reflect``, which CSS has not, turns every
    other one over so that edges meet themselves. ``size`` is the width,
    with the height in proportion, or both, where ``None`` is in
    proportion; unsaid, it is the drawing's own. ``position`` is where the
    first tile lies, such as ``(8, 0)``, ``("50%", 0)`` or ``"center"``;
    one that moves scrolls the tiles. ``image_rendering`` is for an image:
    ``"auto"`` mixes neighbouring pixels where it is laid at another size
    and ``"pixelated"`` shows the nearest as a square of its colour.

    Percentages, ``contain``, ``cover``, ``space`` and ``round`` are of the
    ``room`` there is. Unsaid, it is the rectangle an image is shown in,
    and for a fill the whole of the graphics or tree; an element's own
    room is said by a fill of its size,
    ``fill=lambda width, height: tile(leaf, repeat="round", room=(width, height))``.
    """
    if image_rendering not in ("auto", "pixelated"):
        raise ValueError(f"'{image_rendering}' is not an image_rendering: use auto or pixelated")
    if image_rendering != "auto" and not isinstance(drawing, Image):
        raise TypeError("a tile takes an image_rendering for an image: a drawing is made as fine as it is shown")
    ways = _WAYS.get(repeat) if isinstance(repeat, str) else tuple(_AXIS_WAYS.get(way) for way in repeat)
    if ways is None or len(ways) != 2 or None in ways:
        raise ValueError(f"{repeat!r} is not how a tile repeats: use one of {', '.join(_WAYS)}, or two of "
                         f"{', '.join(_AXIS_WAYS)}, across then down")
    if room is not None:
        numbers(room=room[0])
        numbers(room=room[1])
    if room is not None and not (room[0] > 0.0 and room[1] > 0.0):
        raise ValueError(f"the room tiles are laid in has a size, and {room} is none")
    fit = _FITS.get(size, 0.0) if isinstance(size, str) else 0.0
    sides = (None, None) if fit else size if isinstance(size, (tuple, list)) else (size, None)
    across, down = ((0.0, False) if side is None else _length("size", side, relative=False) for side in sides)
    for side, (amount, _) in zip(sides, (across, down)):
        if side is not None:
            _above_zero("size", amount)
    units, share = zip(*((0.0, amount) if shared else (amount, 0.0) for amount, shared in (across, down)))
    shown, natural, extent = _tile(drawing, units)
    placed = _point("position", "center center" if position == "center" else position, relative=False)
    offset, place = zip(*((0.0, amount) if shared else (amount, 0.0) for amount, shared in placed))
    return shader(TILE, shown, natural=natural, extent=extent, fit=fit, size=units, size_share=share, ways=ways,
                  follows=tuple(float(side is None and not fit) for side in sides), position=offset,
                  position_share=place, room=(0.0, 0.0) if room is None else room,
                  pixelated=float(image_rendering == "pixelated"))


def region(image: Image, x: int, y: int, width: int, height: int) -> Image:
    """The part of ``image`` with its top left pixel at ``(x, y)``, ``width`` by ``height`` pixels, as an image.

    It is what a canvas's ``drawImage`` takes as its source and CSS as
    ``object-view-box: xywh()``: one picture of a sheet of them. The
    pixels are copied the first time a part is asked for and kept while
    its image is among the last few cut, so it may be asked for in every
    frame; no other part shows at its edges however far it is stretched.
    """
    return _cut(image, (x, y, width, height))


def frame(image: Image, index: float, *, columns: int = 1, rows: int = 1) -> Image:
    """The picture at ``index`` of a sheet of ``columns`` by ``rows`` of them, row by row from the top left.

    An index between two is the first of them, and one past the last goes
    round again, so ``frame(sheet, time * 12, columns=4, rows=2)`` plays
    the sheet at twelve frames a second. Like :func:`region` it is an
    image, and copied once.
    """
    columns, rows = read_count("columns", columns, least=1), read_count("rows", rows, least=1)
    numbers(index=index)
    if image.width % columns or image.height % rows:
        raise ValueError(f"{columns} columns and {rows} rows do not divide an image of {image.width} by "
                         f"{image.height} pixels into whole ones")
    row, column = divmod(math.floor(index) % (columns * rows), columns)
    width, height = image.width // columns, image.height // rows
    return region(image, column * width, row * height, width, height)


# A tile as a program reads it, and a part of an image.


_AXIS_WAYS = {"no-repeat": 0.0, "repeat": 1.0, "reflect": 2.0, "space": 3.0, "round": 4.0}
_WAYS = {"repeat-x": (1.0, 0.0), "repeat-y": (0.0, 1.0), **{word: (way, way) for word, way in _AXIS_WAYS.items()}}
_FITS = {"contain": 1.0, "cover": 2.0}


def _tile(drawing: Drawing, size: tuple[float, float]) -> tuple[Shown, tuple, tuple]:
    """A drawing as a program's input, with its own size and how many units of it are drawn; ``size`` is 0 unsaid."""
    density = 1.0
    if isinstance(drawing, Node):
        # A composition is made at the size it is shown at.
        natural = size
        if not (size[0] and size[1]):
            raise ValueError("a composition has no size of its own: give the tile both sides of its size in units")
    elif isinstance(drawing, Image) or is_maker(drawing):
        natural = (float(drawing.width), float(drawing.height))
        if not isinstance(drawing, Image):
            # A drawing is made as fine as it is shown, so that one shown larger is not blurred.
            density = max(shown / own for shown, own in zip(size, natural)) or 1.0
    else:
        raise TypeError(f"a tile is a drawing, an image or a composition, not {drawing!r}")
    shown = tiled(drawing, *natural, density)
    if isinstance(drawing, Image):
        # Every pixel an image has is a whole one, so all of them are read.
        return shown, natural, (1e9, 1e9)
    return shown, natural, (natural[0] * density, natural[1] * density)


#: How many bytes of the images parts were cut from are kept, that of the last image cut aside.
KEPT = 128 << 20
#: How many parts of one image are kept.
PARTS = 1024

#: The images last cut, the latest last, each with the parts of it that were asked for. An image is held here
#: with its parts, so no other has its identity while they are.
_sheets: OrderedDict[int, tuple[Image, OrderedDict[tuple[int, int, int, int], Image]]] = OrderedDict()


def _cut(image: Image, rectangle: tuple[int, int, int, int]) -> Image:
    """The pixels of a part of an image, as an image: the same one for the same part while it is kept."""
    held = _sheets.get(id(image))
    part = None if held is None else held[1].get(rectangle)
    if part is None:
        part = _copied(image, rectangle)
        held = _sheets.setdefault(id(image), (image, OrderedDict()))
        held[1][rectangle] = part
        if len(held[1]) > PARTS:
            held[1].popitem(last=False)
    _sheets.move_to_end(id(image))
    while len(_sheets) > 1 and sum(sheet.width * sheet.height * 4 for sheet, _ in _sheets.values()) > KEPT:
        _sheets.popitem(last=False)
    return part


def _copied(image: Image, rectangle: tuple[int, int, int, int]) -> Image:
    if any(edge != int(edge) for edge in rectangle):
        raise ValueError(f"a region is a rectangle of whole pixels, not {rectangle}")
    x, y, width, height = (int(edge) for edge in rectangle)
    if not (x >= 0 and y >= 0 and width > 0 and height > 0 and x + width <= image.width and y + height <= image.height):
        raise ValueError(f"the region {rectangle} is not inside an image of {image.width} by {image.height} "
                         f"pixels")
    pixels, row = memoryview(image.rgba8()), image.width * 4
    return Image.from_rgba8(width, height, b"".join(
        pixels[(y + down) * row + x * 4:(y + down) * row + (x + width) * 4] for down in range(height)))


# A path as a program reads it.


#: How far a curve may stand from the lines drawn for it, in units.
FLATNESS = 0.1
#: How many points stand side by side in the image a program reads them from, which is as wide as any device holds.
ACROSS = 4096


class Outline:
    """A path's points as an image a program reads, one to a column: how far across above, how far down below.

    Points past the :data:`ACROSS` there is room for go on in the two rows
    beneath, and ``count`` is how many there are. A point is two numbers of 16 bits, each a share of the ``extent`` from
    the ``corner``, in red and green; blue says what leads to it: 0 nothing,
    a half a line, and 1 a line of a closed outline.
    """

    def __init__(self, contours: list[tuple[list[tuple[float, float]], bool]]):
        points = [point for contour, _ in contours for point in contour]
        if not points:
            raise ValueError("distance is measured from an outline, and the path is empty")
        left, top = min(x for x, _ in points), min(y for _, y in points)
        self.corner = (left, top)
        self.extent = (max(x for x, _ in points) - left, max(y for _, y in points) - top)
        self.count = len(points)
        rows = bytearray(), bytearray()
        for contour, closed in contours:
            for index, point in enumerate(contour):
                led = 0 if index == 0 else 255 if closed else 128
                for row, place, start, extent in zip(rows, point, self.corner, self.extent):
                    share = round((place - start) / extent * 65535.0) if extent > 0.0 else 0
                    row.extend((share >> 8, share & 255, led, 255))
        width = min(len(points), ACROSS)
        lines = math.ceil(len(points) / width)
        for row in rows:
            row.extend(bytes(lines * width * 4 - len(row)))
        self._image = Image.from_rgba8(width, lines * 2, b"".join(
            row[line * width * 4:(line + 1) * width * 4] for line in range(lines) for row in rows))

    def _paint(self, painter) -> Image:
        return self._image


@lru_cache(maxsize=64)
def _outline(written: str) -> Shown:
    """The outline of a path from its SVG text, as a program's input: the same one for the same text."""
    outlines = []
    for subpath in Path.from_svg(written).subpaths():
        points, closed = subpath.points(FLATNESS), subpath.is_closed()
        if closed:
            points += points[:1]
        if len(points) > 1:
            outlines.append((points, closed))
    return Shown(Outline(outlines))
