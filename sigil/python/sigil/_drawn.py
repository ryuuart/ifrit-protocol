"""A drawing as the input of a program: a maker or a composition as it is, and an image shown whole.

A composition is made of makers and other compositions, and an image is
neither: it has no pen and paints nothing. :func:`node` stands one up as a
maker, so whatever takes a drawing takes an image too.
"""

from __future__ import annotations

from ._native import Image
from .compositor import Drawing, Node, _node, tiled

__all__ = ["node"]


def node(drawing: Drawing) -> Node:
    """A drawing as a program's input."""
    if isinstance(drawing, Image):
        return tiled(drawing, float(drawing.width), float(drawing.height))
    return _node(drawing)
