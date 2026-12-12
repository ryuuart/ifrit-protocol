"""Outlines: the edge of an element as a path.

An element's outline is its box with the corners rounded, unless it
declares a ``shape``. A shape is a path, which is stretched until its own
bounds lie on the box, or a function of the box's width and height that
answers the path, for an outline that is more than a stretch. Either way
the path is written from the box's top left corner.

Corner radii are one number when every corner is alike, or four clockwise
from the top left. Every function here that takes radii takes either.
"""

from __future__ import annotations

from .. import _native

__all__ = ["corners", "fitted", "grown", "hole", "inset", "of", "outline", "shape", "uniform"]


def shape(name: str, value):
    """A shape as it is written: a path, or a function of a box's width and height that answers one."""
    if not isinstance(value, _native.Path) and not callable(value):
        raise TypeError(f"'{name}' takes a path, which is stretched over the box, or a function of the box's width "
                        f"and height that answers one, not {value!r}")
    return value


def fitted(path: _native.Path, width: float, height: float) -> _native.Path:
    """``path`` stretched until its own bounds lie on a box ``width`` by ``height`` whose corner is the origin."""
    left, top, right, bottom = path.bounds()
    across = width / (right - left) if right > left else 1.0
    down = height / (bottom - top) if bottom > top else 1.0
    return path.transformed([across, 0.0, 0.0, down, -left * across, -top * down])


def of(placed, shape=None) -> _native.Path:
    """A placed element's outline, from its box's top left corner.

    It is ``shape`` in the element's box when one is given, else the shape
    the element declares, else the box with its corners rounded.
    """
    _, _, width, height = placed.bounds
    if shape is None:
        shape = placed.element.own.get("shape")
    if shape is None:
        return outline(0.0, 0.0, width, height, corners(placed.element, width, height))
    if isinstance(shape, _native.Path):
        return fitted(shape, width, height)
    made = shape(width, height)
    if not isinstance(made, _native.Path):
        raise TypeError(f"a shape answers a path for a box's width and height, not {made!r}")
    return made


def hole(path: _native.Path) -> _native.Path:
    """``path`` run the way that leaves it empty when it is added to a rectangle that holds it.

    Under the non-zero rule a subpath run against the one that holds it is
    a hole in it, and a rectangle runs the way of a positive area.
    """
    return path.reversed() if path.area() > 0.0 else path


def outline(x: float, y: float, width: float, height: float, radius=0.0) -> _native.Path:
    """A rectangle as a path, its corners rounded by one radius or by four clockwise from the top left."""
    if isinstance(radius, tuple):
        if any(radius):
            return _native.Path.rounded_rect(x, y, width, height, radius)
    elif radius > 0.0:
        return _native.Path.rounded_rect(x, y, width, height, radius)
    return _native.Path.rect(x, y, width, height)


def corners(element, width: float, height: float):
    """An element's corner radii in a box ``width`` by ``height``.

    Radii too large for the box are all scaled down together until the two
    on every side fit it, as CSS scales them.
    """
    radii = element.own.get("border_radius", 0.0)
    if not isinstance(radii, tuple):
        return max(0.0, min(radii, width / 2, height / 2))
    top_left, top_right, bottom_right, bottom_left = radii
    fits = min(1.0, *(side / total for side, total in (
        (width, top_left + top_right), (width, bottom_left + bottom_right),
        (height, top_left + bottom_left), (height, top_right + bottom_right)) if total > 0.0))
    return tuple(max(0.0, radius * fits) for radius in radii)


def inset(radii, top: float, right: float, bottom: float, left: float):
    """The radii of an outline that stands in from the one ``radii`` round, by a distance a side.

    A corner gives up the larger of the two distances beside it.
    """
    if not isinstance(radii, tuple):
        if top == right == bottom == left:
            return max(0.0, radii - top)
        radii = (radii, radii, radii, radii)
    top_left, top_right, bottom_right, bottom_left = radii
    return (max(0.0, top_left - max(top, left)), max(0.0, top_right - max(top, right)),
            max(0.0, bottom_right - max(bottom, right)), max(0.0, bottom_left - max(bottom, left)))


def grown(radii, by: float):
    """The radii of an outline ``by`` outside the one ``radii`` round, or inside it when negative.

    A square corner stays square however far its outline is grown.
    """
    if isinstance(radii, tuple):
        return tuple(max(0.0, radius + by) if radius > 0.0 else 0.0 for radius in radii)
    return max(0.0, radii + by) if radii > 0.0 else 0.0


def uniform(radii) -> float | None:
    """The one radius of corners that are all alike, or ``None`` when they differ."""
    if isinstance(radii, tuple):
        return radii[0] if radii.count(radii[0]) == 4 else None
    return radii
