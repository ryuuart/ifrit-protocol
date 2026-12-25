"""A round of degrees with a hand in it."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Unpack

from sigil.draw import Graphics
from sigil.elements import Element, box, canvas
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable
from .pieces import piece

__all__ = ["dial"]


def dial(angle: float | str | Readable[Any], *, ticks: int = 24, hand: Any = None,
         **declared: Unpack[PieceKeywords]) -> Element:
    """A turn as a hand in a round of ``ticks``, every sixth of them the longer.

    ``angle`` is a number of radians or CSS's text, clockwise from the
    right, as ``rotate`` turns an element. ``hand`` is what the hand is
    filled with, where it is not the stylesheet's. Where :func:`gauge` shows
    how much of a whole there is, this shows which way something points.

    It is a ``.dial`` with its ticks, the ``.round``, and its ``.hand``.
    """
    return piece("dial", (
        canvas(_Round(ticks), classes="round"),
        box(classes="hand", rotate=angle, **({} if hand is None else {"background": hand})),
    ), declared)


@dataclass(frozen=True)
class _Round:
    """A drawing of a circle's ticks, from its edge inward, as large as its canvas has room for."""

    ticks: int

    def __call__(self, graphics: Graphics) -> None:
        radius = min(graphics.width, graphics.height) / 2
        graphics.translate(graphics.width / 2, graphics.height / 2)
        # A tick is filled with the colour of the words round it, and an outline would be black.
        graphics.no_stroke()
        for tick in range(self.ticks):
            long = tick % 6 == 0
            length = radius * (0.2 if long else 0.1)
            with graphics.state():
                graphics.rotate(math.tau * tick / self.ticks)
                thickness = 1.5 if long else 1
                graphics.rect(radius - length, -thickness / 2, length, thickness)
