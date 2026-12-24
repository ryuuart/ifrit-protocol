"""Clean elements: what a tree knows of what it painted before.

A mounted element is clean when what it and everything in it record is
what they recorded when last painted. Painting may keep a recording of a
clean element and paint that in its place, so whatever changes what an
element's painting reads makes it not clean, and with it every element it
is in, up to the first that is not clean already. A recording kept of an
element is let go with its cleanness, and so is what a texture of it is.

What a change reaches depends on where its painting reads it. A
recording is taken inside the element's placement, transform and group,
so a change to its offset, its place in the box it is in, its transform,
its opacity, its blend or its blur leaves its own recording as it is and
reaches only the element it is in. Anything else the element states or
holds, and its size, padding and border, reach the element itself.
"""

from __future__ import annotations

from .style import GROUP
from .transform import TRANSFORM

__all__ = ["OUTSIDE", "located", "moved", "restated", "same", "unclean"]

#: The declarations painted outside an element's own recording: its
#: transform and the group it is composited as.
OUTSIDE = GROUP | TRANSFORM


def unclean(placed) -> None:
    """Makes an element not clean, and every element it is in up to the first already not clean.

    Making the surface itself not clean lets go of the picture the tree
    last answered.
    """
    while placed._clean:
        placed._clean = False
        placed._kept = placed._part = None
        if placed.parent is None:
            placed._tree._painted = None
            return
        placed = placed.parent


def moved(placed) -> None:
    """What holds an element paints it elsewhere: the element it is in is not clean, or the surface itself."""
    unclean(placed if placed.parent is None else placed.parent)


def restated(placed, before, own: dict, inherited: dict, shows, settings, styled) -> None:
    """Makes not clean what an element's statement changed of what its painting reads.

    ``before`` is the element as it was described, and the rest what the
    placed element held before it was stated, ``styled`` the element as it
    and the rules that match it stated it.
    """
    if not placed._clean:
        return
    element = placed.element
    if not (element.kind is before.kind and same(shows, placed.shows) and same(inherited, placed.inherited)
            and same(settings, placed.settings) and same(before.options, element.options)
            and same(before.painters, element.painters)
            and (styled._asked is placed._styled._asked or same(styled._asked, placed._styled._asked))):
        unclean(placed)
        return
    if own is placed.own:
        return
    differing = _differing(own, placed.own)
    if differing is None or not differing <= OUTSIDE:
        unclean(placed)
    elif differing:
        moved(placed)
        if placed._kept is None and own.get("opacity", 1.0) <= 0.0:
            # At no opacity it was clean without being recorded, so what it
            # records, which may read what is beneath it, is not known.
            unclean(placed)


def located(placed, before) -> None:
    """Makes not clean what layout changed of an element's place, ``before`` being the place it had."""
    place = placed.place
    if (before is None or before.width != place.width or before.height != place.height
            or before.padding != place.padding or before.border != place.border):
        unclean(placed)
    elif before.x != place.x or before.y != place.y or before.z != place.z:
        moved(placed)


def same(one, other) -> bool:
    """Whether two values are one, or equal; two that cannot be compared are not."""
    if one is other:
        return True
    try:
        return bool(one == other)
    except Exception:
        return False


def _differing(one: dict, other: dict) -> set[str] | None:
    """The names whose values two dicts of declarations differ in, or ``None`` when one cannot be compared."""
    differing = set(one.keys() ^ other.keys())
    for name in one.keys() & other.keys():
        first, second = one[name], other[name]
        if first is not second:
            try:
                if not first == second:
                    differing.add(name)
            except Exception:
                return None
    return differing
