"""Paint laid against the box it fills, worked out from the size of the box when it is painted."""

from __future__ import annotations

from .geometry import Transform

__all__ = ["Laid", "laid"]


class Laid:
    """A fill worked out against the box it fills.

    :meth:`lay` is given the box's width and height, with the colour of the
    element it is part of where there is one, and answers what a graphics
    fills with, and the transform that places that paint in the box when it
    needs one.
    """

    def lay(self, width: float, height: float, ink: object = None) -> tuple[object, Transform | None]:
        raise NotImplementedError


def laid(fill, width: float, height: float, ink: object = None) -> tuple[object, Transform | None]:
    """What a box ``width`` by ``height`` is filled with, and the transform placing that paint when it has one.

    A :class:`Laid` fill is laid against the box and a function is asked
    for the box's size; anything else is a paint already.
    """
    if isinstance(fill, Laid):
        return fill.lay(width, height, ink)
    if callable(fill):
        return (fill(width, height), None)
    return (fill, None)
