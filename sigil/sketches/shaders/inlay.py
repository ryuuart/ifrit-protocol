"""Brass let into stone by a mask: the mask, what is made of its number, and what comes of it, eight times."""

from math import cos, radians, sin
from pathlib import Path

import numpy as np

from sigil import Graphics, Image, kit
from sigil.compositor import Node, layer, shader, stack
from sigil.elements import Element, box, canvas, image
from sigil.filters import invert
from sigil.masks import mask
from sigil.surface import height, normal

from shaders.dial import PATCH, dial, taken
from shaders.facts import HIGH, HOUR, LOW
from shaders.hero import sun_at

WEAR, LIP = ((Path(__file__).parent / f"{name}.wgsl").read_text(encoding="utf-8") for name in ("inlay", "lip"))
CELL = WIDE, TALL = 325, 232
INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
SMALL = 124, 88
DUSK = 0.4          # how much of the last light is laid over everything

# What a drawing comes to along an axis of its colour, stretched so that `low` is black and `high` is white. A map of the way a surface
# faces holds each direction from -1 to 1 as 0 to 1, which `spread` undoes.
READ = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let held = sample(input0, uv).rgb;
    let along = dot(held * (1.0 + params.spread) - params.spread, params.along);
    return vec4(vec3(clamp((along - params.low) / (params.high - params.low), 0.0, 1.0)), 1.0);
}
"""


def _rose() -> Graphics:
    """Thirty-two points between two rings, white on black."""
    pen = Graphics(*CELL)
    pen.no_stroke()
    pen.fill("black")
    pen.rect(0, 0, *CELL)
    pen.translate(WIDE / 2, TALL / 2)
    pen.fill("white")
    for radius, ink in ((108, "white"), (102, "black"), (99, "white"), (97, "black")):
        pen.fill(ink)
        pen.circle(0, 0, radius)
    # Each point is halved down its middle, as an inlayer cuts it, so that every other half is left in stone.
    for count, reach, waist in ((16, 70, 15), (8, 84, 20), (4, 96, 24)):
        for each in range(count):
            with pen.state():
                pen.rotate(2 * np.pi * (each + (0.5 if count > 4 else 0)) / count)
                half = np.pi / 4 if count == 4 else np.pi / 5
                pen.fill("black")
                pen.polygon([(0, 0), (waist * np.sin(half), -waist * np.cos(half)), (0, -reach), (-waist * np.sin(half), -waist * np.cos(half))])
                pen.fill("white")
                pen.polygon([(0, 0), (waist * np.sin(half), -waist * np.cos(half)), (0, -reach)])
                pen.polygon([(-waist * np.sin(half), -waist * np.cos(half)), (0, -reach), (-waist * np.sin(half) + 1.4, -waist * np.cos(half))])
    pen.fill("black")
    pen.circle(0, 0, 9)
    pen.fill("white")
    pen.circle(0, 0, 6.5)
    return pen


def _by(top, by, **laid):
    """A layer of ``top`` as far as ``by`` is light. ``laid`` is what a layer takes."""
    return layer(mask(top, by, mode="luminance", size=CELL), **laid)


def let_in(base, top, by, **laid) -> Node:
    """``top`` over ``base`` as far as ``by`` is light, with its edges lit by the sun of the dial. Where they are is the slope of ``by``."""
    west = radians(sun_at(HOUR)[1])
    edge = shader(LIP, by, sun=(-sin(west), cos(west)), light="#fff0c8", dark="#1c140a")
    return stack(base, _by(top, by, **laid), layer(edge))


def fit(drawing, low: float, high: float, along=(1, 0, 0), spread: float = 0) -> Node:
    """A number out of a drawing, stretched."""
    return shader(READ, drawing, along=along, spread=spread, low=low, high=high)


def depth(surface) -> int:
    """How many layers lie over the lowest surface of a stack of stacks."""
    layers = getattr(surface, "layers", ())
    return 1 + depth(layers[0].node) if layers else 0


def _levels(drawing) -> Image:
    return taken(drawing if isinstance(drawing, Node) else stack(drawing), *CELL)


def _cell(label: str, code: str, caption: str, made: Node, by, curve=None, ends=("dark", "light")) -> Element:
    """What came of it, over the mask that did it and the way from how light that is to how much brass there is."""
    beside = by if isinstance(by, Element) else image(_levels(by), width=SMALL[0], height=SMALL[1])
    graph = kit.chart(curve, x=(0, 1), y=(0, 1), x_ticks={0: ends[0], 1: ends[1]}, y_ticks={0: "0", 1: "all"}, marked=True, height=SMALL[1],
                      flex_grow=1) if curve else None
    return kit.figure(image(taken(made, *CELL), width=WIDE, height=TALL),
                      box(beside, graph, height=SMALL[1], flex_direction="row", gap=14, align_items="flex-start"), label=label, code=code, caption=caption)


def _tree() -> Element:
    """The last of them as what it is: layers over a base, which is itself layers over a base."""
    rows = [("stack(worn, soot, dusk)", 0), ("base: let_in(stone, brass, wear)", 1), ("base: stone", 2), ("top: brass, by the wear", 2),
            ("top: its edges, by the slope", 2), ("top: soot, by the smoke", 1), (f"top: dusk, by {DUSK} everywhere", 1)]
    high = SMALL[1] / len(rows)

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(kit.PALETTE.rule)
        for place, (_, deep) in enumerate(rows[1:], 1):
            above = max(at for at in range(place) if rows[at][1] < deep)
            x, y = 6 + 30 * (deep - 1), high * (place + 0.5)
            pen.line(x, high * (above + 0.5), x, y)
            pen.line(x, y, x + 26, y)
        pen.no_stroke()
        pen.text_style(kit.MONO, 10)
        for place, (words, deep) in enumerate(rows):
            pen.fill(RED if words.startswith("top") else INK)
            pen.rect(4 + 30 * deep, high * (place + 0.5) - 2.5, 5, 5)
            pen.text(words, 15 + 30 * deep, high * (place + 0.5) + 3.5)
    return canvas(draw, height=SMALL[1], flex_grow=1)


def section() -> list[Element]:
    stone = dial(PATCH, is_brass=0, origin=(300, 40), grown=0, sun_ink="#fff2e2", exposure=0.72)
    brass = dial(PATCH, is_brass=1, origin=(0, 0), metal="#dfa345", exposure=0.66, patina=0.45)
    rose = _rose()
    wear = shader(WEAR, rose)
    heights = height(rose, mode="luminance", shoulder=5)
    facing = normal(heights, depth=6)
    soot = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(0.16, 0.13, 0.11, 1.0); }")
    # A lamp stood in the corner, and its smoke went up the stone.
    smoke = shader("""fn shade(uv: vec2<f32>) -> vec4<f32> {
        return vec4(vec3(smoothstep(0.85, 0.1, distance(uv * vec2(1.4, 1.0), vec2(0.1, 0.1)))), 1.0);
    }""")
    mixed = let_in(stone, brass, wear)
    dusk = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(0.36, 0.42, 0.62, 1.0); }")
    twice = stack(mixed, _by(soot, smoke, blend_mode="multiply", opacity=0.9), layer(dusk, blend_mode="multiply", opacity=DUSK))
    low, turned = fit(heights, 0.85, 0.35), fit(facing, 0.05, 0.6, along=(0.6, 0.8, 0), spread=1)
    cells = [
        _cell("One amount throughout", "let_in(stone, brass, rose, opacity=0.35)",
              "The rose as it was drawn. Wherever it is white, 35 per cent brass is laid on, like a thin gilding.",
              let_in(stone, brass, rose, opacity=0.35), rose, lambda light: 0.35 * light),
        _cell("A number at every place", "let_in(stone, brass, wear)",
              "The lighter the mask, the more brass. People have walked from the upper right to the lower left, and worn it away.",
              mixed, wear, lambda light: light),
        _cell("Inverted", "let_in(stone, brass, invert(wear))", "Light and dark change places, so the rose is stone and all round it is brass.",
              let_in(stone, brass, invert(wear)), invert(wear), lambda light: 1 - light),
        _cell("Stretched", f"let_in(stone, brass, fit(wear, {LOW}, {HIGH}))",
              f"All that is darker than {LOW} becomes black and all that is lighter than {HIGH} white, so the brass ends in an edge and not "
              "in a mist.",
              let_in(stone, brass, fit(wear, LOW, HIGH)), fit(wear, LOW, HIGH), lambda light: min(1, max(0, (light - LOW) / (HIGH - LOW)))),
        _cell("Read as a height", "let_in(…, fit(height(rose), 0.85, 0.35))",
              "The rose is taken as raised. The brass is rubbed off its high parts, and is left low down along every edge.",
              let_in(stone, brass, low), low, lambda light: min(1, max(0, (0.85 - light) / 0.5))),
        _cell("Read as a slope", "let_in(…, fit(normal(height(rose)), …))",
              "What counts is the way a side faces, not how high it is. The brass is on the sides that face up and to the right.",
              let_in(stone, brass, turned), turned, lambda facing: min(1, max(0, (2 * facing - 1.05) / 0.55)), ("away", "toward")),
        _cell("Added, not laid over", 'let_in(…, blend_mode="plus-lighter")',
              "The light of the brass is added to that of the stone. It glows, as no metal in stone would.",
              let_in(stone, brass, wear, blend_mode="plus-lighter"), wear, lambda light: light),
        _cell("Laid over again, by a mask and by none", f"layer(dusk, …, opacity={DUSK})",
              f"What came out is a surface like any other, so it goes under two more: soot by a mask of smoke, and dusk by a number alone, "
              f"evenly. The stacks are {depth(twice)} deep.",
              twice, _tree()),
    ]
    return [kit.comparison(*cells, columns=4)]
