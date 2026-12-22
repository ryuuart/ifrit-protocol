"""Transforms: an element painted away from where layout put it.

Layout gives an element a rectangle. The declarations here move, turn,
scale and shear what is painted in it, and layout never hears of them: no
sibling moves, nothing is measured again, and the element's ``bounds``
stay where layout put them. A point is hit where the element is painted.

Each declaration is a lane of its own, so one can change while the others
hold:

- ``translate_x`` and ``translate_y`` slide the element across and down:
  a length, such as ``12``, ``"12pt"`` or ``"1.5em"``, or text such as
  ``"50%"``, which is that much of the element's own width or height.
- ``rotate`` turns it clockwise, in radians, or by CSS's angle text:
  ``"45deg"``, ``"0.25turn"``.
- ``scale`` scales it, and ``scale_x`` and ``scale_y`` scale one axis,
  multiplied into ``scale``.
- ``skew_x`` leans its verticals and ``skew_y`` its horizontals, by an
  angle written as ``rotate``'s is.
- ``transform_origin`` is the point the turn, the scale and the shear hold
  still: two parts, across then down, each a length from the box's top
  left corner, a percentage of the box, or ``left``, ``center``,
  ``right``, ``top`` or ``bottom``. Unstated, it is the box's centre.
- ``offset_path`` stands that point on a path, drawn from the top left
  corner of the box the element is in, wherever layout put the element.
  ``offset_distance`` is how far along it: a length, or a percentage of
  the path, held at the ends of an open one and going round a closed one.
  ``offset_rotate`` is how the element turns there: ``"auto"`` with the
  path, which it does unasked, ``"reverse"`` the other way, an angle to
  hold, or a word and an angle.

The lanes combine in one fixed order whatever order they are written in:
the element is sheared, then stood on its path, then scaled, then turned,
all about the origin, and then slid. That is the order CSS gives its
``translate``, ``rotate``, ``scale`` and ``offset`` properties.
"""

from __future__ import annotations

import math

from ..geometry import IDENTITY, Transform
from . import length as lengths
from . import travel
from .angle import UNITS as _ANGLE_UNITS
from .angle import read as angle

__all__ = ["TRANSFORM", "angle", "distance", "factor", "matrix", "origin", "turn"]

#: The declarations that place what an element paints away from its rectangle.
TRANSFORM = frozenset({
    "translate_x", "translate_y", "rotate", "scale", "scale_x", "scale_y", "skew_x", "skew_y", "transform_origin",
    "offset_path", "offset_distance", "offset_rotate",
})

# The sides of a box as percentages of it.
_SIDES = {"left": 0.0, "top": 0.0, "center": 50.0, "right": 100.0, "bottom": 100.0}

# A length here is ``(amount, share)``: units when ``share`` is false, and
# that fraction of the element's own extent when it is true. An amount
# that is still an em or a rem is text until the tree brings it to units.
_CENTRE = ((0.5, True), (0.5, True))

# How an element turns on its path unasked.
_WITH_THE_PATH = (True, 0.0)


def factor(name: str, value) -> float:
    """A scale: 1 leaves the element the size layout gave it."""
    return lengths.number(name, value)


def distance(name: str, value, *, relative: bool = True) -> tuple[float | str, bool]:
    """A length along an axis, or ``"50%"`` of the element's own extent.

    The length is read as every length is, so an em or a rem stays text
    until the tree brings it to units; ``relative`` false refuses one.
    What this answers is taken back as it is: ``(amount, share)``, a
    length when ``share`` is false and that fraction of the element's own
    extent when it is true, so a placed element's ``own`` can be declared
    again.
    """
    if isinstance(value, str) and value.strip().endswith("%"):
        try:
            share = float(value.strip()[:-1])
        except ValueError:
            raise ValueError(f"'{value}' is not a percentage for '{name}': write a number before the '%'") from None
        return (lengths.ranged(name, share, "a percentage", value) / 100.0, True)
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[1], bool):
        amount, share = value
        if share:
            return (lengths.number(name, amount, "a fraction of the element's extent"), True)
        return distance(name, amount, relative=relative)
    try:
        return (lengths.read(name, value, relative=relative), False)
    except ValueError as problem:
        raise ValueError(f"{problem}, or a percentage such as '50%'") from None


def origin(name: str, value, *, relative: bool = True) -> tuple[tuple[float | str, bool], tuple[float | str, bool]]:
    """The point a turn holds still: two parts, across then down, each read as :func:`distance` reads it."""
    parts = value.split() if isinstance(value, str) else value
    if not isinstance(parts, (tuple, list)) or len(parts) != 2:
        raise TypeError(f"'{name}' takes two parts, across then down, such as ('0%', '100%') or 'left bottom', "
                        f"not {value!r}")
    return tuple(distance(name, f"{_SIDES[part]}%" if part in _SIDES else part, relative=relative)
                 for part in parts)


def _along(length: tuple[float, bool] | None, extent: float) -> float:
    if length is None:
        return 0.0
    amount, share = length
    return amount * extent if share else amount


def turn(name: str, value) -> tuple[bool, float]:
    """An ``offset_rotate``: whether the element turns with its path, and the angle it is turned by beside that."""
    return travel.turn(value)


def matrix(own: dict, width: float, height: float, left: float = 0.0, top: float = 0.0) -> Transform | None:
    """The transform an element's lanes give a box ``width`` by ``height``, about the box's own corner.

    ``left`` and ``top`` are where that corner is in the box the element
    is in, which an ``offset_path`` is drawn from.

    ``own`` is the element's declarations as they were read, with every
    length in units: a placed element's ``own``. ``None``
    when no lane is stated, which is how most elements are painted.
    """
    if own.keys().isdisjoint(TRANSFORM):
        return None
    result = IDENTITY
    across, down = _along(own.get("translate_x"), width), _along(own.get("translate_y"), height)
    if across or down:
        result = Transform.translate(across, down)
    turned = own.get("rotate", 0.0)
    scale = own.get("scale", 1.0)
    scale_x, scale_y = scale * own.get("scale_x", 1.0), scale * own.get("scale_y", 1.0)
    lean_x, lean_y = own.get("skew_x", 0.0), own.get("skew_y", 0.0)
    along = own.get("offset_path")
    if turned or along is not None or scale_x != 1.0 or scale_y != 1.0 or lean_x or lean_y:
        pivot_x, pivot_y = own.get("transform_origin", _CENTRE)
        pivot = (_along(pivot_x, width), _along(pivot_y, height))
        about = IDENTITY
        if turned:
            about = about @ Transform.rotate(turned)
        if scale_x != 1.0 or scale_y != 1.0:
            about = about @ Transform.scale(scale_x, scale_y)
        if along is not None:
            length, closed = travel.measured(along)
            distance = _along(own.get("offset_distance"), length)
            x, y, facing = travel.stands(along, distance % length if closed else distance,
                                         *own.get("offset_rotate", _WITH_THE_PATH))
            about = about @ Transform.translate(x - left - pivot[0], y - top - pivot[1]) @ Transform.rotate(facing)
        if lean_x:
            about = about @ Transform.skew(lean_x)
        if lean_y:
            about = about @ Transform.skew(0.0, lean_y)
        result = result @ Transform.translate(*pivot) @ about @ Transform.translate(-pivot[0], -pivot[1])
    return result
