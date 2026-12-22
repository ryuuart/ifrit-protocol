"""Columns: one text set in several, and any text set into what is left of its room.

``column_count`` and ``column_width`` say how many columns a text has and
how wide each is, as CSS works them out: a count alone shares the width
out, a width alone gives as many columns at least that wide as fit, and
with both the count is the most there are. Between them is the
``column_gap``, the size of the type unless it is stated.

A text with no height of its own is as tall as its columns are when they
are of one height, as near as its lines divide. In a room of a stated
height ``column_fill`` says whether they are still made even, which is
``"balance"``, or each is filled before the next is begun, ``"auto"``;
text that does not fit in the columns there are goes on in more beside
them, past the edge of the box, unless the text is one that ends in an
ellipsis or at a number of lines.

A room may have areas taken out of it, which text runs round.
"""

from __future__ import annotations

import math
from typing import NamedTuple

from .. import _native
from ..text import Flow
from . import edging, ink
from .standoff import Standoff

__all__ = ["Area", "Columns", "frames", "even", "of", "rules", "set_in"]

# Added to a length of a column that lines whose own lengths add up to it are to reach.
_SLACK = 0.01

# The most columns text goes on in beside the ones it is given.
_BESIDE = 256


class Area(NamedTuple):
    """A standoff, and where the corner it is written from stands in the room of a text."""

    standoff: Standoff
    x: float
    y: float

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        left, top, right, bottom = self.standoff.bounds
        return (left + self.x, top + self.y, right + self.x, bottom + self.y)


class Columns(NamedTuple):
    """How many columns a room holds, how wide each is, and how far apart."""

    count: int
    width: float
    gap: float


def of(placed, width: float) -> Columns | None:
    """The columns a text's room ``width`` wide is set in, or ``None`` for a text that asks for none."""
    settings = placed.settings
    count, wide = getattr(settings, "column_count", None), getattr(settings, "column_width", None)
    if count is None and wide is None:
        return None
    stated = settings.column_gap or (settings.gap or "normal").split()[-1]
    gap = (float(stated[:-2]) if stated.endswith("px") else float(stated[:-1]) / 100.0 * width if stated.endswith("%")
           else placed.inherited["size"])
    if wide is not None:
        fit = max(1, math.floor((width + gap) / (wide + gap)))
        count = fit if count is None else min(count, fit)
    return Columns(count, max(0.0, (width + gap) / count - gap), gap)


def _column(width: float, height: float | None, areas: tuple, x: float) -> Flow:
    """A column ``width`` wide whose left edge is ``x`` across the room, with the areas that reach it cut out."""
    flow = Flow(width, None if height is None else height + _SLACK)
    for area in areas:
        left, top, right, bottom = area.bounds
        if right <= x or left >= x + width or bottom <= 0.0 or height is not None and top >= height:
            continue
        path = area.standoff.path
        if path is None:
            left, right = max(left - x, -1.0), min(right - x, width + 1.0)
            flow.exclude(_native.Path.rect(left, top, right - left, bottom - top))
        else:
            flow.exclude(path.transformed([1.0, 0.0, 0.0, 1.0, area.x - x, area.y]), area.standoff.margin)
    return flow


def frames(width: float, height: float | None, areas: tuple, columns: Columns | None, y: float = 0.0) -> list:
    """A room as the columns a text is set into, one after another: each a flow and where its corner is."""
    if columns is None:
        return [(_column(width, height, areas, 0.0), 0.0, y)]
    return [(_column(columns.width, height, areas, at), at, y)
            for at in (index * (columns.width + columns.gap) for index in range(columns.count))]


def even(setting, whole, count: int) -> float:
    """The least height at which ``count`` columns hold all that one endless column does.

    ``setting(height)`` is the text set in columns that tall, and
    ``whole`` is it set in one endless one.
    """
    if count == 1 or not whole.lines:
        return whole.height
    tops = [(line.top, line.bottom) for line in whole.lines]

    def columns(height: float) -> list[float]:
        """How tall each column comes to when none is taller than ``height`` and every line is as wide in each."""
        start, ends = tops[0][0], []
        for (top, bottom), (_, before) in zip(tops[1:], tops):
            if bottom - start > height:
                ends.append(before - start)
                start = top
        return [*ends, tops[-1][1] - start]

    low, high = max(bottom - top for top, bottom in tops), whole.height
    for _ in range(24):
        middle = (low + high) / 2.0
        low, high = (low, middle) if len(columns(middle)) <= count else (middle, high)
    height = max(columns(high))
    # Areas cut out of the columns leave less room than that in some of them.
    if setting(height).overflow == whole.overflow:
        return height
    low, high = height, max(whole.height, height)
    while setting(high).overflow != whole.overflow and high < 64.0 * whole.height:
        low, high = high, high * 2.0
    while high - low > 0.5:
        middle = (low + high) / 2.0
        low, high = (low, middle) if setting(middle).overflow == whole.overflow else (middle, high)
    return high


def set_in(paragraph, width: float, height: float | None, areas: tuple, columns: Columns | None,
           fill: str | None = None, ends: bool = False):
    """A paragraph set in a room ``width`` wide, in its columns and round its areas.

    ``height`` is the height of the room, or ``None`` for as tall as the
    text comes to, and only columns are broken by it: other text runs on
    past the foot of its room. ``ends`` says the text has an end of its
    own when it does not all fit.
    """
    if columns is None:
        return paragraph.layout(None, _column(width, None, areas, 0.0))

    def setting(tall: float, columns: Columns = columns):
        return paragraph.layout(None, Flow.frames(frames(width, tall, areas, columns)))

    tall = height
    if height is None or fill != "auto":
        whole = paragraph.layout(None, _column(columns.width, None, areas, 0.0))
        tall = even(setting, whole, columns.count)
        tall = tall if height is None else min(tall, height)
    made = setting(tall)
    count = columns.count
    while made.overflow is not None and not ends and made.lines and count < _BESIDE:
        count *= 2
        made = setting(tall, columns._replace(count=count))
    return made


def rules(graphics, rule: tuple, columns: Columns, set_text, room: tuple[float, float, float, float], current) -> None:
    """Draws a line down the middle of each gap between two columns that both hold text, as tall as the room."""
    width, style, color = rule
    x, y, _, height = room
    each = columns.width + columns.gap
    # A line starts in its column to within what a single is rounded by.
    last = max((int((line.left + _SLACK) // each) for line in set_text.lines), default=0) if each > 0.0 else 0
    paint = current if color == ink.CURRENT else color
    for index in range(last):
        middle = x + (index + 1) * each - columns.gap / 2.0
        edging.edged(graphics, (middle - width / 2.0, y, width, height), 0.0, (0.0, 0.0, 0.0, width),
                     (None, None, None, paint), ("none", "none", "none", style))
