"""A sketch being run.

A :class:`Session` owns one sketch's instance, its context and its clock.
Of a sketch that is a class the instance is one of it, and of a function a
:class:`~sigil.component.Component`. The session turns a moment of it into a
:class:`ComposedFrame`: what ``draw`` returned, painted into named surfaces
and the composition that joins them. A frame is still a description;
:meth:`ComposedFrame.draw` draws one, which on the graphics device leaves it
a texture there, and :meth:`ComposedFrame.render` gives its pixels.

The clock is the caller's. Nothing here reads the time of day, so the
same calls give the same frames on any machine. The session owns the
fixed step: moving the clock runs ``update`` once for every whole step
passed, then ``draw`` once at the moment shown.

While a session runs, Python's garbage collector starts a young
collection less often, so that describing a frame does not set one off.
"""

from __future__ import annotations

import gc
import itertools
import threading
import warnings
import weakref
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from sigil.signals import owner as owners
from sigil.signals.rows import Failure, joined, newly
from . import _files, _native, _region
from . import compositor as composition
from ._delivering import Delivery
from ._device import device, forget, has_device
from ._handing import Handing
from ._reports import begins, beside, blame, is_told_by, told, warn
from .clock import Clock
from .component import Component
from .compositor import is_maker
from .context import Context
from .draw import Graphics
from .elements.element import Element
from .elements.tree import Tree
from .keys import Keys
from .painter import Deferred, Names, Painter, Staged, sources, waits_to_know
from .pointer import Pointer
from .size import Size
from .sketch import Sketch, as_sketch

if TYPE_CHECKING:
    from ._native import _Source
    from ._region import Region
    from .arrange import Rectangle

__all__ = ["ComposedFrame", "Drawn", "Session", "device", "has_device"]

_streams = itertools.count(1)


class _FewerCollections:
    """The garbage collector's young threshold, raised for as long as any session holds it raised.

    A frame's description is thousands of objects made at once, which
    die by reference count when the next one takes their place, so a
    young collection in the middle of a frame walks them and frees
    nothing. The collector still runs, for the cycles a sketch makes.

    The threshold is the whole process's. It is raised when the first
    holder comes and put back when the last one goes, and only where it
    is still the one set here: a value someone else set in between stays.
    One already as high, or at zero, which turns collection off, is left
    as it is. The other thresholds are never touched.
    """

    #: More tracked objects than describing some ten thousand elements makes.
    #: No round number, so that one set by something else is told from it.
    YOUNG = 50_021

    def __init__(self):
        # Reentrant, because a collection inside a call here can let go of a session that holds this.
        self._lock = threading.RLock()
        self._holders = 0
        # The threshold to put back, or ``None`` when it was not raised.
        self._before: int | None = None

    def hold(self) -> None:
        with self._lock:
            self._holders += 1
            if self._holders == 1:
                young, *others = gc.get_threshold()
                if 0 < young < self.YOUNG:
                    self._before = young
                    gc.set_threshold(self.YOUNG, *others)

    def release(self) -> None:
        with self._lock:
            self._holders -= 1
            if self._holders == 0 and self._before is not None:
                young, *others = gc.get_threshold()
                if young == self.YOUNG:
                    gc.set_threshold(self._before, *others)
                self._before = None


_fewer_collections = _FewerCollections()


class Drawn:
    """A frame as it was drawn.

    Drawn on the graphics device it is a texture there: a host that
    shows textures takes :attr:`texture` as it is, and :meth:`image`
    reads the pixels back the first time they are asked for and not
    before. Drawn without a device it is its pixels, and has no texture.
    """

    __slots__ = ("texture", "_image", "_behind")

    def __init__(self, *, texture: _native.Texture | None = None, image: _native.Image | None = None,
                 behind: bool = False):
        if (texture is None) == (image is None):
            raise ValueError("a drawn frame is a texture on the device or an image, one of the two")
        #: The frame on the graphics device, or ``None`` when it was drawn without one.
        self.texture = texture
        self._image = image
        # Whether something in it stands in for a picture still on its way, as a video's frame shown live may, so
        # that the same moment drawn again would differ.
        self._behind = behind

    @property
    def width(self) -> int:
        """How many pixels across."""
        return (self.texture or self._image).width

    @property
    def height(self) -> int:
        """How many pixels down."""
        return (self.texture or self._image).height

    def image(self) -> _native.Image:
        """The frame's pixels."""
        if self._image is None:
            self._image = self.texture.image()
        return self._image


@dataclass
class ComposedFrame:
    """One moment of a sketch: what its makers made, and how it is composed."""

    width: float
    height: float
    time: float
    index: int
    #: What each maker shown made, by the name the composition reads it by.
    surfaces: dict[str, object]
    composition: composition.Node
    pixel_ratio: float = 1.0
    #: Which run of frames this is one of, for a composition that reads
    #: the frame before it.
    stream: int = 0
    # The session that painted it, told how it is drawn.
    _session: "Session | None" = field(default=None, init=False, repr=False, compare=False)
    # The pixels a unit it was painted live for, and the parts each of its
    # surfaces shows from textures there, by the surface's name.
    _live: float | None = field(default=None, init=False, repr=False, compare=False)
    _parts: dict = field(default_factory=dict, init=False, repr=False, compare=False)
    # The tree of elements it is a picture of and of nothing else, where it is.
    _tree: Tree | None = field(default=None, init=False, repr=False, compare=False)

    def worlds(self) -> dict[str, Staged]:
        """The worlds among the frame's surfaces, as staged when the frame was painted."""
        return {name: surface for name, surface in self.surfaces.items() if isinstance(surface, Staged)}

    def composed(self) -> dict[str, composition.Composed]:
        """The compositions among the frame's surfaces: each one a drawing shows, at the size it shows it."""
        return {name: surface for name, surface in self.surfaces.items()
                if isinstance(surface, composition.Composed)}

    def textures(self) -> dict[str, _native.Texture | Deferred]:
        """The textures among the frame's surfaces: pictures that are on the graphics device already, or are brought there as it is drawn."""
        return {name: surface for name, surface in self.surfaces.items()
                if isinstance(surface, (_native.Texture, Deferred))}

    @property
    def needs_device(self) -> bool:
        """Whether only a graphics device can draw this frame.

        A shader, a blur, feedback or a world needs one, and so do a
        composition shown in a drawing and a picture that is a texture
        on the device.
        """
        return (self.composition.needs_device or bool(self.worlds()) or bool(self.composed())
                or bool(self.textures()))

    @property
    def feeds_back(self) -> bool:
        """Whether the frame reads the one before it, itself or in a composition that a maker in it shows."""
        return self.composition.feeds_back or any(shown.node.feeds_back for shown in self.composed().values())

    def _vectors(self) -> dict[str, object]:
        """The surfaces, each that shows parts from textures showing them from their pictures instead."""
        if not self._parts:
            return self.surfaces
        return {**self.surfaces, **{name: self._vector(name) for name in self._parts}}

    def _vector(self, name: str) -> object:
        """One surface, showing the parts it has as textures from their pictures instead."""
        surface, parts = self.surfaces[name], self._parts.get(name)
        return surface.with_surfaces({part: sized.picture for part, sized in parts.items()}) if parts else surface

    def _for_device(self, pixel_ratio: float) -> tuple[_native.Node, dict[str, _Source]]:
        """The composition and the surfaces as the device takes them.

        The parts of a surface are shown from their textures where they
        land as painted, and from their pictures in what a layer enlarges.
        """
        live = pixel_ratio == self._live
        composed, surfaces = composition._drawn_as_shown(
            self.composition, self.surfaces if live else self._vectors(), self._vector, self.width, self.height)
        taken = sources(surfaces, pixel_ratio)
        if live:
            for parts in self._parts.values():
                taken.update(sources(parts, pixel_ratio))
        return composed._native(), taken

    def picture(self) -> _native.Picture:
        """The whole frame as one picture, when it needs no device."""
        if self.worlds():
            raise ValueError("this frame has a world in it, which a graphics device renders, not a picture")
        if self.composed():
            raise ValueError("this frame has a composition shown in a drawing, which a graphics device makes, "
                             "not a picture")
        if self.textures():
            raise ValueError("this frame shows a texture on the graphics device, which only the device reads, "
                             "not a picture")
        return composition._flatten(self.composition, self._vectors(), self.width, self.height)

    def transcript(self) -> str:
        """The frame as text: the composition, then what each maker in it made."""
        parts = [f"frame {self.width:g} by {self.height:g} at {self.time:g}s", self.composition.describe()]
        surfaces = self._vectors()
        for name in sorted(self.composition.sources() | set(surfaces)):
            surface = surfaces.get(name)
            parts.append(f"surface {name}")
            if isinstance(surface, _native.Picture):
                parts.append(_indent(surface.transcript()))
            elif isinstance(surface, (_native.Image, _native.Texture, Deferred)):
                kind = "image" if isinstance(surface, _native.Image) else "texture"
                parts.append(f"  {kind} {surface.width} by {surface.height}")
            elif isinstance(surface, Staged):
                parts.append(_indent(surface.scene.describe()))
            elif isinstance(surface, composition.Composed):
                dense = "" if surface.density == 1.0 else f" at density {surface.density:g}"
                parts.append(f"  composition {surface.width:g} by {surface.height:g}{dense}")
                parts.append(surface.describe("    "))
            else:
                parts.append("  missing")
        return "\n".join(part for part in parts if part) + "\n"

    def draw(self, target: str = "auto", pixel_ratio: float | None = None, region: Region | None = None) -> Drawn:
        """Draws the frame.

        ``cpu`` draws with the reference rasteriser, whose pixels are the
        same on every machine, and refuses a frame that needs a device;
        ``device`` draws on the graphics device; ``auto`` takes the
        reference rasteriser when the frame allows it. ``live`` is for
        showing frames as they come: the device when the machine has one,
        otherwise the CPU with every core and vector instruction it has,
        whose pixels can differ in the last bit between machines.

        On the device every surface is made there in the order it is
        read, a drawing sampling the compositions it shows as textures
        and a world wearing what it wears as textures, and the finished
        frame stays there, a texture, until its pixels are asked for. This
        returns once the device is done with the frame drawn before, so
        that frames drawn one after another come at the pace it can keep.

        A frame drawn ``live`` on the device tells its session so, and
        the session's next frames are painted live at ``pixel_ratio``: an
        element tree among them shows the parts that did not change from
        textures the device keeps, where drawn on the device at that
        ratio. Drawn any other way, such a frame shows every part from
        its picture, and the next frames are painted as vectors
        throughout.

        ``region`` is the part of the frame to draw, all of it when left
        out: ``(x, y, width, height)`` in the sketch's units, or a selector
        such as ``".title"``, for where the box of the first element it
        finds is. What is drawn has the pixels the whole frame has there,
        every one that the region covers any of.
        """
        pixel_ratio = self.pixel_ratio if pixel_ratio is None else pixel_ratio
        if target not in ("auto", "cpu", "device", "live"):
            raise ValueError(f"{target!r} is not a render target: use auto, cpu, device or live")
        if target == "cpu" and self.needs_device:
            raise ValueError("this frame has a shader, a blur, feedback, a composition shown in a drawing, "
                             "a texture on the device or a world in it, which only a graphics device draws: "
                             "render it with target='device', which is --target device at the command line")
        part = None if region is None else self._rectangle(region)
        live = target == "live"
        if live:
            target = "device" if self.needs_device or has_device() else "fast"
        if self._session is not None:
            self._session._live = pixel_ratio if live and target == "device" else None
        if target == "device" or (target == "auto" and self.needs_device):
            composed, surfaces = self._for_device(pixel_ratio)
            texture = device().render(composed, surfaces, self.width, self.height, pixel_ratio, self.time, self.stream,
                                      part)
            return Drawn(texture=texture, behind=any(isinstance(shown, Deferred) and shown.behind
                                                     for shown in self.surfaces.values()))
        return Drawn(image=_native.render_cpu(self.picture(), self.width, self.height, pixel_ratio, None,
                                              target != "fast", part))

    def _rectangle(self, region: Region) -> Rectangle:
        """The rectangle of the frame that a region is, that of a selector where the box of the element is in it."""
        size = (self.width, self.height)
        region = _region.read(region, size)
        if not isinstance(region, str):
            return region
        if self._tree is None:
            raise ValueError(f"the region '{region}' is where an element is, and this frame is not of a sketch that shows "
                             "elements and nothing round them: give it as (x, y, width, height)")
        if self._session.context.clock.frame_count != self.index + 1:
            raise ValueError(f"the region '{region}' is where an element is in the last frame its session made, and this is "
                             "one before it: give it as (x, y, width, height)")
        return _region.found(region, self._tree, size)

    def render(self, target: str = "auto", pixel_ratio: float | None = None, region: Region | None = None) -> _native.Image:
        """The frame's pixels: :meth:`draw`, read back where it was drawn on the device."""
        return self.draw(target, pixel_ratio, region).image()

    def feed(self, pixel_ratio: float | None = None) -> None:
        """Draws the frame on the device only so that the next one can read it as the frame before."""
        self.draw("device", pixel_ratio)


def _indent(text: str) -> str:
    return "\n".join("  " + line for line in text.splitlines())


class Session:
    """One sketch, running.

    From :meth:`start` until :meth:`finish`, or until nothing refers to
    the session any more, the garbage collector's young threshold is
    raised for the whole process, so that a frame is not interrupted by a
    collection that finds nothing. When the last session running ends it
    is put back, unless something else has set it since.
    ``fewer_collections=False`` leaves the collector alone.
    """

    def __init__(self, sketch, *, start: bool = False, fewer_collections: bool = True):
        self.sketch: Sketch = as_sketch(sketch)
        self.settings = self.sketch.settings
        self.context = self._context()
        #: The instance of the sketch's class, once :meth:`start` made it; of a function, what goes on over every run of it.
        self.instance = None
        # The description ``setup`` returned, for a sketch with no ``draw`` to be shown again
        # where a description that was refused has left its tree with none; until the first
        # frame that finds another in the tree.
        self._set_up: Element | None = None
        # What hands on the values of a version before to a function, until it is started.
        self._handing: Handing | None = None
        # The versions of a function that rest while another is tried in their place, the one that last drew first; and
        # the run of frames that one drew, where the other draws another.
        self._aside: list[Sketch] = []
        self._stream_before: int | None = None
        # The session this one is tried in the place of, until it has drawn, which goes on where this fails.
        self._replaced: Session | None = None
        self._stream = next(_streams)
        self._names = Names()
        self._forgetting = weakref.finalize(self, forget, self._stream)
        self._warned = False
        # What kept rows of a function out in the last frame, as was warned of.
        self._failed: list[Failure] = []
        # The pixels a unit its last frame was drawn at, live on the
        # graphics device; ``None`` when it was drawn otherwise.
        self._live: float | None = None
        # Whether its frames are shown as they come, whatever they are drawn with, so that the next waits for nothing.
        self._running = False
        # Whether they wait all the same, each to show exactly what is of its time, as the frames of a test do.
        self._exact = False
        # Whether the next is the first of a version, which waits as the first of a session does.
        self._is_first = False
        self._fewer_collections = fewer_collections
        # Lets the collector's threshold go, once, when called or when the session is no more.
        self._release: weakref.finalize | None = None
        if start:
            self.start()

    def _context(self) -> Context:
        width, height = self.settings.size
        return Context(Clock(self.settings.update_time_step), Pointer(), Keys(), Size(width, height),
                       Graphics(width, height))

    # -- the lifecycle -----------------------------------------------------

    @property
    def time(self) -> float:
        return self.context.clock.time

    @property
    def size(self) -> tuple[float, float]:
        return self.settings.size

    def start(self) -> None:
        """Makes the sketch's instance, gives it the context and runs ``setup``; done on the first frame if not before.

        A description ``setup`` returns is rendered into the context's tree.
        Of a sketch that is a function this runs its body, and renders the
        element that returns. One that raises has ended all it had made, and
        its body runs again when it is next started.
        """
        if self.instance is not None:
            return
        make = self.sketch.make
        instance = Component(make) if self.sketch._is_function else make()
        instance.context = self.context
        if self.sketch._is_function:
            instance.handing, self._handing = self._handing, None
        self.instance = instance
        if self._fewer_collections:
            _fewer_collections.hold()
            self._release = weakref.finalize(self, _fewer_collections.release)
        try:
            with self._at_work(), _files.Within(self.sketch.path):
                self._set_out()
        except BaseException as error:
            if self.sketch._is_function:
                try:
                    self.finish()
                except Exception as problem:
                    error.add_note(f"ending what it had made, {type(problem).__name__}: {problem}")
            raise

    def _at_work(self) -> owners.At:
        """What is open while the sketch's code may run, beside its folder: it says whose it is, a function's or that of none."""
        return self.instance.at_work() if self.sketch._is_function else owners.At(None, None)

    def _set_out(self) -> None:
        """Runs ``setup``, and renders what it describes."""
        instance, returned = self.instance, self._call("setup")
        self._set_up = returned if isinstance(returned, Element) else None
        if self._set_up is not None:
            self.context.tree.render(self._set_up)
            if self.sketch._is_function:
                instance.stood()
        elif returned is not None:
            problem = TypeError(f"{type(instance).__name__}.setup() returns nothing, or a description of what the sketch "
                                f"shows, one element such as box(...), not {returned!r}: a maker is held on the sketch "
                                f"and returned from draw()")
            raise blame(problem, "it is written here", begins(getattr(instance, "setup", None)))

    def finish(self) -> None:
        """Runs ``finish`` and lets the instance go."""
        if self.instance is not None:
            try:
                with self._at_work(), _files.Within(self.sketch.path):
                    self._call("finish")
            finally:
                self.instance = self._set_up = None
                if self._release is not None:
                    self._release()
                    self._release = None

    def _take_lines(self, before: Session) -> None:
        """Has the feeds of a function take over the lines that those of the version before listen on, which is to end."""
        if self.sketch._is_function and before.sketch._is_function and None not in (self.instance, before.instance):
            self.instance.take_lines(before.instance.owner)

    def _begin_again(self, sketch: Sketch, handing: Handing, time: float, reads_before: bool) -> None:
        """Runs the body of another version of a function in the place of the one before, which rests until this has drawn.

        The clock, the tree, the pointer and the keys go on, and what the
        graphics device keeps of the frames. Where the version before
        ``reads_before``, the frame before it, this one begins with none, in a
        run of frames of its own. One that raises has ended all it had made, and the
        version before goes on.
        """
        if reads_before and not self._aside:
            self._stream_before = self._stream
            self._draw_in(next(_streams))
        self._aside.append(self.sketch)
        self.sketch = sketch
        if time != self.context.clock.time:
            self.context.clock.jump(time)
        self.instance.begin_again(sketch.make, handing)
        self._is_first = True
        try:
            with self._at_work(), _files.Within(sketch.path):
                self._set_out()
                self.context.tree._begin_version(handing.may_be_another)
        except BaseException as error:
            try:
                self._go_back()
            except Exception as problem:
                error.add_note(f"ending what it had made, {type(problem).__name__}: {problem}")
            raise

    def _go_back(self) -> None:
        """Ends a version that is not to go on, and has the one before it do."""
        try:
            with self._at_work(), _files.Within(self.sketch.path):
                self.instance.go_back()
        finally:
            # With its settings, which those of what fails may be others than where they were edited alone.
            self.take_settings(self._aside.pop())
            self._set_up = None
            self._is_first = bool(self._aside)
            forget(self._stream)
            if self._stream_before is not None and not self._aside:
                self._draw_in(self._stream_before)
                self._stream_before = None

    def _end_before(self, which: int = 0) -> None:
        """Ends a version before that rests, the one that last drew, whose feeds hand their lines on first."""
        sketch = self._aside.pop(which)
        if self._stream_before is not None and not self._aside:
            forget(self._stream_before)
            self._stream_before = None
        with self._at_work(), _files.Within(sketch.path):
            self.instance.end_before(which)

    def _draw_in(self, stream: int) -> None:
        """Has the frames from now on be of a run of frames, which the device keeps what it does for until this is no more."""
        self._forgetting.detach()
        self._stream = stream
        self._forgetting = weakref.finalize(self, forget, stream)

    def restart(self, sketch: Sketch | None = None) -> None:
        """Finishes the instance and starts a new one, of ``sketch`` if given, on a clock at zero.

        What the finished one held, such as an open video, is let go before
        the new one is set up.
        """
        self.finish()
        if sketch is not None:
            self.sketch, self.settings = sketch, sketch.settings
        self.context = self._context()
        self._forgetting()
        self._stream = next(_streams)
        self._names = Names()
        self._forgetting = weakref.finalize(self, forget, self._stream)
        self._warned = False
        self._failed = []
        self._live = None
        self._running = False
        # A sketch whose tree calls back into it is in a cycle with its context, which only the collector undoes,
        # and that seldom comes by itself while a session runs.
        gc.collect()
        self.start()

    def take_settings(self, sketch: Sketch) -> None:
        """Takes a new version of the running sketch's declaration, keeping the instance and the clock."""
        self.sketch = sketch
        if sketch.settings == self.settings:
            return
        self.settings = sketch.settings
        width, height = self.settings.size
        if Size(width, height) != self.context.size:
            self.context._resize(Size(width, height))
        self.context.clock.restep(self.settings.update_time_step)

    def _take_back(self, taken: Sketch, before: Sketch) -> None:
        """Has a version be the one ``before`` again that was ``taken`` in its place while it ran, whether it runs still or rests.

        It is neither where another has ended it since, and then there is nothing to be taken back.
        """
        if self.sketch is taken:
            self.take_settings(before)
        else:
            self._aside = [before if each is taken else each for each in self._aside]

    def _call(self, name: str):
        method = getattr(self.instance, name, None)
        return method() if callable(method) else None

    # -- frames -----------------------------------------------------------

    def frame(self, time: float | None = None, pixel_ratio: float | None = None) -> ComposedFrame:
        """The frame at a time on the sketch's clock, or at the present time.

        A sketch that is a function is told the time, has the functions
        under :func:`~sigil.use_frame` called, and shows what its body made
        as it is then. Of a class, a description ``draw`` returns
        is rendered into the context's tree and the tree is shown. A sketch
        with no ``draw`` shows that tree while a description stands in it,
        and the canvas otherwise.

        Moving the clock runs ``update`` once for every whole step passed,
        each with input edges that arrived since the step before; then
        ``draw`` runs once and what it returns is painted at the moment
        shown: live, when the frame before was drawn live on the device.
        ``pixel_ratio`` is the pixels a unit the frame is to be drawn at, the
        sketch's own when left out: it draws at any, and what in it is
        made of pixels lands on whole ones at that.

        A row of a list whose component raises is left out of the frame, and
        is warned of once, at the line that raised.
        """
        return self._frame(time, self._live, pixel_ratio, waits=self._waits())

    def _frame(self, time: float | None, live: float | None, pixel_ratio: float | None = None, *,
               waits: bool = True) -> ComposedFrame:
        """The frame at a time, painted live at ``live`` pixels a unit, or as vectors throughout when it is ``None``.

        One that ``waits`` shows exactly what is of its time, however long that takes to come.
        """
        self.start()
        with self._at_work(), _files.Within(self.sketch.path):
            return self._composed(time, live, pixel_ratio, waits)

    def _next(self, time: float, pixel_ratio: float | None, owed: bool) -> ComposedFrame | None:
        """The frame at a time as :meth:`frame` answers it, or ``None`` where its picture would be the last one again.

        That is known of a sketch that is a function. One that is a class
        may draw anything, so it has a picture in every frame. With ``owed``
        there is one whatever it shows. What handlers raised is left for
        :meth:`_tell`, so that the frame is shown all the same.
        """
        self.start()
        with self._at_work(), _files.Within(self.sketch.path):
            self._turn(time)
            composed = None
            if owed or not self.sketch._is_function or self._wants():
                composed = self._compose(self._live, pixel_ratio, self._waits())
            self._settle()
            return composed

    def _wants(self) -> bool:
        """Whether a function's picture of the present time may show anything the last one did not, waiting to know it where that would."""
        before = waits_to_know.set(self._waits())
        try:
            return self.instance.wants()
        finally:
            waits_to_know.reset(before)

    def _waits(self) -> bool:
        """Whether the next frame waits for what is still on its way: none does of a sketch whose frames are shown as they come."""
        return self._exact or self._is_first or self._live is None and not self._running

    def _composed(self, time: float | None, live: float | None, pixel_ratio: float | None, waits: bool) -> ComposedFrame:
        try:
            self._turn(time)
            composed = self._compose(live, pixel_ratio, waits)
            self._settle()
        except Exception as problem:
            # What is raised tells of what keeps a list from being shown, which then is not warned of too.
            self._failed = self._failures()
            raise beside(problem, self._raised(problem))
        self._warn_of_failures()
        self._tell()
        return composed

    def _failures(self) -> list[Failure]:
        """What keeps rows out of the lists of a function: a component that raised, or a list that was refused."""
        return self.instance.failures() if self.instance is not None and self.sketch._is_function else []

    def _warn_of_failures(self) -> None:
        """Warns of what has come to keep rows out, at the line that the first of it was raised at."""
        before, self._failed = self._failed, self._failures()
        added = newly(self._failed, {each.said for each in before})
        if added:
            warn(f"making a row failed:\n{told(joined([each.error for each in added]))}\n"
                 "The sketch goes on with the rows it has.", added[0].site)

    def _raised(self, known: BaseException | None = None) -> list[Exception]:
        """What handlers raised since this was last asked, but for what is told by ``known``, by which the frame itself failed."""
        problems = [] if (events := self._events()) is None else events.raised()
        return problems if known is None else [each for each in problems if not is_told_by(each, known)]

    def _tell(self, known: BaseException | None = None) -> None:
        """Raises what handlers raised in this frame, which went on all the same, or failed by what is ``known``."""
        problems = self._raised(known)
        if problems:
            raise beside(problems[0], problems[1:])

    def _settle(self) -> None:
        """Ends what has left the picture, now that this is as it is."""
        if self.sketch._is_function:
            self.instance.let_go()

    def _turn(self, time: float | None) -> None:
        """Moves the clock to a time, with all that the sketch does on the way there."""
        context = self.context
        clock = context.clock
        for _ in clock.steps_to(clock.time if time is None else time):
            context.pointer.latch()
            context.keys.latch()
            try:
                self._call("update")
            finally:
                context.pointer.settle()
                context.keys.settle()
        if self.sketch._is_function:
            self.instance.turn()

    def _compose(self, live: float | None, pixel_ratio: float | None, waits: bool) -> ComposedFrame:
        """What the sketch shows at the time its clock stands at, painted."""
        context = self.context
        clock = context.clock
        canvas = context.canvas
        canvas._wipe()
        product = self._call("draw")
        if isinstance(product, Element):
            context.tree.render(product)
            product = context.tree
        elif product is None:
            if not callable(getattr(self.instance, "draw", None)):
                product = context._described()
                if product is None and self._set_up is not None:
                    product = context.tree
                    product.render(self._set_up)
            if product is None:
                product = canvas
                self._check_return(canvas)
        elif isinstance(product, composition.Layer):
            product = composition.stack(product)
        elif not (isinstance(product, composition.Node) or is_maker(product)):
            problem = TypeError("draw() returns nothing to show self.context.canvas, or what it shows: a description, "
                                "one element such as box(...), or a Graphics, a Tree, a Page, a World, a Video, a Guest, or a "
                                f"composition such as stack(...) or layer(...) of them, not {product!r}")
            raise blame(problem, "it is written here", begins(getattr(self.instance, "draw", None)))
        if self._set_up is not None:
            described = context._described()
            if described is not None and all(held is not self._set_up for held in described.root.element.children):
                self._set_up = None
        self._names.turn()
        pixel_ratio = self.settings.pixel_ratio if pixel_ratio is None else pixel_ratio
        painter = Painter(clock.time, pixel_ratio if live is None else live, canvas=canvas,
                          names=self._names, live=live is not None, waits=waits)
        composed = painter.composition(product)
        width, height = self.settings.size
        frame = ComposedFrame(width, height, clock.time, clock.frame_count, painter.surfaces, composed,
                      self.settings.pixel_ratio, self._stream)
        frame._session = self
        frame._tree = product if isinstance(product, Tree) else None
        if painter.parts:
            frame._live, frame._parts = painter.pixel_ratio, painter.parts
        clock.frame_count += 1
        return frame

    def _check_return(self, canvas: Graphics) -> None:
        """Says once when draw() showed an empty canvas while the sketch holds makers of its own."""
        if self._warned or canvas.picture.transcript():
            return
        held = [name for name, value in vars(self.instance).items() if name != "context" and is_maker(value)]
        if self.context._described() is not None:
            held.append("context.tree")
        if held:
            self._warned = True
            warnings.warn(f"{type(self.instance).__name__}.draw() returned nothing, so the frame is the canvas, "
                          f"which it left empty; it holds {', '.join(held)}: return what should be shown",
                          stacklevel=3)

    def run_to(self, time: float, pixel_ratio: float | None = None) -> ComposedFrame:
        """Moves the clock frame by frame at the sketch's ``fps`` up to ``time`` and returns that frame.

        ``pixel_ratio`` is the pixels a unit it is to be drawn at, as for :meth:`frame`.

        This is how a still is taken of a sketch whose state builds up:
        every frame on the way is drawn as a live one would be, so the
        still does not depend on how fast a machine is, and a page's
        transitions start when its tree changed. Nothing is rasterised on
        the way, except where a frame reads the one before it, itself or in
        something it shows: such a frame is drawn on the device, so the
        last one finds its history there. No frame on the way is painted
        live, so a still of a session that was shown live is the still of
        one that never was.
        """
        clock = self.context.clock
        step = 1.0 / self.settings.fps
        if time < clock.time:
            raise ValueError("the clock only runs forward: start a new session to go back")
        # Whole frames are counted so that rounding never adds or drops one.
        frames = int((time - clock.time) / step + 1e-9)
        start = clock.time
        times = [start + index * step for index in range(1, frames + 1)]
        if self.instance is None or clock.frame_count == 0:
            times.insert(0, start)
        if not times or times[-1] < time - 1e-9:
            times.append(time)
        frame = None
        for moment in times:
            if frame is not None and frame.feeds_back:
                frame.feed(pixel_ratio)
            frame = self._frame(moment, None, pixel_ratio)
        return frame

    def frames(self, count: int, time: float | None = None, pixel_ratio: float | None = None) -> Iterator[ComposedFrame]:
        """``count`` frames one after another at the sketch's ``fps``, the first at ``time`` or at the present time.

        The first is reached as :meth:`run_to` reaches it, and each is
        described when it is asked for, once. A frame that reads the one
        before it finds it where each was drawn on the device before the
        next was asked for.
        """
        first = self.time if time is None else time
        for index in range(count):
            moment = first + index / self.settings.fps
            yield self._frame(moment, None, pixel_ratio) if index else self.run_to(moment, pixel_ratio)

    def render(self, time: float | None = None, target: str = "auto",
               pixel_ratio: float | None = None, region: Region | None = None) -> _native.Image:
        """A still of the sketch at ``time``, in seconds, or at the time its settings ask for, or of a ``region`` of it."""
        if region is not None:
            region = _region.read(region, self.settings.size)
        return self.run_to(self.settings.capture_at if time is None else time, pixel_ratio).render(target, pixel_ratio, region)

    # -- input -----------------------------------------------------------

    def pointer(self, x: float, y: float, pressed: bool | None = None, inside: bool = True, button: int = 0) -> None:
        """Tells the sketch where the pointer is, and with ``pressed`` whether a button of it is held down now.

        ``button`` is which, as the DOM counts them: 0 the main one, 1 the
        middle one and 2 the second. What reads the pointer, as
        ``context.pointer`` and the pointer of a frame, knows of the main one.
        """
        self.context.pointer.move(x, y, pressed if button == 0 else None, inside)
        for events in self._listening():
            events.pointer(x, y, None if pressed is None else bool(pressed), bool(inside), button)

    def wheel(self, delta_x: float, delta_y: float) -> None:
        """Tells the sketch that the wheel was turned where the pointer is, in pixels: more than 0 to the right, and down."""
        for events in self._listening():
            events.wheel(delta_x, delta_y)

    def key(self, name: str, pressed: bool = True) -> None:
        """Tells the sketch a key went down or came up. One that is held and said to go down again did not."""
        keys = self.context.keys
        changed = pressed is not keys.pressed(name)
        if pressed:
            keys.press(name)
        else:
            keys.release(name)
        for events in self._listening() if changed else ():
            events.key(name, pressed)

    def _events(self) -> Delivery | None:
        """What hands on what happens to the things of a sketch that is a function, once that runs."""
        return self.instance.events if self.sketch._is_function and self.instance is not None else None

    def _listening(self) -> list[Delivery]:
        """What notes all that a host says: that of the version there is, and of each that is to go on where this one fails.

        Such a one hands it on only then, and so knows of a button that came up while it rested.
        """
        own = self.instance.listening() if self.sketch._is_function and self.instance is not None else []
        return own if self._replaced is None else [*own, *self._replaced._listening()]

    def _forget(self) -> None:
        """Lets go of what was pressed for the version before this one and is not handed on yet."""
        if (events := self._events()) is not None:
            events.forget()

    def _leave(self) -> None:
        """Tells what the pointer is over that it is left, before another version takes over the values this one holds."""
        if (events := self._events()) is not None:
            with self._at_work(), _files.Within(self.sketch.path):
                self.instance.show_again()
                events.leave()
            self._tell()
