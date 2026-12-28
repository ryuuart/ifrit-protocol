"""Brass laid on stone by a mask: the mask, what is made of its number, and what comes of it, eight times."""

from pathlib import Path

import numpy as np

from sigil import Graphics, Image, kit
from sigil.compositor import Node, layer, shader, stack
from sigil.elements import Element, box, canvas, image, row
from sigil.filters import invert
from sigil.masks import mask
from sigil.surface import height, normal

from shaders.dial import PATCH, dial, taken
from shaders.facts import HIGH, LOW

WEAR = (Path(__file__).parent / "inlay.wgsl").read_text(encoding="utf-8")
CELL = WIDE, TALL = 325, 232
INK, RED, GREY = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash
SMALL = 124, 88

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


def over(base, top, by=None, **laid) -> Node:
    """``top`` over ``base`` as far as ``by`` is light, or all of it. ``laid`` is what a layer takes."""
    return stack(base, layer(top if by is None else mask(top, by, mode="luminance", size=CELL), **laid))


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


def _tree(surface: Node) -> Element:
    """The last of them as what it is: layers over a base, which is itself layers over a base."""

    def draw(pen: Graphics):
        pen.text_style(kit.MONO, 10.5)
        names = [("over(…, soot, smoke, blend_mode=\"multiply\")", 0, 0), ("base", 1, 1), ("top: soot, by the smoke", 1, 4),
                 ("base: stone", 2, 2), ("top: brass, by the wear", 2, 3)]
        for words, deep, row_ in names:
            x, y = 12 + 34 * deep, 9 + 18.5 * row_
            pen.no_stroke()
            pen.fill(RED if words.startswith("top") else INK)
            pen.rect(x - 8, y - 7, 5, 5)
            pen.text(words if words != "base" else "base: over(stone, brass, wear)", x + 4, y)
        pen.no_fill()
        pen.stroke(kit.PALETTE.rule)
        for x, top, bottom, right in ((7, 8, 79.5, 34), (41, 27, 60.5, 68)):
            pen.line(x, top, x, bottom)
        for x, y in ((7, 23.5), (7, 79), (41, 42), (41, 60.5)):
            pen.line(x, y, x + 28, y)
    return canvas(draw, height=SMALL[1], flex_grow=1)


def section() -> list[Element]:
    stone, brass = dial(PATCH, is_brass=0, origin=(300, 40), grown=0, sun_ink="#fff2e2", exposure=0.72), dial(PATCH, is_brass=1, origin=(0, 0), metal="#dfa345", exposure=1.4, patina=0.35)
    rose = _rose()
    wear = shader(WEAR, rose)
    heights = height(rose, mode="luminance", shoulder=5)
    facing = normal(heights, depth=6)
    soot = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(0.16, 0.13, 0.11, 1.0); }")
    # A lamp stood in the corner, and its smoke went up the stone.
    smoke = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(smoothstep(0.85, 0.1, distance(uv * vec2(1.4, 1.0), vec2(0.1, "
                   "0.1)))), 1.0); }")
    mixed = over(stone, brass, wear)
    twice = over(mixed, soot, smoke, blend_mode="multiply", opacity=0.9)
    low, turned = fit(heights, 0.85, 0.35), fit(facing, 0.05, 0.6, along=(0.6, 0.8, 0), spread=1)
    two = row(*(image(_levels(each), width=94, height=67) for each in (stone, brass)), gap=6)
    cells = [
        _cell("A number and no mask", "over(stone, brass, opacity=0.35)", "Stone, and brass over all of it by the one amount. Below, the "
                                                                          "two as they are.",
              over(stone, brass, opacity=0.35), two, lambda light: 0.35),
        _cell("As it is worn", "over(stone, brass, wear)", "How light the mask is, is how much is laid on. Feet went from the upper right "
                                                           "to the lower left.",
              mixed, wear, lambda light: light),
        _cell("Inverted", "over(stone, brass, invert(wear))", "The same number taken from one: what was let in is now what is round it.",
              over(stone, brass, invert(wear)), invert(wear), lambda light: 1 - light),
        _cell("Stretched", f"fit(wear, {LOW}, {HIGH})", "A slope becomes an edge. Metal is there or it is not, and does not thin out to a mist.",
              over(stone, brass, fit(wear, LOW, HIGH)), fit(wear, LOW, HIGH), lambda light: min(1, max(0, (light - LOW) / (HIGH - LOW)))),
        _cell("Read as a height", "fit(height(rose), 0.85, 0.35)", "The rose is raised, and gilding is rubbed off what stands highest. It "
                                                                   "is left along the foot of every edge.",
              over(stone, brass, low), low, lambda light: min(1, max(0, (0.85 - light) / 0.5))),
        _cell("Read as a slope", "fit(normal(height(rose)), …)", "Not how high it is but which way it faces: brass on what looks up and to "
                                                                 "the right.",
              over(stone, brass, turned), turned, lambda facing: min(1, max(0, (2 * facing - 1.05) / 0.55)), ("away", "toward")),
        _cell("Added and not laid over", 'blend_mode="plus-lighter"', "Light is added to light. The brass glows, as nothing let into stone does.",
              over(stone, brass, wear, blend_mode="plus-lighter"), wear, lambda light: light),
        _cell("A third surface over the two", 'over(mixed, soot, …, blend_mode="multiply")',
              f"What was answered is a surface again, so it goes under "
              f"another. Here {depth(twice)} layers lie over the lowest: the value is asked, and says so.",
              twice, _tree(twice)),
    ]
    return [kit.comparison(*cells, columns=4)]
