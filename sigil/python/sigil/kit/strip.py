"""A row of thin marks, one for each of many items, laid on whole units."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Unpack

from sigil.draw import Graphics
from sigil.elements import Element, canvas
from sigil.elements.keywords import PieceKeywords
from sigil.signals import Readable
from .pieces import followed, piece

__all__ = ["strip"]


def strip(marks: Iterable[Any] | Readable[Iterable[Any]], **declared: Unpack[PieceKeywords]) -> Element:
    """A mark for every item of a run, side by side in the order they came, each in the colour of its state.

    A mark is a colour, or ``(colour, share)`` for one that stands as high
    as a share of the strip. The marks fill the width between them: each
    starts and ends on a whole unit and is one unit from the next, so that
    many of them are as even as few, and where the width is no multiple of
    their number some are a unit wider than others. Marks that have less
    than two units each stand close, with none between::

        kit.strip([kit.PALETTE.warm if kept else kit.PALETTE.figure for kept in frames])
    """
    return piece("strip", (canvas(followed(_Marks.of, marks), flex_grow=1, align_self="stretch"),), declared)


@dataclass(frozen=True)
class _Marks:
    """A drawing of the marks over all of its canvas."""

    marks: tuple[tuple[Any, float], ...]

    @classmethod
    def of(cls, marks: Iterable[Any]) -> _Marks:
        return cls(tuple((mark[0], mark[1]) if _has_a_share(mark) else (mark, 1.0) for mark in marks))

    def __call__(self, graphics: Graphics) -> None:
        if not self.marks:
            return
        pitch = graphics.width / len(self.marks)
        between = 1 if pitch >= 2 else 0
        graphics.no_stroke()
        for place, (color, share) in enumerate(self.marks):
            start, end = round(place * pitch), round((place + 1) * pitch)
            high = round(graphics.height * min(1.0, max(0.0, share)))
            graphics.fill(color)
            graphics.rect(start, graphics.height - high, end - start - between, high)


def _has_a_share(mark: Any) -> bool:
    """Whether a mark is a colour with a share, and not a colour of three or four numbers."""
    return isinstance(mark, tuple) and len(mark) == 2
