"""What a body should hold, by a rule from its drawing, so that its mesh may be held against it. None of these is shown the mesh."""

from math import gamma, pi, sin

import numpy as np

from sigil import Path, curves
from .things import FACE, FLOOR, ROOK, SLOTS, SLOT_LOW, SLOT_WIDE, STEM, WALL, WHORLS, eased, strand_depth, whorl


def turned(line) -> float:
    """What a profile holds once round: its area times the way its middle goes, which is Pappus's rule."""
    points = np.array([*line, (0, line[-1][1]), (0, line[0][1])], float)
    x, y = points.T
    later_x, later_y = np.roll(x, -1), np.roll(y, -1)
    return float(abs(2 * pi * ((x + later_x) * (x * later_y - later_x * y)).sum() / 6))


def pushed(outline: Path, depth: float) -> float:
    return abs(outline.area()) * depth


def carried(line: curves.Curve, outline: Path, share: float = 1) -> float:
    """Area times length, for an outline whose middle lies on the curve."""
    return abs(outline.area()) * line.length() * share


def up(low: float, high: float, area, count: int = 20000) -> float:
    """The areas of level sections added up from one height to another."""
    return float(np.mean(area(low + (np.arange(count) + 0.5) * (high - low) / count)) * (high - low))


def vessel(sections, wall: float = WALL, floor: float = FLOOR) -> float:
    """What superellipses hold up the height of a vessel, less those a wall within them that are its inside."""
    whole = np.vectorize(lambda exponent: gamma(1 + 1 / exponent) ** 2 / gamma(1 + 2 / exponent))

    def outside(height):
        wide, exponent = eased(sections, height)
        return wide ** 2 * whole(exponent)

    def inside(height):
        return outside(height) * (1 - 2 * wall / eased(sections, height)[0]) ** 2
    top = sections[-1][0]
    return up(0, top, outside) - up(floor, top, inside)


def strands(radius: float = 1.5) -> float:
    """What a wave round a rod adds to it. A radius of r (1 + d cos) encloses half of d squared more than the round, however often it goes."""
    return up(*STEM, lambda height: pi * radius ** 2 * strand_depth(height) ** 2 / 2)


def bars() -> float:
    """What the rook's bars take from the wall of its head, each of them twice."""
    (inner, top), half = min(step for step in ROOK if step[1] == max(high for _, high in ROOK)), SLOT_WIDE / 2
    wall = [(height, radius) for radius, height in ROOK if radius > inner and height > 4.4]

    def under(radius):
        """What of a disc is as near its middle line as half a bar, on one side."""
        return half * np.sqrt(radius ** 2 - half ** 2) + radius ** 2 * np.arcsin(half / radius)
    return 2 * len(SLOTS) * up(SLOT_LOW, top, lambda height: under(np.interp(height, *zip(*wall))) - under(inner))


def wound(within: bool) -> float:
    """All that is within the shell's outside, or within its inside: Pappus's rule for a round that grows as it goes about the axis."""
    def swept(turns):
        out, reach = whorl(turns, within)
        return 2 * pi * out * pi * reach ** 2
    return up(0, WHORLS, swept)


def twelve_faced() -> float:
    """What twelve regular pentagons enclose, by the length of an edge."""
    edge = 2 * FACE * sin(pi / 5)
    return (15 + 7 * 5 ** 0.5) / 4 * edge ** 3


def superellipsoid(radii, exponent: float) -> float:
    a, b, c = radii
    return 8 * a * b * c * gamma(1 + 1 / exponent) ** 3 / gamma(1 + 3 / exponent)


def superegg(radius: float, half: float, exponent: float, count: int = 20000) -> float:
    """Round discs from the middle up, twice."""
    up = (np.arange(count) + 0.5) / count
    return float(2 * pi * radius ** 2 * half * ((1 - up ** exponent) ** (2 / exponent)).mean())
