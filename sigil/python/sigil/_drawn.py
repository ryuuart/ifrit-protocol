"""A drawing as the input of a program: a maker or a composition as it is, and an image shown whole.

A composition is made of makers and other compositions, and an image is
neither: it has no pen and paints nothing. :func:`node` stands one up as a
maker, so whatever takes a drawing takes an image too.
"""

from __future__ import annotations

import weakref
from typing import TypeAlias

from ._native import Image
from .compositor import Composed, Node, Shown, _node, wanted

__all__ = ["Drawing", "Tile", "node", "tiled"]

#: What is filtered, masked, repeated or lit: a composition, an image, or a maker of pictures, such as a graphics,
#: a tree, a page or a world.
Drawing: TypeAlias = Node | Image | object


class Tile:
    """A drawing alone in a texture of its own, ``width`` by ``height`` units of it and ``density`` times as fine."""

    def __init__(self, drawing: Drawing, width: float, height: float, density: float):
        self.drawing = drawing
        self.width, self.height, self.density = width, height, density

    def _paint(self, painter) -> Image | Composed:
        if isinstance(self.drawing, Image):
            return self.drawing
        return Composed(painter.composition(self.drawing), self.width, self.height, self.density)

    def _wants(self, time: float) -> bool:
        return not isinstance(self.drawing, Image) and wanted(self.drawing, time)


#: Each tile some composition shows, by what it is a tile of, so that a drawing shown twice is one texture. A
#: tile holds its drawing, so no other object has the drawing's identity while the tile is here.
_tiles: weakref.WeakValueDictionary[tuple, Shown] = weakref.WeakValueDictionary()


def tiled(drawing: Drawing, width: float, height: float, density: float = 1.0) -> Shown:
    """A drawing in a texture of its own, the same one for as long as something shows it."""
    key = (id(drawing), width, height, density)
    shown = _tiles.get(key)
    if shown is None:
        shown = _tiles[key] = Shown(Tile(drawing, width, height, density))
    return shown


def node(drawing: Drawing) -> Node:
    """A drawing as a program's input."""
    if isinstance(drawing, Image):
        return tiled(drawing, float(drawing.width), float(drawing.height))
    return _node(drawing)
