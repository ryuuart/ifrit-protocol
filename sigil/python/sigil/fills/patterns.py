"""Fills worked out from numbers: runs of colour, dots, noise, grain, and colours laid by how far an outline is."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Literal, TypeAlias

from sigil._angle import read as _radians
from sigil._checked import count as read_count
from sigil._checked import number, numbers
from sigil._checked import seed as read_seed
from sigil._drawn import Drawing, node
from sigil._length import read as _units
from sigil._native import Image, Path
from sigil._stops import _stops as _read_stops
from sigil.color import Color, rgba
from sigil.compositor import Node, Shader, Shown, is_maker, shader
from sigil.motion.chance import OCTAVES, _key

__all__ = ["checker", "distance", "dots", "grain", "rays", "rings", "stripes", "turbulence"]

#: A colour and how wide its run is, or a colour alone, whose width is the pattern's own.
Run: TypeAlias = Color | tuple[Color, float | str]
#: A colour and where it stands, or a colour alone, which stands evenly between those beside it.
Stop: TypeAlias = Color | tuple[Color, float | str]


# What the programs are written from.

#: Where a pixel is, in units from the fill's origin, and half the width of a pixel in units.
PLACE = """
fn place(uv: vec2<f32>) -> vec2<f32> { return uv * frame.resolution / frame.pixel_ratio - params.origin; }
fn half_pixel() -> f32 { return 0.5 / frame.pixel_ratio; }
"""

#: A point as the axes of a pattern turned clockwise see it; ``turn`` is the cosine and the sine of its angle.
TURNED = """
fn turned(point: vec2<f32>) -> vec2<f32> {
    return vec2<f32>(dot(point, params.turn), dot(point, vec2<f32>(-params.turn.y, params.turn.x)));
}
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
    let reach = max(half_pixel(), params.softness * 0.5);
    return runs(along - reach, along + reach);
}
"""

RINGS = PLACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let out = length(place(uv));
    let reach = max(half_pixel(), params.softness * 0.5);
    return runs(max(out - reach, 0.0), out + reach);
}
"""

RAYS = PLACE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let point = place(uv);
    let shares = params.shares / 6.283185307179586;
    let along = (atan2(point.x, -point.y) - params.start) * shares;
    let reach = max(half_pixel() / max(length(point), half_pixel()) * shares, params.softness * 0.5);
    return runs(along - reach, along + reach);
}
"""

CHECKER = PLACE + TURNED + """
fn even(t: f32) -> f32 { let pair = floor(t * 0.5); return pair + min(t - 2.0 * pair, 1.0); }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let reach = half_pixel() / params.size;
    let across = turned(place(uv)) / params.size;
    let share = vec2<f32>(even(across.x + reach) - even(across.x - reach),
                          even(across.y + reach) - even(across.y - reach)) / (2.0 * reach);
    return mix(params.second, params.first, share.x * share.y + (1.0 - share.x) * (1.0 - share.y));
}
"""


@lru_cache(maxsize=None)
def _dots(count: int) -> str:
    """Round dots, one to each cell of a square lattice, each with the colour chance gives it of ``count``."""
    chosen = "".join(f"\n    if (pick >= {index}u) {{ color = params.color{index}; }}" for index in range(1, count))
    return PLACE + TURNED + CHANCE + f"""
fn color_of(pick: u32) -> vec4<f32> {{
    var color = params.color0;{chosen}
    return color;
}}
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    let across = turned(place(uv)) / params.spacing;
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
            let covered = min(4.0 * radius * radius * frame.pixel_ratio * frame.pixel_ratio, 1.0)
                * clamp(0.5 - outside / max(params.softness, 2.0 * half_pixel()), 0.0, 1.0);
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
TURBULENCE = PLACE + TURNED + CHANCE + """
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
    var point = turned(place(uv)) * params.base_frequency;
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

GRAIN = PLACE + TURNED + CHANCE + """
fn light(cell: vec2<i32>) -> f32 { return f32(chance(cell.x, cell.y, i32(params.seed)).x >> 8u) / 8388608.0 - 1.0; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    // Each grain is centred on a cell, so grains a pixel across keep all their light.
    let point = turned(place(uv)) / params.size - 0.5;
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


def _turn(angle: float | str) -> tuple[float, float]:
    """How far a pattern is turned, as :data:`TURNED` reads it."""
    turned = _radians("angle", angle)
    return math.cos(turned), math.sin(turned)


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
        read = [_paired(name, stop) for stop in stops]
        if any(place is None for _, place in read):
            raise ValueError(f"{name} takes each colour with its place in units, (colour, place)")
    else:
        read = _read_stops(stops)
    uniforms: dict[str, object] = {}
    furthest = -math.inf
    for index, (color, place) in enumerate(read):
        # A stop placed before the one ahead of it stands where that one does, as in CSS.
        furthest = max(furthest, place)
        uniforms[f"color{index}"] = _ink(color)
        uniforms[f"place{index}"] = furthest
    return uniforms


def _seeded(seed: int | str) -> float:
    """A seed as a program takes it: a whole number single precision holds."""
    seed = read_seed(seed)
    return float((_key("fill", seed) if isinstance(seed, str) else seed) & 0xFFFFFF)


@dataclass(frozen=True)
class _Pattern(Shader):
    """A fill measured in units from its ``origin``, which goes on every way for as far as there is something to paint."""

    def _past(self, left: float, top: float, room: tuple[float, float]) -> Shader:
        given = dict(self.uniforms)
        x, y = given["origin"]
        return replace(self, uniforms=tuple({**given, "origin": (x - left, y - top)}.items()))


def _pattern(wgsl: str, *inputs, **uniforms) -> Shader:
    """A program that reads where it is by ``place`` alone, as :func:`~sigil.compositor.shader` answers one."""
    made = shader(wgsl, *inputs, **uniforms)
    return _Pattern(made.wgsl, made.inputs, made.uniforms)


# The fills.


def stripes(*runs: Run, size: float | str = 8.0, angle: float | str = "180deg", softness: float | str = 0.0,
            scale: float = 1.0, x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another, over and over, along a line at ``angle``: down, when it is not said.

    A run is a colour ``size`` wide, or ``(colour, width)``. ``softness`` is
    how wide the blend at each edge is; at 0 the edges are hard. ``scale``
    enlarges the whole, every run and blend, about ``(x, y)``.
    """
    scale = _enlarged(scale)
    uniforms = _run_uniforms("stripes", runs, size, scale)
    turned = _radians("angle", angle)
    return _pattern(_runs(len(runs), STRIPES), **uniforms, origin=_origin(x, y),
                    toward=(math.sin(turned), -math.cos(turned)), softness=_reach("softness", softness) * scale)


def rings(*runs: Run, size: float | str = 8.0, softness: float | str = 0.0, scale: float = 1.0,
          x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another, over and over, outward from ``(x, y)``; they are said as :func:`stripes`'."""
    scale = _enlarged(scale)
    return _pattern(_runs(len(runs), RINGS), **_run_uniforms("rings", runs, size, scale), origin=_origin(x, y),
                    softness=_reach("softness", softness) * scale)


def rays(*runs: Run, count: int = 12, start: float | str = 0.0, softness: float = 0.0,
         x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Runs of colour one after another round ``(x, y)``, clockwise from ``start``, ``count`` times in the turn.

    A run is a colour, or ``(colour, share)`` for one wider or narrower
    than another; ``softness`` is the blend at each edge, in the same shares.
    """
    count = read_count("count", count, least=1)
    uniforms = _run_uniforms("rays", runs, 1.0)
    return _pattern(_runs(len(runs), RAYS), **uniforms, origin=_origin(x, y), start=_radians("start", start),
                    softness=number("softness", softness, "a number, 0 or more", least=0.0),
                    shares=count * uniforms[f"end{len(runs) - 1}"])


def checker(first: Color, second: Color, *, size: float | str = 8.0, angle: float | str = 0.0,
            x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Squares ``size`` a side in two colours by turns, the first at ``(x, y)``, turned by ``angle``."""
    return _pattern(CHECKER, first=_ink(first), second=_ink(second), size=_above_zero("size", size),
                    origin=_origin(x, y), turn=_turn(angle))


def dots(*colors: Color, spacing: float | str = 12.0, radius: float | str | tuple[float | str, float | str] = 2.0,
         jitter: float = 0.0, angle: float | str = 0.0, background: Color = "transparent", softness: float | str = 0.0,
         seed: int | str = 0, scale: float = 1.0, x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """Round dots, one to each square of a lattice ``spacing`` apart, turned by ``angle``, over a ``background``.

    ``jitter`` is how far each may stray from the middle of its square: 0
    is a grid and 1 is a speckle. A ``radius`` of two numbers is the
    smallest and the largest, up to the spacing; each dot takes a radius
    between them, and one of ``colors``, by chance. ``softness`` is how wide
    the blend at a dot's edge is. ``scale`` enlarges the whole, the
    lattice and its dots, about ``(x, y)``.
    """
    if not colors:
        raise ValueError("dots takes at least one colour")
    smallest, largest = (_length_of("radius", side)
                         for side in (radius if isinstance(radius, (tuple, list)) else (radius, radius)))
    softness = _reach("softness", softness)
    spacing = _above_zero("spacing", spacing)
    if not 0.0 <= smallest <= largest <= spacing:
        raise ValueError(f"the radius of a dot is from 0 to its spacing, {spacing:g}, not {radius}")
    numbers(jitter=jitter)
    if not 0.0 <= jitter <= 1.0:
        raise ValueError(f"'jitter' is from 0 to 1, not {jitter}")
    scale = _enlarged(scale)
    spacing, smallest, largest, softness = (length * scale for length in (spacing, smallest, largest, softness))
    kept = spacing * (1.0 - jitter) >= 2.0 * largest + softness + 2.0
    return _pattern(_dots(len(colors)), **{f"color{index}": _ink(color) for index, color in enumerate(colors)},
                    background=_ink(background), origin=_origin(x, y), turn=_turn(angle),
                    spacing=spacing, radius=(smallest, largest), jitter=jitter, softness=softness, seed=_seeded(seed),
                    beside=0 if kept else 1)


def turbulence(*stops: Stop, type: Literal["turbulence", "fractalNoise"] = "turbulence",
               base_frequency: float | tuple[float, float] = 0.02, num_octaves: int = 1,
               angle: float | str = 0.0, seed: int | str = 0, evolution: float = 0.0, x: float | str = 0.0,
               y: float | str = 0.0) -> Shader:
    """Noise in the words of SVG's ``feTurbulence``, as the colours of a gradient or, with none, as four channels.

    ``base_frequency`` is how many features there are to a unit, one
    number or one across and one down; each octave past the first adds
    detail twice as fine and half as strong. ``angle`` turns across and
    down about ``(x, y)``, so ``base_frequency=(0.01, 0.2), angle="30deg"``
    is grain drawn out along a line 30 degrees below level.
    ``"fractalNoise"`` lies about
    0.5 like cloud, and ``"turbulence"`` rises from 0 along its creases
    like marble. A stop is a colour, or ``(colour, place)`` with the place
    the noise it stands at, 0 to 1 or ``"60%"``; two at one place cut the
    noise there. The pattern a ``seed`` makes is this function's own, and
    not the one a browser makes of it.
    ``evolution`` changes the noise where it stands, and comes back to
    where it began at every whole number.
    """
    if type not in ("turbulence", "fractalNoise"):
        raise ValueError(f"{type!r} is not a type of turbulence: use turbulence or fractalNoise")
    num_octaves = read_count("num_octaves", num_octaves, least=1, most=OCTAVES)
    numbers(evolution=evolution)
    across, down = base_frequency if isinstance(base_frequency, (tuple, list)) else (base_frequency, base_frequency)
    frequency = number("base_frequency", across), number("base_frequency", down)
    program, uniforms = TURBULENCE_CHANNELS, {}
    if stops:
        program, uniforms = _stops(len(stops), TURBULENCE_COLORS), _stop_uniforms("turbulence", stops, False)
    return _pattern(program, **uniforms, origin=_origin(x, y), base_frequency=frequency, num_octaves=num_octaves,
                    turn=_turn(angle),
                    folded=1 if type == "turbulence" else 0, seed=_seeded(seed), evolution=evolution % 1.0)


def grain(drawing: Color | Drawing, *, amount: float = 0.06,
          size: float | str | tuple[float | str, float | str] = 1.0, angle: float | str = 0.0, seed: int | str = 0,
          x: float | str = 0.0, y: float | str = 0.0) -> Shader:
    """A ``drawing`` with grain in it: each grain, ``size`` across, lightens or darkens it by ``amount`` at most.

    A ``size`` of two is across and down, and ``angle`` turns them about
    ``(x, y)``, so ``size=(40, 1.5), angle="10deg"`` is the grain of wood.
    The drawing may be a colour, an image or another fill. Where it is
    see-through the grain is too. A ``seed`` that changes with each frame
    makes the grain of film.
    """
    across, down = size if isinstance(size, (tuple, list)) and len(size) == 2 else (size, size)
    options = dict(amount=number("amount", amount), size=(_above_zero("size", across), _above_zero("size", down)),
                   turn=_turn(angle), seed=_seeded(seed), origin=_origin(x, y))
    if isinstance(drawing, (Node, Image)) or is_maker(drawing):
        return shader(GRAIN_OVER_PICTURE, node(drawing), **options)
    return _pattern(GRAIN_OVER_COLOR, color=_ink(drawing), **options)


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
    return _pattern(_stops(len(stops), DISTANCE_REPEATING if repeat else DISTANCE_ONCE), outline, **uniforms,
                    origin=_origin(x, y), corner=tuple(side * scale for side in outline.maker.corner),
                    extent=tuple(side * scale for side in outline.maker.extent),
                    count=outline.maker.count)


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

    def _wants(self, time: float) -> bool:
        return False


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
