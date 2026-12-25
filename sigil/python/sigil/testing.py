"""One way to test a sketch, or a component of one: mount it, look for what stands, let time pass, and measure.

:func:`mount` runs a component as a window does, on :class:`sigil.live.Live`,
for as long as a ``with`` block lasts::

    from sigil.testing import mount

    with mount(counter) as page:
        reading = page.find("0 beats")
        page.advance(seconds=2)
        assert page.find("4 beats") is reading

What it answers is a :class:`Mounted`. Nothing passes by itself: the clock
stands until :meth:`Mounted.advance` moves it, one frame of the sketch at a
time, so a test comes out the same on a fast machine and on a slow one. What
is found is the thing the body made, to be assigned to and measured as the
component itself does it.

Two things are otherwise than in a window, so that a test does not depend on
the machine or on what else is running on it. A :class:`~sigil.video.Video`
shows the frame of its time in every picture, which waits for that as a still
does. And what another program publishes does not reach a :mod:`sigil.guest`,
which shows nothing here.
"""

from __future__ import annotations

import gc
import inspect
import math
import re
import sys
import warnings
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Generic, overload
from warnings import WarningMessage

from . import _bound
from ._checked import numbers
from ._native import Image
from ._reports import beside
from .elements import Element, Placed
from .elements.counts import Counts
from .elements.kind import TEXT
from .elements.paint import shown
from .elements.selector import parsed
from .elements.span import flat
from .live import Live, _deliver
from .session import Session
from .sketch import Settings, Sketch, _asks, _parameters, as_sketch, declared
from .world.objects import Group
from .world.stage import Stage
from .world.thing import SceneThing

if TYPE_CHECKING:
    from typing_extensions import TypeVar

    # What find() answers for words: the element of a sketch that is a function, and of a class where one stands.
    Found = TypeVar("Found", default=Element)
else:
    from typing import TypeVar

    Found = TypeVar("Found")

__all__ = ["Mounted", "mount"]

# How many lines of what stands a refusal shows, and how many characters of a text a line does.
_LINES = 40
_CHARACTERS = 60


class _Watched(Live):
    """A sketch run as a host runs one, with what the host would report of a failure kept for the test to raise."""

    def __init__(self, sketch: Sketch, target: str) -> None:
        self.problem: BaseException | None = None
        super().__init__(sketch=sketch, target=target, report=lambda message: None)
        assert self.session is not None
        # Between two frames no time passes on the wall, in which what is on its way could come by itself.
        self.session._exact = True

    def _fail(self, doing: str) -> None:
        super()._fail(doing)
        problem = sys.exception()
        assert problem is not None, "an exception is being handled"
        self.problem = problem if self.problem is None else beside(self.problem, [problem])


class Mounted(Generic[Found]):
    """A component that is mounted, for as long as the block of :func:`mount` lasts.

    To an editor it is a ``Mounted[Element]`` where that is a function, and
    a ``Mounted[Placed]`` where it is a class, by what :meth:`find` answers.

    An error of the component's own, raised in a function under
    :func:`~sigil.use_frame`, in a drawing or in a row that comes, is raised
    by the call of a method here that led to it, as it is. That of a row is
    raised once, and the frame it was raised in is drawn with the others.
    """

    #: The warnings raised since the component was mounted, those of its body the first, whoever raised them: the
    #: test's own and those of another component mounted meanwhile are among them. Each is a
    #: :class:`warnings.WarningMessage` with its ``message``, ``category``, ``filename`` and ``lineno``.
    warnings: list[WarningMessage]

    def __init__(self, live: _Watched, given: list[WarningMessage]) -> None:
        self._live: _Watched | None = live
        self.warnings = given
        # Frames are counted from a time that was reached, so that adding never drifts.
        self._origin, self._passed = 0.0, 0

    # -- time ---------------------------------------------------------------------

    @property
    def time(self) -> float:
        """The seconds on the sketch's clock, which is at 0 as the block begins."""
        return self._running().playback.time

    def advance(self, frames: int | None = None, *, seconds: float | None = None) -> int:
        """Lets time pass by so many frames of the sketch, one unless it is said, or by so many ``seconds``.

        Each is a whole frame, ``1 / fps`` seconds after the one before: what
        came of the pointer and the keys is seen, the functions under
        :func:`~sigil.use_frame` are called, rows come and go, and a picture
        is drawn where it would show anything new. ``seconds`` are the frames
        that make them, and where they come to no whole number of frames a
        shorter one is the last.

        The answer is how many of the frames had a picture: 0 says that
        nothing that is seen changed.
        """
        live = self._running()
        fps = self._session().settings.fps
        if seconds is None:
            frames = 1 if frames is None else frames
            if isinstance(frames, bool) or not isinstance(frames, int):
                raise TypeError(f"advance() takes a whole number of frames, not {frames!r}: a time is given by its name, "
                                "advance(seconds=0.5)")
            whole, end = frames, None
        else:
            if frames is not None:
                raise TypeError("advance() goes on by frames or by seconds: give it one of the two")
            numbers(seconds=seconds)
            whole = math.floor(seconds * fps + 1e-6)
            end = live.playback.time + seconds if seconds * fps - whole > 1e-6 else None
        if whole < 0 or not (whole or end is not None):
            raise ValueError("advance() goes on by at least one frame, or by more than no seconds: the clock of a sketch "
                             "runs forward, and mount() begins another at 0")
        pictures = 0
        for _ in range(whole):
            self._passed += 1
            pictures += self._step(self._origin + self._passed / fps)
        if end is not None:
            pictures += self._step(end)
            self._origin, self._passed = end, 0
        return pictures

    def _step(self, time: float) -> bool:
        """One turn of the loop of a host, to a time; says whether it had a picture."""
        live = self._running()
        _bound.release()
        drawn = live.step(time - live.playback.time)
        self._raise()
        return drawn is not None

    # -- input --------------------------------------------------------------------

    def pointer(self, x: float, y: float, pressed: bool | None = None, inside: bool = True, *, button: int = 0) -> None:
        """Has the pointer be at a point of the frame, in its units, as a window reports it.

        ``pressed`` says whether it is held down from now on, and is left as
        it was where it is not said; ``inside`` whether it is over the frame.
        ``button`` is the one that is held, 0 the main one, 1 the middle one
        and 2 the second.
        The component sees it in the next frame, so :meth:`advance` follows.
        """
        numbers(x=x, y=y)
        _said("inside", inside, "over the frame", "beside it")
        _button(button)
        if pressed is not None:
            _said("pressed", pressed, "held down", "let go, and is left out for it to stay as it was")

        self._report({"type": "pointer", "x": x, "y": y, "pressed": pressed, "inside": inside, "button": button})

    @overload
    def click(self, thing: Element | SceneThing, /, *, button: int = 0) -> None: ...

    @overload
    def click(self, x: float, y: float, /, *, button: int = 0) -> None: ...

    def click(self, x: Any, y: float | None = None, /, *, button: int = 0) -> None:
        """Presses and lets go in the middle of a thing as it is seen now, or at a point of the frame.

        It is what :meth:`pointer` does three times, there, down and up, so
        whatever is under that point hears it, in the order it is seen. A
        thing that is not met in its middle, as one with a hole there, one
        that is cut off or one the pointer passes over, is refused. The
        component sees it in the next frame.
        """
        _button(button)
        if y is None:
            if not isinstance(x, (Element, SceneThing)):
                raise TypeError(f"click() takes a thing that find() answered, or the x and the y of a point, not {x!r}")
            x, y = self._middle(x)
        self.pointer(x, y)
        self.pointer(x, y, True, button=button)
        self.pointer(x, y, False, button=button)

    def _middle(self, thing: Element | SceneThing) -> tuple[float, float]:
        """The point of the frame in the middle of a thing, where the pointer meets it."""
        if isinstance(thing, Element):
            place = thing.place
            x, y = thing.to_global(place.width / 2, place.height / 2)
        else:
            stage = getattr(thing._place, "stage", None)
            scene = next((each._thing for each, _ in self._standing() if isinstance(each, Placed)
                          and stage is not None and each.element.content is stage), None)
            if scene is None:
                raise LookupError(f"{thing!r} stands in no scene now, so there is nowhere to click it")
            x, y, _ = scene.project(thing.bounds.center)
        events = self._session()._events()
        if events is not None and not any(thing in path for path in events.under(x, y)):
            there = next((path[0] for path in events.under(x, y)), None)
            raise LookupError(f"the middle of {thing!r}, ({x:g}, {y:g}), is not where the pointer meets it: "
                              + ("nothing is met there" if there is None else f"{there!r} is met there")
                              + ". Click at a point of it that is seen, click(x, y)")
        return x, y

    def wheel(self, delta_x: float = 0.0, delta_y: float = 0.0) -> None:
        """Turns the wheel where the pointer is, in pixels: more than 0 is to the right, and down.

        The component sees it in the next frame, as it does the pointer.
        """
        numbers(delta_x=delta_x, delta_y=delta_y)
        self._report({"type": "wheel", "delta_x": delta_x, "delta_y": delta_y})

    def key(self, name: str, pressed: bool = True) -> None:
        """Has a key go down, or with ``pressed`` false come up, by the name a window gives it, such as ``"ArrowLeft"``.

        The component sees it in the next frame, as it does the pointer.
        """
        if not isinstance(name, str) or not name:
            raise TypeError(f"key() takes the name a window gives a key, such as 'a', 'Enter', 'ArrowLeft' or ' ', not {name!r}")
        _said("pressed", pressed, "going down", "coming up")
        self._report({"type": "key", "key": name, "pressed": pressed})

    def _report(self, event: dict[str, Any]) -> None:
        _deliver(self._running(), event)
        self._raise()

    # -- what came of it ----------------------------------------------------------

    def image(self) -> Image:
        """The last picture that was drawn, as pixels.

        A thing assigned to in the test is in the picture of the next frame.
        """
        image = self._running().image
        assert image is not None, "the first frame has a picture, or mount() raises"
        return image

    @property
    def counts(self) -> Counts:
        """The work done for the elements since the component was mounted: ``arranged`` is how many times it was laid out.

        Each count only goes up: read them before and after, and the
        difference, ``page.counts - before``, is the work done in between.
        """
        return self._session().context.tree.counts

    # -- what stands --------------------------------------------------------------

    @overload
    def find(self, words: str | re.Pattern[str], /, *, selector: str | None = None, key: Any = None) -> Found: ...

    @overload
    def find(self, words: None = None, /, *, selector: str | None = None, key: Any = None) -> Any: ...

    def find(self, words: str | re.Pattern[str] | None = None, /, *, selector: str | None = None, key: Any = None) -> Any:
        """The one thing that shows ``words``, that a ``selector`` matches or that has a ``key``.

        ``words`` are the whole of what a text shows, or a pattern,
        ``re.compile("beats")``, that is found somewhere in it. A line break
        and a run of spaces are one space. Only what is displayed shows
        words. A text given to an element as a bare string is answered as
        the thing it is in.

        ``selector`` is one a rule of a stylesheet takes, such as
        ``".reading"`` or ``"text.reading"``. The things of a scene go by the
        name of the function that makes them, as in ``"cuboid"`` and
        ``"point_light"``. Of several of the three, all hold of what is found.

        What is on its way out is passed over, and :meth:`leaving` answers
        it. None, or more than one, is a
        :class:`LookupError` that shows what stands. In a sketch that is a
        class, whose elements are values made anew for every frame, the
        answer is the :class:`~sigil.elements.Placed` of the element: it is
        asked for its ``place`` and its ``origin``, and is not assigned to.
        """
        found = self.find_all(words, selector=selector, key=key)
        if len(found) == 1:
            return found[0]
        by = _by(words, selector, key)
        if not found:
            raise LookupError(f"nothing is found by {by}{self._otherwise(words)}. This is what stands:\n{self._outline(())}")
        raise LookupError(f"{len(found)} things are found by {by}, and find() answers one: say more of it, or take them "
                          f"all with find_all(). They are marked in what stands:\n{self._outline(found)}")

    def _otherwise(self, words: Any) -> str:
        """What to write where a text that is shown nowhere is a selector or a key of something, or looks like a selector."""
        if not isinstance(words, str):
            return ""
        ways = [name for name in ("selector", "key") if name == "selector" and words.startswith(".") or self._has(**{name: words})]
        return f": as a {ways[0]} it is written find({ways[0]}={words!r})" if ways else ""

    def _has(self, **by: Any) -> bool:
        try:
            return bool(self.find_all(**by))
        except ValueError:
            # No selector at all.
            return False

    @overload
    def find_all(self, words: str | re.Pattern[str], /, *, selector: str | None = None,
                 key: Any = None) -> list[Found]: ...

    @overload
    def find_all(self, words: None = None, /, *, selector: str | None = None, key: Any = None) -> list[Any]: ...

    def find_all(self, words: str | re.Pattern[str] | None = None, /, *, selector: str | None = None,
                 key: Any = None) -> list[Any]:
        """Every thing that :meth:`find` would answer, in the order they stand in, which may be none."""
        if words is None and selector is None and key is None:
            raise TypeError("a thing is found by the words it shows, by a selector or by its key: write "
                            "find('0 beats'), find(selector='.reading') or find(key='reading')")
        if words is not None and not isinstance(words, (str, re.Pattern)):
            raise TypeError(f"a thing is found by the words it shows, a text or a pattern, not by {words!r}")
        compounds = None if selector is None else parsed(selector)
        asked = _spaced(words) if isinstance(words, str) else words
        found: dict[int, Any] = {}
        for each, _ in self._standing():
            if asked is not None:
                shows = _words(each)
                if shows is None or not (shows == asked if isinstance(asked, str) else asked.search(shows)):
                    continue
            if compounds is not None and not any(compound.matches(*_matched(each)) for compound in compounds):
                continue
            if key is not None and _key(each) != key:
                continue
            thing = _thing(each)
            found.setdefault(id(thing), thing)
        return [*found.values()]

    def children(self, thing: Any = None) -> list[Any]:
        """What stands in a thing now, in order: in an element, in a scene or in a group; of the frame, what fills it.

        The things of a list and of a condition stand there in place of
        these, and what is on its way out is passed over::

            first, second = page.children(page.find(selector="scene"))[:2]
        """
        return [*{id(found): found for found in map(_thing, _held(self._stands(thing))) if found is not thing}.values()]

    def leaving(self) -> list[Any]:
        """What is on its way out, in the order it stands: a list or a condition let go of it, and it is still seen.

        It is what goes out by its ``transition`` to its ``ending_style``,
        and may be asked where it is until it has gone::

            names.set([])
            page.advance(seconds=0.5)
            assert page.leaving() == [row] and page.find_all(key="a") == []
        """
        def walk(holder: Placed) -> Iterator[Any]:
            for each in holder.children:
                if not each.leaving:
                    yield from walk(each)
                else:
                    yield each if each._left is None else each._left
        return [*walk(self._root())]

    def words(self, thing: Any = None) -> str:
        """The words a thing shows now, as :meth:`find` would find it by them; of the frame, all that are shown.

        Of what holds texts they are the words of each, in the order they
        stand in, with a space between two. Where none are shown they are
        ``""``::

            assert page.words(page.find(selector=".reading")) == "4 beats"
        """
        holder = self._stands(thing)
        return " ".join(shows for each in (holder, *(each for each, _ in self._standing(holder))) if (shows := _words(each)))

    def outline(self) -> str:
        """What stands, a line for each thing under what holds it: its kind, its classes, its key and the words it shows."""
        return self._outline((), None)

    def _outline(self, marked: Any, lines: int | None = _LINES) -> str:
        """What stands, those of ``marked`` with a mark, cut after so many ``lines`` but for the ones marked."""
        names = {id(each) for each in marked}
        written = []
        rest = 0
        for number, (each, depth) in enumerate(self._standing()):
            is_marked = id(_thing(each)) in names
            if lines is not None and number >= lines and not (is_marked and len(written) < 2 * lines):
                rest += 1
                continue
            written.append(f"{'>' if is_marked else ' '} {'  ' * depth}{_line(each)}")
        if rest:
            written.append(f"  and {rest} more, which outline() has too")
        return "\n".join(written)

    def _stands(self, thing: Any) -> Any:
        """What a thing stands as, which is the thing itself in a scene; of ``None``, the frame."""
        root = self._root()
        if thing is None:
            return root
        holder = thing if isinstance(thing, (Placed, SceneThing)) else getattr(thing, "_placed", None)
        if holder is None:
            raise ValueError(f"{thing!r} stands nowhere on the frame: ask a thing that find() answers")
        return holder

    def _standing(self, holder: Any = None) -> Iterator[tuple[Placed | SceneThing, int]]:
        """Everything that stands on the frame or in ``holder``, each with how many others it is in, in the order of the tree."""
        def walk(holder: Placed | SceneThing, depth: int) -> Iterator[tuple[Placed | SceneThing, int]]:
            for each in _held(holder):
                yield each, depth
                yield from walk(each, depth + 1)
        return walk(self._root() if holder is None else holder, 0)

    def _root(self) -> Placed:
        """The frame as what holds the element the body returned, with all that was written until now."""
        tree = self._session().context.tree
        tree.lay_out()
        root = tree.root
        if root is None:
            raise LookupError("no element stands: this sketch is a class that draws on self.context.canvas, or shows "
                              "what another maker made")
        return root

    # -- the end ------------------------------------------------------------------

    def _running(self) -> _Watched:
        if self._live is None:
            raise RuntimeError("the block of mount() is over, and what it mounted has ended: ask inside the block")
        return self._live

    def _session(self) -> Session:
        session = self._running().session
        assert session is not None
        return session

    def _raise(self) -> None:
        """Raises what went wrong in the component since this was last asked."""
        live = self._running()
        problem, live.problem = live.problem, None
        if problem is not None:
            raise problem

    def _end(self) -> None:
        """Ends what was mounted, and lets go of what it held, such as an open video."""
        session, self._live = self._session(), None
        try:
            session.finish()
        finally:
            # Its elements and its context are in cycles, and the collector seldom comes by itself.
            del session
            gc.collect()


@overload
def mount(component: Callable[[], Element], /, *, size: tuple[float, float] | None = None, fps: float | None = None,
          pixel_ratio: float | None = None, target: str = "live") -> AbstractContextManager[Mounted[Element]]: ...


@overload
def mount(component: type, /, *, size: tuple[float, float] | None = None, fps: float | None = None,
          pixel_ratio: float | None = None, target: str = "live") -> AbstractContextManager[Mounted[Placed]]: ...


@overload
def mount(component: Sketch, /, *, size: tuple[float, float] | None = None, fps: float | None = None,
          pixel_ratio: float | None = None, target: str = "live") -> AbstractContextManager[Mounted[Any]]: ...


def mount(component: Callable[[], Any] | type | Sketch, /, *, size: tuple[float, float] | None = None,
          fps: float | None = None, pixel_ratio: float | None = None, target: str = "live") -> AbstractContextManager[Mounted[Any]]:
    """Mounts a component for as long as a ``with`` block lasts, and answers the :class:`Mounted` to test it by.

    ``component`` is a function that takes nothing and returns an element,
    whether or not it is under :func:`~sigil.sketch`. One that takes
    something, or that answers a body and no element, is called in a function
    written there::

        with mount(lambda: dial(level)) as page: ...
        with mount(lambda: scene(arm(length=2))) as page: ...

    A sketch read from its file is mounted too,
    ``mount(sigil.load("sketches/clock.py"))``, and so is a class under
    :func:`~sigil.sketch`, in which what is found is measured and not
    assigned to. What stands at the top of a file, such as a signal there, is
    made as the file is read: load the sketch in each ``mount``, or one that
    is mounted again goes on with what was left there.

    ``size`` is the width and the height of the frame, ``fps`` how many
    frames a second has and ``pixel_ratio`` how many pixels a unit has: each
    is the sketch's own, and else what a sketch has that states none.
    ``target`` is what draws the pictures. ``"live"`` is what a window has;
    ``"cpu"`` has the same pixels on every machine, and refuses what only a
    graphics device draws.

    As the block begins, the body has run and the first picture is drawn, at
    0 seconds. As it ends the component does: its cleanups run, also where the
    block raised, nothing it followed is followed any longer, and what it
    held, such as an open video, is let go. An error in
    a cleanup is raised there, or noted on the one that the block raised.
    """
    return _Mounting(_mounted(_sketch(component, {"size": size, "fps": fps, "pixel_ratio": pixel_ratio}), target))


class _Mounting(AbstractContextManager[Mounted[Any]]):
    """What a ``with`` statement is written over. Nothing runs until its block begins."""

    def __init__(self, block: AbstractContextManager[Mounted[Any]]) -> None:
        self._block = block

    def __enter__(self) -> Mounted[Any]:
        return self._block.__enter__()

    def __exit__(self, *raised: Any) -> bool | None:
        return self._block.__exit__(*raised)

    if not TYPE_CHECKING:
        # Hidden from an editor, which would take a name it does not know for one of these.
        def __getattr__(self, name: str) -> Any:
            if name.startswith("_"):
                raise AttributeError(name)
            raise AttributeError(f"mount() has mounted nothing yet, so there is no '{name}': a component stands for as long "
                                 f"as a block does, 'with mount(...) as page:', and page.{name} is asked in that")


@contextmanager
def _mounted(sketch: Sketch, target: str) -> Iterator[Mounted[Any]]:
    """The block of :func:`mount`."""
    with warnings.catch_warnings():
        given = _noting()
        page = Mounted(_Watched(sketch, target), given)
        try:
            page._step(0.0)
            yield page
        except BaseException as error:
            try:
                page._end()
            except Exception as problem:
                error.add_note(f"ending what was mounted, {type(problem).__name__}: {problem}")
            raise
        page._end()


def _sketch(component: Any, stated: dict[str, Any]) -> Sketch:
    """The sketch that runs a component, with what is ``stated`` of it in place of its own settings."""
    stated = {name: value for name, value in stated.items() if value is not None}
    if isinstance(component, Element):
        raise TypeError(f"mount() takes the component and not what it returned, {component!r}: write mount(counter), or "
                        "mount(lambda: counter(3)) where it takes something")
    if inspect.isfunction(component) and _asks(_parameters(component)):
        name = component.__name__
        raise TypeError(f"mount() calls {name}() with nothing, and it takes something: give it that in a function of its "
                        f"own, mount(lambda: {name}(...))")
    if declared(component):
        sketch = as_sketch(component)
    elif inspect.isfunction(component):
        # Taken as it is and not declared, which would leave the author's own function a sketch from then on.
        sketch = Sketch(Settings(name=component.__name__), component)
    else:
        instead = ("" if not callable(component) else ": put @sketch over the class" if inspect.isclass(component) else
                   ": call it in a function written there, mount(lambda: ...)")
        raise TypeError(f"mount() takes a component, a function that returns an element, or a sketch, not {component!r}{instead}")
    return sketch.replace(**stated) if stated else sketch


def _noting() -> list[WarningMessage]:
    """Has every warning from here on be listed as well as shown, each time it is raised, and answers the list."""
    given: list[WarningMessage] = []
    show = warnings.showwarning

    def note(message: Any, category: Any, filename: str, lineno: int, file: Any = None, line: str | None = None) -> None:
        given.append(WarningMessage(message, category, filename, lineno, file, line))
        show(message, category, filename, lineno, file, line)

    # Put last, so that what was asked of a warning before, such as that it be an error, is still done.
    warnings.simplefilter("always", append=True)
    warnings.showwarning = note
    return given


def _button(value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise TypeError(f"'button' is 0 for the main button, 1 for the middle one and 2 for the second, not {value!r}")


def _said(name: str, value: Any, true: str, false: str) -> None:
    if not isinstance(value, bool):
        raise TypeError(f"'{name}' is True for {true} and False for {false}, not {value!r}")


# -- one of what stands ---------------------------------------------------------------


def _held(holder: Placed | SceneThing) -> list[Any]:
    """What stands in one that does, but for what is on its way out."""
    if isinstance(holder, SceneThing):
        stage = getattr(holder._place, "stage", None)
        return stage.standing(holder) if isinstance(holder, Group) and stage is not None else []
    if isinstance(holder.element.content, Stage):
        return holder.element.content.standing()
    return [child for child in holder.children if not child.leaving]


def _thing(each: Placed | SceneThing) -> Any:
    """What a test is given for one of what stands: the thing the body made, or of a sketch that is a class the element."""
    around = each
    while isinstance(around, Placed):
        if around._thing is not None:
            return around._thing
        around = around.parent
    return each


def _words(each: Placed | SceneThing) -> str | None:
    """The words a text shows, where it is displayed."""
    if not isinstance(each, Placed) or each.element.kind is not TEXT or not _displayed(each):
        return None
    return _spaced(flat(each.shows)[0])


def _displayed(placed: Placed | None) -> bool:
    return placed is None or shown(placed) and _displayed(placed.parent)


def _spaced(words: str) -> str:
    return " ".join(words.split())


def _matched(each: Placed | SceneThing) -> tuple[str, frozenset[str], bool, frozenset[str]]:
    """What a selector is held against: the kind of one, its classes, whether it is a stylesheet's root, and its states."""
    if isinstance(each, SceneThing):
        return each._called, frozenset(), False, frozenset()
    states = frozenset() if each._thing is None else each._thing._states
    return each.element.kind.name, each.element.classes, each.element.stylesheet is not None, states


def _key(each: Placed | SceneThing) -> Any:
    return each._given.get("key") if isinstance(each, SceneThing) else each.key


def _line(each: Placed | SceneThing) -> str:
    kind, classes, *_ = _matched(each)
    said = [kind + "".join(f".{name}" for name in sorted(classes))]
    key, words = _key(each), _words(each)
    if key is not None:
        said.append(f"key={key!r}")
    if words is not None:
        said.append(repr(words if len(words) <= _CHARACTERS else words[:_CHARACTERS - 3] + "..."))
    if isinstance(each, Placed) and not shown(each):
        said.append("(not displayed)")
    return " ".join(said)


def _by(words: Any, selector: str | None, key: Any) -> str:
    """What a thing was looked for by, as a refusal says it."""
    by = [] if words is None else [f"the words {words!r}" if isinstance(words, str) else f"the pattern {words.pattern!r}"]
    if selector is not None:
        by.append(f"the selector {selector!r}")
    if key is not None:
        by.append(f"the key {key!r}")
    return " and ".join(by)
