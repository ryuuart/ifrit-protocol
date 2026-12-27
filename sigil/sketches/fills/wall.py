"""Paper on a wall: how it is fitted, how a roll is cut into drops, and how one inking of a block lasts."""

from __future__ import annotations

from functools import cache
from math import ceil
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, Transform, kit
from sigil.color import with_alpha
from sigil.fills import stripes
from sigil.paths import union

from .blocks import CREAM, INDIGO, SIDE, impressed, sprig

RED, INK, ASH = kit.PALETTE.warm, kit.PALETTE.figure, kit.PALETTE.ash
ROLL, BROAD, REPEAT, WALL = 10.05, 0.53, 0.53, 2.35             # in metres: a roll, how broad it is, the block's repeat, and how high the wall is


class Drop(NamedTuple):
    """A length cut from the roll: where on it, in metres, and what is thrown away before it."""

    start: float
    waste: float


def drops(half: bool, wall: float = WALL) -> list[Drop]:
    """Where a roll is cut so that each drop meets the one before it. With a half drop every other one begins half a repeat on."""
    found, used = [], 0.0
    while True:
        phase = 0.5 * (half and len(found) % 2)
        start = (ceil(used / REPEAT - phase - 1e-9) + phase) * REPEAT
        if start + wall > ROLL + 1e-9:
            return found
        found.append(Drop(start, start - used))
        used = start + wall


@cache
def strip(metre: float) -> Graphics:
    """The roll drawn once, from its beginning at the top to its end: one impression after another, each with those beside it that lean over it."""
    side = REPEAT * metre
    pen = Graphics(BROAD * metre, ROLL * metre)
    pen.no_stroke()
    pen.fill(CREAM)
    pen.rect(0, 0, pen.width, pen.height)
    with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
        for down in range(-1, ceil(ROLL / REPEAT) + 1):
            for across in (-1, 0, 1):
                with pen.state():
                    pen.translate(across * side, down * side)
                    pen.scale(side / SIDE)
                    impressed(pen, sprig)
    return pen


def unrolled(half: bool, metre: float):
    """The roll laid on its side, with every cut in red and what is thrown away hatched."""
    roll, cuts = strip(metre), drops(half)

    def draw(pen: Graphics):
        with pen.state():
            pen.translate(0, pen.height)
            pen.rotate(-np.pi / 2)
            pen.draw(roll)
        used = cuts[-1].start + WALL
        pen.no_stroke()
        for start, long in [(each.start - each.waste, each.waste) for each in cuts] + [(used, ROLL - used)]:
            if long > 1e-6:
                pen.fill(with_alpha(kit.PALETTE.background, 0.72))
                pen.rect(start * metre, 0, long * metre, pen.height)
                pen.fill(stripes((INK, 0.9), ("transparent", 3.6), angle="45deg"))
                pen.rect(start * metre, 0, long * metre, pen.height)
        pen.stroke(RED)
        pen.stroke_width(1.6)
        for each in cuts:
            pen.lines([(at * metre, -4, at * metre, pen.height + 4) for at in (each.start, each.start + WALL)])
    return draw


def hung(cut: Drop, metre: float, turned: bool = False):
    """A window on the strip, which shows of it what begins there: the pen is moved up by as much, under a clip. ``turned`` is seen from behind."""
    roll = strip(metre)

    def draw(pen: Graphics):
        with pen.layer(clip=Path.rect(0, 0, pen.width, pen.height)):
            if turned:
                pen.translate(pen.width, 0)
                pen.scale(-1, 1)
            pen.translate(0, -cut.start * metre)
            pen.draw(roll)
    return draw


def yields(half: bool, wall: float = WALL) -> tuple[int, float]:
    """How many drops a roll gives, and what share of it is thrown away."""
    cut = drops(half, wall)
    return len(cut), 1 - len(cut) * wall / ROLL


# One inking.

@cache
def stamp() -> Path:
    """The flower and leaf of the block as one shape, about its middle."""
    cut = sprig()
    whole = union(*(part for parts in list(cut.values())[:2] for part in parts))
    return whole.transformed(Transform.translate(-60, -60))


COPIES = 12


def printed_on(ink: np.ndarray, step: float = 54.0, size: float = 0.52):
    """The block set down again and again by equal steps, with so much ink left on it each time."""
    index = np.arange(len(ink))

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.instances(stamp(), np.array([34, pen.height / 2]) + np.outer(index, (step, 0)), scale=size,
                      fill=[with_alpha(INDIGO, float(share)) for share in np.clip(ink, 0, 1)])
    return draw


BY_SHARE = lambda: 0.78 ** np.arange(COPIES)
BY_STEP = lambda: 1 - 0.12 * np.arange(COPIES)


def fern(turn: float = 0.052, shrink: float = 0.925, count: int = 38):
    """A frond: each leaflet stands a step on, is turned a step more and is a share smaller, and so is the step itself."""
    index = np.arange(count)

    def draw(pen: Graphics):
        heading = -0.62 + turn * index
        long = 15.6 * shrink ** index
        ways = np.stack([np.cos(heading), np.sin(heading)], 1) * long[:, None]
        places = np.array([28, pen.height - 28]) + np.concatenate([np.zeros((1, 2)), np.cumsum(ways, 0)[:-1]])
        pen.no_fill()
        pen.stroke("#3f6a49")
        pen.stroke_width(1.6)
        pen.polygon(places, closed=False)
        pen.no_stroke()
        pen.fill("#5d8a63")
        leaflet = Path.from_svg("M 0 0 C 6 -12 6 -34 -6 -62 C -16 -40 -14 -14 0 0 Z")
        for side in (1, -1):
            pen.instances(leaflet, places, rotate=heading + (0.35 if side > 0 else np.pi - 0.35),
                          scale=0.57 * np.stack([side * shrink ** index, shrink ** index], 1))
    return draw
