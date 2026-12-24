"""Corners: the stretches of an outline round the places it turns.

An outline has a corner where it turns by more than :data:`TURN` at a
point, and where one curve joins two straight lines, which is a corner
rounded.
"""

from __future__ import annotations

import math

from sigil import _native

__all__ = ["TURN", "stretches"]

#: The least an outline turns at a point for that to be a corner, in radians.
TURN = math.radians(30.0)

# How short a line is, in units, that says nothing of where the outline heads.
_NOTHING = 1e-6


def stretches(contour: _native.Path, reach: float) -> list[tuple[float, float]]:
    """The parts of one contour within ``reach`` of a corner along it, in order and apart, as distances from its start.

    A stretch round the start of a closed contour is two, one at each end
    of it.
    """
    closed = contour.is_closed()
    pieces, length = _pieces(contour)
    around = []
    for index, (begun, ended, curved, enters, leaves) in enumerate(pieces):
        if not closed and index == 0:
            continue
        before = pieces[index - 1]
        following = pieces[(index + 1) % len(pieces)]
        # The start of the contour is where the last piece ends.
        if _turn(before[4], enters) > TURN:
            around.append((begun - reach, begun + reach))
        if curved and not before[2] and not following[2] and (closed or index + 1 < len(pieces)):
            around.append((begun - reach, ended + reach))
    drawn = []
    for begun, ended in around:
        if ended - begun >= length:
            return [(0.0, length)]
        if closed and begun < 0.0:
            drawn += [(0.0, ended), (begun + length, length)]
        elif closed and ended > length:
            drawn += [(begun, length), (0.0, ended - length)]
        else:
            drawn.append((max(begun, 0.0), min(ended, length)))
    apart: list[tuple[float, float]] = []
    for begun, ended in sorted(drawn):
        if apart and begun <= apart[-1][1]:
            apart[-1] = (apart[-1][0], max(apart[-1][1], ended))
        elif ended > begun:
            apart.append((begun, ended))
    return apart


def _pieces(contour: _native.Path) -> tuple[list[tuple], float]:
    """A contour's lines and curves, each where it begins and ends, whether it is a curve, and how it heads at each."""
    pieces: list[tuple] = []
    start = at = (0.0, 0.0)
    along = 0.0
    for letter, numbers in contour.segments():
        if letter == "M":
            start = at = numbers
            continue
        points = [at, *(zip(numbers[::2], numbers[1::2]) if numbers else (start,))]
        if len(points) == 2:
            length = math.dist(*points)
        else:
            curve = _native.Path()
            curve.move_to(*at)
            (curve.quadratic_curve_to if letter == "Q" else curve.bezier_curve_to)(*numbers)
            length = curve.length()
        at = points[-1]
        if length > _NOTHING:
            pieces.append((along, along + length, len(points) > 2, _heading(points), _heading(points[::-1]) + math.pi))
            along += length
    return pieces, along


def _heading(points: list[tuple[float, float]]) -> float:
    """The way from the first of some points toward the next that stands away from it."""
    x, y = points[0]
    for to_x, to_y in points[1:]:
        if math.hypot(to_x - x, to_y - y) > _NOTHING:
            return math.atan2(to_y - y, to_x - x)
    return 0.0


def _turn(before: float, after: float) -> float:
    return abs(math.remainder(after - before, math.tau))
