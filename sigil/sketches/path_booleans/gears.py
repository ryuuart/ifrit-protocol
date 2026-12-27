"""Gears that nobody draws: a straight-sided rack is rolled round a blank, and all that it passes over is taken away."""

from functools import lru_cache
from math import cos, pi, radians, sin, sqrt, tan, tau

import numpy as np

from path_booleans.workshop import placed
from sigil import Path, Transform, paths

PRESSURE = radians(20)                          # how far the sides of the rack lean
TIP, ROOT = 1, 1.25                             # how far a tooth stands out past the pitch circle and how deep a gap goes in, in modules
SWEEP = 1.6                                     # how far to each side the rack rolls, in teeth


@lru_cache
def positions(teeth: int, module: float, count: int) -> tuple[Path, ...]:
    """One tooth of the rack at each of the places it comes to, as the blank that rolls along it sees it."""
    radius, pitch, lean = teeth * module / 2, pi * module, tan(PRESSURE)
    deep, up = ROOT * module, 1.6 * module
    tooth = Path.polygon([(-pitch / 4 - up * lean, -up), (pitch / 4 + up * lean, -up),
                          (pitch / 4 - deep * lean, deep), (-pitch / 4 + deep * lean, deep)])
    return tuple(tooth.transformed(Transform.rotate(rolled / radius) @ Transform.translate(-rolled, -radius))
                 for rolled in np.linspace(-SWEEP * pitch, SWEEP * pitch, count))


@lru_cache
def gear(teeth: int, module: float, count: int = 48) -> Path:
    """The blank, less every place of the rack in every one of its gaps. A gap is at the top."""
    gap = paths.union(*positions(teeth, module, count))
    return paths.subtract(Path.circle(0, 0, teeth * module / 2 + TIP * module), *(placed(gap, turn=tau * at / teeth) for at in range(teeth)))


def involute(teeth: int, module: float, count: int = 24) -> np.ndarray:
    """One side of the tooth to the right of the gap at the top, by the formula, from the base circle to the tip: rows of x and y."""
    pitch = teeth * module / 2
    base = pitch * cos(PRESSURE)
    radii = np.linspace(base, pitch + TIP * module, count)
    slant = np.arccos(np.minimum(1, base / radii))
    turn = pi / teeth - (pi / (2 * teeth) + tan(PRESSURE) - PRESSURE - (np.tan(slant) - slant))
    return np.stack([radii * np.sin(turn), -radii * np.cos(turn)], 1)


def undercut(teeth: int, module: float, count: int = 48) -> tuple[Path, float, float]:
    """What the rack digs out of one tooth under its flanks, how thick the tooth would be at its neck without that, and how thick it is.

    Without it a side goes straight in from the base circle to the middle.
    """
    cut, side = gear(teeth, module, count), involute(teeth, module)
    middle = pi / teeth
    other = side @ np.array([[-cos(2 * middle), -sin(2 * middle)], [-sin(2 * middle), cos(2 * middle)]])
    foot = teeth * module / 2 - (ROOT - 0.25) * module
    inner = side[0] * foot / np.hypot(*side[0])
    outer = other[0] * foot / np.hypot(*other[0])
    whole = Path.polygon([inner, *side, *other[::-1], outer])
    dug = paths.subtract(whole, cut)
    radii = np.linspace(foot, teeth * module / 2, 14)
    necks = []
    for outline in (whole, cut):
        turns = np.linspace(0, 2 * middle, 721)
        inside = [sum(outline.contains(radius * sin(turn), -radius * cos(turn)) for turn in turns) / 721 for radius in radii]
        necks.append(min(2 * radius * sin(share * middle) for radius, share in zip(radii, inside)))
    return dug, *necks


def meshed(first: int, second: int, module: float, turn: float) -> tuple[Path, Path]:
    """Two gears that touch, the first about 0, 0 and turned by an angle, the second to its right and driven by it."""
    apart = (first + second) * module / 2
    # The first has a gap at the top. Turned to the right that is a gap at a quarter turn, where the second needs a tooth.
    return (placed(gear(first, module), turn=pi / 2 + turn),
            placed(gear(second, module), apart, turn=-pi / 2 + pi / second - turn * first / second))


def touching(first: int, second: int, module: float, turn: float) -> list[tuple[float, float]]:
    """Where the two touch, all on the one line that both their base circles touch: a base pitch apart, as far as both teeth reach."""
    near, far = first * module / 2, second * module / 2
    step = pi * module * cos(PRESSURE)
    ends = [sqrt((radius + TIP * module) ** 2 - (radius * cos(PRESSURE)) ** 2) - radius * sin(PRESSURE) for radius in (near, far)]
    met = []
    for flank in (-1, 1):
        along = flank * (turn * near * cos(PRESSURE)) - step / 4
        for at in range(-4, 5):
            place = along + at * step
            if -ends[1] <= place <= ends[0]:
                met.append((near + place * sin(PRESSURE), flank * place * cos(PRESSURE)))
    return met


def base_radius(teeth: int, module: float) -> float:
    return teeth * module / 2 * cos(PRESSURE)
