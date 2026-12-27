"""What a body should hold, by a rule from its drawing, so that its mesh may be held against it.

``sliced`` is the one that asks the mesh: it adds up level sections where no rule is at hand.
"""

from math import gamma, pi

import numpy as np

from sigil import Path, curves
from sigil.world import Mesh
from .carving import across, section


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


def sliced(mesh: Mesh, count: int = 60) -> float:
    """The areas of a mesh's own level sections, each taken in the middle of its slice."""
    heights = [y for _, y, _ in mesh.measures[0]]
    low, thick = min(heights), (max(heights) - min(heights)) / count
    return sum(section(mesh, across((0, low + (at + 0.5) * thick, 0), (0, -1, 0))).area() for at in range(count)) * thick


def superellipsoid(radii, exponent: float) -> float:
    a, b, c = radii
    return 8 * a * b * c * gamma(1 + 1 / exponent) ** 3 / gamma(1 + 3 / exponent)


def superegg(radius: float, half: float, exponent: float, count: int = 20000) -> float:
    """Round discs from the middle up, twice."""
    up = (np.arange(count) + 0.5) / count
    return float(2 * pi * radius ** 2 * half * ((1 - up ** exponent) ** (2 / exponent)).mean())
