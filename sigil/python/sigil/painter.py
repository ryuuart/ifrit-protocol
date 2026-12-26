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
surface under a name of its own, made at the size it is shown at. What a
world wears is such a surface, and so is a world a drawing shows, so
neither leaves the graphics device on its way. A maker that would show
itself, directly or through others, is refused.

A surface's name is how the device knows it from one frame to the next:
what it kept of it, and the frame before that a composition reads. So a
name belongs to what made the surface, and :class:`Names` keeps it for a
run of frames, whatever else is shown beside it.

A frame drawn on the graphics device as one of a run shown as they come
is painted ``live``. A maker the frame reads as a surface of its own, at
the frame's own pixels a unit, may then show parts of what it makes as
surfaces too, each a :class:`Sized` picture the device keeps as a
texture while it stands: an element tree shows so the parts that did not
change. The parts are named among :attr:`Painter.parts`, by the surface
that shows them, not among the surfaces, so that a frame drawn otherwise
draws each part from its picture where the surface shows it. A maker
that something else reads too, at other pixels a unit, is drawn from its
pictures throughout.
"""

from __future__ import annotations

import bisect
import math
import weakref
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Callable, Iterator

from . import _native
from . import compositor as composition
from ._length import number

if TYPE_CHECKING:
    from ._native import _Source

__all__ = ["Deferred", "Names", "Painter", "Sized", "Staged", "extent", "sources"]


class Names:
    """The name each surface of a run of frames goes by, kept from one frame to the next.

    - A maker (a graphics, a page, a world) keeps the name it was first
      given for as long as it lives.
    - A composition shown in a drawing is known by what it is: its
      steps, its programs and the surfaces it reads, and not the numbers
      it is given, so one whose numbers move with the clock is still
      itself. Two that are alike are told apart by a key
      (``composition.keyed(key)``), or else by the order they are shown
      in. It keeps its name while it is shown in each frame.

    A name is its kind, numbered from the second of that kind on.
    """

    def __init__(self) -> None:
        self.frame = 0
        # "canvas" is the canvas a sketch is lent, and nothing else's.
        self._taken: set[str] = {"canvas"}
        self._makers: dict[int, tuple[weakref.ref, str]] = {}
        self._composed: dict[tuple, list] = {}
        # The kind and number of each name given, the numbers of each kind
        # that were taken and let go, in order, and the number after the
        # highest of each kind ever taken.
        self._numbers: dict[str, tuple[str, int]] = {}
        self._free: dict[str, list[int]] = {}
        self._next: dict[str, int] = {}

    def turn(self) -> None:
        """Begins the next frame, letting go of the compositions the frame before did not show."""
        self.frame += 1
        for identity in [identity for identity, (_, shown) in self._composed.items() if shown < self.frame - 1]:
            self._release(self._composed.pop(identity)[0])

    def fresh(self, kind: str, beside=()) -> str:
        """A name of ``kind`` that nothing has, neither here nor among ``beside``."""
        for count in self._free.get(kind, ()):
            named = kind if count == 1 else f"{kind} {count}"
            if named not in self._taken and named not in beside:
                break
        else:
            count = self._next.get(kind, 1)
            named = kind if count == 1 else f"{kind} {count}"
            while named in self._taken or named in beside:
                count += 1
                named = f"{kind} {count}"
        self._numbers[named] = (kind, count)
        return named

    def _take(self, named: str) -> None:
        self._taken.add(named)
        kind, count = self._numbers[named]
        free = self._free.get(kind)
        if free:
            place = bisect.bisect_left(free, count)
            if place < len(free) and free[place] == count:
                del free[place]
        if count >= self._next.get(kind, 1):
            self._next[kind] = count + 1

    def _release(self, named: str) -> None:
        if named not in self._taken:
            return
        self._taken.discard(named)
        numbered = self._numbers.get(named)
        if numbered is not None:
            bisect.insort(self._free.setdefault(numbered[0], []), numbered[1])

    def maker(self, maker, beside=()) -> str:
        """The name ``maker`` goes by, given to it the first time it is asked for."""
        return self.lasting(maker, type(maker).__name__.lower(), beside)

    def lasting(self, thing, kind: str, beside=()) -> str:
        """The name of ``kind`` that ``thing`` goes by for as long as it lives, given the first time it is asked for."""
        key = id(thing)
        known = self._makers.get(key)
        if known is not None and known[0]() is thing:
            return known[1]
        named = self.fresh(kind, beside)
        try:
            alive = weakref.ref(thing, lambda _, key=key, named=named: self._let_go(key, named))
        except TypeError:
            # Nothing says when this thing is gone, so its name is its own for one frame only.
            return named
        self._makers[key] = (alive, named)
        self._take(named)
        return named

    def _let_go(self, key: int, named: str) -> None:
        known = self._makers.get(key)
        if known is not None and known[1] == named:
            del self._makers[key]
            self._release(named)

    def composed(self, kind: str, signature: tuple, key=None, place: int = 0, beside=()) -> str:
        """The name of the composition of ``kind`` that ``signature`` says it is.

        Among those alike it is the one under ``key``, or without a key
        the one at ``place`` in the order they are shown in.
        """
        identity = (kind, signature, ("place", place) if key is None else ("key", key))
        known = self._composed.get(identity)
        if known is None:
            wanted = kind if key is None else f"{kind} {key}"
            known = self._composed[identity] = [self.fresh(wanted, beside), self.frame]
            self._take(known[0])
        known[1] = self.frame
        return known[0]


def extent(maker) -> tuple[float, float]:
    """How many units wide and high ``maker`` says its surface is, refused naming its class where it says none."""
    sizes = []
    for name in ("width", "height"):
        try:
            size = getattr(maker, name)
        except AttributeError:
            raise TypeError(f"a {type(maker).__name__} has no '{name}': a maker something else shows says how large "
                            f"its surface is, by its 'width' and its 'height' in units") from None
        sizes.append(number(f"{type(maker).__name__}.{name}", size, "a number of units from zero", least=0.0))
    return tuple(sizes)


# The painters at work, innermost last, so that a maker shown inside a
# page finds the painter painting the page.
_working: list["Painter"] = []

#: Whether what is still on its way is waited for where a maker is asked if it would paint another picture, as
#: :attr:`Painter.waits` says it of the picture itself.
waits_to_know: ContextVar[bool] = ContextVar("waits_to_know", default=False)


class Painter:
    """Paints makers at ``time`` seconds on the clock, for a frame of ``pixel_ratio`` pixels a unit.

    A ``time`` of ``None`` is for a maker painted where no time was told:
    :attr:`time` is then 0, and a maker that is told the time itself shows
    what it does at the time it was last told.

    ``live`` says the frame is drawn on the graphics device at
    ``pixel_ratio``, as one of a run of frames shown as they come.
    ``waits`` says that what is still on its way, as a frame of a video is
    until it has been decoded, is waited for, as a still does; without it
    whatever is there already is shown.
    """

    def __init__(self, time: float | None = 0.0, pixel_ratio: float = 1.0, *, canvas=None, names: Names | None = None,
                 live: bool = False, waits: bool = True):
        self.time = 0.0 if time is None else float(time)
        #: Whether :attr:`time` was told, and is not 0 for want of one.
        self.told = time is not None
        self.pixel_ratio = float(pixel_ratio)
        #: Whether the frame is drawn on the graphics device at :attr:`pixel_ratio`, one of a run shown as they come.
        self.live = bool(live)
        #: Whether what is still on its way is waited for.
        self.waits = bool(waits)
        #: What each maker shown in the composition made, by its name.
        self.surfaces: dict[str, object] = {}
        #: The parts each surface shows as surfaces of their own, by the
        #: surface's name, each part by its own name.
        self.parts: dict[str, dict[str, Sized]] = {}
        #: The names of the run of frames this one belongs to; its own when it stands alone.
        self.names = Names() if names is None else names
        self._alike: dict[tuple, int] = {}
        self._canvas = canvas
        self._painted: dict[tuple, object] = {}
        self._shown_apart: dict[int, dict[str, Sized]] = {}
        self._named: dict[int, str] = {}
        self._contents: dict[int, object] = {}
        self._composed: dict[tuple, str] = {}
        self._held: dict[int, str] = {}
        self._kept: list = []
        self._open: list = []
        # How many compositions shown at a size of their own are being lowered.
        self._sizing = 0

    @staticmethod
    def current(time: float | None = 0.0) -> "Painter":
        """The painter at work, or a new one at ``time``, ``None`` where none was told, when none is."""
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
        if isinstance(node, composition.Keyed):
            return replace(node, node=self._lower(node.node))
        return node

    def name(self, maker) -> str:
        """The name what ``maker`` made goes by among :attr:`surfaces`, painting it if it is not yet."""
        # Only a surface the frame itself reads is read at the frame's own
        # pixels a unit: not one shown inside another maker, nor in a
        # composition made at a size and density of its own.
        apart = not self._open and not self._sizing
        named = self._named.get(id(maker))
        if named is not None:
            parts = None if apart else self.parts.pop(named, None)
            if parts:
                # Read at other pixels a unit too, it shows its parts from their pictures to every reader.
                pictures = {part: sized.picture for part, sized in parts.items()}
                self.surfaces[named] = self.surfaces[named].with_surfaces(pictures)
            return named
        surface = self._made(maker, apart)
        named = "canvas" if maker is self._canvas else self.names.maker(maker, self.surfaces)
        self._named[id(maker)] = named
        self.surfaces[named] = surface
        parts = self._shown_apart.get(id(maker)) if apart else None
        if parts:
            self.parts[named] = parts
        return named

    def show(self, shown, width: float, height: float, density: float = 1.0, kind: str = "composition") -> str:
        """The name of the surface a composition makes at ``width`` by ``height`` units.

        The makers in it are painted and it is entered among
        :attr:`surfaces` the first time, named for its ``kind``; the same
        composition shown again at the same size and ``density``, pixels
        a unit on top of the frame's, is the same surface. Which name it
        has is :class:`Names`' to say, so that it is the one it had the
        frame before.
        """
        if not (width > 0.0 and height > 0.0):
            raise ValueError(f"a composition is shown at a size, and {width:g} by {height:g} is none")
        self._sizing += 1
        try:
            with self._at_work():
                lowered = self._lower(composition._node(shown))
        finally:
            self._sizing -= 1
        key = (lowered, float(width), float(height), float(density))
        named = self._composed.get(key)
        if named is None:
            signature = composition._signature(lowered)
            if isinstance(lowered, composition.Keyed):
                named = self.names.composed(kind, signature, key=lowered.key, beside=self.surfaces)
            else:
                alike = (kind, signature)
                place = self._alike.get(alike, 0)
                self._alike[alike] = place + 1
                named = self.names.composed(kind, signature, place=place, beside=self.surfaces)
            self._composed[key] = named
            self.surfaces[named] = composition.Composed(*key)
        return named

    def hold(self, drawn: _native.Picture | _native.Image) -> str:
        """The name a picture or an image that no maker made goes by among :attr:`surfaces`."""
        named = self._held.get(id(drawn))
        if named is None:
            kind = "image" if isinstance(drawn, _native.Image) else "picture"
            named = self._held[id(drawn)] = self.names.fresh(kind, self.surfaces)
            self.surfaces[named] = drawn
            self._kept.append(drawn)
        return named

    def paint(self, maker):
        """What ``maker`` makes at this painter's time: a picture, an image, or a world's staged scene."""
        return self._made(maker, False)

    def _made(self, maker, apart: bool):
        """What ``maker`` makes, painted once however often it is asked for.

        Shown ``apart``, as a surface of its own the frame reads at its
        own pixels a unit, in a frame painted :attr:`live`, a maker that
        can is painted as such a surface, which may show parts of itself
        as surfaces of their own, answered beside what it makes; painted
        for another maker to show, or for a surface read at other pixels
        a unit, it never is.
        """
        apart = apart and self.live and hasattr(maker, "_paint_apart")
        key = (id(maker), apart)
        if key in self._painted:
            return self._painted[key]
        if any(maker is open_maker for open_maker in self._open):
            raise ValueError(f"a {type(maker).__name__.lower()} is shown inside itself, "
                             "through the makers that show it: a maker cannot be its own input")
        self._open.append(maker)
        try:
            with self._at_work():
                if apart:
                    painted, self._shown_apart[id(maker)] = maker._paint_apart(self)
                else:
                    painted = maker._paint(self)
        finally:
            self._open.pop()
        if not isinstance(painted, _MADE):
            raise TypeError(f"a {type(maker).__name__} painted {painted!r}: what a maker's '_paint' answers is a "
                            f"Picture, such as a graphics' finish(), an Image or a texture")
        self._painted[key] = painted
        # Kept so that no other object takes the same id while this painter remembers it.
        self._kept.append(maker)
        return painted

    def content(self, maker) -> "_native.Picture | _native.Image | composition.Node":
        """What ``maker`` makes, for another maker to show: a picture, an image, or a composition.

        A world is made on the graphics device, so it is shown as the
        composition that is the world alone, which a drawing shows with
        :meth:`Graphics.image` and the device keeps as a texture.
        """
        key = id(maker)
        if key not in self._contents:
            painted = self.paint(maker)
            flat = isinstance(painted, (_native.Picture, _native.Image))
            self._contents[key] = painted if flat else composition.Shown(maker)
        return self._contents[key]


@dataclass(frozen=True, eq=False)
class Sized:
    """A picture with a size of its own in units, which the device draws as fine as whatever reads it.

    Its texture covers ``width`` by ``height`` units from the picture's
    origin, in as many whole pixels as that rounds up to, and is kept
    while the picture under its name stands.
    """

    picture: _native.Picture
    width: float
    height: float


@dataclass(frozen=True, eq=False)
class Staged:
    """A world's scene as painted at one time, everything it wears a surface of the frame it is painted in."""

    #: The :class:`~sigil.world.World` that was painted.
    world: object
    #: The :class:`~sigil.world.Scene` it was given.
    scene: object
    #: The scene as the renderer reads it.
    lowered: dict
    #: What each texture the scene names is: an image, or the name of a surface of the frame.
    wears: dict[str, object]

    def staged(self, pixel_ratio: float = 1.0) -> _native.World:
        """The world's renderer readied with the scene, for a frame of ``pixel_ratio`` pixels a unit to have it render.

        The frame has it render into a texture of the frame's own, on the
        graphics device they share, with that many pixels a unit times the
        world's own scale.
        """
        width, height, scale = self.world.width, self.world.height, self.world.scale
        finest = _native.World.LARGEST_SIDE / max(width, height) / scale
        if pixel_ratio > finest:
            raise ValueError(f"a scene of {width:g} by {height:g} units is made whole, however little of it is seen, and at most "
                             f"{_native.World.LARGEST_SIDE} pixels a side: a pixel_ratio up to {math.floor(finest * 1000) / 1000:g} makes it "
                             f"no larger, and {pixel_ratio:.4g} does not")
        return self.world._stage(self.lowered, self.wears, pixel_ratio * scale)


@dataclass(eq=False)
class Deferred:
    """A picture on the graphics device that is asked for when the frame showing it is drawn, and not when it is painted.

    A still is painted once for every frame on the way to it and drawn
    once, so what it costs to bring such a picture onto the device, as a
    frame of a video is decoded, is paid for the ones that are seen.
    """

    #: Its size in pixels.
    width: int
    height: int
    #: Brings it: the texture, or an image where there is nothing to show yet, and whether what is brought stands
    #: in for a picture still on its way.
    texture: Callable[[], tuple[_native.Texture | _native.Image, bool]]
    #: Whether what was brought last stood in for one still on its way.
    behind: bool = False


# What a maker may make: a drawing, pixels, a texture there already or to be brought, a world's scene or a
# composition with its size.
_MADE = (_native.Picture, _native.Image, _native.Texture, Deferred, Staged, composition.Composed)


def sources(surfaces: dict[str, object], pixel_ratio: float) -> dict[str, _Source]:
    """Painted surfaces as the device takes them, for a frame of ``pixel_ratio`` pixels a unit.

    A world goes as its renderer readied with its scene, which the device
    has render into a texture of the frame's, a composition a drawing
    shows or a world wears goes as its description with its size in
    units, for the device to make as fine as whatever reads it, times its
    own density, a picture with a size of its own goes with that size, and
    one that was deferred is brought.
    """
    taken = dict(surfaces)
    for name, surface in surfaces.items():
        if isinstance(surface, Staged):
            taken[name] = surface.staged(pixel_ratio)
        elif isinstance(surface, composition.Composed):
            taken[name] = surface._native()
        elif isinstance(surface, Sized):
            taken[name] = (surface.picture, surface.width, surface.height)
        elif isinstance(surface, Deferred):
            taken[name], surface.behind = surface.texture()
    return taken
