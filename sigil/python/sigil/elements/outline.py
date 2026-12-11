"""Outlines: a box's edge as a path, and the radii that round its corners.

Corner radii are one number when every corner is alike, or four clockwise
from the top left. Every function here takes either.
"""

from __future__ import annotations

from .. import _native

__all__ = ["corners", "grown", "inset", "outline", "uniform"]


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
