"""Where a run of things goes: along a path, round a ring, in the cells of a rectangle.

Every function here answers places and draws nothing. A :class:`Placement`
is a point and the angle a thing faces there, and its ``transform`` puts a
drawing made round the origin at that point, turned to that angle; a
:class:`Rectangle` is a corner and a size. ``along`` and ``ring`` deal a run of
placements, ``on_path`` and ``on_ring`` answer one, ``nearest`` the one
nearest a point, ``cells`` divides a rectangle, and ``contain`` moves and
scales points to fit one.

A run occupies both ends of what it is dealt over, so the first thing
stands at the start and the last at the end. Where the end is the start
again, all the way round a ring or a closed path, the last one stops a step
short of the first.

How a thing is set on a path is said in the words of CSS's motion path. An
``offset_distance`` is a length from the path's start or text such as
``"50%"``, a share of the path. ``offset_rotate`` is how the thing turns:
``"auto"`` faces it the way the path runs, ``"reverse"`` the opposite way,
an angle holds it at that angle wherever it stands, and ``"auto 45deg"``
turns it that much further than ``auto`` does. An angle is a number of
radians, clockwise from the x axis, or CSS's text for one.

Nothing is kept from one call to the next: the same arguments answer the
same places.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Literal, NamedTuple

from ._angle import read as read_angle
from ._checked import MOST, numbers
from ._checked import count as read_count
from ._native import Path
from ._numpy import numpy
from ._position import distance as read_distance
from ._travel import measured, stands, turn
from .geometry import Transform

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

__all__ = ["Placement", "Rectangle", "along", "cells", "contain", "nearest", "on_path", "on_ring", "ring"]

#: How a thing turns where it stands: ``offset_rotate``'s values.
OffsetRotate = Literal["auto", "reverse"] | str | float

# The share of a path or a turn below which two places on it are the same.
_SAME = 1e-6


class Placement(NamedTuple):
    """Where a thing stands, ``x`` and ``y``, and the ``angle`` it faces, in radians."""

    x: float
    y: float
    angle: float = 0.0

    @property
    def transform(self) -> Transform:
        """Puts a drawing's origin at this point, its x axis turned to face along ``angle``."""
        sine, cosine = math.sin(self.angle), math.cos(self.angle)
        return Transform((cosine, sine, -sine, cosine, self.x, self.y))


class Rectangle(NamedTuple):
    """A top left corner and a size, in the order ``rect`` takes them."""

    x: float
    y: float
    width: float
    height: float

    @property
    def center(self) -> Placement:
        """The middle of the rectangle, facing along the x axis."""
        return Placement(self.x + self.width / 2, self.y + self.height / 2)

    def union(self, other: "Rectangle") -> "Rectangle":
        """The rectangle that covers this one, ``other`` and all that lies between them, gaps included."""
        left, top = min(self.x, other.x), min(self.y, other.y)
        return Rectangle(left, top, max(self.x + self.width, other.x + other.width) - left,
                         max(self.y + self.height, other.y + other.height) - top)


def on_path(path: Path, offset_distance: float | str = 0.0, *,
            offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place ``offset_distance`` along a path: held at the ends of an open one, going round a closed one."""
    length, closed = measured(path)
    distance = _units("offset_distance", offset_distance, length)
    return _on_path(path, distance % length if closed else distance, *turn(offset_rotate))


def along(path: Path, count: int | None = None, *, spacing: float | str | None = None,
          start: float | str = 0.0, end: float | str = "100%",
          offset_rotate: OffsetRotate = "auto") -> list[Placement]:
    """Places dealt evenly along a path: ``count`` of them, or one every ``spacing``.

    ``start`` and ``end`` are the part of the path they are dealt over,
    each written as an ``offset_distance`` and read as :func:`on_path`
    reads one, so ``start="25%", end="125%"`` goes once round a closed
    path from a quarter of the way along it. An ``end`` before the
    ``start`` deals them backwards and leaves which way they face alone. A
    path is closed when it ends where it begins, and one of several
    subpaths is measured from each to the next.
    """
    if (count is None) == (spacing is None):
        raise TypeError("along() takes a count or a spacing, one of the two")
    if count == 0:
        return []
    length, closed = measured(path)
    first = _units("start", start, length)
    extent = _units("end", end, length) - first
    round_again = closed and _whole_turns(extent, length)
    if spacing is None:
        distances = _dealt(first, extent, count, round_again)
    else:
        step = _units("spacing", spacing, length)
        if not step > 0.0:
            raise ValueError(f"a spacing is more than zero, not {spacing!r}")
        steps = abs(extent) / step
        if steps > MOST:
            raise ValueError(f"a spacing of {spacing!r} is {steps:.0f} places over {abs(extent):g} units, "
                             f"and no more than {MOST} are dealt at once")
        # The end is reached where a whole number of steps comes to it,
        # give or take what adding them up loses.
        reached = math.floor(steps + _SAME)
        lands_on_start = round_again and abs(steps - reached) <= _SAME
        step = math.copysign(step, extent)
        distances = [first + step * index for index in range(reached + (not lands_on_start))]
    follows, turned = turn(offset_rotate)
    return [_on_path(path, distance % length if closed else distance, follows, turned) for distance in distances]


def nearest(path: Path, x: float, y: float, *, offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place on a path nearest the point ``(x, y)``, whichever turn, corner or subpath of it that is on."""
    numbers(x=x, y=y)
    length, _ = measured(path)
    follows, turned = turn(offset_rotate)
    if length == 0.0:
        return _on_path(path, 0.0, follows, turned)

    def away(distance: float) -> float:
        across, down, _ = path.sample(distance)
        return math.hypot(across - x, down - y)

    # A path goes no nearer between two places than its distance at them
    # less the way between, so the parts that cannot hold the nearest are
    # let go and the rest halved, until a part is short beside the path.
    left, top, right, bottom = path.bounds()
    pieces = 128 * max(1, len(path.subpaths()))
    step, short = length / pieces, math.hypot(right - left, bottom - top) / 512
    ends = [away(step * index) for index in range(pieces + 1)]
    parts = [(step * index, near, far) for index, (near, far) in enumerate(zip(ends, ends[1:]))]
    while True:
        best = min(min(near, far) for _, near, far in parts)
        parts = [part for part in parts if min(part[1:]) - step < best]
        if step <= short:
            break
        step /= 2
        halves = []
        for start, near, far in parts:
            middle = away(start + step)
            halves += (start, near, middle), (start + step, middle, far)
        parts = halves
    # Where a whole stretch is as near as any, as an arc is to its centre, a few parts of it say so.
    found = min((start if near <= far else start + step for start, near, far in parts), key=away)
    for start, *_ in sorted(parts, key=lambda part: part[1] + part[2])[:16]:
        low, high = start, start + step
        for _ in range(24):
            third = (high - low) / 3
            if away(low + third) <= away(high - third):
                high -= third
            else:
                low += third
        found = min(found, (low + high) / 2, key=away)
    # An end of the path is answered as itself, not as a place just short of it.
    return _on_path(path, min(found, length), follows, turned)


def on_ring(x: float, y: float, radius: float | tuple[float, float], angle: float | str, *,
            offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place at ``angle`` on the ring round ``(x, y)``, the angle and the radius as :func:`ring` takes them."""
    numbers(x=x, y=y)
    return _on_ring(x, y, *_radii(radius), read_angle("angle", angle), *turn(offset_rotate))


def ring(x: float, y: float, radius: float | tuple[float, float], count: int, *,
         start: float | str = -math.pi / 2, stop: float | str | None = None,
         offset_rotate: OffsetRotate = "auto") -> list[Placement]:
    """``count`` places at equal angles round ``(x, y)``, clockwise from twelve o'clock.

    ``radius`` is one length, or ``(across, down)`` for an ellipse.
    ``start`` is the angle the first stands at, zero being three o'clock.
    They go once round until a ``stop`` is given: between two angles there
    is a place at both, and a ``stop`` before the ``start`` runs
    anticlockwise.
    Under ``auto`` a place faces clockwise along the ring whichever way
    they are dealt, so a drawing stands upright at the top with its feet
    to the centre. On an ellipse equal angles are not equal distances:
    ``along(Path.ellipse(...), count)`` deals by distance.
    """
    numbers(x=x, y=y)
    across, down = _radii(radius)
    first = read_angle("start", start)
    extent = math.tau if stop is None else read_angle("stop", stop) - first
    follows, turned = turn(offset_rotate)
    return [_on_ring(x, y, across, down, angle, follows, turned)
            for angle in _dealt(first, extent, count, _whole_turns(extent, math.tau))]


def cells(x: float, y: float, width: float, height: float, *, columns: int = 1, rows: int = 1,
          gap: float = 0.0, column_gap: float | None = None, row_gap: float | None = None) -> list[Rectangle]:
    """The equal cells of a rectangle, row by row from its top left.

    ``gap`` lies between neighbours and never round the outside;
    ``column_gap`` and ``row_gap`` state the one between columns and the
    one between rows apart from it.
    """
    columns, rows = read_count("columns", columns, least=1), read_count("rows", rows, least=1)
    read_count("columns times rows", columns * rows)
    column_gap = gap if column_gap is None else column_gap
    row_gap = gap if row_gap is None else row_gap
    numbers(x=x, y=y, width=width, height=height, gap=gap, column_gap=column_gap, row_gap=row_gap)
    across = (width - column_gap * (columns - 1)) / columns
    down = (height - row_gap * (rows - 1)) / rows
    if across < 0.0 or down < 0.0:
        raise ValueError(f"the gaps between {columns} columns and {rows} rows are more than "
                         f"the {width} by {height} they divide")
    return [Rectangle(x + (across + column_gap) * column, y + (down + row_gap) * row, across, down)
            for row in range(rows) for column in range(columns)]


def contain(points: "ArrayLike", x: float, y: float, width: float, height: float, *, padding: float = 0.0,
            of: "ArrayLike | None" = None) -> "NDArray":
    """``points`` moved and scaled alike both ways, centred in a rectangle as large as fits it.

    A row is ``(x, y)``, or several points one after another, such as the
    ``(x0, y0, x1, y1)`` of a line, and what is answered has the shape that
    was given. ``padding`` is the room left inside the rectangle all
    round. ``of`` is the points whose bounds are fitted, ``points`` itself
    until given, so a part of a drawing lands where it lies in the whole.
    """
    numbers(x=x, y=y, width=width, height=height, padding=padding)
    if min(width, height) < 2 * padding or padding < 0.0:
        raise ValueError(f"a padding of {padding!r} does not fit inside {width!r} by {height!r}")
    points = _pairs("points", points)
    whole = points.reshape(-1, 2) if of is None else _pairs("of", of).reshape(-1, 2)
    if not len(points):
        return points.copy()
    if not len(whole):
        raise ValueError("'of' takes one point or more")
    low, high = whole.min(axis=0), whole.max(axis=0)
    room, extent = numpy.array((width - 2 * padding, height - 2 * padding)), high - low
    scale = (room[extent > 0.0] / extent[extent > 0.0]).min() if extent.any() else 1.0
    placed = (points.reshape(-1, 2) - (low + high) / 2) * scale + (x + width / 2, y + height / 2)
    return placed.reshape(points.shape)


def _pairs(name: str, given: "ArrayLike") -> "NDArray":
    """An array whose rows are points, ``x`` and ``y`` in turn."""
    points = numpy.asarray(given, float)
    if points.size == 0:
        return points
    if points.ndim < 1 or points.shape[-1] % 2 or not numpy.isfinite(points).all():
        raise ValueError(f"'{name}' takes rows of finite numbers, x and y in turn, "
                         f"not an array of the shape {points.shape}")
    return points


def _units(name: str, value: float | str, length: float) -> float:
    """A distance along a path of ``length``, in units."""
    amount, share = read_distance(name, value, relative=False)
    return amount * length if share else amount


def _radii(radius: float | tuple[float, float]) -> tuple[float, float]:
    across, down = radius if isinstance(radius, (tuple, list)) else (radius, radius)
    numbers(radius=across)
    numbers(radius=down)
    return across, down


def _whole_turns(extent: float, turn: float) -> bool:
    """Whether going ``extent`` comes back to where it began on a line ``turn`` round."""
    turns = abs(extent) / turn
    return round(turns) >= 1 and abs(turns - round(turns)) <= _SAME


def _dealt(start: float, extent: float, count: int, round_again: bool) -> list[float]:
    """``count`` values from ``start`` over ``extent``, the last short of its end where that is the start."""
    count = read_count("count", count)
    step = extent / max(1, count if round_again else count - 1)
    return [start + step * index for index in range(count)]


def _on_path(path: Path, distance: float, follows: bool, turned: float) -> Placement:
    return Placement(*stands(path, distance, follows, turned))


def _on_ring(x: float, y: float, across: float, down: float, angle: float, follows: bool, turned: float) -> Placement:
    sine, cosine = math.sin(angle), math.cos(angle)
    if follows:
        # A ring of no size still has a way round it: a circle's.
        wide, tall = (across, down) if across or down else (1.0, 1.0)
        turned += math.atan2(tall * cosine, -wide * sine)
    return Placement(x + across * cosine, y + down * sine, turned)
