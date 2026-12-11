"""Painting placed elements through the drawing verbs.

Each function draws on a :class:`~sigil.Graphics` whose origin is the top
left corner of the box being painted. Nothing here decides where a box is
or what it declares: it reads a :class:`~sigil.elements.Placed` and draws.

An element is painted in this order, each step over the one before:

1. the shadows its box casts outward;
2. its fill;
3. the shadows cast into it;
4. its border;
5. its own content, which is its kind's: text, an image, a canvas;
6. what it holds, back to front.

The first four are :func:`box`, which a kind's own painting starts with.
The whole is painted where the element's transform puts it and, when it
is faded, blended or blurred, apart as one group.
"""

from __future__ import annotations

from .. import _native
from ..draw import Graphics
from ..geometry import coefficients
from . import fill as fills
from . import shadow as shadows
from . import transform
from .outline import corners, inset, outline

__all__ = ["box", "clips", "content_outline", "outline", "shown", "subtree"]


def shown(placed) -> bool:
    """Whether an element is painted at all: one its layout leaves out of the picture is not, nor what it holds."""
    return getattr(placed.settings, "display", None) != "none"


def subtree(graphics: Graphics, placed, origin: tuple[float, float] = (0.0, 0.0)) -> None:
    """Paints an element and everything in it. ``origin`` is where the box it is in stands."""
    if not shown(placed):
        return
    own = placed.element.own
    opacity = own.get("opacity", 1.0)
    if opacity <= 0.0:
        return
    x, y, width, height = placed.bounds
    with graphics.state():
        graphics.translate(x - origin[0] + placed.offset[0], y - origin[1] + placed.offset[1])
        moved = transform.matrix(own, width, height)
        if moved is not None:
            graphics.apply(moved)
        blend, blur = own.get("blend", "normal"), own.get("blur", 0.0)
        if opacity < 1.0 or blend != "normal" or blur > 0.0:
            with graphics.layer(opacity=min(opacity, 1.0), blend=blend, blur=blur or None):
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
    if clips(placed):
        with graphics.layer(clip=outline(0.0, 0.0, width, height, corners(element, width, height))):
            for child in children:
                subtree(graphics, child, here)
    else:
        for child in children:
            subtree(graphics, child, here)


def clips(placed) -> bool:
    """Whether what an element holds is cut to its box."""
    return getattr(placed.settings, "overflow", None) in ("hidden", "clip")


def _depth(placed) -> float:
    return placed.place.z


def content_outline(placed) -> _native.Path:
    """The room inside an element's border and padding as a path, rounded as far as the box's corners reach in."""
    _, _, width, height = placed.bounds
    x, y, inner_width, inner_height = placed.inner
    edges = [border + padding for border, padding in zip(placed.border, placed.padding)]
    return outline(x, y, inner_width, inner_height, inset(corners(placed.element, width, height), *edges))


def box(graphics: Graphics, placed) -> None:
    """An element's box as it declares it: the shadows it casts, its ``fill``, and its border in ``border_color``.

    A border follows the box's rounded corners on both its edges: the
    outer is the box's own outline and the inner stands in from it by the
    border's width on each side.
    """
    element = placed.element
    own = element.own
    _, _, width, height = placed.bounds
    if width <= 0 or height <= 0:
        return
    radius = corners(element, width, height)
    cast = own.get("box_shadow", ())
    if cast:
        shadows.cast(graphics, cast, width, height, radius)
    fill = own.get("fill")
    if fill is not None:
        paint, placing = fills.laid(fill, width, height)
        if placing is None:
            graphics.no_stroke()
            graphics.fill(paint)
            graphics.path(outline(0.0, 0.0, width, height, radius))
        else:
            # A paint with a placing of its own is recorded with it: the
            # outline stays where the box is and only the paint is moved.
            graphics.picture.fill(outline(0.0, 0.0, width, height, radius), paint, coefficients(graphics.transform),
                                  False, coefficients(placing))
    top, right, bottom, left = placed.border
    if cast:
        shadows.cast_inset(graphics, cast, (left, top, width - left - right, height - top - bottom),
                           inset(radius, top, right, bottom, left))
    color = own.get("border_color")
    if color is None:
        return
    graphics.no_stroke()
    graphics.no_fill()
    if top == right == bottom == left:
        if top > 0.0:
            graphics.stroke(color)
            graphics.stroke_weight(top)
            half = top / 2
            graphics.path(outline(half, half, width - top, height - top, inset(radius, half, half, half, half)))
        return
    if max(top, right, bottom, left) <= 0.0:
        return
    # An uneven border is everything between the box's outline and the
    # outline of what the border surrounds, which runs the other way round
    # so that the non-zero rule leaves it empty.
    ring = outline(0.0, 0.0, width, height, radius)
    across, down = width - left - right, height - top - bottom
    if across > 0.0 and down > 0.0:
        ring.extend(outline(left, top, across, down, inset(radius, top, right, bottom, left)).reversed())
    graphics.fill(color)
    graphics.path(ring)
