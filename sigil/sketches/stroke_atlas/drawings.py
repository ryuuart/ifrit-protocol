"""The small drawings that are put down along a line, and the lines that a stroke is laid along."""

from collections.abc import Callable
from math import hypot

from sigil import Path, shapes

# The small drawings that are put down along a line. Each is made round the origin and faces right.

TIE = Path.rect(-0.8, -5, 1.6, 10)
TICK = Path.rect(-0.8, -5.5, 1.6, 11)
BAR = Path.rect(-1.8, -6, 1.8, 12)
DOT = Path.circle(0, 0, 4)
HEAD = Path.polygon([(-9, -5), (2, 0), (-9, 5)])
LOZENGE = Path.polygon([(-3.6, 0), (0, -3.6), (3.6, 0), (0, 3.6)])
LINK = Path.ellipse(0, 0, 7, 5)
LEAF = Path.from_svg("M-5 0Q-1.5 -4.8 5 0Q-1.5 4.8 -5 0Z")
SQUARE = Path.rect(-6, -6, 12, 12)
SIDE = Path.rect(-4, -0.6, 8, 1.2)
CHEVRON = Path.polygon([(-6, -7), (7, 0), (-6, 7)], closed=False)
BUD = Path.from_svg("M0 0C-1 -4 2 -8 7 -7C6 -3 4 -1 0 0Z")


# The columns of the crossing: lines that fit their room.

def straight(width: float, height: float) -> Path:
    return Path.line(8, height / 2, width - 8, height / 2)


def serpent(width: float, height: float) -> Path:
    """One gentle bend and then a tight one."""
    line = Path()
    line.move_to(8, height * 0.5)
    for shares in ((0.30, 0.5, 0.28, 0.16, 0.50, 0.19), (0.66, 0.21, 0.60, 0.86, 0.78, 0.82),
                   (0.88, 0.79, 0.90, 0.5, 1, 0.5)):
        line.bezier_curve_to(*(share * height if place % 2 else 8 + share * (width - 16)
                               for place, share in enumerate(shares)))
    return line


def spiral(width: float, height: float) -> Path:
    return shapes.spiral(2.3, radius=height / 2 - 9, x=width / 2, y=height / 2)


def switchback(width: float, height: float, turns: int = 3) -> Path:
    """Turns so sharp that each, rounded from 12 before its point to 12 after it, is left a radius of 2 or 3."""
    across, top, foot = (width - 40) / 4, 16, height - 16
    return shapes.rounded(Path.polygon([(20 + across * step, foot if step % 2 else top) for step in range(turns + 2)], closed=False), 12)


def ring(width: float, height: float) -> Path:
    return Path.circle(width / 2, height / 2, height / 2 - 10)


def frame(inset: float = 12, **corners) -> Callable[[float, float], Path]:
    return lambda width, height: shapes.xywh(inset, inset, width - 2 * inset, height - 2 * inset, **corners)


def knot(width: float, height: float) -> Path:
    """A line of three loops. A trochoid sets out from inside a loop, and this one from outside, where a broad end has room."""
    *points, _ = shapes.trochoid(3, 1, 2.3, radius=height / 2 - 11, x=width / 2, y=height / 2).points(0.01)
    first = max(range(len(points)), key=lambda place: hypot(points[place][0] - width / 2, points[place][1] - height / 2))
    return Path.polygon(points[first:] + points[:first])
