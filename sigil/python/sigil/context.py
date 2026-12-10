"""What a sketch is given.

A running sketch finds a :class:`Context` on itself as ``self.context``
before its ``setup`` runs. The context only holds its parts; each part is
a class of its own that works with no sketch at all.
"""

from __future__ import annotations

from .clock import Clock
from .draw import Graphics
from .keys import Keys
from .pointer import Pointer
from .size import Size

__all__ = ["Context"]


class Context:
    """The clock, the input, the frame's size and the canvas lent for drawing."""

    def __init__(self, clock: Clock, pointer: Pointer, keys: Keys, size: Size, canvas: Graphics):
        self.clock = clock
        self.pointer = pointer
        self.keys = keys
        self.size = size
        #: A frame-sized graphics, wiped before each ``draw``; what ``draw``
        #: shows when it returns nothing.
        self.canvas = canvas
