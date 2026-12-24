"""What an element says of text flowing: round it, on into another element, and in columns.

These are settings of the box layout, in CSS's words. An element that
states ``float`` or ``wrap_flow`` is one text runs round, by the area
``shape_outside`` and ``shape_margin`` give it; ``clear`` puts an element
below the floats before it. ``column_count``, ``column_width``,
``column_fill`` and ``column_rule`` set one text in columns, with the
``column_gap`` every box has between them. ``flow_into`` sends a text's
content into a flow by name, and ``flow_from`` shows what of that flow the
elements before it had no room for. ``orphans`` and ``widows`` are the
fewest lines of a paragraph left before a break between two columns or two
elements, and after it.

The boxes laid out know nothing of any of them. Each is read here, where
the layout reads an element's settings, into the one form the rest of the
layout takes, every length in units.
"""

from __future__ import annotations

from sigil import _length as lengths
from . import border, ink
from . import standoff
from .kind import TEXT

__all__ = ["COLUMNS", "NAMES", "WRAPS", "read"]

#: What only a text states.
COLUMNS = frozenset({"column_count", "column_width", "column_fill", "column_rule", "orphans", "widows"})
_TEXT_ONLY = COLUMNS | {"flow_into", "flow_from"}

#: Every setting read here.
NAMES = _TEXT_ONLY | {"float", "clear", "shape_outside", "shape_margin", "wrap_flow"}

#: The sides of an element out of the flow that text is set on, by CSS's names.
WRAPS = ("auto", "both", "start", "end", "clear")

_KEYWORDS = {"float": ("none", "left", "right"), "clear": ("none", "left", "right", "both"), "wrap_flow": WRAPS,
             "column_fill": ("balance", "auto")}


_COUNTS = {"column_count": "a whole number of columns, such as 2, or 'auto'",
           "orphans": "a whole number of lines, such as 2", "widows": "a whole number of lines, such as 2"}


def read(name: str, value, kind, em: float, rem: float):
    """One of :data:`NAMES` as the layout takes it, or a refusal naming it.

    ``kind`` is the element's, and ``em`` and ``rem`` are what an em and a
    rem in the value are times. A value that is CSS's initial one is read
    as ``None``, as if it were not stated.
    """
    if name in _TEXT_ONLY and kind is not TEXT:
        raise TypeError(f"'{name}' says how a text is set, and is stated on the text itself")
    if name in _KEYWORDS:
        names = _KEYWORDS[name]
        if not isinstance(value, str) or value not in names:
            raise ValueError(f"'{name}' takes one of {', '.join(names)}, not {value!r}")
        return None if value == names[0] else value
    if name in ("flow_into", "flow_from"):
        if not isinstance(value, str) or not value:
            raise TypeError(f"'{name}' takes the name of a flow, such as 'story', not {value!r}")
        return None if value == "none" else value
    if name == "shape_outside":
        return standoff.read(name, value, em, rem)
    if name == "shape_margin":
        return _length(name, value, em, rem, 0.0)
    if name == "column_rule":
        width, style, color = border.expanded({"outline": value}).values()
        if style == "none":
            return None
        return (lengths.resolved(width, em, rem), style, color if color == ink.CURRENT else ink.read(name, color))
    if isinstance(value, str) and value == "auto" and name in ("column_count", "column_width"):
        return None
    if name in _COUNTS:
        takes = _COUNTS[name]
        count = lengths.number(name, value, takes, least=1.0)
        if count != int(count):
            raise ValueError(f"'{name}' takes {takes}, not {value!r}")
        return int(count)
    width = _length(name, value, em, rem, 0.0)
    if width == 0.0:
        raise ValueError(f"'{name}' takes a length above zero, or 'auto', not {value!r}")
    return width


def _length(name: str, value, em: float, rem: float, least: float) -> float:
    amount = lengths.resolved(lengths.read(name, value), em, rem)
    return lengths.ranged(name, amount, "a length of zero or more", value, least=least)
