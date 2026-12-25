"""Corners: where a path turns, how sharply, and which stretches of it lie near a turn.

A path has a corner where it turns by more than an angle at a point, and
where one curve joins two straight lines, which is a corner rounded, as far
as that curve goes. A path that bends all the way, a circle, has none.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from . import _native
from ._angle import read as read_angle
from ._checked import number

__all__ = ["Corner", "around_corners", "corners"]

#: The least a path turns at a point for that to be a corner.
_THRESHOLD = "30deg"

#: The most a path can turn at a point, which is back the way it came.
_MOST = math.pi

# A turn so small, in radians, is what rounding leaves where one curve goes on into the next.
_STRAIGHT = 1e-6

# How short a line is, in units, that says nothing of where the path heads.
_NOTHING = 1e-6


class Corner(NamedTuple):
    """A place a path turns at. An angle is in radians, clockwise from the x axis where y runs down."""

    #: Where it is, the middle of the curve where it is rounded.
    point: tuple[float, float]
    #: How far along the path that is, as ``Path.point_at_length`` counts it.
    distance: float
    #: How much of the path it takes: the length of the curve it is rounded by, and 0 at a point.
    length: float
    #: How far the path turns there, to the right above 0 and to the left below.
    turn: float
    #: The angle the path heads at as it comes to the corner.
    before: float
    #: The angle it leaves at.
    after: float


def corners(path: _native.Path, *, threshold_angle: float | str = _THRESHOLD) -> list[Corner]:
    """The corners of a path in the order it comes to them, each with how far along it is and how far the path turns there.

    ``threshold_angle`` is how far it has to turn at a point for that to be
    one, up to half a turn: a number of radians or CSS's text for an angle,
    and with 0 however little it turns. A curve between two straight lines is
    a corner whichever is stated. The ends of an open
    path are none::

        [corner.distance for corner in paths.corners(shapes.star(5))]
        paths.corners(outline, threshold_angle="10deg")
    """
    least = _threshold(threshold_angle)
    return [corner for found, _, _, _ in _contours(path, least) for corner in found]


def around_corners(path: _native.Path, reach: float, *, threshold_angle: float | str = _THRESHOLD) -> list[tuple[float, float]]:
    """The stretches of a path within ``reach`` of a corner along it, in order and apart, each from one distance to another.

    They are what ``stroke_corners`` draws. Stretches that meet are one, and
    one round the start of a closed path is two, at either end of it.
    ``threshold_angle`` is as for :func:`corners`::

        near = paths.around_corners(outline, 12)
        share = sum(end - start for start, end in near) / outline.length()
    """
    reach = number("reach", reach, "a length of 0 or more", least=0.0)
    least = _threshold(threshold_angle)
    return [stretch for found, begun, length, closed in _contours(path, least)
            for stretch in _around(found, begun, length, closed, reach)]


def _threshold(angle: float | str) -> float:
    """How far a path turns at a corner at the least, in radians."""
    least = read_angle("threshold_angle", angle)
    if not 0 <= least <= _MOST:
        raise ValueError(f"'threshold_angle' is from 0 to half a turn, in radians or as text such as '30deg', not {angle!r}")
    return max(least, _STRAIGHT)


def _contours(path: _native.Path, least: float) -> list[tuple[list[Corner], float, float, bool]]:
    """The corners of each contour, how far along the path that begins, how long it is and whether it is closed."""
    contours, begun = [], 0.0
    for contour in path.subpaths():
        pieces, length = _pieces(contour)
        closed = contour.is_closed()
        contours.append((_found(contour, pieces, closed, begun, least), begun, length, closed))
        begun += length
    return contours


def _found(contour: _native.Path, pieces: list[tuple], closed: bool, begun: float, least: float) -> list[Corner]:
    found = []

    def add(start: float, end: float, before: float, after: float) -> None:
        middle = (start + end) / 2
        found.append(Corner(contour.point_at_length(middle)[:2], begun + middle, end - start,
                            math.remainder(after - before, math.tau), before, after))

    for index, (start, end, curved, enters, leaves) in enumerate(pieces):
        if not closed and index == 0:
            continue
        # The start of a closed contour is where its last piece ends.
        before, following = pieces[index - 1], pieces[(index + 1) % len(pieces)]
        if abs(math.remainder(enters - before[4], math.tau)) > least:
            add(start, start, before[4], enters)
        if curved and not before[2] and not following[2] and (closed or index + 1 < len(pieces)):
            add(start, end, enters, leaves)
    return found


def _around(found: list[Corner], begun: float, length: float, closed: bool, reach: float) -> list[tuple[float, float]]:
    """The stretches round the corners of one contour, as distances along the whole path."""
    near = []
    for corner in found:
        middle, far = corner.distance - begun, corner.length / 2 + reach
        start, end = middle - far, middle + far
        if end - start >= length:
            return [(begun, begun + length)]
        if closed and start < 0.0:
            near += [(0.0, end), (start + length, length)]
        elif closed and end > length:
            near += [(start, length), (0.0, end - length)]
        else:
            near.append((max(start, 0.0), min(end, length)))
    apart: list[tuple[float, float]] = []
    for start, end in sorted(near):
        if apart and start <= apart[-1][1]:
            apart[-1] = (apart[-1][0], max(apart[-1][1], end))
        elif end > start:
            apart.append((start, end))
    return [(begun + start, begun + end) for start, end in apart]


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
            pieces.append((along, along + length, len(points) > 2, _heading(points),
                           math.remainder(_heading(points[::-1]) + math.pi, math.tau)))
            along += length
    return pieces, along


def _heading(points: list[tuple[float, float]]) -> float:
    """The way from the first of some points toward the next that stands away from it."""
    x, y = points[0]
    for to_x, to_y in points[1:]:
        if math.hypot(to_x - x, to_y - y) > _NOTHING:
            return math.atan2(to_y - y, to_x - x)
    return 0.0
