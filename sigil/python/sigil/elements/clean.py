"""Clean parts: what a change to an element reaches of what a tree painted of it.

A tree keeps what it painted of an element in parts, each a drawing of its
own: its box, what it shows, its strokes and outline, the edge what it
holds is cut to, its own steps, and what an effect made of the whole. How
the element stands in what holds it (where, how turned, how faded) is in
none of them. A part is clean while whatever it was drawn from is as it
was, and is painted as it is kept. So a change marks the parts it reaches
and no others, and one that moves or fades an element marks none, but of a
kind of an author's own, which may read any declaration as it paints.

:data:`REACHED` is the one table that says which parts a declaration
reaches. It errs to more: a name it does not hold, such as one a kind of an
author's own declares, reaches every part.
"""

from __future__ import annotations

from sigil import _native
from . import border, effect, stroke, transition
from . import outline as outlines
from .style import GROUP
from .transform import TRANSFORM

__all__ = ["EVERY", "PLACED", "REACHED", "located", "restated", "same"]

_PARTS = _native.Tree

#: Every part of an element.
EVERY = _PARTS.CUT | _PARTS.BOX | _PARTS.CONTENT | _PARTS.STEPS | _PARTS.OVER | _PARTS.EFFECT

#: The declarations that say how an element stands in what holds it, and
#: are in none of its parts.
PLACED = (GROUP - effect.EFFECTS) | TRANSFORM

#: The parts each declaration reaches, by its name.
REACHED = {
    **dict.fromkeys({"background", "background_blend_mode", "box_shadow"} | border.NAMES, _PARTS.BOX),
    # What an element shows and holds is cut to its outline too.
    **dict.fromkeys(outlines.DECLARED, EVERY),
    **dict.fromkeys(stroke.NAMES | border.OUTLINE, _PARTS.OVER),
    **dict.fromkeys(effect.EFFECTS, _PARTS.EFFECT),
    **dict.fromkeys(("object_fit", "object_position"), _PARTS.CONTENT),
    # How the others change says nothing of what they are now.
    **dict.fromkeys(PLACED | transition.NAMES, 0),
}


def restated(placed, before, own: dict, inherited: dict, shows, settings, styled) -> None:
    """Marks what an element's statement reached of what is kept of it.

    ``before`` is the element as it was described, and the rest what the
    placed element held before it was stated, ``styled`` the element as it
    and the rules that match it stated it.
    """
    element, drawing = placed.element, placed._tree._drawing
    if not (element.kind is before.kind and same(inherited, placed.inherited) and same(settings, placed.settings)
            and same(before.painters, element.painters)
            and (styled._asked is placed._styled._asked or same(styled._asked, placed._styled._asked))):
        drawing.mark(placed, EVERY)
        drawing.stated(placed)
        drawing.moved(placed)
        return
    if not (same(shows, placed.shows) and same(before.options, element.options)):
        drawing.mark(placed, _PARTS.CONTENT)
    if own is placed.own:
        return
    differing = _differing(own, placed.own)
    if not differing:
        return
    reached = 0
    for name in differing:
        reached |= REACHED.get(name, EVERY)
    if not element.kind._sets_out:
        # A kind of an author's own may read any of them in what it paints, those that place it too.
        reached |= _PARTS.CONTENT
    if reached:
        drawing.mark(placed, reached)
        drawing.stated(placed)
    if not PLACED.isdisjoint(differing):
        drawing.moved(placed)


def located(placed, before) -> None:
    """Marks what layout reached by giving an element its place, ``before`` being the place it had."""
    place, drawing = placed._place, placed._tree._drawing
    if (before is None or before.width != place.width or before.height != place.height
            or before.padding != place.padding or before.border != place.border):
        drawing.mark(placed, EVERY)
        if place.border.__class__ is not tuple:
            # One a layout may change where it is, which is no value to tell a box by.
            drawing.stated(placed)
    drawing.moved(placed)


def same(one, other) -> bool:
    """Whether two values are one, or equal; two that cannot be compared are not."""
    if one is other:
        return True
    try:
        return bool(one == other)
    except Exception:
        return False


def _differing(one: dict, other: dict) -> set[str]:
    """The names whose values two dicts of declarations differ in, those that cannot be compared among them."""
    differing = set(one.keys() ^ other.keys())
    for name in one.keys() & other.keys():
        if not same(one[name], other[name]):
            differing.add(name)
    return differing
