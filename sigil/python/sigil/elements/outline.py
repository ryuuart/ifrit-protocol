"""Outlines: the edge of an element as a path.

An element's outline is its box with the corners rounded, unless it
declares a ``shape``. A shape is a path, which is stretched until its own
bounds lie on the box, or a function of the box's width and height that
answers the path, for an outline that is more than a stretch. Either way
the path is written from the box's top left corner.

Corner radii are one number when every corner is alike, or four clockwise
from the top left. Each of the four is a number, for a corner that is a
quarter of a circle, or ``(across, down)``, for a quarter of an ellipse.
Every function here that takes radii takes any of these.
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
        shape = placed.own.get("shape")
    if shape is None:
        return outline(0.0, 0.0, width, height, corners(placed, width, height))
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
        if any(corner != 0.0 and corner != (0.0, 0.0) for corner in radius):
            return _native.Path.rounded_rect(x, y, width, height, radius)
    elif radius > 0.0:
        return _native.Path.rounded_rect(x, y, width, height, radius)
    return _native.Path.rect(x, y, width, height)


def corners(placed, width: float, height: float):
    """A placed element's corner radii in a box ``width`` by ``height``.

    Radii too large for the box are all scaled down together until the two
    on every side fit it, as CSS scales them.
    """
    radii = placed.own.get("border_radius", 0.0)
    if not isinstance(radii, tuple):
        return max(0.0, min(radii, width / 2, height / 2))
    top_left, top_right, bottom_right, bottom_left = radii
    fits = min(1.0, *(side / total for side, total in (
        (width, top_left + top_right), (width, bottom_left + bottom_right),
        (height, top_left + bottom_left), (height, top_right + bottom_right)) if total > 0.0))
    return tuple(max(0.0, radius * fits) for radius in radii)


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
    if isinstance(radii, tuple):
        return _radii((_spread(across, by), _spread(down, by)) for across, down in map(_pair, radii))
    return _spread(radii, by)


def uniform(radii) -> float | None:
    """The one radius of corners that are all one circle's, or ``None`` when they differ."""
    if isinstance(radii, tuple):
        return radii[0] if radii.count(radii[0]) == 4 and not isinstance(radii[0], tuple) else None
    return radii
