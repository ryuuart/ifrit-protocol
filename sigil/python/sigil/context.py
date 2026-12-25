"""What a sketch is given.

A running sketch finds a :class:`Context` on itself as ``self.context``
before its ``setup`` runs. The context only holds its parts; each part is
a class of its own that works with no sketch at all.
"""

from __future__ import annotations

from .clock import Clock
from .draw import Graphics
from .elements.tree import Tree
from .keys import Keys
from .pointer import Pointer
from .size import Size

__all__ = ["Context"]

# What the surface of the sketch's tree is: one cell as large as itself, so
# that the element described fills the frame, as a tree's own background does,
# whatever the element holds and unless it says how large it is.
_ONE_CELL = {"display": "grid", "grid_template_columns": "100%", "grid_template_rows": "100%"}


class Context:
    """The clock, the input, the frame's size, and the canvas and the tree lent for showing something."""

    def __init__(self, clock: Clock, pointer: Pointer, keys: Keys, size: Size, canvas: Graphics):
        self.clock = clock
        self.pointer = pointer
        self.keys = keys
        self.size = size
        #: A frame-sized graphics, wiped before each ``draw``; what ``draw``
        #: shows when it returns nothing.
        self.canvas = canvas
        # The tree lent, once it was asked for.
        self._tree: Tree | None = None

    @property
    def tree(self) -> Tree:
        """The tree a description that ``setup`` or ``draw`` returns is rendered into, as large as the frame.

        It is made the first time it is asked for and is the same one from
        then on. The one element it is given fills the frame unless it
        says how large it is, and states what is so of everything: the
        background, the colour and the type, the stylesheet, the variables.
        """
        if self._tree is None:
            self._tree = Tree(*self.size, **_ONE_CELL)
        return self._tree

    def _described(self) -> Tree | None:
        """The tree where a description stands in it, making none to find out."""
        return None if self._tree is None or self._tree.root is None else self._tree

    def _renew(self) -> None:
        """Has all that the tree shows placed and drawn anew, where a description stands in it."""
        if self._described() is not None:
            self.tree._renew()

    def _resize(self, size: Size) -> None:
        """Makes the frame another size: the canvas a new one, the tree the same one with what it holds laid out again."""
        self.size = size
        self.canvas = Graphics(*size)
        if self._tree is not None:
            self._tree.resize(*size)
