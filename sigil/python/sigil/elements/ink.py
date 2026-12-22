"""Paints as a declaration takes them: a colour, or what a graphics fills and strokes with, read where it is written.

A colour is CSS colour text, or three or four numbers in a tuple or a
list, which are answered as a tuple. A surface a device is handed is its
name with its width and height, answered as a tuple too. A gradient, an
image, an image's pattern and a composition are painted as written, and
the text of a CSS gradient is the fill it states. A fill laid against the
box, made by :mod:`sigil.elements.fill` or a function of the box's size,
is taken by ``fill`` and ``stroke`` alone, since a border, an outline and
a text's glyphs are not laid against a box. ``"currentcolor"`` is the ink
of the element, taken by what is drawn along its edge. Anything else is
refused, naming the declaration.
"""

from __future__ import annotations

import re

from .. import _native
from .. import color as colors
from .. import compositor
from . import fill as fills
from . import length as lengths
from .kept import Kept

__all__ = ["CURRENT", "parts", "read"]

#: The colour that is the element's own ink, as CSS writes it.
CURRENT = "currentcolor"

# Colours read as text, kept so that text written again is not read again.
_COLOURS = Kept(16384)

# The declarations whose paint may be laid against the box.
_LAID = frozenset({"fill", "stroke"})
# The declarations that may name the element's own ink.
_CURRENT = frozenset({"stroke", "outline_color", "border_color", "border_top_color", "border_right_color",
                      "border_bottom_color", "border_left_color"})

_PAINTS_ARE = ("a colour is CSS colour text or three or four numbers; a paint is a Gradient, an Image, an "
               "image's pattern, a composition, or a surface's name with its width and height, such as "
               "('feed', 640, 360)")

# One value of several in CSS text: a name, or a function with what its brackets hold.
_PART = re.compile(r"[^\s()]+(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?")


def parts(text: str) -> list[str]:
    """The values CSS text states one after the other, a function such as ``rgb(1 2 3)`` whole."""
    return _PART.findall(text)


def _takes(name: str) -> str:
    return "a colour, a paint or a fill laid against the box" if name in _LAID else "a colour or a paint"


def read(name: str, value):
    """The colour or the paint ``value`` states for the declaration ``name``, as painting takes it."""
    if isinstance(value, str):
        if _COLOURS[value] is None:
            if name in _CURRENT and value.strip().lower() == CURRENT:
                return CURRENT
            if name in _LAID and "gradient(" in value:
                gradient = fills.css(value)
                if gradient is not None:
                    return gradient
            try:
                colors.rgba(value)
            except (TypeError, ValueError):
                raise ValueError(f"'{name}' takes {_takes(name)}, not {value!r}: {_PAINTS_ARE}") from None
            _COLOURS.put(value, True)
        return value
    if isinstance(value, (tuple, list)):
        try:
            if len(value) == 3 and isinstance(value[0], str):
                return (value[0], lengths.number(name, value[1], least=0.0), lengths.number(name, value[2], least=0.0))
            numbers = tuple(lengths.number(name, part) for part in value) if len(value) in (3, 4) else None
        except (TypeError, ValueError):
            numbers = None
        if numbers is None:
            raise ValueError(f"'{name}' takes {_takes(name)}, not {value!r}: {_PAINTS_ARE}")
        return colors.in_range(f"'{name}'", numbers)
    if (isinstance(value, (_native.Gradient, _native.Image, _native.Pattern, compositor.Node)) or compositor.is_maker(value)
            or (name in _LAID and (isinstance(value, fills.Laid) or callable(value)))):
        return value
    if isinstance(value, fills.Laid) or callable(value):
        raise TypeError(f"'{name}' takes {_takes(name)}, not {value!r}: a fill laid against the box is a fill's or a "
                        f"stroke's alone, since a border and a text's glyphs are not laid against a box")
    raise TypeError(f"'{name}' takes {_takes(name)}, not {value!r}: {_PAINTS_ARE}")
