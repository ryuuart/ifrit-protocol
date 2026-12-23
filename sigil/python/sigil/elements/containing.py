"""Containing blocks: what an element out of the flow is measured against, and where that puts it in the box it is in.

An element whose ``position`` is ``absolute`` stands in its containing
block, which is CSS's: the nearest element it is in whose ``position`` is
anything but ``static``, or the surface when there is none; a ``fixed``
one's is always the surface. The boxes answer where such an element stands
from its containing block's corner, and a :class:`~sigil.elements.Place`
is from the corner of the box the element is in, so the boxes between the
two are taken off here. One of those may move while the element stands
still in its containing block, so the elements that have any between are
gone over at every arrange that moved something.
"""

from __future__ import annotations

from .floats import side

__all__ = ["Containing", "depth"]


def _position(placed) -> str:
    """The ``position`` an element states, as CSS reads it: in any case, and ``static`` where it states none."""
    stated = getattr(placed.settings, "position", None)
    return "static" if stated is None else stated.strip().lower()


def _is_grid(placed) -> bool:
    return (placed.settings.display or "").strip().lower() == "grid"


def depth(placed) -> int:
    """How many elements a placed element is in."""
    count = 0
    while placed.parent is not None:
        placed, count = placed.parent, count + 1
    return count


class Containing:
    """The elements out of the flow of one tree, each with where it stands from its containing block's corner."""

    def __init__(self, boxes):
        self._boxes = boxes
        # A box laid out nowhere, for each element that was given one, and
        # whether any element was ever out of the flow, before which only a
        # grid that holds nothing is.
        self._nothing: dict[object, int] = {}
        self._used = False
        # Where the boxes put each element that is, or since it was mounted
        # was, out of the flow. It is kept once the element is back in the
        # flow, where it is from the box the element is in. A float's box is
        # in one added for it, so where it stands is not kept here.
        self._stands: dict[object, tuple[float, float]] = {}
        # Those with a box between them and their containing block, an
        # element before what it holds, or ``None`` when a position was
        # stated or an element let go since they were found.
        self._apart: list | None = []

    def stated(self, placed, before: str | None, position: str | None) -> None:
        """An element states ``position`` where it stated ``before``: what each element in it is measured against may differ."""
        if position == before or placed.parent is None:
            # The surface stands at its own corner, whatever it states.
            return
        self._apart = None
        if _position(placed) in ("absolute", "fixed") and placed not in self._stands:
            self._stands[placed] = (placed.place.x, placed.place.y)
            self._used = True

    def emptied(self, placed) -> list[int]:
        """The boxes an element that holds nothing is given in place of children."""
        # workaround: Taffy goes on placing the boxes out of the flow a box was
        # last measured against, let go or not, once that box has no children
        # at all, and it lays out a grid with no children as a box with no
        # tracks. So either is given one that is laid out nowhere.
        if placed.element.kind.measured or not (self._used or _is_grid(placed)):
            return []
        if placed not in self._nothing:
            nothing = self._nothing[placed] = self._boxes.create()
            self._boxes.set(nothing, "display", "none")
        return [self._nothing[placed]]

    def released(self, placed) -> None:
        nothing = self._nothing.pop(placed, None)
        if nothing is not None:
            self._boxes.remove(nothing)
        if self._stands.pop(placed, None) is not None:
            self._apart = None

    def answered(self, placed, x: float, y: float) -> None:
        """The boxes put an element at ``(x, y)`` from its containing block's corner, or from the box it is in."""
        if placed in self._stands:
            self._stands[placed] = (x, y)

    def settle(self) -> list:
        """Gives each element out of the flow its place in the box it is in, and answers those whose place changed."""
        changed = []
        if self._apart is None:
            apart = []
            for placed, stands in self._stands.items():
                if self._between(placed):
                    apart.append(placed)
                elif not side(placed):
                    self._put(placed, *stands, changed)
            self._apart = sorted(apart, key=depth)
        for placed in self._apart:
            x, y = self._stands[placed]
            for inside in self._between(placed):
                x, y = x - inside.place.x, y - inside.place.y
            self._put(placed, x, y, changed)
        return changed

    @staticmethod
    def _between(placed) -> list:
        """The elements an element is in that are inside its containing block, the nearest first."""
        position = _position(placed)
        if position not in ("absolute", "fixed"):
            return []
        between, inside = [], placed.parent
        while inside.parent is not None and (position == "fixed" or _position(inside) == "static"):
            between.append(inside)
            inside = inside.parent
        return between

    @staticmethod
    def _put(placed, x: float, y: float, changed: list) -> None:
        if (placed.place.x, placed.place.y) != (x, y):
            placed.place = placed.place._replace(x=x, y=y)
            changed.append(placed)
