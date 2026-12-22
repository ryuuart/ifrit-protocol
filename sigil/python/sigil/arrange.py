"""Where a run of things goes: along a path, round a ring, in the cells of a rectangle.

Every function here answers places and draws nothing. A :class:`Placement`
is a point and the angle a thing faces there, and its ``transform`` puts a
drawing made round the origin at that point, turned to that angle; a
:class:`Cell` is a rectangle. ``along`` and ``ring`` deal a run of
placements, ``on_path`` and ``on_ring`` answer one, ``nearest`` the one
nearest a point, and ``cells`` divides a rectangle.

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
import operator
from typing import Literal, NamedTuple

from ._native import Path
from .elements.transform import angle as read_angle
from .elements.transform import distance as read_distance
from .geometry import Transform

__all__ = ["Cell", "Placement", "along", "cells", "nearest", "on_path", "on_ring", "ring"]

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


class Cell(NamedTuple):
    """A rectangle of a grid: its top left corner and its size, in the order ``rect`` takes them."""

    x: float
    y: float
    width: float
    height: float

    @property
    def center(self) -> Placement:
        """The middle of the cell, facing along the x axis."""
        return Placement(self.x + self.width / 2, self.y + self.height / 2)

    def union(self, other: "Cell") -> "Cell":
        """The cell that covers this one, ``other`` and all that lies between them, gaps included."""
        left, top = min(self.x, other.x), min(self.y, other.y)
        return Cell(left, top, max(self.x + self.width, other.x + other.width) - left,
                    max(self.y + self.height, other.y + other.height) - top)


def on_path(path: Path, offset_distance: float | str = 0.0, *,
            offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place ``offset_distance`` along a path: held at the ends of an open one, going round a closed one."""
    length, closed = _measured(path)
    distance = _units("offset_distance", offset_distance, length)
    return _on_path(path, distance % length if closed else distance, *_turn(offset_rotate))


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
    length, closed = _measured(path)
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
        # The end is reached where a whole number of steps comes to it,
        # give or take what adding them up loses.
        reached = math.floor(steps + _SAME)
        lands_on_start = round_again and abs(steps - reached) <= _SAME
        step = math.copysign(step, extent)
        distances = [first + step * index for index in range(reached + (not lands_on_start))]
    follows, turn = _turn(offset_rotate)
    return [_on_path(path, distance % length if closed else distance, follows, turn) for distance in distances]


def nearest(path: Path, x: float, y: float, *, offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place on a path nearest the point ``(x, y)``.

    The path is looked at in 128 places and then closely on both sides of
    the nearest, so where it bends back within a hundredth of its length
    the place answered may be on the wrong side of that bend.
    """
    length, _ = _measured(path)

    def away(distance: float) -> float:
        across, down, _ = _sampled(path, distance)
        return math.hypot(across - x, down - y)

    step = length / 127
    found = min((step * index for index in range(128)), key=away)
    low, high = max(0.0, found - step), min(length, found + step)
    for _ in range(24):
        third = (high - low) / 3
        if away(low + third) <= away(high - third):
            high -= third
        else:
            low += third
    # An end of the path is answered as itself, not as a place just short of it.
    return _on_path(path, min(found, (low + high) / 2, key=away), *_turn(offset_rotate))


def on_ring(x: float, y: float, radius: float | tuple[float, float], angle: float | str, *,
            offset_rotate: OffsetRotate = "auto") -> Placement:
    """The place at ``angle`` on the ring round ``(x, y)``, the angle and the radius as :func:`ring` takes them."""
    return _on_ring(x, y, *_radii(radius), read_angle("angle", angle), *_turn(offset_rotate))


def ring(x: float, y: float, radius: float | tuple[float, float], count: int, *,
         start: float | str = -math.pi / 2, sweep: float | str = math.tau,
         offset_rotate: OffsetRotate = "auto") -> list[Placement]:
    """``count`` places at equal angles round ``(x, y)``, clockwise from twelve o'clock.

    ``radius`` is one length, or ``(across, down)`` for an ellipse.
    ``start`` is the angle the first stands at, zero being three o'clock,
    and ``sweep`` how far round they are dealt: less than a turn is an arc
    with a place at both its ends, and a negative one runs anticlockwise.
    Under ``auto`` a place faces clockwise along the ring whichever way
    they are dealt, so a drawing stands upright at the top with its feet
    to the centre. On an ellipse equal angles are not equal distances:
    ``along(Path.ellipse(...), count)`` deals by distance.
    """
    across, down = _radii(radius)
    first, extent = read_angle("start", start), read_angle("sweep", sweep)
    follows, turn = _turn(offset_rotate)
    return [_on_ring(x, y, across, down, angle, follows, turn)
            for angle in _dealt(first, extent, count, _whole_turns(extent, math.tau))]


def cells(x: float, y: float, width: float, height: float, *, columns: int = 1, rows: int = 1,
          gap: float = 0.0, column_gap: float | None = None, row_gap: float | None = None) -> list[Cell]:
    """The equal cells of a rectangle, row by row from its top left.

    ``gap`` lies between neighbours and never round the outside;
    ``column_gap`` and ``row_gap`` state the one between columns and the
    one between rows apart from it.
    """
    columns, rows = operator.index(columns), operator.index(rows)
    if columns < 1 or rows < 1:
        raise ValueError(f"a rectangle is divided into at least one column and one row, not {columns} by {rows}")
    column_gap = gap if column_gap is None else column_gap
    row_gap = gap if row_gap is None else row_gap
    across = (width - column_gap * (columns - 1)) / columns
    down = (height - row_gap * (rows - 1)) / rows
    if across < 0.0 or down < 0.0:
        raise ValueError(f"the gaps between {columns} columns and {rows} rows are more than "
                         f"the {width} by {height} they divide")
    return [Cell(x + (across + column_gap) * column, y + (down + row_gap) * row, across, down)
            for row in range(rows) for column in range(columns)]


def _measured(path: Path) -> tuple[float, bool]:
    """A path's length, and whether it ends where it begins."""
    length = path.length()
    begins, ends = _sampled(path, 0.0), _sampled(path, length)
    return length, 0.0 < length and math.dist(begins[:2], ends[:2]) <= length * _SAME


def _sampled(path: Path, distance: float) -> tuple[float, float, float]:
    """The point ``distance`` along a path and its heading there, a path of no length having its one point."""
    sampled = path.sample(distance)
    if not math.isnan(sampled[0]):
        return sampled
    # workaround: a path that starts with a line of no length answers no
    # number at its start, and the right one just past it.
    sampled = path.sample(distance + 1e-9)
    return (*path.bounds()[:2], 0.0) if math.isnan(sampled[0]) else sampled


def _units(name: str, value: float | str, length: float) -> float:
    """A distance along a path of ``length``, in units."""
    amount, share = read_distance(name, value, relative=False)
    return amount * length if share else amount


def _turn(offset_rotate: OffsetRotate) -> tuple[bool, float]:
    """Whether a thing turns with the path, and the angle it is turned by beside that."""
    if not isinstance(offset_rotate, str):
        return False, read_angle("offset_rotate", offset_rotate)
    words = offset_rotate.split()
    follows = [word for word in words if word in ("auto", "reverse")]
    angles = [word for word in words if word not in ("auto", "reverse")]
    if not words or len(follows) > 1 or len(angles) > 1:
        raise ValueError(f"'{offset_rotate}' is not an offset_rotate: write auto, reverse, an angle, "
                         "or one of the two words and an angle, such as 'auto 45deg'")
    turn = read_angle("offset_rotate", angles[0]) if angles else 0.0
    return bool(follows), turn + (math.pi if follows == ["reverse"] else 0.0)


def _radii(radius: float | tuple[float, float]) -> tuple[float, float]:
    across, down = radius if isinstance(radius, (tuple, list)) else (radius, radius)
    return across, down


def _whole_turns(extent: float, turn: float) -> bool:
    """Whether going ``extent`` comes back to where it began on a line ``turn`` round."""
    turns = abs(extent) / turn
    return round(turns) >= 1 and abs(turns - round(turns)) <= _SAME


def _dealt(start: float, extent: float, count: int, round_again: bool) -> list[float]:
    """``count`` values from ``start`` over ``extent``, the last short of its end where that is the start."""
    count = operator.index(count)
    if count < 0:
        raise ValueError(f"a count is zero or more, not {count}")
    step = extent / max(1, count if round_again else count - 1)
    return [start + step * index for index in range(count)]


def _on_path(path: Path, distance: float, follows: bool, turn: float) -> Placement:
    x, y, heading = _sampled(path, distance)
    return Placement(x, y, heading + turn if follows else turn)


def _on_ring(x: float, y: float, across: float, down: float, angle: float, follows: bool, turn: float) -> Placement:
    sine, cosine = math.sin(angle), math.cos(angle)
    if follows:
        # A ring of no size still has a way round it: a circle's.
        wide, tall = (across, down) if across or down else (1.0, 1.0)
        turn += math.atan2(tall * cosine, -wide * sine)
    return Placement(x + across * cosine, y + down * sine, turn)
