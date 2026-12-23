"""Baselines: what lines texts up by the line they stand on.

``align_items="baseline"`` and ``align_self="baseline"`` put the first
baselines of the elements they align on one line, as CSS does. A kind
whose content stands on a line says where that is, by its
:meth:`~sigil.elements.Kind.baseline`; an element with none stands on its
bottom edge.

The boxes ask a content its size and nothing else, and take its bottom
edge for its baseline. A column of boxes, though, has the baseline of the
first box in it, so where baselines are lined up a content that has one is
given to them as such a column of two: the part of it above the baseline,
and the part below. Only a content in an element that lines baselines up
is parted, and it is whole again once none does.
"""

from __future__ import annotations

import math

__all__ = ["Baselines"]

#: What the box of a parted content is, whatever its element states of how
#: a box places what is in it, which says nothing of a content.
COLUMN = {"display": "flex", "flex_direction": "column"}

# The settings that say how a box places what is in it.
_PLACES = frozenset({
    "align_items", "align_content", "justify_items", "justify_content", "gap", "row_gap", "column_gap",
    "flex_direction", "flex_wrap",
})

# Parts of a unit a baseline is told to, a power of two, so that the two
# parts of a content add up to it exactly in single precision.
_FINE = 64.0


def _lines(alignment: str | None) -> bool:
    """Whether an alignment, as CSS reads it, in any case, is by baselines."""
    return alignment is not None and alignment.strip().lower() == "baseline"


class Baselines:
    """The contents of one tree of boxes that are parted at their baselines, and the elements that line them up."""

    def __init__(self, boxes):
        self._boxes = boxes
        # The elements that state a baseline to line up what is in them, or themselves, by.
        self._lining: set = set()
        # The two boxes each parted content is given as, above its baseline and below it.
        self._parts: dict[object, tuple[int, int]] = {}
        # Whose content each such box is a part of, and whether it is the part below.
        self._whose: dict[int, tuple[object, bool]] = {}

    def lining(self) -> bool:
        """Whether any element lines up what is in it, or itself, by a baseline."""
        return bool(self._lining)

    def declared(self, placed, declared: dict) -> dict:
        """What an element states of its box, as the box of its content is given it."""
        if placed not in self._parts:
            return declared
        kept = {name: value for name, value in declared.items() if name not in _PLACES}
        return {**kept, **COLUMN, **({"display": "none"} if declared.get("display") == "none" else {})}

    def stated(self, placed) -> list:
        """An element was stated: answers the elements whose content that parted, or made whole.

        An element whose alignment is as it was changes nothing here; one
        whose own content is another is told by :meth:`fit`.
        """
        lines = _lines(placed.settings.align_items) or _lines(placed.settings.align_self)
        if lines is (placed in self._lining):
            return []
        (self._lining.add if lines else self._lining.discard)(placed)
        fitted, waiting = [], [placed]
        while waiting:
            inside = waiting.pop()
            waiting.extend(inside.children)
            if self.fit(inside):
                fitted.append(inside)
        return fitted

    def fit(self, placed) -> bool:
        """Parts an element's content, or makes it whole, as the elements it is in now ask, and says whether it did."""
        # With nothing lined up by a baseline, no content is parted, and none is asked for.
        if not self._lining and not self._parts:
            return False
        lined, inside = False, placed if placed.element.kind.has_baseline(placed) else None
        while inside is not None and not lined:
            lined, inside = inside in self._lining, inside.parent
        if lined is (placed in self._parts):
            return False
        if lined:
            parts = self._parts[placed] = (self._boxes.create(), self._boxes.create())
            for part, below in zip(parts, (False, True)):
                self._whose[part] = (placed, below)
                self._boxes.set(part, "flex-shrink", "0")
                self._boxes.set_content(part, part)
            self._boxes.set_children(placed.handle, list(parts))
        else:
            self._boxes.set_children(placed.handle, [])
            self._let_go(placed)
        return True

    def _let_go(self, placed) -> None:
        for part in self._parts.pop(placed, ()):
            del self._whose[part]
            self._boxes.remove(part)

    def released(self, placed) -> None:
        self._lining.discard(placed)
        self._let_go(placed)

    def parts(self, placed) -> tuple[int, ...]:
        """The two boxes an element's parted content is given as, or none where it is whole."""
        return self._parts.get(placed, ())

    def boxes(self, placed) -> tuple[int, ...]:
        """The boxes an element's content is measured for: its two parts, or its own."""
        return self._parts.get(placed) or (placed.handle,)

    def whose(self, box: int):
        """The element whose content a box is a part of, and whether it is the part below its baseline."""
        return self._whose[box]


def part(measure, placed, below: bool, known_width, known_height, width: float, height: float) -> tuple[float, float]:
    """The size of one part of an element's content: above its baseline, or below it.

    ``measure`` answers the whole content's size, as the layout asks it.
    Told the room the parts are laid out in, the part below tells the
    whole content's.
    """
    across, down = measure(placed, known_width, None, width, height)
    room = known_width if known_width is not None else None if math.isinf(width) else width
    above = min(max(round(placed.element.kind.baseline(placed, room) * _FINE) / _FINE, 0.0), down)
    if not below:
        return (across, above)
    if known_width is not None and known_height is not None:
        measure(placed, known_width, above + known_height, width, height)
    return (across, down - above)
