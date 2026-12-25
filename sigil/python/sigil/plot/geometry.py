"""The layers that are drawn to measure: a path in the units of the plot, and a length marked between two places of it.

What they are drawn with is not to measure: a line is as wide on the page,
and words as large, however many units of the page one of the plot's is.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real
from typing import Any, Literal

from sigil._checked import number
from sigil._native import Path
from sigil._ticks import signed
from sigil.scales import Linear

from .layers import Field, Layer, ShapeRendering, _crisp, _dashes, _held, _pen, _rendering, _sized, _words

__all__ = ["dimension", "path"]

# How long the ticks at the ends of a dimension are, how far its words stand from them where they are beside it, and how
# far from the line itself where they are over it or under it.
_TICK, _BESIDE, _OVER = 9, 6.0, 8.0

# Which way each side of a dimension lies, across the page and down it.
_SIDES = {"top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0)}

# Less than this is no length, and no slope.
_NOTHING = 1e-6


def path(outline: Path, *, fill: Any = None, stroke: Any = None, stroke_width: float = 1.5,
         stroke_dasharray: Sequence[float] | None = None, shape_rendering: ShapeRendering = "auto") -> Layer:
    """A path whose points are values of x and of y.

    It is a line in the plot's colour, or filled where ``fill`` is stated
    and drawn round only where a ``stroke`` is too. The width of the line
    and its dashes are units of the page, as those of every layer are, so
    a small shape drawn large has no thicker an outline.
    ``shape_rendering="crisp-edges"`` moves what is level or upright in it by
    less than a unit onto whole ones, as a line's does. Both scales are
    linear, since a path that is not carried over evenly is another path::

        plot(path(shapes.star(5), fill="#1b1b18"), view_box=(-1, -1, 2, 2))
    """
    if not isinstance(outline, Path):
        raise TypeError(f"path() takes a sigil.Path, not {outline!r}")
    return _Path(outline, fill, stroke, _sized("stroke_width", stroke_width), _dashes(stroke_dasharray), _rendering(shape_rendering))


def dimension(length: Any, start: tuple[Any, Any], end: tuple[Any, Any], *,
              anchor: Literal["top", "bottom", "left", "right"] | None = None, offset: float = 0.0, color: Any = None,
              **type: Any) -> Layer:
    """A line from one place to another with a tick across each end, and its ``length`` beside it, in words.

    A number is written to four places at most, and one below 0 with a minus
    sign. A place is an x and a y of the plot, a date or a name where its
    scale is of those. ``anchor`` is the side of the line the words are on,
    over it unless stated, and at the right of one that is upright. Along a
    line that slants they lie along it, the right way up whichever end comes
    first. ``offset`` stands the line that many units of the page away from
    the two places, to the side its words are on, clear of what it measures.
    With ``None`` for a length there are no words, and between two places
    that are one there is one tick, with its words. ``color`` is of the line
    and the words, and ``type`` any of the text style::

        dimension("across", (0, 0), (40, 0), offset=12)
        dimension("down", (0, 0), (0, 30), anchor="left", offset=12, color="#c8321f", font_weight=700)

    It holds values. One that changes is a layer made again, which the plot
    follows::

        plot(computed(lambda: dimension(wide(), (0, 0), (wide(), 0))), view_box=(0, 0, 100, 40))
    """
    if anchor is not None and anchor not in _SIDES:
        raise ValueError(f"'anchor' is one of {', '.join(_SIDES)}, not {anchor!r}")
    words = None if _held("dimension", length) is None else signed(_words("dimension", length))
    return _Dimension(words, _place(start), _place(end), anchor, number("offset", offset), color, type)


def _place(given: tuple[Any, Any]) -> tuple[Any, Any]:
    """An x and a y as they are given, where neither is a number that no place has."""
    across, down = _held("dimension", given)
    for name, value in (("x", across), ("y", down)):
        if isinstance(_held("dimension", value), Real):
            number(name, value)
    return across, down


@dataclass(frozen=True)
class _Path(Layer):
    outline: Path
    fill: Any
    stroke: Any
    stroke_width: float
    stroke_dasharray: tuple | None
    shape_rendering: str

    def values(self, of, x, y):
        if not self.outline.segments():
            return ()
        left, top, width, height = self.outline.bounds()
        return (left, left + width) if of == "x" else (top, top + height)

    def paint(self, graphics, field):
        if not isinstance(field.x, Linear) or not isinstance(field.y, Linear):
            raise ValueError("a path is drawn on linear scales, and one of this plot's is not")
        left, top = field.x(0), field.y(0)
        carried = self.outline.transformed((field.x(1) - left, 0.0, 0.0, field.y(1) - top, left, top))
        lined = self.stroke is not None or self.fill is None
        if self.shape_rendering != "auto":
            carried = _on_units(carried, self.stroke_width if lined else 0.0)
        if self.fill is not None:
            graphics.no_stroke()
            graphics.fill(field.paint(self.fill))
            graphics.path(carried)
        if lined:
            _pen(graphics, field.paint(self.stroke), self.stroke_width, self.stroke_dasharray)
            graphics.stroke_linejoin("miter")
            graphics.path(carried)


def _on_unit(place: float, width: float) -> float:
    """Where a line ``width`` wide covers whole units. Two sums that differ only in the last of their digits come to one place."""
    return _crisp(round(place, 6), width)


def _on_units(outline: Path, width: float) -> Path:
    """An outline whose level and upright lines are moved to where a line ``width`` wide covers whole units.

    What meets such a line goes with it, so nothing comes apart, and a line
    that slants is moved only where it meets one. Where the outline is open,
    such a line also ends between two units.
    """
    key = lambda point: (round(point[0], 3), round(point[1], 3))
    level, upright = set(), set()
    ends = {key(place) for contour in outline.subpaths() if not contour.is_closed() for place in (contour.points()[0], contour.points()[-1])}
    at = start = (0.0, 0.0)
    for letter, numbers in outline.segments():
        before, at = at, start if letter == "Z" else numbers[-2:]
        if letter == "M":
            start = at
        elif letter in "LZ":
            if abs(at[1] - before[1]) < _NOTHING:
                level |= {key(before), key(at)}
            if abs(at[0] - before[0]) < _NOTHING:
                upright |= {key(before), key(at)}

    def moved(point):
        """How far a point goes, across and down."""
        place = key(point)
        across = width if place in upright else 0.0 if place in ends & level else None
        down = width if place in level else 0.0 if place in ends & upright else None
        return tuple(0.0 if wide is None else _on_unit(part, wide) - part for part, wide in zip(point, (across, down)))

    whole = Path()
    at = start = (0.0, 0.0)
    for letter, numbers in outline.segments():
        if letter == "Z":
            whole.close()
            at = start
            continue
        points = [*zip(numbers[::2], numbers[1::2])]
        to = moved(points[-1])
        # A curve leaves and arrives as it did: each point it is drawn toward goes with the end it is beside.
        ways = {"C": [moved(at), to, to], "Q": [to, to]}.get(letter, [to])
        placed = [part for point, way in zip(points, ways) for part in (point[0] + way[0], point[1] + way[1])]
        {"M": whole.move_to, "L": whole.line_to, "Q": whole.quadratic_curve_to, "C": whole.bezier_curve_to}[letter](*placed)
        at = points[-1]
        if letter == "M":
            start = at
    return whole


@dataclass(frozen=True)
class _Dimension(Layer):
    words: str | None
    start: tuple[Any, Any]
    end: tuple[Any, Any]
    anchor: str | None
    offset: float
    color: Any
    type: dict

    def values(self, of, x, y):
        place = 0 if of == "x" else 1
        return (self.start[place], self.end[place])

    def paint(self, graphics, field: Field):
        places = field.at(*self.start), field.at(*self.end)
        if None in places:
            return
        # From left to right, so that words along it are the right way up, and an upright one downward.
        (x, y), (to_x, to_y) = sorted(places)
        long = math.hypot(to_x - x, to_y - y)
        if long < _NOTHING:
            # One that measures nothing runs the way that has a side for its words.
            along = (0.0, 1.0) if self.anchor in ("left", "right") else (1.0, 0.0)
        else:
            along = ((to_x - x) / long, (to_y - y) / long)
        upright, level = abs(along[0]) < _NOTHING, abs(along[1]) < _NOTHING
        side = _SIDES[self.anchor or ("right" if upright else "top")]
        toward = along[0] * side[1] - along[1] * side[0]
        if abs(toward) < _NOTHING:
            raise ValueError(f"the words of a dimension that is {'upright' if upright else 'level'} stand at the "
                             f"{'left or the right' if upright else 'top or the bottom'}, not at the {self.anchor}")
        out = (math.copysign(1, toward) * -along[1], math.copysign(1, toward) * along[0])
        x, y, to_x, to_y = (place + self.offset * way for place, way in zip((x, y, to_x, to_y), out * 2))
        if upright or level:
            # Its line and its ticks each cover a whole unit, the one its place is in, so that two that meet share a tick.
            x, y, to_x, to_y = (_on_unit(place, 1.0) for place in (x, y, to_x, to_y))
        middle = ((x + to_x) / 2, (y + to_y) / 2)
        long = math.hypot(to_x - x, to_y - y)
        graphics.no_stroke()
        graphics.fill(field.paint(self.color))
        with graphics.state():
            graphics.translate(*middle)
            # Drawn as a level one is, its words over it, or under it where they are on the other side.
            graphics.rotate(math.atan2(along[1], along[0]))
            graphics.rect(-long / 2 - 0.5, -0.5, long + 1, 1)
            for tick in (-long / 2, long / 2):
                graphics.rect(tick - 0.5, -_TICK / 2, 1, _TICK)
            if self.words and not upright:
                self._write(graphics, 0, math.copysign(_OVER, out[1]), "center", "bottom" if out[1] < 0 else "top")
        if self.words and upright:
            self._write(graphics, middle[0] + math.copysign(_BESIDE + _TICK / 2, out[0]), middle[1],
                        "left" if out[0] > 0 else "right", "middle")

    def _write(self, graphics, x: float, y: float, align: str, baseline: str) -> None:
        graphics.text_style(**self.type)
        graphics.text_align(align, baseline)
        graphics.text(self.words, x, y)
