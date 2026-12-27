"""What a tool does along the edge of a mark. A work is a call that is given a field and answers how high the matter is left there."""

from collections.abc import Callable
from functools import cache
from math import radians, tan

import numpy as np

from .field import Field, levelled

__all__ = ["Work", "chopped", "claw", "cut", "die", "flats", "matted", "pierced", "point", "pressed", "punched", "raised", "rubbed", "smooth", "struck", "sunk",
           "worn"]

Work = Callable[[Field], np.ndarray]


def smooth(low: float, high: float, at: np.ndarray) -> np.ndarray:
    share = np.clip((at - low) / (high - low), 0, 1)
    return share * share * (3 - 2 * share)


@cache
def cut(angle: float) -> Work:
    """A V, whose two walls lean ``angle`` degrees apart until they meet, so a wide stroke is deep and a hairline is not."""
    return lambda at: -np.maximum(at.edge, 0) / tan(radians(angle / 2))


@cache
def sunk(deep: float, wall: float = 0.012) -> Work:
    """One depth whatever the width, with walls that nearly stand and a floor left by the point."""
    def work(at: Field):
        inside = smooth(0, wall, at.edge)
        return -inside * (deep - 0.08 * deep * np.maximum(at.noise(0.03, 2, 3), -0.3))
    return work


@cache
def raised(high: float, frame: float = 0.07, wall: float = 0.018) -> Work:
    """The mark is what is left. The ground round it goes down, as far as a frame at the rim."""
    def work(at: Field):
        rim = frame - np.minimum(at.wide / 2 - np.abs(at.x), at.high / 2 - np.abs(at.y))
        return -high * (1 - smooth(-wall, 0, np.maximum(at.edge, rim)))
    return work


@cache
def struck(high: float, soft: float = 0.035) -> Work:
    """Metal that rose into a die: soft at the foot and round over the top, flat along the middle of a stroke that is wide enough."""
    return lambda at: high * levelled(smooth(-0.15 * soft, soft, at.edge), 0.16 * soft * at.density)


@cache
def die(work: Work) -> Work:
    """What strikes a work: its negative. The sheet is turned over beside it, so left is right."""
    return lambda at: -work(at)


@cache
def pressed(deep: float, lip: float = 0.03, soft: float = 0.03) -> Work:
    """A stamp in clay. Nothing is lost: what was in the hollow stands round it, and the lip is as high as that asks."""
    def work(at: Field):
        hollow = -deep * smooth(-0.3 * soft, soft, at.edge)
        round_it = np.where(at.edge < 0, np.exp(np.minimum(at.edge, 0) / lip) * smooth(0, -0.012, at.edge), 0)
        return hollow - round_it * hollow.sum() / round_it.sum()
    return work


@cache
def pierced(thick: float) -> Work:
    """Gone, as deep as the plate is thick."""
    return lambda at: np.where(at.edge > 0, -thick, 0)


@cache
def worn(work: Work, by: float) -> Work:
    """A work with ``by`` rubbed off its face, from which it is measured anew, and every edge made round on both sides of the line it was.

    What stands over the mean of what is round it goes down to that, again and again, and what lies under it is out of reach. So an edge
    that is rubbed from two sides goes first, and no hollow is made deeper. Last, the foot of the hollow is a little less keen.
    """
    if not by:
        return work

    def rubbed(at: Field):
        heights = np.minimum(work(at) + by, 0)
        for _ in range(8):
            heights = np.minimum(heights, levelled(heights, 0.45 * by * at.density))
        return levelled(heights, 0.38 * by * at.density) if by * at.density > 4 else heights
    return rubbed


@cache
def chopped(work: Work, long: float = 0.045, by: float = 0.006) -> Work:
    """A work as the chisel leaves it: a flat to each blow, square to the edge."""
    def facets(at: Field):
        heights, blow = work(at), at.along / long + 0.6 * at.noise(0.2, 1, 5)
        return heights - by * (blow % 1) * smooth(0, 0.008, at.edge)
    return facets


@cache
def matted(work: Work, below: float, size: float = 0.026, by: float = 0.008) -> Work:
    """A work whose ground, all that lies ``below``, is beaten over with a punch that leaves a ring."""
    def rings(at: Field):
        heights, marks = work(at), np.zeros_like(at.edge)
        chance = np.random.default_rng(at.seed + 40)
        for layer in range(3):
            across, down = at.x / size + chance.random(), at.y / size + chance.random()
            column, row = np.floor(across), np.floor(down)
            jitter = np.random.default_rng(at.seed + layer).random((2, int(np.ptp(row)) + 2, int(np.ptp(column)) + 2)) * 0.5 - 0.25
            place = (row - row.min()).astype(int), (column - column.min()).astype(int)
            away = np.hypot(across - column - 0.5 - jitter[0][place], down - row - 0.5 - jitter[1][place])
            marks = np.minimum(marks, -np.exp(-((away - 0.33) / 0.10) ** 2))
        return heights + by * marks * smooth(-below, -below * 1.2, heights)
    return rings


# What a tool leaves on a face that has no mark in it.

def claw(at: Field) -> np.ndarray:
    """A chisel with teeth, driven across in strokes that lie beside one another: furrows, a stroke's worth at a time."""
    across, down = at.x * 0.94 + at.y * 0.34, at.y * 0.94 - at.x * 0.34 + 0.01 * at.noise(0.3, 2, 1)
    stroke = np.floor(down / 0.085)
    chance = np.random.default_rng(3).random(200)[(stroke - stroke.min()).astype(int)]
    furrow = np.sin((down + 0.02 * chance + 0.05 * chance * across) / 0.0026) * 0.5 + 0.5
    return -0.011 * furrow ** 0.7 * (0.7 + 0.5 * at.noise(0.10, 3, 2)) - 0.006 * smooth(0.1, 0, down / 0.085 - stroke)


def point(at: Field) -> np.ndarray:
    """A spike, struck: pits, each with a run to it from the side the blow came from."""
    pits, chance = np.zeros_like(at.edge), np.random.default_rng(5)
    for x, y, size in zip(chance.uniform(-0.6, 0.6, 330) * at.wide, chance.uniform(-0.6, 0.6, 330) * at.high, chance.uniform(0.7, 1.3, 330)):
        on, off = (at.x - x) * 0.6 - (at.y - y) * 0.8, (at.x - x) * 0.8 + (at.y - y) * 0.6
        pits = np.minimum(pits, -0.022 * size * np.exp(-(off / 0.011) ** 2 - (np.where(on > 0, on / 0.010, on / 0.038)) ** 2))
    return pits + 0.004 * at.noise(0.07, 3, 3)


def flats(at: Field) -> np.ndarray:
    """A flat chisel, a blow beside a blow: each lifts a little toward its end."""
    row = np.floor((at.y + 0.012 * at.noise(0.4, 2, 6)) / 0.075)
    blow = (at.x + 0.031 * (row % 3)) / 0.055 + 0.25 * at.noise(0.12, 2, 4)
    return -0.010 * (blow % 1) - 0.007 * np.abs((at.y / 0.075) % 1 - 0.5)


def punched(at: Field) -> np.ndarray:
    """A punch whose end is a ring, all over."""
    return matted(lambda sheet: np.full_like(sheet.edge, -0.01), 0.004, 0.034, 0.007)(at)


def rubbed(at: Field) -> np.ndarray:
    """Sand and water, and then a finer stone."""
    return 0.0006 * at.noise(0.35, 2, 5)
