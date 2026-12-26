"""Outlines: the edge of an element as a path.

An element's outline is its box with the corners rounded, unless it
declares a ``border_shape``. A shape is a path, which is stretched until its
own bounds lie on the box, or a function of the box's width and height that
answers the path, for an outline that is more than a stretch. Either way
the path is written from the box's top left corner.

Corner radii are one number when every corner is alike, or four clockwise
from the top left. Each of the four is a number, for a corner that is a
quarter of a circle, or ``(across, down)``, for a quarter of an ellipse.
Every function here that takes radii takes any of these, and :class:`Cut`,
which is four radii with the shape each corner is cut to in place of a
round. What is worked out from those, further in or further out, is cut to
the same shapes, so everything that follows an outline follows them.
"""

from __future__ import annotations

import math
from typing import Any, Callable, TypeAlias

from sigil import _native, shapes
from sigil._reports import about

__all__ = ["Cut", "DECLARED", "Shape", "corner_shape", "corners", "fitted", "grown", "hole", "inset", "of", "outline", "shape", "uniform"]


#: The declarations an element's outline is worked out from.
DECLARED = ("border_radius", "corner_shape", "border_shape")

#: A shape, as ``border_shape`` takes one: a path, which is stretched over the
#: box, or a function of the box's width and height that answers one.
Shape: TypeAlias = _native.Path | Callable[[float, float], _native.Path]


def shape(name: str, value: Any) -> Shape:
    """A shape as it is written: a path, or a function of a box's width and height that answers one."""
    if not isinstance(value, _native.Path) and not callable(value):
        raise TypeError(f"'{name}' takes a path, which is stretched over the box, or a function of the box's width "
                        f"and height that answers one, not {value!r}")
    return value


class Cut(tuple):
    """Four radii clockwise from the top left, and ``shapes``, the shape each of those corners is cut to.

    A shape is a word of CSS's ``corner-shape`` or the number its
    ``superellipse()`` takes.
    """

    def __new__(cls, radii, shapes: tuple):
        made = super().__new__(cls, radii)
        made.shapes = shapes
        return made


def corner_shape(name: str, value) -> str | float | tuple:
    """The shape of an element's corners: one for all of them, or two to four clockwise from the top left."""
    four = shapes._four(name, shapes.corner_shapes(name, value))
    return four[0] if four.count(four[0]) == 4 else four


def fitted(path: _native.Path, width: float, height: float) -> _native.Path:
    """``path`` stretched until its own bounds lie on a box ``width`` by ``height`` whose corner is the origin."""
    left, top, wide, high = path.bounds()
    across = width / wide if wide > 0.0 else 1.0
    down = height / high if high > 0.0 else 1.0
    return path.transformed([across, 0.0, 0.0, down, -left * across, -top * down])


def of(placed, shape=None) -> _native.Path:
    """A placed element's outline, from its box's top left corner.

    It is ``shape`` in the element's box when one is given, else the shape
    the element declares, else the box with its corners rounded.
    """
    width, height = placed.place[2:4]
    if shape is None:
        shape = placed.own.get("border_shape")
    if shape is None:
        return outline(0.0, 0.0, width, height, corners(placed, width, height))
    if isinstance(shape, _native.Path):
        return fitted(shape, width, height)
    try:
        made = shape(width, height)
        if not isinstance(made, _native.Path):
            raise TypeError(f"a shape answers a path for a box's width and height, not {made!r}")
    except Exception as problem:
        raise about(problem, "border_shape")
    return made


def hole(path: _native.Path) -> _native.Path:
    """``path`` run the way that leaves it empty when it is added to a rectangle that holds it.

    Under the non-zero rule a subpath run against the one that holds it is
    a hole in it, and a rectangle runs the way of a positive area.
    """
    return path.reversed() if path.area() > 0.0 else path


def outline(x: float, y: float, width: float, height: float, radius=0.0) -> _native.Path:
    """A rectangle as a path, its corners rounded by one radius or four from the top left, or cut by a :class:`Cut`."""
    if isinstance(radius, Cut):
        return shapes.xywh(x, y, width, height, corner_radius=radius, corner_shape=radius.shapes)
    if isinstance(radius, tuple):
        if any(corner != 0.0 and corner != (0.0, 0.0) for corner in radius):
            return _native.Path.rounded_rect(x, y, width, height, radius)
    elif radius > 0.0:
        return _native.Path.rounded_rect(x, y, width, height, radius)
    return _native.Path.rect(x, y, width, height)


def corners(placed, width: float, height: float):
    """A placed element's corner radii in a box ``width`` by ``height``.

    A radius that is a share is one of the width across the corner and of
    the height down it. Radii too large for the box are all scaled down
    together until the two on every side fit it, as CSS scales them.
    """
    radii = placed.own.get("border_radius", 0.0)
    if isinstance(radii, tuple) and any(isinstance(radius, tuple) for radius in radii):
        radii = _radii((radius[0] * width, radius[0] * height) if isinstance(radius, tuple) else (radius, radius)
                       for radius in radii)
    cut = placed.own.get("corner_shape", "round")
    if cut != "round" and radii:
        listed = radii if isinstance(radii, tuple) else (radii,) * 4
        return Cut(_fitted(listed, width, height), cut if isinstance(cut, tuple) else (cut,) * 4)
    if not isinstance(radii, tuple):
        return max(0.0, min(radii, width / 2, height / 2))
    return _fitted(radii, width, height)


def _fitted(radii: tuple, width: float, height: float) -> tuple:
    """Four radii scaled down together until the two on every side fit it."""
    top_left, top_right, bottom_right, bottom_left = map(_pair, radii)
    fits = min((1.0, *(side / total for side, total in (
        (width, top_left[0] + top_right[0]), (width, bottom_left[0] + bottom_right[0]),
        (height, top_left[1] + bottom_left[1]), (height, top_right[1] + bottom_right[1])) if total > 0.0)))
    return tuple(tuple(max(0.0, part * fits) for part in radius) if isinstance(radius, tuple) else max(0.0, radius * fits)
                 for radius in radii)


def _pair(corner) -> tuple[float, float]:
    return corner if isinstance(corner, tuple) else (corner, corner)


def _radii(corners) -> float | tuple:
    """Four corners as radii: one number when they are one circle's, else four, each a number or a pair."""
    corners = tuple(across if across == down else (across, down) for across, down in corners)
    return corners[0] if corners.count(corners[0]) == 4 and not isinstance(corners[0], tuple) else corners


def inset(radii, top: float, right: float, bottom: float, left: float):
    """The radii of an outline that stands in from the one ``radii`` round, by a distance a side.

    As CSS rounds a box's padding edge, a corner gives up the distance of
    the side beside it in each direction: across, the left or right
    distance, and down, the top or bottom one. So where those differ the
    corner is a quarter of an ellipse.
    """
    if isinstance(radii, Cut):
        gives = [_gives(shape) for shape in radii.shapes]
        return Cut([(max(0.0, across - beside * give), max(0.0, down - above * give))
                    for (across, down), (beside, above), give in zip(
                        map(_pair, radii), ((left, top), (right, top), (right, bottom), (left, bottom)), gives)],
                   radii.shapes)
    if not isinstance(radii, tuple):
        if top == right == bottom == left:
            return max(0.0, radii - top)
        radii = (radii, radii, radii, radii)
    top_left, top_right, bottom_right, bottom_left = (_pair(corner) for corner in radii)
    return _radii((
        (max(0.0, top_left[0] - left), max(0.0, top_left[1] - top)),
        (max(0.0, top_right[0] - right), max(0.0, top_right[1] - top)),
        (max(0.0, bottom_right[0] - right), max(0.0, bottom_right[1] - bottom)),
        (max(0.0, bottom_left[0] - left), max(0.0, bottom_left[1] - bottom))))


def _gives(shape) -> float:
    """How much of a distance in from an outline a corner's radius gives up, for as much to lie between them there.

    A round corner gives up all of it. One cut flatter gives up less, and
    one cut squarer more, by where the corner crosses its diagonal.
    """
    curvature = shapes._curvature(shape)
    if abs(curvature) >= shapes.SHARP:
        return 0.0 if curvature < 0.0 else 1.0
    crosses = 0.5 ** (2.0 ** -abs(curvature))
    if curvature < 0.0:
        crosses = 1.0 - crosses
    return (math.sqrt(2.0) - 1.0) / (math.sqrt(2.0) * (1.0 - crosses))


def _spread(radius: float, by: float) -> float:
    """One radius of an outline ``by`` outside the one it rounds, or inside it when negative.

    Grown, a radius smaller than ``by`` grows by less, by ``by`` times
    ``1 + (radius / by - 1) ** 3``, as CSS grows a shadow's corners, so
    that a square corner stays square and a small one stays nearly so.
    """
    if by <= 0.0:
        return max(0.0, radius + by)
    if radius >= by:
        return radius + by
    return radius + by * (1.0 + (radius / by - 1.0) ** 3)


def grown(radii, by: float):
    """The radii of an outline ``by`` outside the one ``radii`` round, or inside it when negative.

    A square corner stays square however far its outline is grown.
    """
    if isinstance(radii, Cut):
        gives = [_gives(shape) for shape in radii.shapes]
        return Cut([(_spread(across, by * give), _spread(down, by * give))
                    for (across, down), give in zip(map(_pair, radii), gives)], radii.shapes)
    if isinstance(radii, tuple):
        return _radii((_spread(across, by), _spread(down, by)) for across, down in map(_pair, radii))
    return _spread(radii, by)


def uniform(radii) -> float | None:
    """The one radius of corners that are all one circle's, or ``None`` when they differ or are cut otherwise."""
    if isinstance(radii, Cut):
        return None
    if isinstance(radii, tuple):
        return radii[0] if radii.count(radii[0]) == 4 and not isinstance(radii[0], tuple) else None
    return radii
