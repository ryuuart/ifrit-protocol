"""Every fill there is in stock, asked along one line: the colours that it answers there, and how light each of them is."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from math import cos, tau
from typing import NamedTuple

import numpy as np

from sigil import Graphics, io, kit, shapes
from sigil.compositor import layer, solid, stack
from sigil.elements import box, canvas, text
from sigil.fills import checker, distance, dots, grain, rays, rings, stripes, tile, turbulence
from sigil.filters import contrast

from .blocks import CORAL, CREAM, GREEN, INDIGO, block, sprig
from .measured import again, lightness, pixels, shares

WIDE, HIGH, STRIP, RISE = 180, 72, 7, 24                        # a swatch, the strip of its colours, and the room for how light they are
NAVY, BONE, GOLD, RUST, CLEAR = "#22395c", "#efe6d2", "#d9a53a", "#a3402c", "transparent"
MIDDLE = {"x": WIDE / 2, "y": HIGH / 2}
STAR = shapes.star(6, inner_radius=0.62, radius=27, **MIDDLE)
LINE = (BONE, 1), (CLEAR, 14)
PASS = 18                                                       # how many seconds the line takes down and back
SCREEN = lambda: dots("white", background="black", spacing=8, radius=2, softness=4, angle="18deg")
TONE = lambda: distance(shapes.xywh(0, -1, WIDE, 1), ("#3b3b3b", 0), ("#d3d3d3", HIGH))


class Stock(NamedTuple):
    name: str
    call: Callable
    colors: Mapping[str, str] = {}                              # what one that repeats is made of, by name
    said: str = "It never comes round."


STOCK = [
    Stock("Stripes", lambda: stripes((NAVY, 14), (BONE, 4), (RUST, 7), angle="90deg"), {"navy": NAVY, "bone": BONE, "rust": RUST}),
    Stock("Rings", lambda: rings((RUST, 7), (BONE, 3), (NAVY, 4), **MIDDLE), said="Every 14 outward, and never across."),
    Stock("Rays", lambda: rays(GOLD, NAVY, count=18, **MIDDLE), said="Round and round, and never across."),
    Stock("Checker", lambda: checker(NAVY, BONE, size=14), {"navy": NAVY, "bone": BONE}),
    Stock("Dots", lambda: dots(NAVY, spacing=12, radius=4, background=BONE), {"navy": NAVY, "bone": BONE}),
    Stock("Grid, two stripes in a stack", lambda: stack(solid(NAVY), stripes(*LINE), stripes(*LINE, angle="90deg")),
          {"navy": NAVY, "bone": BONE}),
    Stock("Tile", lambda: tile(block(sprig, side=46, ground=CREAM)),
          {"cream": CREAM, "coral": CORAL, "green": GREEN, "indigo": INDIGO}),
    Stock("Noise, in four channels", lambda: turbulence(type="fractalNoise", base_frequency=0.03, num_octaves=4)),
    Stock("Noise, folded", lambda: turbulence(NAVY, BONE, base_frequency=0.03, num_octaves=4)),
    Stock("Noise, between two colours", lambda: turbulence((NAVY, 0.35), (BONE, 0.65), type="fractalNoise", base_frequency=0.03)),
    Stock("Grain over a colour", lambda: grain(GOLD, amount=0.3, size=2)),
    Stock("Grain over another fill", lambda: grain(rays(GOLD, NAVY, count=18, **MIDDLE), amount=0.4, size=(9, 1))),
    Stock("Distance", lambda: distance(STAR, (GOLD, -4), (BONE, -4), (BONE, 0), (NAVY, 0), ("#7f93b3", 40)), said="It goes by its outline alone."),
    Stock("A screen that swells, of three",
          lambda: stack(contrast(stack(SCREEN(), layer(TONE(), opacity=0.5)), 14), layer(solid(GOLD), blend_mode="multiply")),
          said="Every 8, on a slant, and larger."),
]


def at_line(found: np.ndarray, line: Callable[[], float]):
    """The red line over a swatch, and beneath it what the fill answers there."""
    picture, levels = io.image((found * 255).round().astype(np.uint8)), lightness(found)
    fine = len(found) / HIGH

    def draw(pen: Graphics):
        y = line() * HIGH
        along = min(int(y * fine), len(found) - 1)
        pen.stroke([(kit.PALETTE.warm, 1.3), (kit.PALETTE.background, 3.2)])
        pen.line(0, y, WIDE, y)
        pen.translate(0, HIGH + 5)
        pen.image(picture, 0, 0, WIDE, STRIP, source_rect=(0, along, found.shape[1], 1))
        pen.translate(0, STRIP + 4)
        pen.no_fill()
        pen.stroke(kit.PALETTE.rule)
        pen.stroke_width(1)
        pen.line(0, RISE, WIDE, RISE)
        pen.stroke(kit.PALETTE.figure)
        across = (np.arange(found.shape[1]) + 0.5) / fine
        pen.polygon(np.stack([across, RISE * (1 - levels[along])], 1), closed=False)
    return canvas(draw, position="absolute", inset=0)


def shelf(time):
    line = lambda: 0.5 - 0.46 * cos(time() * tau / PASS)
    read = pixels([each.call() for each in STOCK], WIDE, HIGH, ground="black")
    wide = pixels([each.call() for each in STOCK if each.colors], 300, 300, 3, ground="black")
    said = {each.name: each.said for each in STOCK}
    for each, sheet in zip((each for each in STOCK if each.colors), wide):
        ways, whole = again(sheet, 3)
        parts = ", ".join(f"{name} {share:.0%}" for name, share in shares(whole, each.colors).items())
        said[each.name] = f"{ways.removeprefix('Again every ')}. {parts.capitalize()}."
    cells = []
    for each, found in zip(STOCK, read):
        cells.append(box(
            text(each.name, classes="label"),
            box(box(background=each.call(), width=WIDE, height=HIGH), at_line(found, line), position="relative",
                height=HIGH + STRIP + RISE + 12),
            text(kit.source(each.call), classes="code"),
            text(said[each.name], classes="caption"), gap=5, width=WIDE))
    return cells
