"""How large the printed things are, and the lines they are folded along. A unit of the scene is 100 mm."""

from collections.abc import Callable
from math import cos, pi, radians, sin

import numpy as np

UNIT = 400                              # units of a printed sheet to one of the scene
BOARD, HIGH, THICK, STIFF = 1.42, 2.16, 0.34, 0.03     # a board across, down, the book through, and a board through
JOINT, TURN = 0.09, 0.15                # the hinge between a board and the spine, and what is turned in over every edge
PAGE = 1.38, 2.10
FLAP = 0.62


def along(points) -> tuple[Callable[[float], tuple[float, float]], np.ndarray]:
    """A line through places, by the share of its length, and how far along it each place is."""
    points = np.asarray(points, dtype=float)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])

    def at(share: float) -> tuple[float, float]:
        reached = min(max(share, 0), 1) * far[-1]
        return float(np.interp(reached, far, points[:, 0])), float(np.interp(reached, far, points[:, 1]))

    return at, far


def _case_line() -> tuple[list[tuple[float, float]], dict[str, int]]:
    """The cloth seen from above the book: from the turn-in of the back board, round the spine, to that of the front."""
    half, round_by = THICK / 2, 0.010
    back: list[tuple[float, float]] = [(BOARD - TURN + 0.029, -half + STIFF), (BOARD - round_by, -half + STIFF)]
    back += [(BOARD - round_by + round_by * sin(turn), -half + STIFF / 2 + (STIFF / 2) * cos(turn)) for turn in np.linspace(0.3, pi - 0.3, 7)]
    marks = {"back": len(back)}
    back += [(BOARD - round_by, -half), (0.0, -half)]
    back += [(-JOINT * step / 14, -half + 0.034 * sin(pi * step / 14) ** 2) for step in range(1, 15)]
    marks["spine"] = len(back) - 1
    arc = [(-JOINT - 0.075 * sin(pi * step / 40) ** 0.8, -half * cos(pi * step / 40)) for step in range(1, 40)]
    line = back + arc
    marks["over"] = len(line)
    line += [(-JOINT + JOINT * step / 14, half - 0.034 * sin(pi * step / 14) ** 2) for step in range(15)]
    marks["front"] = len(line) - 1
    line += [(x, -z) for x, z in reversed(back[: marks["back"] + 1])]
    return line, marks


_line, _marks = _case_line()
case_at, _far = along(_line)
SPINE = float(_far[_marks["over"]] - _far[_marks["spine"]])
#: Where the parts of the case begin along its cloth, laid flat. A board begins at its edge, half way round which the cloth is.
CASE = {"back": float(_far[_marks["back"]]) - 0.010, "spine": float(_far[_marks["spine"]]), "front": float(_far[_marks["front"]]), "long": float(_far[-1]), "high": HIGH + 2 * TURN}
BACK_ARC = _line[_marks["spine"]:_marks["over"] + 1]

def cased(u: float, v: float) -> tuple[float, float, float]:
    """Where a place of the flat case comes to lie: round the book by how far along it is, and over the edge of the boards by how high."""
    x, z = case_at(u)
    down = v * CASE["high"] - TURN
    past = max(-down, down - HIGH, 0)
    # The corners are cut away, so what is turned in at the side does not go over the top as well.
    if past and CASE["back"] < u * CASE["long"] < CASE["long"] - CASE["back"]:
        (ax, az), (bx, bz) = case_at(u - 0.002), case_at(u + 0.002)
        long = max(np.hypot(bx - ax, bz - az), 1e-9)
        inward = min(past, STIFF)
        x, z = x + inward * (bz - az) / long, z - inward * (bx - ax) / long
        down = max(past - STIFF, 0) if down < 0 else HIGH - max(past - STIFF, 0)
    else:
        down = min(max(down, 0), HIGH)
    return x, HIGH - down, z


#: The panels of the wrapper from its left, and how each stands when it is set up as a screen.
PANELS = (FLAP, BOARD, SPINE, BOARD, FLAP)
WRAPPER = {"back": FLAP, "spine": FLAP + BOARD, "front": FLAP + BOARD + SPINE, "flap": FLAP + 2 * BOARD + SPINE, "long": 2 * (FLAP + BOARD) + SPINE}


def _screen() -> list[tuple[float, float]]:
    x = z = 0.0
    line = [(x, z)]
    for long, turn in zip(PANELS, (-40, 22, -52, 7, -58)):
        x, z = x + long * cos(radians(turn)), z - long * sin(radians(turn))
        line.append((x, z))
    # A fold in paper has a small round to it.
    share = np.concatenate([[0], np.cumsum(PANELS)])
    fine, soft = np.linspace(0, share[-1], 900), np.ones(15) / 15
    across = [np.convolve(np.pad(np.interp(fine, share, [place[way] for place in line]), 7, mode="reflect", reflect_type="odd"), soft, "valid") for way in (0, 1)]
    return list(zip(*across))


screen_at, _ = along(_screen())
