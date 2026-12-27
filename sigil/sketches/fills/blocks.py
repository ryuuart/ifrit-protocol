"""What is cut on a printer's block, where the block goes next, and the least rectangle that comes round again of the two.

A motif is three blocks, one for each ink. Each is laid so that it darkens what is there, so where a leaf crosses a stem there is a green that
nobody mixed. Neither motif is the same turned over, or a turned one could not be told from one that is not.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import cache
from math import atan2, cos, hypot, pi, sin

import numpy as np

from sigil import Graphics, Path

SIDE = 120                                                      # of the square that comes round again, in units
PIN = 1.9                                                       # how large a mark the pins of a block leave, at the corners of that square
GREEN, INDIGO, CORAL = "#5d8a63", "#2c4468", "#e2977c"          # leaf, line and flower
CREAM, STRAW = "#f3ead6", "#e2cf9f"
Motif = Callable[[], dict[str, list[Path]]]


def leaf(root: Sequence[float], tip: Sequence[float], width: float, bend: float = 0.0) -> Path:
    """A leaf from its root to its tip, ``width`` across at its widest, its spine bowed to the left of its way by ``bend``."""
    (x0, y0), (x1, y1) = root, tip
    along, length = atan2(y1 - y0, x1 - x0), hypot(x1 - x0, y1 - y0)

    def at(share, out):
        return (x0 + share * length * cos(along) + out * sin(along), y0 + share * length * sin(along) - out * cos(along))
    path = Path()
    path.move_to(x0, y0)
    path.bezier_curve_to(*at(0.22, bend + 0.75 * width), *at(0.62, bend + 0.62 * width), x1, y1)
    path.bezier_curve_to(*at(0.70, bend - 0.30 * width), *at(0.30, bend - 0.66 * width), x0, y0)
    path.close()
    return path


def stem(points: Sequence[Sequence[float]], thick: float, thin: float) -> Path:
    """A stalk along a cubic curve, that tapers."""
    share = np.linspace(0, 1, 30)[:, None]
    a, b, c, d = np.array(points, float)
    line = a * (1 - share) ** 3 + 3 * b * share * (1 - share) ** 2 + 3 * c * share ** 2 * (1 - share) + d * share ** 3
    way = np.gradient(line, axis=0)
    out = np.stack([way[:, 1], -way[:, 0]], 1) / np.linalg.norm(way, axis=1)[:, None] * (thick + (thin - thick) * share) / 2
    return Path.polygon(np.concatenate([line + out, (line - out)[::-1]]))


def petal(x: float, y: float, heading: float, length: float, spread: float, teeth: int) -> Path:
    """A fan with a pinked edge, from its claw outward."""
    turns = np.linspace(-spread / 2, spread / 2, 2 * teeth + 1)
    reach = length * (0.90 + 0.10 * np.cos(turns / spread * pi) + np.where(np.arange(len(turns)) % 2, 0.075, -0.035))
    edge = np.stack([x + reach * np.cos(heading + turns), y + reach * np.sin(heading + turns)], 1)
    return Path.polygon(np.concatenate([[(x, y)], edge]))


@cache
def sprig() -> dict[str, list[Path]]:
    """A carnation with a bud and two leaves that are not a pair."""
    x, y = 73, 45
    heads = (-2.62, 30, 0.72), (-2.05, 35, 0.74), (-1.42, 37, 0.76), (-0.80, 34, 0.74), (-0.22, 28, 0.70)
    calyx = Path.from_svg("M 66 44 C 66 54 69 61 73 65 C 78 61 81 53 80 43 L 76.5 47 L 73 42 L 69.5 47 Z")
    return {
        CORAL: [petal(x, y + 4, heading, length, spread, 5) for heading, length, spread in heads]
               + [petal(24, 41, -1.95, 17, 0.95, 4)],
        GREEN: [calyx, stem([(38, 118), (46, 96), (70, 92), (73, 62)], 3.6, 2.6), stem([(48, 97), (36, 84), (28, 70), (25, 48)], 2.2, 1.6),
                leaf((47, 98), (127, 80), 14, 10), leaf((40, 112), (-7, 66), 10, -8), leaf((68, 82), (94, 108), 6, 5),
                Path.from_svg("M 19.5 40 C 19 49 22 53 25.5 54 C 29.5 52 31 46 29.5 38 L 24.5 43 Z")],
        INDIGO: [stem([(48, 98), (70, 80), (100, 76), (125, 80)], 1.3, 0.5), stem([(39, 111), (28, 88), (12, 74), (-5, 67)], 1.2, 0.5),
                 *(stem([(x, y + 2), (x + 0.4 * r * cos(a), y + 0.4 * r * sin(a)), (x + 0.6 * r * cos(a + 0.06), y + 0.6 * r * sin(a + 0.06)),
                         (x + 0.74 * r * cos(a), y + 0.74 * r * sin(a))], 1.5, 0.4)
                   for heading, r, _ in heads for a in (heading - 0.16, heading + 0.17)),
                 *(Path.circle(*at, 1.7) for at in ((99, 30), (106, 41), (97, 52), (44, 22), (36, 14), (50, 12)))],
    }


@cache
def pomegranate() -> dict[str, list[Path]]:
    """A fruit split down one side, its seeds showing, with the leaf that holds it."""
    seeds = [(62, 48), (57, 58), (66, 57), (60, 68), (69, 67), (64, 78), (73, 77), (69, 87)]
    return {
        CORAL: [Path.from_svg("M 60 98 C 30 97 22 70 32 52 C 40 38 54 36 60 34 L 55 20 L 63 27 L 69 16 L 73 27 L 82 21 L 76 35 "
                              "C 96 40 103 60 95 78 C 89 92 76 99 60 98 Z M 60 38 C 50 52 50 78 70 94 C 84 82 82 52 60 38 Z")],
        GREEN: [leaf((62, 118), (14, 28), 22, 16), leaf((66, 116), (112, 58), 13, -16), leaf((104, 40), (118, 6), 7, 4),
                stem([(56, 119), (60, 112), (62, 106), (62, 97)], 4, 3.4), stem([(66, 116), (100, 100), (114, 70), (104, 40)], 2.2, 1.4)],
        INDIGO: [*(Path.ellipse(x, y, 3.1, 4.1) for x, y in seeds), stem([(61, 117), (30, 98), (12, 62), (15, 31)], 1.6, 0.5),
                 *(stem([(40, 84 - 13 * n), (34, 80 - 13 * n), (28, 78 - 13 * n), (22, 78 - 14 * n)], 1.1, 0.3) for n in range(3)),
                 *(Path.circle(*at, 1.7) for at in ((96, 16), (88, 8), (100, 5)))],
    }


def impressed(pen: Graphics, motif: Motif, inks: Sequence[str] = (), pins: bool = False) -> None:
    """One impression of all three blocks. ``inks`` are others for the three, and ``pins`` the marks that the pins at the corners leave."""
    cut = motif()
    pen.no_stroke()
    for ink, printed in zip(inks or cut, cut.values()):
        with pen.layer(blend_mode="multiply"):
            pen.fill(ink)
            for part in printed:
                pen.path(part)
    if pins:
        pen.fill(INDIGO)
        for x in (0, SIDE):
            for y in (0, SIDE):
                pen.circle(x, y, PIN)


def block(motif: Motif = sprig, drop: str = "", turned: str = "", side: float = SIDE, inks: Sequence[str] = (), ground: str = "",
          pins: bool = False) -> Graphics:
    """The least rectangle that comes round again: one impression, two or four.

    ``drop`` is where the next goes, straight on, or by half a block down every other column (``"half"``) or along every other row
    (``"brick"``). ``turned`` is whether it is turned over, ``"across"`` or ``"across and down"``. What reaches over an edge of the rectangle is
    printed again over the one across from it, so nothing is cut. With ``pins`` each impression has its four marks: the printer sets the next
    block by laying its pins on those that are there.
    """
    columns = 2 if drop == "half" or turned else 1
    rows = 2 if drop == "brick" or "down" in turned else 1
    pen = Graphics(columns * side, rows * side)
    if ground:
        pen.no_stroke()
        pen.fill(ground)
        pen.rect(0, 0, columns * side, rows * side)
    for column in range(-2, columns + 2):
        for row in range(-2, rows + 2):
            with pen.state():
                pen.translate((column + 0.5 * (drop == "brick") * (row % 2)) * side, (row + 0.5 * (drop == "half") * (column % 2)) * side)
                pen.scale(side / SIDE)
                pen.translate(SIDE / 2, SIDE / 2)
                pen.scale(-1 if turned and column % 2 else 1, -1 if "down" in turned and row % 2 else 1)
                pen.translate(-SIDE / 2, -SIDE / 2)
                impressed(pen, motif, inks, pins)
    return pen
