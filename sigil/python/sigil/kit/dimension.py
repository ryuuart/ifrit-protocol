"""A length marked on a picture, as a draughtsman marks one."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Unpack

from sigil.draw import Graphics
from sigil.elements import Element, canvas, text
from sigil.elements.keywords import PieceKeywords, Words
from .numbers import signed
from .pieces import piece

__all__ = ["dimension"]


def dimension(length: Words = None, *, orientation: str = "horizontal", **declared: Unpack[PieceKeywords]) -> Element:
    """A line with a tick across each of its ends, and what it measures over its middle or beside it.

    It is as long as the box it is given, and is laid over a picture by the
    box's place, in the colour of the words round it::

        kit.dimension("170.00", position="absolute", left=40, bottom=20, width=255)
        kit.dimension(0.14, orientation="vertical", height=50)

    An upright one has its length at the right, and at the left with
    ``flex_direction="row-reverse"``. It is a ``.dimension`` with the line,
    its ``.span``, each ``.vertical`` where it is.
    """
    if orientation not in ("vertical", "horizontal"):
        raise ValueError(f"'orientation' is 'vertical' or 'horizontal', not {orientation!r}")
    upright = orientation == "vertical"
    beside = " vertical" if upright else ""
    span = canvas(_Span(upright), classes=f"span{beside}")
    said = text(signed(length)) if length is not None else None
    return piece(f"dimension{beside}", (span, said) if upright else (said, span), declared)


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
