"""Painting placed elements through the drawing verbs.

Each function draws on a :class:`~sigil.Graphics` whose origin is the top
left corner of the box being painted. Nothing here decides where a box is
or what it declares: it reads a :class:`~sigil.elements.Placed` and draws.
"""

from __future__ import annotations

from .. import _native
from ..draw import Graphics

__all__ = ["box", "outline", "subtree"]


def subtree(graphics: Graphics, placed, origin: tuple[float, float] = (0.0, 0.0)) -> None:
    """Paints an element and everything in it. ``origin`` is where the box it is in stands."""
    x, y, width, height = placed.bounds
    with graphics.state():
        graphics.translate(x - origin[0] + placed.offset[0], y - origin[1] + placed.offset[1])
        opacity = float(placed.element.own.get("opacity", 1.0))
        if opacity < 1.0:
            with graphics.layer(opacity=opacity):
                _own_then_children(graphics, placed, width, height)
        else:
            _own_then_children(graphics, placed, width, height)


def _own_then_children(graphics: Graphics, placed, width: float, height: float) -> None:
    element = placed.element
    with graphics.state():
        if element.painter is None:
            element.kind.paint(graphics, placed)
        else:
            element.painter(graphics, placed)
    if not placed.children:
        return
    here = placed.bounds[:2]
    # Children are painted back to front: by the depth the layout gave each,
    # and in the tree's order where depths are equal.
    children = placed.children
    if any(child.place.z for child in children):
        children = sorted(children, key=_depth)
    if getattr(placed.settings, "overflow", None) in ("hidden", "clip"):
        with graphics.layer(clip=outline(0.0, 0.0, width, height, _radius(element, width, height))):
            for child in children:
                subtree(graphics, child, here)
    else:
        for child in children:
            subtree(graphics, child, here)


def _depth(placed) -> float:
    return placed.place.z


def _radius(element, width: float, height: float) -> float:
    return max(0.0, min(float(element.own.get("border_radius", 0.0)), width / 2, height / 2))


def outline(x: float, y: float, width: float, height: float, radius: float = 0.0) -> _native.Path:
    """A rectangle as a path, its corners rounded when it has a radius."""
    if radius > 0.0:
        return _native.Path.rounded_rect(x, y, width, height, radius)
    return _native.Path.rect(x, y, width, height)


def box(graphics: Graphics, placed) -> None:
    """An element's box as it declares it: its ``fill``, then its border in ``border_color``.

    A border as wide on every side follows the box's rounded corners; an
    uneven one is a bar a side, square at the corners.
    """
    element = placed.element
    _, _, width, height = placed.bounds
    if width <= 0 or height <= 0:
        return
    radius = _radius(element, width, height)
    fill = element.own.get("fill")
    if fill is not None:
        graphics.no_stroke()
        graphics.fill(fill)
        graphics.path(outline(0.0, 0.0, width, height, radius))
    color = element.own.get("border_color")
    if color is None:
        return
    top, right, bottom, left = placed.border
    graphics.no_stroke()
    graphics.no_fill()
    if top == right == bottom == left:
        if top > 0.0:
            graphics.stroke(color)
            graphics.stroke_weight(top)
            graphics.path(outline(top / 2, top / 2, width - top, height - top, max(0.0, radius - top / 2)))
        return
    graphics.fill(color)
    for x, y, bar_width, bar_height in ((0.0, 0.0, width, top), (0.0, height - bottom, width, bottom),
                                        (0.0, top, left, height - top - bottom),
                                        (width - right, top, right, height - top - bottom)):
        if bar_width > 0.0 and bar_height > 0.0:
            graphics.path(_native.Path.rect(x, y, bar_width, bar_height))
