"""The layers that are drawn to measure: a path in the units of the plot, and a length marked between two places of it.

What they are drawn with is not to measure: a line is as wide on the page,
and words as large, however many units of the page one of the plot's is.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from sigil._checked import number, numbers
from sigil._native import Path
from sigil.scales import Linear

from .layers import Field, Layer, _crisp, _dashes, _pen, _sized

__all__ = ["dimension", "path"]

# How long the ticks at the ends of a dimension are, and how far its words stand from it, less where they lie along it.
_TICK, _BESIDE, _OVER = 9.0, 6.0, 4.0

# Which way each side of a dimension lies, across the page and down it.
_SIDES = {"top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0)}


def path(outline: Path, *, fill: Any = None, stroke: Any = None, stroke_width: float = 1.5,
         stroke_dasharray: Sequence[float] | None = None) -> Layer:
    """A path whose points are values of x and of y.

    It is a line in the plot's colour, or filled where ``fill`` is stated
    and drawn round only where a ``stroke`` is too. The width of the line
    and its dashes are units of the page, as those of every layer are, so
    a small shape drawn large has no thicker an outline. Both scales are
    linear, since a path that is not carried over evenly is another path::

        plot(path(shapes.star(5), fill="#1b1b18"), view_box=(-1, -1, 2, 2))
    """
    if not isinstance(outline, Path):
        raise TypeError(f"path() takes a sigil.Path, not {outline!r}")
    return _Path(outline, fill, stroke, _sized("stroke_width", stroke_width), _dashes(stroke_dasharray))


def dimension(length: Any, start: tuple[float, float], end: tuple[float, float], *,
              anchor: Literal["top", "bottom", "left", "right"] | None = None, offset: float = 0.0, color: Any = None,
              **type: Any) -> Layer:
    """A line from one place to another with a tick across each end, and its ``length`` beside it, in words.

    ``anchor`` is the side of the line the words are on, over it unless
    stated, and at the right of one that is upright. Along a line that
    slants they lie along it, the right way up whichever end comes first.
    ``offset`` stands the line that many units of the page away from the two
    places, to the side its words are on, clear of what it measures. With
    ``None`` for a length there are no words. ``color`` is of the line and
    the words, and ``type`` any of the text style::

        dimension("across", (0, 0), (40, 0), offset=12)
        dimension("down", (0, 0), (0, 30), anchor="left", offset=12, color="#c8321f", font_weight=700)
    """
    if anchor is not None and anchor not in _SIDES:
        raise ValueError(f"'anchor' is one of {', '.join(_SIDES)}, not {anchor!r}")
    for place in (start, end):
        numbers(x=place[0], y=place[1])
    return _Dimension(None if length is None else str(length), tuple(start), tuple(end), anchor, number("offset", offset), color, type)


@dataclass(frozen=True)
class _Path(Layer):
    outline: Path
    fill: Any
    stroke: Any
    stroke_width: float
    stroke_dasharray: tuple | None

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
        if self.fill is not None:
            graphics.no_stroke()
            graphics.fill(field.paint(self.fill))
            graphics.path(carried)
        if self.stroke is not None or self.fill is None:
            _pen(graphics, field.paint(self.stroke), self.stroke_width, self.stroke_dasharray)
            graphics.stroke_linejoin("miter")
            graphics.path(carried)


@dataclass(frozen=True)
class _Dimension(Layer):
    words: str | None
    start: tuple[float, float]
    end: tuple[float, float]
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
        if long == 0:
            return
        upright, level = abs(to_x - x) < 1e-6, abs(to_y - y) < 1e-6
        side = _SIDES[self.anchor or ("right" if upright else "top")]
        out = (-(to_y - y) / long, (to_x - x) / long)
        toward = out[0] * side[0] + out[1] * side[1]
        if abs(toward) < 1e-6:
            raise ValueError(f"the words of a dimension that is {'upright' if upright else 'level'} stand at the "
                             f"{'left or the right' if upright else 'top or the bottom'}, not at the {self.anchor}")
        out = (math.copysign(1, toward) * out[0], math.copysign(1, toward) * out[1])
        middle = [(x + to_x) / 2 + out[0] * self.offset, (y + to_y) / 2 + out[1] * self.offset]
        if upright:
            middle[0] = _crisp(middle[0], 1.0)
        elif level:
            middle[1] = _crisp(middle[1], 1.0)
        color = field.paint(self.color)
        with graphics.state():
            graphics.translate(*middle)
            # Drawn as a level one is, its words over it, or under it where they are on the other side.
            graphics.rotate(math.atan2(to_y - y, to_x - x))
            graphics.no_stroke()
            graphics.fill(color)
            graphics.rect(-long / 2, -0.5, long, 1)
            for tick in (-long / 2, long / 2 - 1):
                graphics.rect(tick, -_TICK / 2, 1, _TICK)
            if self.words and not upright:
                self._write(graphics, 0, math.copysign(_OVER, out[1]), "center", "bottom" if out[1] < 0 else "top")
        if self.words and upright:
            graphics.no_stroke()
            graphics.fill(color)
            self._write(graphics, middle[0] + math.copysign(_BESIDE + _TICK / 2, out[0]), middle[1],
                        "left" if out[0] > 0 else "right", "middle")

    def _write(self, graphics, x: float, y: float, align: str, baseline: str) -> None:
        graphics.text_style(**self.type)
        graphics.text_align(align, baseline)
        graphics.text(self.words, x, y)
