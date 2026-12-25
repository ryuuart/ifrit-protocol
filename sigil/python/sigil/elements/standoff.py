"""Standoffs: the area text keeps clear of round an element it flows round.

That is the element's box with its margins, unless it states a
``shape_outside``, as CSS Shapes has it: the edge of one of its boxes
with its corners rounded, by name; one of CSS's basic shapes as text,
``circle()``, ``ellipse()``, ``inset()`` or ``polygon()``, measured
against the box with its margins or the box named after it; or a path or
a function of the box's width and height, as ``border_shape`` takes, laid on
the element's border box. ``shape_margin`` keeps that much more clear all
round a stated shape.

Beside a float text runs on one side only, so what the shape leaves open
on its other side is closed too, and none of it reaches past the
element's margins. The shape is then read a unit at a time down the page
into one outline, once for each shape and size. For text whose lines run
down the page the sides are its top and its bottom, and it is read a unit
at a time across.
"""

from __future__ import annotations

import math
import re

from sigil import _native
from sigil import _length as lengths
from . import outline as outlines

__all__ = ["FAR", "Standoff", "margins", "of", "read"]

#: Further across than any text is set: where what is closed on one side ends.
FAR = 1.0e5

_BOXES = ("margin-box", "border-box", "padding-box", "content-box")
_BASIC = re.compile(r"(circle|ellipse|inset|polygon)\(([^()]*)\)")
_TAKES = ("the name of a box, one of " + ", ".join(_BOXES) + "; a shape as text, such as 'circle(50%)', "
          "'ellipse(40% 50% at 50% 50%)', 'inset(10px round 8px)' or 'polygon(0 0, 100% 0, 0 100%)'; a path; or a "
          "function of the box's width and height that answers one")


# -- reading ------------------------------------------------------------


def read(name: str, value, em: float, rem: float):
    """A ``shape_outside`` as it is written: ``None``, the name of a box, a basic shape read, a path or a function."""
    if not isinstance(value, str):
        if not isinstance(value, _native.Path) and not callable(value):
            raise TypeError(f"'{name}' takes {_TAKES}, not {value!r}")
        return value
    text = value.strip().lower()
    if text == "none":
        return None
    if text in _BOXES:
        return text
    found = _BASIC.search(text)
    box = (text[:found.start()] + text[found.end():]).strip() or _BOXES[0] if found else ""
    if box not in _BOXES:
        raise ValueError(f"'{name}' takes {_TAKES}, not {value!r}")
    try:
        return (_SHAPES[found[1]](found[2].strip(), lambda part: _part(name, part, em, rem)), box)
    except (ValueError, IndexError) as problem:
        raise ValueError(f"'{name}' takes {_TAKES}, not {value!r}: {problem}") from None


def _part(name: str, text: str, em: float, rem: float) -> tuple[float, float]:
    """A length or a percentage, as the units it is and the share of a side it adds to them."""
    if text.endswith("%"):
        return (0.0, lengths.number(name, float(text[:-1])) / 100.0)
    return (lengths.resolved(lengths.read(name, text), em, rem), 0.0)


def _at(part: tuple[float, float], side: float) -> float:
    return part[0] + part[1] * side


_ACROSS = {"left": (0.0, 0.0), "center": (0.0, 0.5), "right": (0.0, 1.0)}
_DOWN = {"top": (0.0, 0.0), "center": (0.0, 0.5), "bottom": (0.0, 1.0)}


def _centre(text: str, part) -> tuple:
    """Where a circle or an ellipse stands, from the words after ``at``."""
    words = text.split() or ["center"]
    if len(words) > 2:
        raise ValueError(f"'{text}' is not one or two places across and down")
    if words[0] in ("top", "bottom") or len(words) == 2 and words[1] in ("left", "right"):
        words = [*words[1:], words[0]] if len(words) == 2 else ["center", words[0]]
    across, down = words[0], words[1] if len(words) == 2 else "center"
    return (_ACROSS.get(across) or part(across), _DOWN.get(down) or part(down))


_SIDES = {"closest-side": min, "farthest-side": max}


def _circle(text: str, part):
    size, _, centre = f" {text} ".partition(" at ")
    size, centre = size.strip() or "closest-side", _centre(centre, part)
    named = _SIDES.get(size)
    radius = None if named else part(size)

    def shape(width, height):
        x, y = _at(centre[0], width), _at(centre[1], height)
        reach = (named(abs(x), abs(width - x), abs(y), abs(height - y)) if named
                 else _at(radius, math.hypot(width, height) / math.sqrt(2.0)))
        return _native.Path.circle(x, y, max(0.0, reach))

    return shape


def _ellipse(text: str, part):
    sizes, _, centre = f" {text} ".partition(" at ")
    sizes, centre = sizes.split() or ["closest-side"] * 2, _centre(centre, part)
    if len(sizes) != 2:
        raise ValueError("an ellipse has two radii, across and down")
    across, down = (_SIDES.get(size) or part(size) for size in sizes)

    def shape(width, height):
        x, y = _at(centre[0], width), _at(centre[1], height)
        radii = (across(abs(x), abs(width - x)) if callable(across) else _at(across, width),
                 down(abs(y), abs(height - y)) if callable(down) else _at(down, height))
        return _native.Path.ellipse(x, y, max(0.0, radii[0]), max(0.0, radii[1]))

    return shape


def _inset(text: str, part):
    sides, _, round_by = text.partition("round")
    sides = [part(side) for side in sides.split()]
    radii = part(round_by.strip()) if round_by.strip() else (0.0, 0.0)
    if not 1 <= len(sides) <= 4:
        raise ValueError("an inset has one to four distances, clockwise from the top")
    top = sides[0]
    right = sides[1] if len(sides) > 1 else top
    bottom = sides[2] if len(sides) > 2 else top
    left = sides[3] if len(sides) > 3 else right

    def shape(width, height):
        x, y = _at(left, width), _at(top, height)
        across, down = width - x - _at(right, width), height - y - _at(bottom, height)
        across, down = max(0.0, across), max(0.0, down)
        return outlines.outline(x, y, across, down, max(0.0, min(_at(radii, width), across / 2, down / 2)))

    return shape


def _polygon(text: str, part):
    corners = [corner.split() for corner in text.split(",")]
    if corners[0] == ["nonzero"]:
        del corners[0]
    if len(corners) < 3 or any(len(corner) != 2 for corner in corners):
        raise ValueError("a polygon has three corners or more, each two lengths, across and down")
    corners = [(part(across), part(down)) for across, down in corners]
    return lambda width, height: _native.Path.polygon([(_at(x, width), _at(y, height)) for x, y in corners])


_SHAPES = {"circle": _circle, "ellipse": _ellipse, "inset": _inset, "polygon": _polygon}


# -- the area an element keeps clear ------------------------------------------


class Standoff:
    """An area text keeps clear of, from the top left corner of the element's border box.

    ``edges`` is ``(left, top, right, bottom)``. ``path`` is the shape
    where the area is no rectangle, and ``margin`` how much more is kept
    clear round it. Two are the same area only when they are one object.
    """

    __slots__ = ("edges", "path", "margin")

    def __init__(self, edges: tuple[float, float, float, float], path=None, margin: float = 0.0):
        self.edges, self.path, self.margin = edges, path, margin


_MARGINS = ("margin_top", "margin_right", "margin_bottom", "margin_left")


def margins(placed) -> tuple[float, float, float, float]:
    """An element's margins as ``(top, right, bottom, left)``, in units; one that is ``auto`` is none.

    A percentage is of the width of the room in the box the element is in.
    """
    settings = placed.settings
    stated = [getattr(settings, name) for name in _MARGINS]
    every = settings.margin
    if every is None and stated == [None] * 4:
        return (0.0, 0.0, 0.0, 0.0)
    four = [0.0] if every is None else every.split()
    right = four[1] if len(four) > 1 else four[0]
    four = (four[0], right, four[2] if len(four) > 2 else four[0], four[3] if len(four) > 3 else right)
    place = placed.parent._place
    room = place.width - place.padding[1] - place.padding[3] - place.border[1] - place.border[3]

    def units(side) -> float:
        if not isinstance(side, str):
            return 0.0 if side is None else side
        if side.endswith("px"):
            return float(side[:-2])
        return float(side[:-1]) / 100.0 * room if side.endswith("%") else 0.0

    return tuple(units(one if own is None else own) for own, one in zip(stated, four))


def of(placed, side: str) -> tuple:
    """What a placed element's standoff is made from, and a function that makes it.

    ``side`` is the side what it leaves open is closed on: ``"left"``,
    ``"right"``, ``"both"`` for one that takes the whole width, or
    ``"none"``; and for text whose lines run down the page ``"top"``,
    ``"bottom"`` or ``"height"`` for one that takes the whole height. An area made from equal values is equal, so it need be made
    only where they differ.
    """
    settings, place = placed.settings, placed._place
    around = margins(placed)
    stated = settings.shape_outside
    # A shape may be a function equal to the one before that answers otherwise, which what the element states tells.
    follows = (*[placed.own.get(name) for name in outlines.DECLARED], placed._styled._asked, place.border, place.padding)
    made_from = (side, place.width, place.height, around, stated, settings.shape_margin or 0.0,
                 follows if stated is not None else None)
    return made_from, lambda: _made(placed, side, around, stated, settings.shape_margin or 0.0)


def _made(placed, side: str, around: tuple, stated, margin: float) -> Standoff:
    top, right, bottom, left = around
    width, height = placed._place.width, placed._place.height
    room = (-left, -top, width + right, height + bottom)
    if stated is None or side in ("both", "height"):
        return Standoff((-FAR if side in ("left", "both") else room[0], -FAR if side in ("top", "height") else room[1],
                         FAR if side in ("right", "both") else room[2], FAR if side in ("bottom", "height") else room[3]))
    path = _shape(placed, stated, room)
    if side == "none":
        x, y, wide, high = path.bounds()
        return Standoff((x - margin, y - margin, x + wide + margin, y + high + margin), path, margin)
    if side in _TURNED:
        # Across and down change places, so that what is closed above is closed on the left.
        closed = _closed(path.transformed(_EXCHANGED), margin, _TURNED[side], (room[1], room[0], room[3], room[2]))
        top, left, bottom, right = closed.edges
        return Standoff((left, top, right, bottom), None if closed.path is None else closed.path.transformed(_EXCHANGED))
    return _closed(path, margin, side, room)


# The side each is where across and down change places, and the change.
_TURNED = {"top": "left", "bottom": "right"}
_EXCHANGED = [0.0, 1.0, 1.0, 0.0, 0.0, 0.0]


def _shape(placed, stated, room: tuple) -> _native.Path:
    """The shape an element states, from its border box's corner."""
    width, height = placed._place.width, placed._place.height
    if isinstance(stated, _native.Path) or callable(stated):
        return outlines.of(placed, stated)
    shape, box = (None, stated) if isinstance(stated, str) else stated
    if box == "border-box" and shape is None:
        return outlines.of(placed)
    radii = outlines.corners(placed, width, height)
    if box == "margin-box":
        x, y, x1, y1 = room
        radii = outlines.grown(radii, max(0.0, -x, -y, x1 - width, y1 - height))
    else:
        distances = [0.0] * 4
        if box != "border-box":
            distances = list(placed._place.border)
        if box == "content-box":
            distances = [edge + pad for edge, pad in zip(distances, placed._place.padding)]
        top, right, bottom, left = distances
        x, y, x1, y1 = left, top, width - right, height - bottom
        radii = outlines.inset(radii, *distances)
    across, down = max(0.0, x1 - x), max(0.0, y1 - y)
    if shape is None:
        return outlines.outline(x, y, across, down, radii)
    return shape(across, down).transformed([1.0, 0.0, 0.0, 1.0, x, y])


# Room left open at either side of a shape while it is read, wider than the
# narrowest stretch a flow opens.
_OPEN = 4.0


def _closed(path: _native.Path, margin: float, side: str, room: tuple) -> Standoff:
    """A shape with all of one side of it closed too, kept inside ``room``, the element's box with its margins."""
    x, y, wide, high = path.bounds()
    top, bottom = max(room[1], y - margin), min(room[3], y + high + margin)
    left, wide = x - margin - _OPEN, wide + 2.0 * (margin + _OPEN)
    if bottom <= top:
        return Standoff((0.0, top, 0.0, top))
    flow = _native.Flow(wide)
    flow.exclude(path.transformed([1.0, 0.0, 0.0, 1.0, -left, -top]), margin)
    away = -FAR if side == "left" else FAR
    edge = []
    reach = away
    y = 0.0
    while y < bottom - top:
        deep = min(1.0, bottom - top - y)
        open_to = flow.band(y, deep)
        x = away
        if len(open_to) > 1:
            x = (min(left + open_to[-1][0], room[2]) if side == "left"
                 else max(left + open_to[0][1], room[0]))
            reach = max(reach, x) if side == "left" else min(reach, x)
        edge += [(x, top + y), (x, top + y + deep)]
        y += deep
    edges = (away, top, reach, bottom) if side == "left" else (reach, top, away, bottom)
    return Standoff(edges, _native.Path.polygon([(away, top), *edge, (away, bottom)]))
