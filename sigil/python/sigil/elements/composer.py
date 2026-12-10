"""The composer: where a description is mounted, laid out and painted.

A :class:`Composer` keeps one :class:`Placed` for every element of the
last description. Describing again changes only what differs: a child with
a key is the same child wherever it moves, one without is the next of its
kind, and what is no longer described is let go. Laying out gives each
its rectangle; painting walks them in order. What an element is, the
composer asks of the element's :class:`~sigil.elements.Kind`.
"""

from __future__ import annotations

from typing import Iterator

from .. import _native
from .. import text as typesetting
from ..draw import Graphics
from ..reconcile import pair
from . import paint as painting
from .element import Element, box
from .kind import TEXT
from .style import ROOT

__all__ = ["Composer", "Placed"]

_NOWHERE = (0.0, 0.0, 0.0, 0.0)


class Placed:
    """An element where the composer mounted it, and after layout where it stands.

    A placed element outlives the description it came from: the next
    description that has the same child at the same place, or with the same
    key, changes this one and makes no other.
    """

    __slots__ = ("element", "parent", "children", "offset", "inherited", "depends", "state",
                 "_composer", "_node", "_box", "_padding", "_border", "_origin")

    def __init__(self, composer: "Composer", node: int, element: Element, parent: "Placed | None"):
        #: The description this was last given.
        self.element = element
        self.parent = parent
        self.children: list[Placed] = []
        #: How far, across and down, the element and everything in it is
        #: painted from where layout put it. It lasts until the tree is
        #: described again.
        self.offset = (0.0, 0.0)
        #: The type and ink in force here: what the element states, over
        #: what the element it is in has.
        self.inherited: dict = {}
        #: What the element's kind last said its content's size depends on.
        self.depends: object = None
        #: The kind's own workings for this element, emptied when
        #: :attr:`depends` changes.
        self.state: dict = {}
        self._composer = composer
        self._node = node
        self._box = self._padding = self._border = _NOWHERE
        self._origin = (0.0, 0.0)

    @property
    def key(self):
        return self.element.key

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the element's box, border included, on the composer's surface."""
        self._composer.lay_out()
        return (self._origin[0], self._origin[1], self._box[2], self._box[3])

    @property
    def padding(self) -> tuple[float, float, float, float]:
        """The padding layout resolved, as ``(top, right, bottom, left)``."""
        self._composer.lay_out()
        return self._padding

    @property
    def border(self) -> tuple[float, float, float, float]:
        """The border widths layout resolved, as ``(top, right, bottom, left)``."""
        self._composer.lay_out()
        return self._border

    @property
    def inner(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the room inside the border and padding, from the box's own corner.

        This is the rectangle a kind paints its content in.
        """
        _, _, width, height = self.bounds
        (pad_top, pad_right, pad_bottom, pad_left), (top, right, bottom, left) = self._padding, self._border
        return (left + pad_left, top + pad_top,
                max(0.0, width - left - pad_left - right - pad_right),
                max(0.0, height - top - pad_top - bottom - pad_bottom))

    @property
    def content(self) -> tuple[float, float, float, float]:
        """``(x, y, width, height)`` of the room inside the border and padding, on the composer's surface."""
        x, y, width, height = self.inner
        return (self._origin[0] + x, self._origin[1] + y, width, height)

    @property
    def ink(self):
        """What the element's text is painted in: its own ink, or that of the element it is in."""
        return self.inherited["ink"]

    @property
    def text(self) -> typesetting.Layout | None:
        """A text element's text as it is set at the width layout gave it: its lines and every glyph."""
        if self.element.kind is not TEXT:
            return None
        return TEXT.set(self, self.inner[2])

    def set(self, *, content=None, **declared) -> None:
        """States declarations of this element anew where it is mounted, with no new description.

        The element keeps its children and its place; ``None`` takes a
        declaration back, and ``content`` replaces what the element shows,
        such as a text's string. This is how a tree described once is
        changed afterwards. A later description of the whole tree states
        everything again, this element included.
        """
        self._composer._restate(self, self.element.restated(content=content, **declared))

    def paint_own(self, graphics: Graphics) -> None:
        """Paints the element's own box as its kind does, with the box's top left corner at the origin.

        This is what an element with no ``paint`` of its own is painted
        by, so a ``paint`` function calls it to add to the usual painting
        and leaves it out to replace it.
        """
        self.element.kind.paint(graphics, self)

    def __repr__(self) -> str:
        return f"<placed {self.element!r}>"


class Composer:
    """A surface ``width`` by ``height`` that a description is mounted on, laid out in and painted from.

    ``declared`` are declarations of the surface itself, which is a box
    that stacks the described tree downward: its ``padding``, its ``fill``,
    the ``ink`` and type everything is set in unless it says otherwise.
    """

    def __init__(self, width: float, height: float, **declared):
        self.width = float(width)
        self.height = float(height)
        # Refused here, where they were written, if a box cannot declare them.
        box(**declared)
        self._declared = declared
        self._boxes = _native.Boxes()
        self._root: Placed | None = None
        self._by_node: dict[int, Placed] = {}
        self._by_key: dict = {}
        self._stale = True

    def resize(self, width: float, height: float) -> None:
        self.width, self.height = float(width), float(height)
        if self._root is not None:
            self._root.set(width=self.width, height=self.height)

    # -- description to boxes ------------------------------------------

    def render(self, tree) -> None:
        """Makes what is mounted match a description, changing only what differs."""
        surface = box(tree, **{"width": self.width, "height": self.height, **self._declared})
        self._root = self._reconcile(None, [] if self._root is None else [self._root], [surface], ROOT)[0]
        for placed in self._walk(self._root):
            placed.offset = (0.0, 0.0)
        self._index()

    def _index(self) -> None:
        self._by_key = {}
        for placed in self._walk(self._root):
            if placed.key is not None:
                self._by_key.setdefault(placed.key, placed)
        self._stale = True

    def _reconcile(self, parent: Placed | None, old: list[Placed], new: list[Element], inherited: dict) -> list[Placed]:
        was, left = pair(old, new, lambda placed: _identity(placed.element), _identity)
        for placed in left:
            self._release(placed)
        result = []
        for element, placed in zip(new, was):
            if placed is None:
                placed = Placed(self, self._boxes.create(), element, parent)
                self._by_node[placed._node] = placed
                self._describe(placed, None, element, inherited)
            else:
                before, placed.element = placed.element, element
                self._describe(placed, before, element, inherited)
            result.append(placed)
        return result

    def _restate(self, placed: Placed, element: Element) -> None:
        """States one mounted element anew, leaving what it holds mounted as it is.

        What is in it is not described again, so a change made to one of
        them earlier stands; each only takes the type and ink that now
        reach it.
        """
        if self._by_node.get(placed._node) is not placed:
            raise ValueError("this element is no longer mounted: a later description left it out")
        before, placed.element = placed.element, element
        self._state(placed, before, element, ROOT if placed.parent is None else placed.parent.inherited)
        for inside in self._walk(placed):
            if inside is not placed:
                self._state(inside, inside.element, inside.element, inside.parent.inherited)
        self._index()

    def _describe(self, placed: Placed, before: Element | None, element: Element, inherited: dict) -> None:
        """Brings a placed element and what it holds up to its new description."""
        self._state(placed, before, element, inherited)
        children = self._reconcile(placed, placed.children, list(element.children), placed.inherited)
        if [child._node for child in children] != [child._node for child in placed.children]:
            self._boxes.set_children(placed._node, [child._node for child in children])
        placed.children = children

    def _state(self, placed: Placed, before: Element | None, element: Element, inherited: dict) -> None:
        """Brings a placed element's own box, type and measured content up to a description."""
        node = placed._node
        stated = {} if before is None else before.layout
        for name in stated.keys() - element.layout.keys():
            self._boxes.reset(node, name.replace("_", "-"))
        for name, value in element.layout.items():
            if stated.get(name) != value:
                self._boxes.set(node, name.replace("_", "-"), value)

        placed.inherited = {**inherited, **element.inherited} if element.inherited else inherited
        kind = element.kind
        if kind.measured:
            if before is None:
                self._boxes.set_content(node, node)
            depends = kind.depends(placed)
            if before is None or depends != placed.depends:
                placed.depends, placed.state = depends, {}
                self._boxes.mark(node)

    def _release(self, placed: Placed) -> None:
        for child in placed.children:
            self._release(child)
        del self._by_node[placed._node]
        self._boxes.remove(placed._node)

    def _walk(self, placed: Placed) -> Iterator[Placed]:
        yield placed
        for child in placed.children:
            yield from self._walk(child)

    # -- boxes to rectangles -------------------------------------------

    def lay_out(self) -> None:
        """Gives every element its rectangle, if the description changed since they were last given."""
        if not self._stale or self._root is None:
            return
        self._stale = False
        self._boxes.compute(self._root._node, self.width, self.height, self._measure)
        self._place(self._root, 0.0, 0.0)

    def _place(self, placed: Placed, left: float, top: float) -> None:
        placed._box, placed._padding, placed._border = self._boxes.placed(placed._node)
        placed._origin = (left + placed._box[0], top + placed._box[1])
        for child in placed.children:
            self._place(child, *placed._origin)

    def _measure(self, node: int, known_width, known_height, width: float, height: float) -> tuple[float, float]:
        placed = self._by_node[node]
        return placed.element.kind.measure(placed, known_width, known_height, width, height)

    # -- rectangles to a picture ---------------------------------------

    def _paint(self, painter) -> _native.Picture:
        return self.paint()

    def paint(self) -> _native.Picture:
        """What is mounted as a picture, every element painted where it stands."""
        graphics = Graphics(self.width, self.height)
        if self._root is not None:
            self.lay_out()
            painting.subtree(graphics, self._root)
        return graphics.finish()

    def picture(self, tree=None) -> _native.Picture:
        """Renders a description if one is given, and paints what is mounted."""
        if tree is not None:
            self.render(tree)
        return self.paint()

    # -- asking where things are ---------------------------------------

    @property
    def root(self) -> Placed | None:
        """The surface itself as a placed element, whose children are the described tree."""
        return self._root

    def find(self, key) -> Placed | None:
        """The element with a key, the first in the tree's order when several have it."""
        return self._by_key.get(key)

    def bounds(self, key) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the element with a key."""
        placed = self.find(key)
        return None if placed is None else placed.bounds

    def hit(self, x: float, y: float) -> Placed | None:
        """The topmost element with a key whose box holds a point, as the elements are painted."""
        if self._root is None:
            return None
        self.lay_out()
        return self._hit(self._root, x, y)

    def _hit(self, placed: Placed, x: float, y: float) -> Placed | None:
        x, y = x - placed.offset[0], y - placed.offset[1]
        for child in reversed(placed.children):
            found = self._hit(child, x, y)
            if found is not None:
                return found
        left, top = placed._origin
        inside = left <= x < left + placed._box[2] and top <= y < top + placed._box[3]
        return placed if inside and placed.key is not None else None

    def __len__(self) -> int:
        """How many elements are mounted, the surface among them."""
        return len(self._by_node)


def _identity(element: Element) -> tuple[bool, object]:
    """Who a described child is: its kind and key, or its kind alone."""
    return (False, element.kind) if element.key is None else (True, (element.kind, element.key))
