"""The declarations that each state several others in one value, and what they state them as.

A ``border`` states a width, a style and a colour, a ``transition`` what
changes and how, a ``text_decoration`` the lines drawn with a text and
how they look, a ``text_emphasis`` the mark beside its characters and its
colour, a ``white_space`` what is left of the white space of a
text and whether its lines break to fit, and a ``flex`` how an element
shares the room of the row or the column it is in. An element and a rule keep the declarations stated and none
of these names, so that whichever was written last decides.
"""

from __future__ import annotations

import re

from sigil import _length as lengths
from sigil import _position as positions
from sigil import color as colors
from sigil import text as typesetting
from . import border, following, transition
from .held import held
from .variable import Part, Var

__all__ = ["JOINED", "NAMES", "expanded", "several", "spread"]

# What ``flex`` states, in the order CSS writes it.
_FLEX = ("flex_grow", "flex_shrink", "flex_basis")
# The declarations that state parts none of which stands for a side: those each states, in order.
_IN_PARTS = {name: tuple(states) for name, (states, _) in typesetting._SHORTHANDS.items()} | {"flex": _FLEX}

#: The declarations that state several others in one value.
NAMES = border._WHOLE.keys() | {"transition"} | _IN_PARTS.keys()

#: The declarations that say something of one another: which of these stand,
#: and as what, is known of them together. What any other is read as depends
#: on none of them.
JOINED = (border.JOINED | border._OVER | {"transition"} | transition.READ.keys()
          | _IN_PARTS.keys() | {name for states in _IN_PARTS.values() for name in states})


def expanded(declared: dict, taking: bool = True) -> dict:
    """Declarations with each that states several named by those it states, over any of them written before it.

    ``None`` takes a name back, and so all it states; where nothing is
    there to take back, ``taking`` false, it says nothing. The same
    dictionary where none states several.
    """
    return transition.expanded(_in_parts(border.expanded(declared, taking), taking), taking)


def _in_parts(declared: dict, taking: bool) -> dict:
    """Declarations with what states parts of a text or of a ``flex`` named by those, each a part of the variable it is given."""
    if _IN_PARTS.keys().isdisjoint(declared):
        return declared
    stated: dict = {}
    for name, value in declared.items():
        if name in _IN_PARTS and value.__class__ is Var:
            parts = {each: Part(several, name, value, index) for index, each in enumerate(_IN_PARTS[name])}
        elif name == "flex":
            parts = dict(zip(_FLEX, _flex(value))) if value is not None else dict.fromkeys(_FLEX) if taking else {}
        else:
            parts = typesetting._expanded({name: value}, taking)
        for each, part in parts.items():
            stated.pop(each, None)
            stated[each] = part
    return stated


# A number in CSS text that has no unit.
_NUMBER = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")


# The sizes a ``flex`` may say by name. Any other is a length or a percentage.
_SIZES = ("auto", "content", "min-content", "max-content", "fit-content", "stretch")
# What a ``flex`` is refused with.
_FLEX_TAKES = ("how much an element grows, how much it shrinks and the size it does so from, such as 1, '2 1 200px', "
               "'1 auto' or 'none'")


def _flex(value) -> tuple:
    """How much an element grows, how much it shrinks, and the size it does so from, as CSS reads a ``flex``.

    One number is how much it grows and two how much it grows and shrinks,
    and a size stands before them or after. Each number that is not said
    is 1. A size that is not said is 0% of the room, so that elements share
    the whole of it and not what is left. In a row or a column that is as
    large as what it holds a percentage is of nothing yet known, and there
    an element starts from the size of its contents, where a length of 0
    would leave one that cuts them off with no size at all.
    """
    if value == "none":
        return 0, 0, "auto"
    if value == "initial":
        return 0, 1, "auto"
    written = colors.parts(value) if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    parts = [float(part) if isinstance(part, str) and _NUMBER.fullmatch(part) else part for part in written]
    basis = None
    if parts and isinstance(parts[-1], str) or len(parts) == 3 and not isinstance(parts[0], str):
        # A number that stands third is a size: units of the surface, or in CSS text nothing but zero, which needs none.
        basis = parts.pop()
    elif parts and isinstance(parts[0], str):
        basis = parts.pop(0)
    if (len(parts) > 2 or any(isinstance(part, str) for part in parts) or not parts and basis is None
            or isinstance(value, str) and isinstance(basis, float) and basis != 0.0 or not _is_size(basis)):
        raise ValueError(f"'flex' takes {_FLEX_TAKES}, not {value!r}")
    grows, shrinks = [*(lengths.number("flex", part, _FLEX_TAKES, least=0.0) for part in parts), 1, 1][:2]
    return grows, shrinks, "0%" if basis is None else basis


def _is_size(basis) -> bool:
    """Whether the last part of a ``flex`` is a size an element may start from, or none is said."""
    if basis is None or basis in _SIZES:
        return True
    try:
        positions.distance("flex", basis)
    except ValueError:
        return False
    return not str(basis).strip().startswith("-")


def several(name: str, value) -> dict:
    """What one declaration that states several states each of them as; each ``None`` where it is ``None``."""
    return expanded({name: value})


def spread(declared: dict, taking: bool = False) -> dict:
    """Declarations with something to follow among them, with each that states several named by those it states.

    What a signal comes to is not known here, and ``None`` would say
    nothing, so no side's is left out for one of every side stated after it:
    the declarations stand in the order they were written, and are read so
    once each has its value. With ``taking`` a ``None`` among them, which
    takes a declaration back, is kept.
    """
    stated: dict = {}
    for name, value in declared.items():
        if value is None and not taking:
            continue
        if name not in NAMES:
            each = {name: value}
        elif following.holds(value):
            value = held(value)
            each = {one: following.Part(several, name, value, index) for index, one in enumerate(several(name, None))}
        else:
            each = several(name, value)
        for one, part in each.items():
            # Taken out first, since the last to state it says where it stands.
            stated.pop(one, None)
            stated[one] = part
    return stated
