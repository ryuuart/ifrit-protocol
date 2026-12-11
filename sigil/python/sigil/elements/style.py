"""What an element may declare, and how a declaration is read.

A declaration is a keyword argument of an element. Each belongs to one of
three groups, and the set decides which step reads it:

- :data:`PAINT` declarations say how an element's own box is painted. A
  kind of element may read others of its own beside them.
- :data:`INHERITED` declarations are the type and ink text is set in. An
  element that does not state one has the value of the element it is in.
- Every other declaration is a setting of whatever layout places the
  element. An element keeps those as they were written and knows nothing
  of what they mean: the layout of the tree it is mounted on reads them,
  and refuses the ones it does not take.
"""

from __future__ import annotations

import dataclasses

from ..text import STYLE as _TEXT_STYLE

__all__ = ["INHERITED", "PAINT", "declarations"]

#: The declarations that paint a box: what every kind this package offers reads.
PAINT = frozenset({"fill", "border_color", "border_radius", "opacity"})

#: The declarations text is set by, which an element takes from the one it
#: is in when it states none: the ink text is painted in, how its lines are
#: aligned, and every text style property but its colour, which is the ink.
INHERITED = frozenset({"ink", "align"} | (set(_TEXT_STYLE) - {"color"}))

#: What a tree is set in where no element says otherwise.
ROOT = {"ink": "#000000", "align": "start", "size": 16.0}

def declarations(kind, given: dict, typed=None) -> tuple[dict, dict, dict]:
    """An element's keyword arguments sorted into layout settings, own and inherited declarations.

    ``kind`` is the element's :class:`~sigil.elements.Kind`: its
    ``declares`` are the names the element may state of its own. ``typed``
    is a layout's settings object, whose stated fields are settings too.
    """
    settings: dict = {}
    own: dict = {}
    inherited: dict = {}
    if typed is not None:
        if not dataclasses.is_dataclass(typed) or isinstance(typed, type):
            raise TypeError(f"'layout' takes a layout's settings, such as BoxLayout.Settings(...), not {typed!r}")
        for field in dataclasses.fields(typed):
            value = getattr(typed, field.name)
            if value is not None:
                settings[field.name] = value
    for name, value in given.items():
        if value is None:
            settings.pop(name, None)
        elif name in kind.declares:
            own[name] = value
        elif name in INHERITED:
            inherited[name] = value
        else:
            settings[name] = value
    return settings, own, inherited
