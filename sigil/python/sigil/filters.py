"""Filters: each function takes a drawing and answers it filtered, as a composition.

A drawing is a graphics, a tree, a page, a world, an image or another
composition. What a filter answers goes wherever one does, so filters
nest, and the innermost runs first::

    canvas.image(blur(badge, 4), 20, 20, 160, 120)
    canvas.image(glow(outline(badge, "white", width=2), radius=12, color="gold"), 200, 20, 160, 120)
    canvas.image(css(badge, "blur(4px) saturate(1.4)"), 380, 20, 160, 120)

CSS's ten filter functions are here under CSS's names, and :func:`css`
reads them as a stylesheet writes them. Past those are SVG's filter
primitives in SVG's words, :func:`color_matrix`, :func:`morphology` and
:func:`displacement_map`, and three made from them: :func:`outline`,
:func:`bevel` and :func:`glow`. :func:`bright_pass` keeps what is bright of a
drawing, and :func:`bloom` is the drawing under the light of that.

Colours are filtered in sRGB, as CSS filters them. Every length is in
units and a filter looks the same at any scale. Angles are radians, or
text such as ``"45deg"``, clockwise.

A filter draws within the size its composition is shown at and nothing
past it, so a drawing keeps room round itself for what spreads out of it:
a blur, a shadow, an outline, a glow. A blur reads the colour at that
edge as going on past it, so a picture that fills its size keeps its
edges.

The numbers are uniforms, so a filter that moves with the clock is one
program from frame to frame. Filters that only change colour are one
pass however many are nested.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence
from functools import lru_cache
from typing import Literal

from . import _length as _lengths
from ._drawn import Drawing
from ._drawn import node as _node
from .color import Color, rgba
from .compositor import Blur, Node, Shader, shader
from ._angle import read as _radians

__all__ = [
    "bevel", "bloom", "blur", "bright_pass", "brightness", "color_matrix", "contrast", "css", "displacement_map",
    "drop_shadow", "glow", "grayscale", "hue_rotate", "invert", "morphology", "opacity", "outline", "saturate", "sepia",
]


# The programs.

#: A drawing read where nothing lies past its edge.
WITHIN = """
fn within(texture: texture_2d<f32>, uv: vec2<f32>) -> vec4<f32> {
    let inside = all(uv >= vec2<f32>(0.0)) && all(uv <= vec2<f32>(1.0));
    return select(vec4<f32>(0.0), sample(texture, uv), inside);
}
"""

#: One direction of a Gaussian, reaching three deviations. Past 64 readings a side they stand further apart,
#: and the filtering between pixels covers the gaps.
GAUSSIAN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let deviation = max(params.std_deviation * frame.pixel_ratio, 0.001);
    let reach = ceil(deviation * 3.0);
    let readings = min(reach, 64.0);
    let stride = reach / readings;
    var total = vec4<f32>(0.0);
    var weight = 0.0;
    for (var reading = -i32(readings); reading <= i32(readings); reading++) {
        let away = f32(reading) * stride;
        let share = exp(-0.5 * away * away / (deviation * deviation));
        total += sample(input0, uv + params.toward * away / frame.resolution) * share;
        weight += share;
    }
    return total / weight;
}
"""

#: One direction of the largest or the smallest value within a radius, which is read at its own end too so
#: that a part of a pixel counts.
MORPHOLOGY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let radius = params.radius * frame.pixel_ratio;
    let readings = min(ceil(radius), 64.0);
    let stride = max(radius / 64.0, 1.0);
    var found = sample(input0, uv);
    for (var reading = 1; reading <= i32(readings); reading++) {
        let away = params.toward * min(f32(reading) * stride, radius) / frame.resolution;
        found = FURTHER(found, FURTHER(sample(input0, uv - away), sample(input0, uv + away)));
    }
    return found;
}
"""
DILATE = MORPHOLOGY.replace("FURTHER", "max")
ERODE = MORPHOLOGY.replace("FURTHER", "min")

#: What is drawn along a pixel's row within a width, looked for outward from it: how far off the nearest of it is
#: and how opaque, in red and green, and how far off the most opaque is and how opaque, in blue and alpha. Two of
#: them say where a soft edge begins and where it is whole. A distance is counted in pixels, up to 255 of them.
NEAREST = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let reach = min(ceil(params.width * frame.pixel_ratio), frame.resolution.x);
    var near = vec2<f32>(0.0);
    var most = vec2<f32>(0.0);
    for (var away = 0.0; away <= reach && most.y < 1.0; away += 1.0) {
        let step = vec2<f32>(away / frame.resolution.x, 0.0);
        let found = max(sample(input0, uv - step).a, sample(input0, uv + step).a);
        if (found > most.y) {
            if (most.y == 0.0) { near = vec2<f32>(away, found); }
            most = vec2<f32>(away, found);
        }
    }
    let share = 1.0 / max(reach, 255.0);
    return vec4<f32>(near.x * share, near.y, most.x * share, most.y);
}
"""

#: A colour laid beneath a drawing as far out as a width. ``input0`` is the drawing, and ``input1`` what is nearest
#: along each row, of which the nearest is looked for up and down from the pixel.
OUTLINE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input0, uv);
    let width = params.width * frame.pixel_ratio;
    let share = max(min(ceil(width), frame.resolution.x), 255.0);
    let pixel = vec2<i32>(uv * frame.resolution);
    let rows = i32(frame.resolution.y);
    let reach = min(i32(ceil(width)), rows);
    var covered = drawn.a;
    for (var away = 0; away <= reach && covered < 1.0; away++) {
        for (var side = -1; side <= 1; side += 2) {
            let row = clamp(pixel.y + away * side, 0, rows - 1);
            let read = textureLoad(input1, vec2<i32>(pixel.x, row), 0);
            // A pixel is covered by as much of itself as lies nearer than the width to the edge of one that is drawn.
            let far = sqrt(read.xz * read.xz * share * share + f32(away * away));
            let laid = read.yw * clamp(width + 1.0 - far, vec2<f32>(0.0), vec2<f32>(1.0));
            covered = max(covered, max(laid.x, laid.y));
        }
    }
    return drawn + params.color * (covered * (1.0 - drawn.a));
}
"""

#: ``input0`` is the drawing blurred, and ``input1`` the drawing.
DROP_SHADOW = WITHIN + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input1, uv);
    let fallen = within(input0, uv - params.offset * frame.pixel_ratio / frame.resolution).a;
    return drawn + params.color * (fallen * (1.0 - drawn.a));
}
"""

#: ``input0`` is the drawing blurred, and ``input1`` the drawing, which its light stands behind.
GLOW = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input1, uv);
    return drawn + min(LIGHT * params.strength, vec4<f32>(1.0)) * (1.0 - drawn.a);
}
"""
GLOW_OF_ITS_OWN = GLOW.replace("LIGHT", "sample(input0, uv)")
GLOW_IN_A_COLOR = GLOW.replace("LIGHT", "params.color * sample(input0, uv).a")

#: What is bright of a drawing. A pixel is as bright as its strongest channel, read as if it were opaque, so that
#: the soft edge of a light is as bright as the light and only fainter. Black has no light to give: kept where the
#: threshold is 0, it would spread as a shadow.
BRIGHT_PASS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input0, uv);
    let peak = max(max(drawn.r, drawn.g), drawn.b) / max(drawn.a, 0.0001);
    if (params.knee <= 0.0) { return drawn * f32(peak >= params.threshold && peak > 0.0); }
    return drawn * smoothstep(params.threshold, params.threshold + params.knee, peak);
}
"""

#: ``input0`` is what is bright of the drawing, blurred, and ``input1`` the drawing, which it is screened over.
BLOOM = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let light = min(sample(input0, uv) * params.strength, vec4<f32>(1.0));
    return light + sample(input1, uv) * (1.0 - light);
}
"""

#: The blurred alpha is a height, and its slope across a pixel and a part of the blur is what leans.
BEVEL = """
fn height(uv: vec2<f32>) -> f32 { return sample(input0, uv).a; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let drawn = sample(input1, uv);
    let reach = max(params.size * 0.2, 1.0 / frame.pixel_ratio);
    let across = vec2<f32>(reach * frame.pixel_ratio / frame.resolution.x, 0.0);
    let down = vec2<f32>(0.0, reach * frame.pixel_ratio / frame.resolution.y);
    let slope = vec2<f32>(height(uv + across) - height(uv - across), height(uv + down) - height(uv - down));
    let normal = normalize(vec3<f32>(-slope * params.depth / (2.0 * reach), 1.0));
    // A face that lies flat is as light as the light is high, and takes neither colour.
    let flat_face = params.light.z;
    let lit = max(dot(normal, params.light), 0.0);
    var toward = max(lit - flat_face, 0.0) / max(1.0 - flat_face, 0.001);
    let away = max(flat_face - lit, 0.0) / max(flat_face, 0.001);
    if (params.specular_exponent > 0.0) {
        // What shines is brightest where it leans halfway from the eye to the light.
        let halfway = normalize(params.light + vec3<f32>(0.0, 0.0, 1.0));
        let level = pow(halfway.z, params.specular_exponent);
        let shone = pow(max(dot(normal, halfway), 0.0), params.specular_exponent);
        toward = max(shone - level, 0.0) / max(1.0 - level, 0.001);
    }
    let laid = select(params.shadow * away, params.highlight * toward, lit > flat_face);
    return laid * drawn.a + drawn * (1.0 - laid.a);
}
"""

DISPLACEMENT_MAP = WITHIN + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let read = sample(input1, uv);
    let map = vec4<f32>(read.rgb / max(read.a, 0.00001), read.a);
    let away = vec2<f32>(dot(map, params.across), dot(map, params.down)) - 0.5;
    return within(input0, uv + away * params.scale * frame.pixel_ratio / frame.resolution);
}
"""


@lru_cache(maxsize=None)
def _matrices(count: int) -> str:
    """The program of ``count`` matrices over colour, each given what the one before it answered, held to 0 to 1."""
    steps = "".join(f"""
    color = clamp(vec4<f32>(dot(color, params.red{index}), dot(color, params.green{index}),
                            dot(color, params.blue{index}), dot(color, params.alpha{index})) + params.plus{index},
                  vec4<f32>(0.0), vec4<f32>(1.0));""" for index in range(count))
    return f"""
fn shade(uv: vec2<f32>) -> vec4<f32> {{
    let drawn = sample(input0, uv);
    var color = vec4<f32>(drawn.rgb / max(drawn.a, 0.00001), drawn.a);{steps}
    return vec4<f32>(color.rgb * color.a, color.a);
}}
"""


# What the functions read their options with.


def _amount(name: str, value: float, most: float | None = None) -> float:
    """An amount, 0 or more, held to ``most`` as CSS holds one."""
    read = _lengths.number(name, value, "a number, 0 or more", least=0.0)
    return read if most is None else min(read, most)


def _length(name: str, value: float | str) -> float:
    """A length in units: a number, or text such as ``"4px"`` or ``"3pt"``."""
    return _lengths.read(name, value, relative=False)


def _reach(name: str, value: float | str) -> float:
    """A length that is 0 or more."""
    return _lengths.number(name, _length(name, value), "a length, 0 or more", least=0.0)


def _two(name: str, value) -> tuple[float, float]:
    """Two reaches, across and down, from two or from one written once for both."""
    first, second = value if isinstance(value, (tuple, list)) else (value, value)
    return (_reach(name, first), _reach(name, second))


def _scaled(red: float, green: float, blue: float, plus: float = 0.0) -> tuple[float, ...]:
    """The matrix that multiplies each colour channel by a number of its own and adds ``plus``."""
    return (red, 0, 0, 0, plus, 0, green, 0, 0, plus, 0, 0, blue, 0, plus, 0, 0, 0, 1, 0)


# CSS's filter functions.


def css(drawing: Drawing, text: str) -> Node:
    """The drawing under a list of filters as CSS's ``filter`` writes one: ``"blur(4px) saturate(1.4)"``.

    The first function runs first. A length is in units or ``px`` or
    ``pt``, an amount a number or a percentage, and ``"none"`` is the
    drawing as it is. A ``drop-shadow`` that names no colour is black.
    """
    node = _node(drawing)
    for function, values in _read(text):
        node = function(node, **values)
    return node


def blur(drawing: Drawing, std_deviation: float | str | tuple[float, float], *, angle: float | str = 0.0) -> Node:
    """The drawing under a Gaussian blur of ``std_deviation`` units, or of one deviation across and one down.

    ``angle`` turns the two, so ``blur(badge, (12, 0), angle="30deg")``
    smears the drawing along a line.
    """
    node = _node(drawing)
    if not isinstance(std_deviation, (tuple, list)):
        return node.blurred(_reach("std_deviation", std_deviation))
    across, down = _two("std_deviation", std_deviation)
    turned = _radians("angle", angle)
    cos, sin = math.cos(turned), math.sin(turned)
    for reach, toward in ((across, (cos, sin)), (down, (-sin, cos))):
        if reach > 0.0:
            node = shader(GAUSSIAN, node, toward=toward, std_deviation=reach)
    return node


def brightness(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours multiplied by ``amount``: 0 is black and 1 leaves it as it is."""
    amount = _amount("amount", amount)
    return color_matrix(drawing, _scaled(amount, amount, amount))


def contrast(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours moved from middle grey by ``amount``: 0 is grey and 1 leaves it as it is."""
    amount = _amount("amount", amount)
    return color_matrix(drawing, _scaled(amount, amount, amount, 0.5 - 0.5 * amount))


def grayscale(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours ``amount`` of the way to grey, 0 to 1."""
    kept = 1.0 - _amount("amount", amount, 1.0)
    return color_matrix(drawing, (
        0.2126 + 0.7874 * kept, 0.7152 - 0.7152 * kept, 0.0722 - 0.0722 * kept, 0, 0,
        0.2126 - 0.2126 * kept, 0.7152 + 0.2848 * kept, 0.0722 - 0.0722 * kept, 0, 0,
        0.2126 - 0.2126 * kept, 0.7152 - 0.7152 * kept, 0.0722 + 0.9278 * kept, 0, 0,
        0, 0, 0, 1, 0))


def hue_rotate(drawing: Drawing, angle: float | str = 0.0) -> Shader:
    """The drawing with its hues turned by ``angle`` round the colour wheel, their lightness kept."""
    turned = _radians("angle", angle)
    cos, sin = math.cos(turned), math.sin(turned)
    return color_matrix(drawing, (
        0.213 + 0.787 * cos - 0.213 * sin, 0.715 - 0.715 * cos - 0.715 * sin, 0.072 - 0.072 * cos + 0.928 * sin, 0, 0,
        0.213 - 0.213 * cos + 0.143 * sin, 0.715 + 0.285 * cos + 0.140 * sin, 0.072 - 0.072 * cos - 0.283 * sin, 0, 0,
        0.213 - 0.213 * cos - 0.787 * sin, 0.715 - 0.715 * cos + 0.715 * sin, 0.072 + 0.928 * cos + 0.072 * sin, 0, 0,
        0, 0, 0, 1, 0))


def invert(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours ``amount`` of the way to their opposites, 0 to 1; at a half all is grey."""
    amount = _amount("amount", amount, 1.0)
    slope = 1.0 - 2.0 * amount
    return color_matrix(drawing, _scaled(slope, slope, slope, amount))


def opacity(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its alpha multiplied by ``amount``, 0 to 1."""
    return color_matrix(drawing, (1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0,
                                  0, 0, 0, _amount("amount", amount, 1.0), 0))


def saturate(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours moved from grey by ``amount``: 0 is grey, 1 leaves it, and more is more vivid."""
    amount = _amount("amount", amount)
    return color_matrix(drawing, (
        0.213 + 0.787 * amount, 0.715 - 0.715 * amount, 0.072 - 0.072 * amount, 0, 0,
        0.213 - 0.213 * amount, 0.715 + 0.285 * amount, 0.072 - 0.072 * amount, 0, 0,
        0.213 - 0.213 * amount, 0.715 - 0.715 * amount, 0.072 + 0.928 * amount, 0, 0,
        0, 0, 0, 1, 0))


def sepia(drawing: Drawing, amount: float = 1.0) -> Shader:
    """The drawing with its colours ``amount`` of the way to the browns of an old print, 0 to 1."""
    kept = 1.0 - _amount("amount", amount, 1.0)
    return color_matrix(drawing, (
        0.393 + 0.607 * kept, 0.769 - 0.769 * kept, 0.189 - 0.189 * kept, 0, 0,
        0.349 - 0.349 * kept, 0.686 + 0.314 * kept, 0.168 - 0.168 * kept, 0, 0,
        0.272 - 0.272 * kept, 0.534 - 0.534 * kept, 0.131 + 0.869 * kept, 0, 0,
        0, 0, 0, 1, 0))


def drop_shadow(drawing: Drawing, *, x: float | str = 0.0, y: float | str = 0.0,
                std_deviation: float | str = 0.0, color: Color = "#000000") -> Shader:
    """The drawing over its own shadow, cast ``x`` across and ``y`` down in ``color``.

    ``std_deviation`` is the standard deviation of the blur that softens the
    shadow, as the third length of CSS's ``drop-shadow`` is, which is half
    of what a ``box-shadow`` as soft is given.
    """
    node = _node(drawing)
    return shader(DROP_SHADOW, node.blurred(_reach("std_deviation", std_deviation)), node,
                  offset=(_length("x", x), _length("y", y)), color=_ink(color))


# SVG's primitives, and what is made from them.


def color_matrix(drawing: Drawing, values: Sequence[float]) -> Shader:
    """The drawing with each colour put through a matrix: twenty numbers, SVG's ``feColorMatrix`` row by row.

    The rows make red, green, blue and alpha. In each are the shares of
    the drawing's red, green, blue and alpha, not premultiplied, from 0 to
    1, and a number that is added. What comes out is held to 0 to 1.
    """
    numbers = [_lengths.number("values", value) for value in values]
    if len(numbers) != 20:
        raise ValueError(f"a colour matrix is twenty numbers, four rows of five, not {len(numbers)}")
    node = _node(drawing)
    inputs, uniforms, count = (node,), (), 0
    # Over a drawing that a colour matrix already changes, this is one more step of the same pass.
    if isinstance(node, Shader) and node.uniforms and node.wgsl is _matrices(len(node.uniforms) // 5):
        inputs, uniforms, count = node.inputs, node.uniforms, len(node.uniforms) // 5
    rows = [tuple(numbers[start:start + 4]) for start in (0, 5, 10, 15)]
    added = tuple(zip((f"red{count}", f"green{count}", f"blue{count}", f"alpha{count}", f"plus{count}"),
                      (*rows, tuple(numbers[4::5]))))
    return Shader(_matrices(count + 1), inputs, uniforms + added)


def morphology(drawing: Drawing, operator: Literal["dilate", "erode"] = "erode",
               *, radius: float | str | tuple[float, float]) -> Node:
    """The drawing with everything in it fattened by ``radius``, or thinned: SVG's ``feMorphology``.

    Each channel takes the most, or for ``"erode"`` the least, that stands
    within a rectangle reaching ``radius`` each way: one number, or one
    across and one down.
    """
    if operator not in ("dilate", "erode"):
        raise ValueError(f"{operator!r} is not an operator of morphology: use dilate or erode")
    node = _node(drawing)
    for reach, toward in zip(_two("radius", radius), ((1.0, 0.0), (0.0, 1.0))):
        if reach > 0.0:
            node = shader(DILATE if operator == "dilate" else ERODE, node, toward=toward, radius=reach)
    return node


def outline(drawing: Drawing, color: Color, *, width: float | str = 1.0) -> Shader:
    """The drawing over a line of ``color`` round everything drawn in it, ``width`` wide with round corners.

    It is as opaque as what it goes round.
    """
    node, width = _node(drawing), _reach("width", width)
    return shader(OUTLINE, node, shader(NEAREST, node, width=width), color=_ink(color), width=width)


def bevel(drawing: Drawing, *, size: float | str = 4.0, depth: float | str = 4.0,
          azimuth: float | str = "225deg", elevation: float | str = "45deg", highlight: Color = "#ffffffb3",
          shadow: Color = "#00000080", specular_exponent: float | None = None) -> Shader:
    """The drawing as if raised, its edges rounded over ``size`` units and lit from one side.

    ``depth`` is how high it stands. The light comes from
    ``azimuth``, clockwise from the right, so ``"225deg"`` is the top
    left, and from ``elevation`` above the page. An edge that leans to the
    light takes ``highlight``, one that leans away ``shadow``, and what
    lies flat neither. Its face is matte, or shines with a
    ``specular_exponent``, SVG's, whose highlight is a band along the edge
    that narrows as the number grows from 1.
    """
    node = _node(drawing)
    size = _reach("size", size)
    turned, raised = _radians("azimuth", azimuth), _radians("elevation", elevation)
    level = math.cos(raised)
    return shader(BEVEL, node.blurred(size / 2.0), node, size=size,
                  depth=_length("depth", depth),
                  light=(level * math.cos(turned), level * math.sin(turned), math.sin(raised)),
                  highlight=_ink(highlight), shadow=_ink(shadow),
                  specular_exponent=_amount("specular_exponent", specular_exponent or 0.0))


#: The channels of a drawing by SVG's letters, each as the share of every channel a program takes.
CHANNELS = {"R": (1.0, 0.0, 0.0, 0.0), "G": (0.0, 1.0, 0.0, 0.0), "B": (0.0, 0.0, 1.0, 0.0), "A": (0.0, 0.0, 0.0, 1.0)}


def displacement_map(drawing: Drawing, by: Drawing, *, scale: float | str,
                     x_channel_selector: Literal["R", "G", "B", "A"] = "R",
                     y_channel_selector: Literal["R", "G", "B", "A"] = "G") -> Shader:
    """The drawing with each point read from a place ``by``, another drawing, moves it to: ``feDisplacementMap``.

    A channel of ``by`` at a half moves nothing, at 1 reads half of
    ``scale`` further on, and at 0 as far back; one channel moves across
    and one down. The noise of :func:`sigil.fills.turbulence`, in its own
    four channels, is a map that ripples.
    """
    for name, channel in (("x_channel_selector", x_channel_selector), ("y_channel_selector", y_channel_selector)):
        if channel not in CHANNELS:
            raise ValueError(f"'{channel}' is not a channel for '{name}': use R, G, B or A")
    return shader(DISPLACEMENT_MAP, _node(drawing), _node(by), scale=_length("scale", scale),
                  across=CHANNELS[x_channel_selector], down=CHANNELS[y_channel_selector])


def glow(drawing: Drawing, *, radius: float | str = 8.0, strength: float = 1.0, color: Color | None = None) -> Shader:
    """The drawing over its own light, a blurred copy of it that reaches about ``radius`` units past it.

    The light is the drawing's own colours, or its shape in ``color``.
    ``strength`` multiplies it. What is drawn stays as it is; light that
    falls over a drawing as well, and only from what is bright in it, is
    :func:`bloom`.
    """
    node = _node(drawing)
    uniforms: dict[str, object] = {"strength": _amount("strength", strength)}
    if color is not None:
        uniforms["color"] = _ink(color)
    return shader(GLOW_OF_ITS_OWN if color is None else GLOW_IN_A_COLOR,
                  node.blurred(_reach("radius", radius) / 2.0), node, **uniforms)


def bright_pass(drawing: Drawing, *, threshold: float = 0.6, knee: float = 0.2) -> Shader:
    """What is bright of the drawing, in its own colours, and nothing where it is dark.

    A pixel is as bright as the strongest of its red, green and blue, from
    0 to 1, however faint it is drawn. One darker than ``threshold`` is
    left out and one ``knee`` brighter than that is kept whole, with an
    even curve between the two; a ``knee`` of 0 is a hard edge. The two
    together come to no more than 1, so white is always kept, and black
    never is, not by a ``threshold`` of 0 either.

    It is the light a :func:`bloom` spreads. For light spread otherwise,
    near and far at once or in another blend, lay it as layers::

        light = bright_pass(lamps, threshold=0.2, knee=0.1)
        stack(lamps, layer(light, blur=2, opacity=0.3, blend_mode="screen"),
              layer(light, blur=10, opacity=0.3, blend_mode="screen"))
    """
    threshold, knee = (_lengths.number(name, value, "a number from 0 to 1", least=0.0, most=1.0)
                       for name, value in (("threshold", threshold), ("knee", knee)))
    return shader(BRIGHT_PASS, _node(drawing), threshold=threshold, knee=min(knee, 1.0 - threshold))


def bloom(drawing: Drawing, *, radius: float | str = 8.0, strength: float = 1.0, threshold: float = 0.6,
          knee: float = 0.2) -> Shader:
    """The drawing under the light of what is bright in it, which reaches about ``radius`` units past that.

    ``threshold`` and ``knee`` say what is bright, as :func:`bright_pass`
    takes them. Its light is blurred, multiplied by ``strength`` and laid
    over the drawing as well as round it, screened, so that what is lit
    comes nearer to white and never past it.
    """
    node = _node(drawing)
    light = bright_pass(node, threshold=threshold, knee=knee).blurred(_reach("radius", radius) / 2.0)
    return shader(BLOOM, light, node, strength=_amount("strength", strength))


def _ink(color: Color) -> tuple[float, float, float, float]:
    """A colour as a program takes it, multiplied by its alpha."""
    red, green, blue, alpha = rgba(color)
    return (red * alpha, green * alpha, blue * alpha, alpha)


#: How far each program reads past a pixel, in units, from its uniforms. One not here reads no further than it is told.
_READS: dict[str, Callable[[dict], float]] = {
    GAUSSIAN: lambda given: 3.0 * given["std_deviation"],
    DILATE: lambda given: given["radius"],
    OUTLINE: lambda given: given["width"] + 1.0,
    DROP_SHADOW: lambda given: max(map(abs, given["offset"])),
    DISPLACEMENT_MAP: lambda given: abs(given["scale"]) / 2.0,
}


def spread(node: Node) -> float:
    """How far past what is drawn a composition of these filters may draw, in units: the room it is to be given."""
    within = max(map(spread, node._inputs_of()), default=0.0)
    if isinstance(node, Blur):
        return within + 3.0 * node.std_deviation
    if isinstance(node, Shader) and node.wgsl in _READS:
        return within + _READS[node.wgsl](dict(node.uniforms))
    return within


# CSS's text.

#: The functions whose one argument is an amount, by CSS's name.
AMOUNTS: dict[str, Callable[..., Node]] = {
    "brightness": brightness, "contrast": contrast, "grayscale": grayscale, "invert": invert, "opacity": opacity,
    "saturate": saturate, "sepia": sepia,
}

# A function and what is between its brackets, which may hold one more pair, as rgb() does; and a part of that.
_FUNCTION = re.compile(r"\s*([a-zA-Z-]+)\(((?:[^()]|\([^()]*\))*)\)\s*")
_PART = re.compile(r"[^\s(]+(?:\([^()]*\))?")


@lru_cache(maxsize=256)
def _read(text: str) -> tuple[tuple[Callable[..., Node], dict[str, object]], ...]:
    """The functions of a filter list with what each is given."""
    if text.strip().lower() == "none":
        return ()
    steps = []
    end = 0
    while end < len(text):
        found = _FUNCTION.match(text, end)
        if found is None:
            break
        steps.append(_step(text, found[1].lower(), found[2].strip()))
        end = found.end()
    if not steps or end < len(text):
        raise ValueError(f"'{text}' is not a list of filters: write CSS's functions one after another, such as "
                         f"'blur(4px) saturate(1.4)', or 'none'")
    return tuple(steps)


def _step(text: str, name: str, written: str) -> tuple[Callable[..., Node], dict[str, object]]:
    """One function of the list ``text``, by CSS's name, with what is ``written`` in its brackets."""
    if name in AMOUNTS:
        if not written:
            return AMOUNTS[name], {}
        try:
            amount = float(written[:-1]) / 100.0 if written.endswith("%") else float(written)
        except ValueError:
            raise ValueError(f"'{written}' in '{text}' is not an amount for {name}(): write a number or a percentage"
                             ) from None
        return AMOUNTS[name], {"amount": _amount(name, amount)}
    if name == "blur":
        return blur, {"std_deviation": _reach(name, written or 0.0)}
    if name == "hue-rotate":
        return hue_rotate, {"angle": 0.0 if written in ("", "0") else _radians(name, written)}
    if name == "drop-shadow":
        parts = _PART.findall(written)
        lengths = [part for part in parts if re.match(r"[-+.\d]", part)]
        colors = [part for part in parts if part not in lengths]
        # The lengths stand together, with the colour before them or after.
        together = parts in (colors + lengths, lengths + colors)
        if not 2 <= len(lengths) <= 3 or len(colors) > 1 or not together:
            raise ValueError(f"'{written}' in '{text}' is not a drop-shadow(): write how far across, how far down, "
                             f"a deviation if it is soft, and a colour, such as '0 4px 3px #0008'")
        values: dict[str, object] = dict(zip(("x", "y", "std_deviation"), (_length(name, part) for part in lengths)))
        if len(lengths) == 3:
            values["std_deviation"] = _reach(name, lengths[2])
        if colors:
            values["color"] = rgba(colors[0])
        return drop_shadow, values
    raise ValueError(f"'{name}' in '{text}' is not a filter of CSS: use blur, drop-shadow, hue-rotate, "
                     f"{', '.join(AMOUNTS)}")
