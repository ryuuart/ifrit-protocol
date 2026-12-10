"""Layouts: where mounted elements go.

A composer reconciles descriptions and paints; it does not decide where
anything stands. That is a :class:`Layout`'s work, and the set is open:
:class:`BoxLayout`, CSS's flex, grid and block boxes over Taffy, is one
written against the interface, and a layout that places by another rule
(a ring, a packing, a solver of constraints, positions read from data) is
another. A composer is given the layout it uses when it is made.

A layout is told what the composer mounts, restates, reorders and lets
go, and when asked to :meth:`~Layout.arrange` gives every mounted element
a :class:`Place`. A place is a rectangle because that is what painting on
a surface reads; a layout that knows more about where an element stands
(a depth, a turn, a transform) gives a place that also says so, for a
kind or a sketch that reads it.
"""

from __future__ import annotations

from dataclasses import dataclass

from .. import _native

__all__ = ["BoxLayout", "Layout", "Place"]

_NO_EDGES = (0.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True)
class Place:
    """Where a layout put an element: its box from the corner of the box it is in.

    ``padding`` and ``border`` are how far the element's content stands in
    from each side, as ``(top, right, bottom, left)``. A layout with no
    such notion leaves them zero.
    """

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    padding: tuple[float, float, float, float] = _NO_EDGES
    border: tuple[float, float, float, float] = _NO_EDGES


class Layout:
    """What a composer asks of whatever places its elements.

    The composer calls the first five as the mounted tree changes, so a
    layout that keeps a structure of its own keeps it in step, and one
    that works the tree out afresh each time ignores them. Each is given
    the :class:`~sigil.elements.Placed` concerned: its ``element`` is the
    description, with the layout declarations in ``element.layout`` and
    the kind's own in ``element.own``; its ``children`` and ``parent`` are
    the mounted tree; ``placed.handle`` is the layout's to keep whatever
    it needs there.
    """

    def mounted(self, placed) -> None:
        """An element was mounted. Its description is stated next."""

    def stated(self, placed, before) -> None:
        """An element's description changed from ``before``, which is ``None`` for one just mounted."""

    def ordered(self, placed) -> None:
        """An element's children are now ``placed.children``, in that order."""

    def remeasure(self, placed) -> None:
        """The size of an element's own content changed: what its kind's ``measure`` answers is not what it was."""

    def released(self, placed) -> None:
        """An element was let go. Everything in it was let go before it."""

    def arrange(self, root, width: float, height: float) -> None:
        """Gives ``root`` and every element in it a :class:`Place`, as ``placed.place``, on a surface this size.

        The size of an element's own content is its kind's to say:
        ``placed.element.kind.measure(placed, ...)``, for a kind that is
        ``measured``.
        """
        raise NotImplementedError


class BoxLayout(Layout):
    """CSS's boxes: flex containers, grids and blocks, laid out by Taffy.

    It reads every declaration in ``element.layout``, which are CSS's box
    properties as CSS text, and keeps one Taffy box an element, changing
    only what a description changed.
    """

    def __init__(self):
        self._boxes = _native.Boxes()
        self._placed: dict[int, object] = {}

    def mounted(self, placed) -> None:
        placed.handle = self._boxes.create()
        self._placed[placed.handle] = placed
        if placed.element.kind.measured:
            self._boxes.set_content(placed.handle, placed.handle)

    def stated(self, placed, before) -> None:
        declared = placed.element.layout
        was = {} if before is None else before.layout
        for name in was.keys() - declared.keys():
            self._boxes.reset(placed.handle, name.replace("_", "-"))
        for name, value in declared.items():
            if was.get(name) != value:
                self._boxes.set(placed.handle, name.replace("_", "-"), value)

    def ordered(self, placed) -> None:
        self._boxes.set_children(placed.handle, [child.handle for child in placed.children])

    def remeasure(self, placed) -> None:
        self._boxes.mark(placed.handle)

    def released(self, placed) -> None:
        del self._placed[placed.handle]
        self._boxes.remove(placed.handle)

    def arrange(self, root, width: float, height: float) -> None:
        self._boxes.compute(root.handle, width, height, self._measure)
        self._read(root)

    def _measure(self, handle: int, known_width, known_height, width: float, height: float) -> tuple[float, float]:
        placed = self._placed[handle]
        return placed.element.kind.measure(placed, known_width, known_height, width, height)

    def _read(self, placed) -> None:
        box, padding, border = self._boxes.placed(placed.handle)
        placed.place = Place(*box, padding, border)
        for child in placed.children:
            self._read(child)
