"""A sketch being run.

A :class:`Session` owns one sketch's clock, state, fonts and page, and
turns a moment of it into a :class:`Frame`: the surfaces the sketch drew
and the composition that joins them. A frame is still a description;
:meth:`Session.render` rasterises one.

The clock is the caller's. Nothing here reads the time of day, so the
same calls give the same frames on any machine.
"""

from __future__ import annotations

import itertools
import os
import pathlib
import weakref
from dataclasses import dataclass

from . import _native
from . import compositor as composition
from . import text as typesetting
from . import world as scenery
from .compose import Element, Page
from .draw import Pen
from .sketch import Settings, Sketch, as_sketch

__all__ = ["Context", "Frame", "Pointer", "Session", "device", "has_device"]

_device: _native.Device | None = None
_streams = itertools.count(1)


def device() -> _native.Device:
    """The machine's graphics device, opened the first time it is asked for."""
    global _device
    if _device is None:
        _device = _native.Device()
    return _device


def _forget(stream: int) -> None:
    if _device is not None:
        _device.forget(stream)


def has_device() -> bool:
    """Whether the machine has a graphics device this process can open."""
    try:
        device()
    except RuntimeError:
        return False
    return True


@dataclass
class Pointer:
    """Where the pointer is on the frame, in units, and whether it is held down."""

    x: float = 0.0
    y: float = 0.0
    pressed: bool = False
    inside: bool = False


class Context:
    """What a sketch's hooks are told about the moment they run in."""

    def __init__(self, settings: Settings, fonts: typesetting.Fonts, path: str | None):
        self.settings = settings
        self.width, self.height = settings.size
        #: Seconds on the sketch's clock.
        self.time = 0.0
        #: Seconds since the frame before; zero on the first.
        self.delta = 0.0
        #: How many frames came before this one.
        self.frame = 0
        self.fonts = fonts
        self.path = path
        self.pointer = Pointer()
        self.keys: set[str] = set()
        #: Surfaces drawn this frame beyond the canvas and the page, by
        #: name; a composition reads them with ``source(name)``.
        self.surfaces: dict[str, object] = {}
        #: The files the sketch asked for beside its own, which a live
        #: host watches along with the sketch.
        self.assets: set[pathlib.Path] = set()

    def pen(self, width: float | None = None, height: float | None = None) -> Pen:
        """A pen on this frame's clock, the frame's size unless told otherwise."""
        return Pen(self.width if width is None else width, self.height if height is None else height,
                   time=self.time, frame=self.frame, fonts=self.fonts)

    def asset(self, *parts: str | os.PathLike) -> pathlib.Path:
        """A path beside the sketch's file."""
        base = pathlib.Path(self.path).parent if self.path else pathlib.Path.cwd()
        found = base.joinpath(*parts)
        self.assets.add(found)
        return found

    def font(self, source: str | os.PathLike | bytes) -> list[str]:
        """Registers a font file beside the sketch, or a font's bytes, and names its families."""
        if not isinstance(source, (bytes, bytearray, memoryview)):
            source = self.asset(source)
        return typesetting.register_font(source, self.fonts)


@dataclass
class Frame:
    """One moment of a sketch: its surfaces and how they are composed."""

    width: float
    height: float
    time: float
    index: int
    surfaces: dict[str, object]
    composition: composition.Node
    scale: float = 1.0
    #: Which run of frames this is one of, for a composition that reads
    #: the frame before it.
    stream: int = 0

    def worlds(self) -> dict[str, scenery.Scene]:
        """The scenes among the surfaces the composition reads."""
        return {name: self.surfaces[name] for name in self.composition.sources()
                if isinstance(self.surfaces.get(name), scenery.Scene)}

    @property
    def needs_device(self) -> bool:
        """Whether only a graphics device can draw this frame: a shader, a blur, feedback or a world."""
        return self.composition.needs_device or bool(self.worlds())

    def picture(self) -> _native.Picture:
        """The whole frame as one picture, when it needs no device."""
        if self.worlds():
            raise ValueError("this frame has a world in it, which a graphics device renders, not a picture")
        return composition.flatten(self.composition, self.surfaces, self.width, self.height)

    def transcript(self) -> str:
        """The frame as text: the composition, then what each surface it reads drew.

        A world is its scene, and the surfaces the scene wears follow it.
        """
        parts = [f"frame {self.width:g} by {self.height:g} at {self.time:g}s", self.composition.describe()]
        read = set(self.composition.sources())
        for scene in self.worlds().values():
            read |= scene.surfaces()
        for name in sorted(read):
            surface = self.surfaces.get(name)
            parts.append(f"surface {name}")
            if isinstance(surface, _native.Picture):
                parts.append(_indent(surface.transcript()))
            elif isinstance(surface, _native.Image):
                parts.append(f"  image {surface.width} by {surface.height}")
            elif isinstance(surface, scenery.Scene):
                parts.append(_indent(surface.describe()))
            else:
                parts.append("  missing")
        return "\n".join(part for part in parts if part) + "\n"

    def _drawn(self, scale: float, exact: bool = True) -> dict[str, object]:
        """The surfaces with every world among them rendered into an image."""
        scenes = self.worlds()
        if not scenes:
            return self.surfaces
        drawn = dict(self.surfaces)
        for name, scene in scenes.items():
            drawn[name] = scenery.render(scene, self.surfaces, self.width, self.height, scale, exact=exact)
        return drawn

    def render(self, target: str = "auto", scale: float | None = None) -> _native.Image:
        """Rasterises the frame.

        ``cpu`` draws with the reference rasteriser, whose pixels are the
        same on every machine, and refuses a frame that needs a device;
        ``device`` draws on the graphics device; ``auto`` takes the
        reference rasteriser when the frame allows it. ``live`` is for
        showing frames as they come: the device when the machine has one,
        otherwise the CPU with every core and vector instruction it has,
        whose pixels can differ in the last bit between machines.

        What a world wears is rasterised on the CPU whatever the target,
        by the reference rasteriser unless the target is ``live``.
        """
        scale = self.scale if scale is None else scale
        if target not in ("auto", "cpu", "device", "live"):
            raise ValueError(f"'{target}' is not a render target: use auto, cpu, device or live")
        if target == "cpu" and self.needs_device:
            raise ValueError("this frame has a shader, a blur, feedback or a world in it, "
                             "which only a graphics device draws: render it with target='device'")
        exact = target != "live"
        if target == "live":
            target = "device" if self.needs_device or has_device() else "fast"
        if target == "device" or (target == "auto" and self.needs_device):
            return device().render(self.composition.native(scale), self._drawn(scale, exact), self.width,
                                   self.height, scale, self.time, self.stream)
        return _native.render_cpu(self.picture(), self.width, self.height, scale, None, target != "fast")

    def feed(self, scale: float | None = None) -> None:
        """Draws the frame on the device only so that the next one can read it back as the frame before."""
        scale = self.scale if scale is None else scale
        device().render(self.composition.native(scale), self._drawn(scale), self.width, self.height,
                        scale, self.time, self.stream, False)


def _indent(text: str) -> str:
    return "\n".join("  " + line for line in text.splitlines())


class Session:
    """One sketch, running."""

    def __init__(self, sketch, *, start: bool = False):
        sketch = as_sketch(sketch)
        self.sketch = sketch
        self.settings = sketch.settings
        self.fonts = typesetting.Fonts(system=self.settings.system_fonts)
        self.context = Context(self.settings, self.fonts, sketch.path)
        for font in self.settings.fonts:
            self.context.font(font)
        if self.settings.default_font:
            self.fonts.set_default(self.settings.default_font)
        self.hooks = None
        self.page: Page | None = None
        self._set_up = False
        self._drawn = 0
        self._stream = next(_streams)
        weakref.finalize(self, _forget, self._stream)
        if start:
            self.start()

    # -- the clock -------------------------------------------------------

    @property
    def time(self) -> float:
        return self.context.time

    @property
    def size(self) -> tuple[float, float]:
        return self.settings.size

    def start(self) -> None:
        """Makes the sketch's hooks and runs ``setup``; done on the first frame if not before."""
        if self._set_up:
            return
        with typesetting.using(self.fonts):
            self.hooks = self.sketch.make()
            self._call("setup", self.context)
        self._set_up = True

    def _hook(self, name: str):
        return getattr(self.hooks, name, None)

    def _call(self, name: str, *arguments):
        hook = self._hook(name)
        return hook(*arguments) if callable(hook) else None

    def frame(self, time: float | None = None) -> Frame:
        """The frame at a time on the sketch's clock, or at the present time.

        Moving the clock runs ``update`` once with the difference as
        ``ctx.delta``, however large; :meth:`run_to` moves it in even steps.
        """
        self.start()
        context = self.context
        if time is not None:
            context.delta = float(time) - context.time
            context.time = float(time)
        context.frame = self._drawn
        context.surfaces = {}
        with typesetting.using(self.fonts):
            self._call("update", context)
            surfaces: dict[str, object] = {}
            if callable(self._hook("draw")):
                pen = context.pen()
                self.hooks.draw(pen)
                surfaces["canvas"] = pen.finish()
            if callable(self._hook("describe")):
                surfaces["page"] = self._describe()
            surfaces.update(context.surfaces)
            if callable(self._hook("world")):
                context.surfaces = surfaces
                scene = self.hooks.world(context)
                if not isinstance(scene, scenery.Scene):
                    raise TypeError("world() returns a Scene, such as scene(sheet(4, 3, texture='page'))")
                surfaces["world"] = scene
            composed = self._call("compose", context)
            if composed is None:
                composed = self._default_composition(surfaces)
            elif not isinstance(composed, composition.Node):
                raise TypeError("compose() returns a composition node, such as stack(source('canvas'))")
        self._drawn += 1
        context.delta = 0.0
        width, height = self.settings.size
        return Frame(width, height, context.time, context.frame, surfaces, composed, self.settings.scale,
                     self._stream)

    def _describe(self) -> _native.Picture:
        tree = self.hooks.describe(self.context)
        if tree is not None and not isinstance(tree, (Element, str, list, tuple)):
            raise TypeError("describe() returns an Element, such as column(h1('Hello'))")
        if self.page is None:
            width, height = self.settings.size
            self.page = Page(width, height, fonts=self.fonts, stylesheet=self.settings.stylesheet)
        self.page.render(tree)
        self.page.update(self.context.time, self.context.frame)
        return self.page.paint()

    def _default_composition(self, surfaces: dict) -> composition.Node:
        layers: list[composition.Node] = []
        if self.settings.background is not None:
            layers.append(composition.solid(self.settings.background))
        scene = surfaces.get("world")
        # A surface the world wears is seen there, not laid over the frame too.
        worn = scene.surfaces() if isinstance(scene, scenery.Scene) else set()
        for name in ("world", "canvas", "page"):
            if name in surfaces and name not in worn:
                layers.append(composition.source(name))
        return composition.stack(*layers)

    def run_to(self, time: float) -> Frame:
        """Steps the clock evenly at the sketch's frame rate up to ``time`` and returns that frame.

        This is how a still is taken of a sketch whose state builds up:
        every step runs the hooks as a live frame would, so the still does
        not depend on how fast a machine is. Nothing is rasterised on the
        way, except for a composition that reads the frame before it,
        whose every step is drawn on the device so the last one finds its
        history there.
        """
        step = 1.0 / self.settings.fps
        if time < self.context.time:
            raise ValueError("the clock only runs forward: start a new session to go back")
        # Whole steps are counted so that rounding never adds or drops one.
        steps = int((time - self.context.time) / step + 1e-9)
        start = self.context.time
        times = [start + index * step for index in range(1, steps + 1)]
        if not self._set_up or self._drawn == 0:
            times.insert(0, start)
        if not times or times[-1] < time - 1e-9:
            times.append(time)
        frame = None
        for moment in times:
            if frame is not None and frame.composition.feeds_back:
                frame.feed()
            frame = self.frame(moment)
        return frame

    def render(self, at: float | None = None, target: str = "auto", scale: float | None = None) -> _native.Image:
        """A still of the sketch at ``at`` seconds, or at the time its settings ask for."""
        return self.run_to(self.settings.capture_at if at is None else at).render(target, scale)

    # -- input -----------------------------------------------------------

    def pointer(self, x: float, y: float, pressed: bool | None = None, inside: bool = True) -> None:
        """Tells the sketch where the pointer is; a change in ``pressed`` calls its ``pointer`` hook."""
        pointer = self.context.pointer
        was = pointer.pressed
        pointer.x, pointer.y, pointer.inside = float(x), float(y), inside
        if pressed is not None:
            pointer.pressed = pressed
        if self._set_up and pointer.pressed != was:
            with typesetting.using(self.fonts):
                self._call("pointer", self.context)

    def key(self, name: str, pressed: bool = True) -> None:
        """Tells the sketch a key went down or came up, and calls its ``key`` hook."""
        if pressed:
            self.context.keys.add(name)
        else:
            self.context.keys.discard(name)
        if self._set_up:
            with typesetting.using(self.fonts):
                self._call("key", self.context, name, pressed)
