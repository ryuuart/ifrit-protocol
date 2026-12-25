"""Where things are seen, as live values: told after a layout, and what follows them laid out again until none is another.

A question asked of a thing is answered once. What a body asks to be told of
for good is an :class:`Observed`, whose value is written here, between the
layout of a frame and its picture. What follows it may be read by the layout
in its turn, a wire that is drawn as well as a bar that is half as wide as a
card, so a frame goes round: it is laid out, each value that is another now is
written, what follows those is brought up, and it is laid out again. The
chain of what follows what is as long as the sketch made it, so nothing is
known of it beforehand, and only what never comes to rest is cut off.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from sigil._reports import Site, shown
from sigil.arrange import Rectangle
from sigil.signals import Signal
from sigil.signals import owner as owners
from . import measuring
from .element import Element

__all__ = ["NOWHERE", "Observed", "observe", "settle"]

#: Where a thing is that is not there.
NOWHERE = Rectangle(0.0, 0.0, 0.0, 0.0)

# The most rounds a frame goes, or one more than there are values where that is more: every chain that ends does so by then.
MOST = 100
# The most values that are named where some never come to rest.
_NAMED = 6


class Observed:
    """The bounds of a thing as a live value, which the component that asked for it owns.

    What reads it may be outside that component, as a drawing that joins the
    things of many rows is. So it is told of while the component is a row on
    its way out, and once that is shown no more it is told that the thing is
    nowhere, which is the last it is told.
    """

    __slots__ = ("thing", "value", "owner", "site")

    def __init__(self, thing: Any, owner: owners.Owner, site: Site) -> None:
        self.thing, self.owner = thing, owner
        self.value: Signal[Rectangle] = Signal(NOWHERE)
        #: The calls that led to where it was asked for.
        self.site = site

    def now(self, tree: Any, time: float | None) -> Rectangle:
        """Where the thing is, once ``tree`` is laid out for the picture of a time.

        One that stands in another tree, which the sketch shows by an
        ``image``, is where that has it in the same picture.
        """
        if self.owner.has_ended or self.owner.has_left():
            return NOWHERE
        placed = self.thing._mounted
        if placed is not None and placed._tree is not tree:
            placed._tree._stand_at(time)
            placed = self.thing._mounted
        return NOWHERE if placed is None else measuring.bounds(placed)


def observe(thing: Element, owner: owners.Owner, site: Site) -> Observed:
    """Has the bounds of a thing be told to a component, until that ends."""
    observed = Observed(thing, owner, site)
    owner.work.observed[observed] = None
    return observed


def settle(tree: Any, work: owners.Work, time: float | None, lay_out: Callable[[], None]) -> None:
    """Lays out a tree for the picture of a time, and again after each value that is another then was written, until none is."""
    try:
        _go_round(tree, work, time, lay_out)
    finally:
        for each in [each for each in work.observed if each.owner.has_ended]:
            del work.observed[each]


def _go_round(tree: Any, work: owners.Work, time: float | None, lay_out: Callable[[], None]) -> None:
    lay_out()
    if work.cut_off == work.turn:
        # A frame is asked for its picture more than once, and goes round no further for that.
        return
    if work.stand is not None and any(each.thing._mounted is None for each in work.observed):
        # A condition shown in another tree may bring it, and that tree is brought up only as it is painted.
        work.stand()
    late: dict[Observed, None] = {}
    rounds = 0
    while moved := [(each, now) for each in work.observed
                    if (now := each.now(tree, time)) != each.value.peek()]:
        rounds += 1
        most = max(MOST, len(work.observed) + 1)
        if rounds > most // 2:
            late.update(dict.fromkeys(each for each, _ in moved))
        if rounds == most:
            # What was told last is what is shown, so that each value is of the layout that what follows it was in.
            work.cut_off = work.turn
            going = [each for each in work.observed if each in late]
            owners.warn_once(work, lambda: _going_on(going, rounds), going[0].site, "asked for here")
            return
        for each, now in moved:
            each.value._hold(now)
        if work.rows is not None:
            work.rows()
        lay_out()


def _going_on(going: list[Observed], rounds: int) -> str:
    """What is said of the values that were still moving one another, each with the line that asked for it."""
    places = [shown(*each.site[-1]) for each in going]
    said = [*dict.fromkeys(
        f"use_bounds({each.thing!r}) on line {at.lineno}"
        + ("" if at.filename == places[0].filename else f" of {os.path.basename(at.filename)}")
        for each, at in zip(going, places))]
    if len(said) > _NAMED:
        said[_NAMED:] = [f"{len(said) - _NAMED} more"]
    they = "it" if len(going) == 1 else "them"
    return (f"{' and '.join(said)} had not come to rest after {rounds} rounds of one frame, and the picture shows what "
            f"the last came to: what follows {they} moves {they} again. Have {they} followed by nothing that "
            f"{'its' if len(going) == 1 else 'their'} own place or size comes from")
