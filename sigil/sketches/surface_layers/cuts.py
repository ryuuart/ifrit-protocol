"""A cut through a stack of coats, as a microscope shows one: each to scale, and each ending where it ends on the thing."""

from collections.abc import Callable
from math import cos, sin

import numpy as np

from sigil import Graphics, kit, shapes
from surface_layers.forms import Coat

INK, ASH = kit.PALETTE.foreground, kit.PALETTE.ash


def grains(count: int, size: tuple[float, float], *colors: str) -> Callable:
    """Grains by chance, in as many colours as are given."""
    def drawn(pen: Graphics, wide, high):
        chance = np.random.default_rng(4)
        for x, y, radius, color in zip(chance.uniform(0, wide, count), chance.uniform(0, high, count), chance.uniform(*size, count),
                                       chance.integers(0, len(colors), count)):
            pen.fill(colors[color])
            pen.circle(x, y, radius)
    return drawn


def lying(count: int, long: float, color: str) -> Callable:
    """Flakes seen on edge: they settle nearly flat, each a little tipped."""
    def drawn(pen: Graphics, wide, high):
        chance = np.random.default_rng(9)
        pen.stroke(color)
        pen.stroke_width(1.1)
        for x, y, tip, share in zip(chance.uniform(0, wide, count), chance.uniform(2, high - 2, count), chance.normal(0, 0.09, count),
                                    chance.uniform(0.5, 1.2, count)):
            half = long * share / 2
            pen.line(x - half * cos(tip), y - half * sin(tip), x + half * cos(tip), y + half * sin(tip))
        pen.no_stroke()
    return drawn


def cells(pen: Graphics, wide, high):
    """Wood across its grain: rows of open vessels."""
    chance = np.random.default_rng(2)
    pen.fill("#5d3519")
    for x in np.arange(6, wide, 13):
        for y in np.arange(7, high + 6, 11):
            pen.ellipse(x + chance.uniform(-3, 3), y + chance.uniform(-2, 2), chance.uniform(2, 4.4), chance.uniform(1.5, 3))


# What is seen in each when it is cut: its colour and what lies in it.
SEEN = {
    "Turned wood": ("#a9713e", cells),
    "Foundation": ("#b9a88c", grains(420, (0.6, 2.1), "#8b7a60", "#d8cbb2", "#6f6048")),
    "Black": ("#16120f", None),
    "Vermilion": ("#c22a17", grains(500, (0.4, 0.9), "#e8553a", "#8f1a0c")),
    "Amber": ("#dc9a48", None),
    "Amber again": ("#c4701e", None),
    "Bare steel": ("#9aa0a6", grains(260, (0.5, 1.3), "#7f858c", "#b6bbc0")),
    "Primer": ("#8f9294", grains(500, (0.4, 1.0), "#6d7072", "#b9bcbd")),
    "Silver flake": ("#c9ccd0", lying(110, 15, "#5b6066")),
    "Candy": ("#b8141f", None),
}


def cut(coats: list[Coat], scale: float, base: float = 34) -> Callable:
    """``scale`` is how many units a micrometre is drawn, and ``base`` how much is seen of what is under them all."""
    def drawn(pen: Graphics):
        ground, *over = coats
        left, foot = 0, pen.height - 22
        wide = pen.width
        pen.no_stroke()

        def band(name, right, top, high):
            color, within = SEEN[name]
            pen.fill(color)
            pen.rect(left, top, right - left, high)
            if within:
                with pen.layer(clip=shapes.xywh(left, top, right - left, high)), pen.state():
                    pen.translate(left, top)
                    within(pen, right - left, high)

        band(ground.name, wide, foot - base, base)
        top, treads = foot - base, [(1.0, foot - base, ground)]
        for coat in over:
            top -= coat.micrometres * scale
            band(coat.name, wide * coat.reach, top, coat.micrometres * scale)
            treads.append((coat.reach, top, coat))
        ends = [reach for reach, *_ in treads[1:]] + [0.0]
        for (_, height, coat), start in zip(treads, ends):
            pen.fill(INK)
            pen.text_style(font_family=kit.SANS, font_size=11, font_weight=700)
            pen.text(coat.name, wide * start + 5, height - 19 if coat.micrometres else height - 7)
            if coat.micrometres:
                pen.fill(ASH)
                pen.text_style(font_family=kit.SANS, font_size=11, font_weight=400)
                pen.text(f"{coat.micrometres:g} µm", wide * start + 5, height - 6)
        pen.fill(INK)
        pen.rect(0, foot + 10, 50 * scale, 1.5)
        pen.fill(ASH)
        pen.text("50 µm", 50 * scale + 7, foot + 15)
    return drawn
