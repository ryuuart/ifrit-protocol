"""The declarations that each state several others in one value, and what they state them as.

A ``border`` states a width, a style and a colour, a ``transition`` what
changes and how, a ``text_decoration`` the lines drawn with a text and
how they look, a ``text_emphasis`` the mark beside its characters and its
colour, and a ``white_space`` what is left of the white space of a
text and whether its lines break to fit. An element and a rule keep the declarations stated and none
of these names, so that whichever was written last decides.
"""

from __future__ import annotations

from sigil import text as typesetting
from . import border, following, transition
from .held import held
from .variable import Var

__all__ = ["JOINED", "NAMES", "expanded", "spread"]

#: The declarations that state several others in one value.
NAMES = border._WHOLE.keys() | {"transition"} | typesetting._SHORTHANDS.keys()

#: The declarations that say something of one another: which of these stand,
#: and as what, is known of them together. What any other is read as depends
#: on none of them.
JOINED = (border.JOINED | border._OVER | {"transition"} | transition.READ.keys()
          | typesetting._SHORTHANDS.keys()
          | {name for states, _ in typesetting._SHORTHANDS.values() for name in states})


# Those of a text's that state two others, of which a variable may hold either.
_PAIRS = {name: tuple(typesetting._SHORTHANDS[name][0]) for name in ("text_emphasis", "white_space")}


def expanded(declared: dict, taking: bool = True) -> dict:
    """Declarations with each that states several named by those it states, over any of them written before it.

    ``None`` takes a name back, and so all it states; where nothing is
    there to take back, ``taking`` false, it says nothing. The same
    dictionary where none states several.
    """
    return transition.expanded(_of_text(border.expanded(declared, taking), taking), taking)


def _of_text(declared: dict, taking: bool) -> dict:
    """Declarations with what states several of a text's named by those; a variable is the lines a ``text_decoration`` draws."""
    for name, (one, other) in _PAIRS.items():
        if declared.get(name).__class__ is Var:
            raise TypeError(f"'{name}' states two declarations, and which a variable holds is not known here: take it in "
                            f"'{one}' or in '{other}'")
    if declared.get("text_decoration").__class__ is not Var:
        return typesetting._expanded(declared, taking)
    stated: dict = {}
    for name, value in declared.items():
        parts = ({**typesetting._DECORATION, "text_decoration_line": value} if name == "text_decoration"
                 else typesetting._expanded({name: value}, taking))
        for each, part in parts.items():
            stated.pop(each, None)
            stated[each] = part
    return stated


def _several(name: str, value) -> dict:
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
            each = {one: following.Part(_several, name, value, index) for index, one in enumerate(_several(name, None))}
        else:
            each = _several(name, value)
        for one, part in each.items():
            # Taken out first, since the last to state it says where it stands.
            stated.pop(one, None)
            stated[one] = part
    return stated
