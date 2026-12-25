"""A length marked on a picture, as a draughtsman marks one."""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, hypot, isclose
from typing import Any, Unpack

from sigil.draw import Graphics
from sigil.elements import Element, canvas, text
from sigil.elements.keywords import PieceKeywords, Words
from .numbers import signed
from .pieces import classed, piece

__all__ = ["dimension"]


# How wide the line is with its ticks, across the way it runs.
_TICK = 9


def dimension(length: Words = None, *, start: tuple[float, float] | None = None, end: tuple[float, float] | None = None,
              orientation: str | None = None, **declared: Unpack[PieceKeywords]) -> Element:
    """A line with a tick across each of its ends, and what it measures over its middle or beside it.

    It is as long as the box it is given, and is laid over a picture by the
    box's place, in the colour of the words round it::

        kit.dimension("170.00", position="absolute", left=40, bottom=20, width=255)
        kit.dimension(0.14, orientation="vertical", height=50)

    An upright one has its length at the right, and at the left with
    ``flex_direction="row-reverse"``; a level one has it under the line with
    ``"column-reverse"``.

    ``start`` and ``end`` lay it from one point to another instead, in the
    units of the box the picture stands in, whichever way that runs: the line
    is on the points and its length is beside it, along a line that slants,
    the right way up whichever of the two comes first::

        kit.dimension("14.0", start=(120, 200), end=(180, 140))

    It is a ``.dimension`` with the line, its ``.span``, each ``.vertical``
    where it is, and ``.between`` where it is laid from point to point.
    """
    if (start is None) != (end is None):
        raise ValueError("a dimension laid between two points takes both a 'start' and an 'end'")
    if start is not None and orientation is not None:
        raise ValueError("a dimension has an 'orientation' or runs from 'start' to 'end', not both")
    if start is not None:
        orientation, placed = _between(start, end)
        declared = {**placed, **declared, "classes": classed("between", declared.pop("classes", None))}
    elif orientation not in (None, "vertical", "horizontal"):
        raise ValueError(f"'orientation' is 'vertical' or 'horizontal', not {orientation!r}")
    upright = orientation == "vertical"
    beside = " vertical" if upright else ""
    span = canvas(_Span(upright), classes=f"span{beside}")
    said = text(signed(length)) if length is not None else None
    return piece(f"dimension{beside}", (span, said) if upright else (said, span), declared)


def _between(start: tuple[float, float], end: tuple[float, float]) -> tuple[str, dict[str, Any]]:
    """Whether a line between two points is upright, and the box as wide as its ticks that lays it on them."""
    # From left to right, so that the words along it are never upside down.
    (x, y), (to_x, to_y) = sorted((start, end))
    if isclose(x, to_x, abs_tol=1e-6):
        return "vertical", {"left": x - _TICK / 2, "top": min(y, to_y), "width": _TICK, "height": abs(to_y - y)}
    length = hypot(to_x - x, to_y - y)
    laid = {"left": (x + to_x - length) / 2, "top": (y + to_y - _TICK) / 2, "width": length, "height": _TICK}
    return "horizontal", laid if isclose(y, to_y, abs_tol=1e-6) else {**laid, "rotate": f"{degrees(atan2(to_y - y, to_x - x)):.4f}deg"}


@dataclass(frozen=True)
class _Span:
    """A drawing of a line down or across the middle of its canvas, from edge to edge, with a tick at each end."""

    upright: bool

    def __call__(self, graphics: Graphics) -> None:
        wide, high = graphics.width, graphics.height
        # Filled with the colour of the words round it, and an outline would be black.
        graphics.no_stroke()
        if self.upright:
            graphics.rect(wide / 2 - 0.5, 0, 1, high)
            for end in (0, high - 1):
                graphics.rect(0, end, wide, 1)
        else:
            graphics.rect(0, high / 2 - 0.5, wide, 1)
            for end in (0, wide - 1):
                graphics.rect(end, 0, 1, high)
