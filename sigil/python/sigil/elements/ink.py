"""Paints as a declaration takes them: a colour, or what a graphics fills and strokes with, read where it is written.

A colour is CSS colour text, or three or four numbers in a tuple or a
list, which are answered as a tuple. A surface a device is handed is its
name with its width and height, answered as a tuple too. A gradient, an
image, an image's pattern and a composition are painted as written, and
the text of a CSS gradient is the fill it states. A fill laid against the
box, made by :mod:`sigil.elements.fill` or a function of the box's size,
is taken by ``background`` and ``stroke`` alone, since a border, an outline
and a text's glyphs are not laid against a box. ``"currentcolor"`` is the
``color`` of the element, and as a ``color`` that of the element it is in,
as CSS has it; a stop of a gradient laid against the box may be it too,
where that is no gradient and no image. Anything else is refused, naming the
declaration.

A ``background`` is one of these or a list of them, the first on top, and CSS
text may name several gradients with commas between them.
"""

from __future__ import annotations

import re

from sigil import _laid as laying
from sigil import _length as lengths
from sigil import _native
from sigil import color as colors
from sigil import compositor
from sigil._stops import CURRENT
from . import following
from . import fill as laid

__all__ = ["CURRENT", "fills", "parts", "read", "several"]

# What takes a paint laid against the box: two declarations, and the step that fills an outline.
_LAID = frozenset({"background", "stroke", "fill"})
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
        if value.strip().lower() == CURRENT:
            return CURRENT
        if name in _LAID and "gradient(" in value:
            gradient = laid.css(value)
            if gradient is not None:
                return gradient
        try:
            colors.rgba(value)
        except (TypeError, ValueError):
            raise ValueError(f"'{name}' takes {_takes(name)}, not {value!r}: {_PAINTS_ARE}") from None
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
            or (name in _LAID and (isinstance(value, laying.Laid)
                                   or callable(value) and value.__class__ not in following.LIVE))):
        return value
    if value.__class__ in following.LIVE:
        raise TypeError(f"'{name}' takes {_takes(name)}, not {value!r}: an element follows a signal given it for a "
                        f"declaration, itself or in a list or a dictionary, and none held by a value of another kind")
    if isinstance(value, laying.Laid) or callable(value):
        raise TypeError(f"'{name}' takes {_takes(name)}, not {value!r}: a fill laid against the box is a "
                        f"background's or a stroke's alone, since a border and a text's glyphs are not laid against a box")
    raise TypeError(f"'{name}' takes {_takes(name)}, not {value!r}: {_PAINTS_ARE}")


def several(value) -> bool:
    """Whether what a ``background`` states is a list of fills: a tuple or a list that holds no number, as a colour and a surface do."""
    return isinstance(value, (tuple, list)) and not any(hasattr(each, "__float__") for each in value)


def fills(name: str, value):
    """What ``background`` was given: one fill as painting takes it, or a tuple of them in the order they were listed."""
    if isinstance(value, str) and "gradient(" in value:
        listed = laid.listed(value)
        if len(listed) > 1:
            return tuple(read(name, each) for each in listed)
    return tuple(read(name, each) for each in value) if several(value) else read(name, value)
