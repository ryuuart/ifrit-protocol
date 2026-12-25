"""A strip of content that runs past a window without a seam."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, ClassVar, Unpack

from sigil.draw import Graphics
from sigil.elements import Element, paint, row
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable
from .pieces import piece

__all__ = ["ticker"]


# The gap is a box's keyword too, and is this function's own here.
def ticker(*content: Any, scrolled: float | Readable[float] = 0.0, gap: float | str | None = None,
           **declared: Unpack[PieceKeywords]) -> Element:  # pyright: ignore[reportGeneralTypeIssues]
    """Content in a row that runs past a window as wide as its box, over and over with no seam.

    ``scrolled`` is how far the row has run to the left, in units, and
    below zero to the right, so ``scrolled=40 * time`` runs forty units a
    second. The row is as wide as what it holds, and the loop is that long:
    nothing measures it but the layout, and a row shorter than the window
    is repeated until it fills it. ``gap`` is the room between the things
    in the row and between its end and its start again.

    The window is a ``.ticker`` and the row in it a ``.run``. What runs is
    painted, not moved: :meth:`~sigil.elements.Tree.hit_test` finds it where
    the row stands when nothing is scrolled.
    """
    # The empty box at the row's end puts the gap after what it holds, so
    # the row is exactly as wide as one turn of the loop.
    run = row(*content, row(), classes="run", **({} if gap is None else {"gap": gap}))
    return piece("ticker", (run,), {"flex_direction": "row", **declared, "paint": [paint.box, _Repeated(scrolled)]})


@dataclass(frozen=True)
class _Repeated:
    """A step that paints what an element holds side by side across its box, from where it has scrolled to."""

    scrolled: float | Readable[float]
    paints_children: ClassVar[bool] = True

    def __call__(self, graphics: Graphics, placed) -> None:
        length = placed.children[0].bounds[2]
        _, _, width, _ = placed.bounds
        if length <= 0:
            return
        with graphics.layer(clip=placed.outline):
            scrolled = self.scrolled() if isinstance(self.scrolled, Readable) else self.scrolled
            along = -(scrolled % length)
            while along < width:
                with graphics.state():
                    graphics.translate(along, 0)
                    paint.children(graphics, placed)
                along += length
