"""One drawing for the whole skin of the stone: each part of a surface has its place on it by which way that part faces.

Seen from the front alone, a wall that runs away from the viewer is a line, and one dot of a drawing would be drawn out over all of
it. So what faces the front has the front of the drawing, each side has a strip beside or under that, the back has a corner, and
what broke has a strip of clean stone. A point where two of them meet stands on the surface twice, once for each.
"""

from typing import NamedTuple

import numpy as np

from mesh_codecs.relief import ACROSS, FINE, FOOT, LEFT, UP
from mesh_codecs.skin import Skin

WIDE, HIGH = ACROSS * FINE, UP * FINE   # the front of the carving, in metres
DEEP, GAP = 0.118, 0.004                # how much of a wall a strip has room for, and the room between two
BEHIND = 0.012                          # where a strip begins, behind the slab
SHEET = WIDE + 3 * (DEEP + GAP), HIGH + 3 * (DEEP + GAP)            # the whole drawing, which has as many metres to a side
FRONT = 0.40                            # how much of the front a part must face to be drawn from there


class Chart(NamedTuple):
    """A field of the drawing: where its corner is from the lower left, and how large it is."""

    corner: tuple[float, float]
    size: tuple[float, float]


BESIDE, UNDER = [WIDE + GAP + place * (DEEP + GAP) for place in range(3)], [HIGH + GAP + place * (DEEP + GAP) for place in range(3)]
CHARTS = {
    "front": Chart((0, 0), (WIDE, HIGH)), "left": Chart((BESIDE[0], 0), (DEEP, HIGH)), "right": Chart((BESIDE[1], 0), (DEEP, HIGH)), "broken": Chart((BESIDE[2], 0), (DEEP, HIGH)),
    "up": Chart((0, UNDER[0]), (WIDE, DEEP)), "down": Chart((0, UNDER[1]), (WIDE, DEEP)), "back": Chart((BESIDE[0], UNDER[0]), (2 * DEEP, 2 * DEEP)),
}


def _laid(name: str, points):
    """Where in its own field each point lies, from 0 to 1 each way."""
    across, up, forward = (points[:, 0] - LEFT) / WIDE, (points[:, 1] - FOOT) / HIGH, (points[:, 2] + BEHIND) / DEEP
    return {"front": (across, up), "back": (across, up), "left": (forward, up), "right": (forward, up), "up": (across, forward), "down": (across, forward),
            "broken": (forward, (across + up) / 2)}[name]


def charted(made: Skin, broken=None) -> tuple[Skin, np.ndarray]:
    """A surface whose points each have one place on the drawing, and those places from its top left. ``broken`` says which points are of the break."""
    facing = made.normals[made.triangles].mean(1)
    side = np.where(np.abs(facing[:, 0]) > np.abs(facing[:, 1]), np.where(facing[:, 0] < 0, 1, 2), np.where(facing[:, 1] > 0, 4, 5))
    chart = np.where(facing[:, 2] > FRONT, 0, np.where(-facing[:, 2] > np.abs(facing[:, :2]).max(1), 6, side))
    if broken is not None:
        chart[broken[made.triangles].all(1)] = 3
    corners, places = np.unique(made.triangles * len(CHARTS) + chart[:, None], return_inverse=True)
    points, held = corners // len(CHARTS), corners % len(CHARTS)
    made = Skin(made.points[points], places.reshape(-1, 3), made.normals[points])
    on_sheet = np.zeros((len(points), 2))
    for number, (name, field) in enumerate(CHARTS.items()):
        here = held == number
        on_sheet[here] = np.column_stack(_laid(name, made.points[here])) * field.size + field.corner
    return made, on_sheet / SHEET * (1, -1) + (0, 1)
