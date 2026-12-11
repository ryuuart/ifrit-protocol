"""Painting what a sketch's ``draw`` returned.

``draw`` returns a maker, or a composition whose layers are makers. A
:class:`Painter` asks each maker in it for what it makes at one time on
the clock: a graphics gives its picture, a page is laid out and painted
at that time (so its CSS transitions run on the sketch's clock), a world
gives its scene with everything it wears painted too. Each maker is
painted once however often it is shown, and the composition comes back
with every maker replaced by a surface under a name, which is what the
compositor and a frame's transcript read.

A maker shown inside another (a graphics on a page, a page worn by a
world) is painted when the one that shows it is. A composition shown in a
drawing is composed then too: its makers are painted, and it becomes a
surface under a name of its own, made at the size it is shown at. A maker
that would show itself, directly or through others, is refused.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from typing import Iterator

from . import _native
from . import compositor as composition

__all__ = ["Painter"]

# The painters at work, innermost last, so that a maker shown inside a
# page finds the painter painting the page.
_working: list["Painter"] = []


class Painter:
    """Paints makers at ``time`` seconds on the clock, for a frame of ``scale`` pixels a unit."""

    def __init__(self, time: float = 0.0, scale: float = 1.0, *, canvas=None):
        self.time = float(time)
        self.scale = float(scale)
        #: What each maker shown in the composition made, by its name.
        self.surfaces: dict[str, object] = {}
        self._canvas = canvas
        self._painted: dict[int, object] = {}
        self._named: dict[int, str] = {}
        self._contents: dict[int, object] = {}
        self._composed: dict[tuple, str] = {}
        self._kept: list = []
        self._open: list = []

    @staticmethod
    def current(time: float = 0.0) -> "Painter":
        """The painter at work, or a new one at ``time`` when none is."""
        return _working[-1] if _working else Painter(time)

    @staticmethod
    def at_work() -> "Painter | None":
        """The painter at work, when one is."""
        return _working[-1] if _working else None

    @contextmanager
    def _at_work(self) -> Iterator[None]:
        _working.append(self)
        try:
            yield
        finally:
            _working.remove(self)

    def composition(self, product) -> composition.Node:
        """The composition ``product`` stands for, with every maker in it painted and named."""
        with self._at_work():
            return self._lower(composition._node(product))

    def _lower(self, node: composition.Node) -> composition.Node:
        if isinstance(node, composition.Shown):
            return composition.Source(self.name(node.maker))
        if isinstance(node, composition.Stack):
            return replace(node, layers=tuple(replace(item, node=self._lower(item.node)) for item in node.layers))
        if isinstance(node, composition.Shader):
            return replace(node, inputs=tuple(self._lower(item) for item in node.inputs))
        if isinstance(node, composition.Blur):
            return replace(node, input=self._lower(node.input))
        return node

    def name(self, maker) -> str:
        """The name what ``maker`` made goes by among :attr:`surfaces`, painting it if it is not yet."""
        named = self._named.get(id(maker))
        if named is not None:
            return named
        surface = self.paint(maker)
        named = "canvas" if maker is self._canvas else self._fresh(type(maker).__name__.lower())
        self._named[id(maker)] = named
        self.surfaces[named] = surface
        return named

    def _fresh(self, kind: str) -> str:
        """A name no surface has yet: the kind, numbered from the second of it on."""
        named, count = kind, 1
        while named in self.surfaces:
            count += 1
            named = f"{kind} {count}"
        return named

    def show(self, shown, width: float, height: float) -> str:
        """The name of the surface a composition makes at ``width`` by ``height`` units.

        The makers in it are painted and it is entered among
        :attr:`surfaces` the first time; the same composition shown again
        at the same size is the same surface.
        """
        if not (width > 0.0 and height > 0.0):
            raise ValueError(f"a composition is shown at a size, and {width:g} by {height:g} is none")
        with self._at_work():
            lowered = self._lower(composition._node(shown))
        key = (lowered, float(width), float(height))
        named = self._composed.get(key)
        if named is None:
            named = self._composed[key] = self._fresh("composition")
            self.surfaces[named] = composition.Composed(*key)
        return named

    def paint(self, maker):
        """What ``maker`` makes at this painter's time: a picture, an image, or a world's staged scene."""
        key = id(maker)
        if key in self._painted:
            return self._painted[key]
        if any(maker is open_maker for open_maker in self._open):
            raise ValueError(f"a {type(maker).__name__.lower()} is shown inside itself, "
                             "through the makers that show it: a maker cannot be its own input")
        self._open.append(maker)
        try:
            with self._at_work():
                painted = maker._paint(self)
        finally:
            self._open.pop()
        self._painted[key] = painted
        # Kept so that no other object takes the same id while this painter remembers it.
        self._kept.append(maker)
        return painted

    def content(self, maker) -> _native.Picture | _native.Image:
        """What ``maker`` makes as a picture or an image, for another maker to show.

        A world is rendered there and then, at its own scale on top of
        this painter's.
        """
        key = id(maker)
        if key not in self._contents:
            painted = self.paint(maker)
            flat = isinstance(painted, (_native.Picture, _native.Image))
            self._contents[key] = painted if flat else painted.image(self.scale)
        return self._contents[key]
