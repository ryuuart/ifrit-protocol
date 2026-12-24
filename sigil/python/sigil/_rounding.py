"""The corners of any path rounded: each bent from as far before it along the outline as after it."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TypeAlias

from ._native import Path

__all__ = ["Point", "bend_corners", "toward"]

Point: TypeAlias = tuple[float, float]

#: One side of an outline as a cubic curve: its two ends and the handles between them.
Side: TypeAlias = tuple[Point, Point, Point, Point]


def bend_corners(path: Path, distance: float) -> Path:
    """The path with every corner bent, ``distance`` cut from both sides of each, or half a side at most."""
    if distance <= 0.0:
        return path
    made = Path()
    for subpath in path.subpaths():
        _round_corners(made, _sides(subpath), subpath.is_closed(), distance)
    return made


def _sides(subpath: Path) -> list[Side]:
    """The sides of one subpath, those of no length left out."""
    sides, here, begins = [], (0.0, 0.0), (0.0, 0.0)
    for command, values in subpath.segments():
        points = list(zip(values[::2], values[1::2]))
        if command == "M":
            here = begins = points[0]
            continue
        end = points[-1] if points else begins
        if command == "Q":
            handles = toward(here, points[0], 2.0, 3.0), toward(end, points[0], 2.0, 3.0)
        elif command == "C":
            handles = points[0], points[1]
        else:
            handles = toward(here, end, 1.0, 3.0), toward(here, end, 2.0, 3.0)
        if any(math.dist(here, point) > 0.0 for point in (*handles, end)):
            sides.append((here, *handles, end))
        here = end
    if len(sides) > 1 and subpath.is_closed():
        # What closing adds where the last side all but reached the start is no side.
        whole = sum(math.dist(side[0], side[3]) for side in sides)
        if max(math.dist(sides[-1][0], point) for point in sides[-1][1:]) <= whole * 1e-9:
            sides.pop()
    return sides


def _round_corners(made: Path, sides: Sequence[Side], closed: bool, distance: float) -> None:
    """Adds one subpath through ``sides`` to ``made``, bent where two of them meet at an angle."""
    if not sides:
        return
    count = len(sides)
    turns = [(closed or index > 0) and _turned(sides[index - 1], sides[index]) for index in range(count)]
    # The share of each side's parameter its corners leave it.
    kept = []
    for index, side in enumerate(sides):
        first, last = turns[index], turns[(index + 1) % count]
        lengths = _measured(side) if first or last else [0.0]
        reach = min(distance, lengths[-1] / 2)
        kept.append((_share(lengths, reach) if first else 0.0, _share(lengths, lengths[-1] - reach) if last else 1.0))
    cut = [_between(side, *shares) for side, shares in zip(sides, kept)]
    made.move_to(*cut[0][0])
    for index, (whole, side) in enumerate(zip(sides, cut)):
        if not _straight(whole):
            made.bezier_curve_to(*side[1], *side[2], *side[3])
        elif math.dist(side[0], side[3]) > 0.0:
            made.line_to(*side[3])
        after = (index + 1) % count
        if turns[after]:
            enters, corner, leaves = side[3], whole[3], cut[after][0]
            in_x, in_y = _heading(whole, kept[index][1])
            out_x, out_y = _heading(sides[after], kept[after][0])
            # Two thirds of the way to the corner, each way along its own side, makes the
            # quadratic curve about the corner where the sides are straight.
            near, far = math.dist(enters, corner) * 2 / 3, math.dist(leaves, corner) * 2 / 3
            made.bezier_curve_to(enters[0] + in_x * near, enters[1] + in_y * near,
                                 leaves[0] - out_x * far, leaves[1] - out_y * far, *leaves)
    if closed:
        made.close()


def _heading(side: Side, share: float) -> Point:
    """The way a side runs at a share of its parameter, as a step of length 1."""
    if 0.0 < share < 1.0:
        weights = (1.0 - share) ** 2, 2 * share * (1.0 - share), share * share
        steps = [(end[0] - start[0], end[1] - start[1]) for start, end in zip(side, side[1:])]
    else:
        # A handle that lies on the end says nothing, and the next one along does.
        here = side[int(share) * 3]
        weights = (1.0,)
        steps = [next(((end[0] - start[0], end[1] - start[1]) for start, end in (
            ((other, here) for other in side[2::-1]) if share else ((here, other) for other in side[1:]))
            if start != end), (1.0, 0.0))]
    across, down = (sum(weight * step[axis] for weight, step in zip(weights, steps)) for axis in (0, 1))
    length = math.hypot(across, down) or 1.0
    return across / length, down / length


def _turned(before: Side, after: Side) -> bool:
    """Whether the outline turns a corner between two sides, more than what rounding numbers off loses."""
    (in_x, in_y), (out_x, out_y) = _heading(before, 1.0), _heading(after, 0.0)
    return abs(math.atan2(in_x * out_y - in_y * out_x, in_x * out_x + in_y * out_y)) > 1e-3


def _straight(side: Side) -> bool:
    """Whether a side is a straight line, its handles on it."""
    (x, y), *handles, end = side
    across, down = end[0] - x, end[1] - y
    whole = across * across + down * down
    return all(abs((to_x - x) * down - (to_y - y) * across) <= 1e-9 * whole
               and -1e-9 * whole <= (to_x - x) * across + (to_y - y) * down <= (1.0 + 1e-9) * whole
               for to_x, to_y in handles)


def _between(side: Side, begins: float, ends: float) -> Side:
    """The part of a side from one share of its parameter to another."""
    def split(side: Side, share: float) -> tuple[Side, Side]:
        rows = [list(side)]
        while len(rows[-1]) > 1:
            rows.append([toward(start, end, share, 1.0) for start, end in zip(rows[-1], rows[-1][1:])])
        return tuple(row[0] for row in rows), tuple(row[-1] for row in reversed(rows))

    if ends < 1.0:
        side = split(side, ends)[0]
    if begins > 0.0:
        side = split(side, min(1.0, begins / ends) if ends > 0.0 else 0.0)[1]
    return side


def _measured(side: Side, steps: int = 32) -> list[float]:
    """How far along a side each of ``steps`` equal steps of its parameter is, from 0 to all of it."""
    if _straight(side):
        steps = 1
    lengths, last = [0.0], side[0]
    for index in range(1, steps + 1):
        share = index / steps
        rest = 1.0 - share
        weights = rest ** 3, 3 * rest * rest * share, 3 * rest * share * share, share ** 3
        here = tuple(sum(weight * point[axis] for weight, point in zip(weights, side)) for axis in (0, 1))
        lengths.append(lengths[-1] + math.dist(last, here))
        last = here
    return lengths


def _share(lengths: Sequence[float], length: float) -> float:
    """The share of a side's parameter at which it has run ``length``."""
    for index, (before, after) in enumerate(zip(lengths, lengths[1:])):
        if length <= after:
            return (index + ((length - before) / (after - before) if after > before else 0.0)) / (len(lengths) - 1)
    return 1.0


def toward(start: Point, end: Point, distance: float, length: float) -> Point:
    """The point ``distance`` of the ``length`` between two points on from ``start``, or ``start`` where it is none."""
    share = distance / length if length > 0.0 else 0.0
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share
