"""The component whose body is running, and what ends with it.

A component is a function that makes things, and its body runs once. What it
made belongs to its :class:`Owner`, and so do the functions it gave to be
called later: when the owner ends, all of it does. A function that makes
things and is called in a body is part of that body and belongs to the same
owner. The component of a row of a list, or of a condition, has an owner of
its own, which ends when the row is gone; while the row is on its way out all
it owns rests.

Code of a sketch runs in other places too, and a thing made in one of those
would belong to nothing: at the top of the file, before any component runs,
and in what is run again and again, the function of a computed and a drawing.
Where such code is running is a :class:`Place`, which refuses what is not to
be done there and says where it goes.

All of this is of a sketch that is a function. In one that is a class, and in
a program that runs no sketch, no place is known and nothing is refused.

Like the reading of signals, what is running is kept for the whole module,
for the one thread that runs the sketch.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from threading import current_thread, get_ident
from types import CodeType, FrameType
from typing import Any, NamedTuple, TypeAlias, TypeVar
from weakref import WeakSet, ref

from sigil._reports import PACKAGE, Site, blame, line_of, warn
from .reading import ReadOnceWarning, read_once

__all__ = ["Given", "Owner", "Place", "Site", "on_cleanup"]

Function = TypeVar("Function", bound=Callable[[], object])

# How many of the author's calls are noted for a thing: the one that made it, and those that led there. A thing may be
# made a hundred calls deep, and noting it is to cost no more there.
MOST = 4


# The components whose bodies gave a thing to what holds it.
Holders: TypeAlias = "tuple[ref[Owner], ...]"


class Given(NamedTuple):
    """A function that a body gave to be called later, and where in the body that was."""

    function: Any
    site: Site


class Place:
    """Where code of a sketch is running: ``where`` says it in an error, and ``instead`` what to write in its stead.

    One that ``makes`` is a place where things are made. One that is
    ``later`` runs once a body has, when what that made may stand, and may
    write what brings and takes things.
    """

    __slots__ = ("where", "instead", "makes", "later")

    def __init__(self, where: str, instead: str = "", *, makes: bool = False, later: bool = False) -> None:
        self.where, self.instead, self.makes, self.later = where, instead, makes, later

    def making(self, what: str) -> None:
        """Refuses a thing made here by the call of ``what``, where it would belong to nothing."""
        if not self.makes:
            raise RuntimeError(f"{what}(...) is called {self.where}, where what it makes would belong to no component: "
                               f"{self.instead}")


#: The body of a component.
BODY = Place("in the body of a component", makes=True)
#: The function of a computed.
COMPUTED = Place("inside the function of a computed, which runs again whenever something it read has changed",
                 "call it in the body of the component; what is there only while a condition holds is given by "
                 "when(condition, component), and what is there for every item of a list by each(items, component)")
#: What draws with the pen.
DRAWING = Place("inside a drawing, which runs again whenever something it read has changed",
                "call it in the body of the component, and draw here with the pen")
#: A function that is called in every frame, which changes what the body made and makes nothing.
FRAME = Place("inside a function under @use_frame, which runs in every frame",
              "call it in the body of the component, and change what it made here by assigning to it, as in "
              "circle.translate_x = 5; what is there only while a condition holds is given by when(condition, "
              "component), and what is there for every item of a list by each(items, component)", later=True)
#: A function given to :func:`~sigil.signals.effects.effect` or :func:`~sigil.signals.effects.on_mount`.
EFFECT = Place("inside a function given to effect or on_mount, which runs once what the body made stands",
               "call it in the body of the component, and have the function here write a signal: what is there only "
               "while a condition holds is given by when(condition, component), and what is there for every item of a "
               "list by each(items, component)", later=True)
#: A function given to :func:`on_cleanup`, or answered by that of an effect.
CLEANUP = Place("inside a cleanup, which runs as what it is to end does",
                "call it in the body of the component")


class TopOfFile(Place):
    """The top of a file that is being read, whose sketch is not known yet.

    What is made there is noted and not refused, since a sketch that is a
    class may well keep it.
    """

    __slots__ = ("made",)

    def __init__(self) -> None:
        super().__init__("at the top of the file, which runs before any component does",
                         "call it in the body of the component")
        #: What was called first of all that made a thing, and the statement it was called for.
        self.made: tuple[str, Site] | None = None

    def making(self, what: str) -> None:
        if self.made is None:
            frame: FrameType | None = sys._getframe(1)
            while frame is not None and frame.f_code.co_name != "<module>":
                frame = frame.f_back
            # What a module of the package keeps of its own is no sketch's.
            if frame is not None and not frame.f_code.co_filename.startswith(PACKAGE):
                self.made = what, ((frame.f_code, frame.f_lasti),)

    def refuse(self) -> None:
        """Refuses what was made, now that the sketch turned out to be a function."""
        if self.made is not None:
            what, site = self.made
            raise blame(RuntimeError(f"{what}(...) is called {self.where}, where what it makes would belong to no "
                                     f"component: {self.instead}"), "it is called here", site)


# The owner of the sketch that is being run, and where its code is running: ``None`` where no sketch that is a
# function runs, and of the place where it is the package itself that is at work for one.
_owner: Owner | None = None
_place: Place | None = None


class At:
    """While it is open, code runs at a place, and for the sketch of an owner."""

    __slots__ = ("place", "owner", "_outer")

    def __init__(self, place: Place | None, owner: Owner | None) -> None:
        self.place, self.owner = place, owner

    def __enter__(self) -> None:
        global _owner, _place
        self._outer = _owner, _place
        _owner, _place = self.owner, self.place

    def __exit__(self, *raised: object) -> None:
        global _owner, _place
        _owner, _place = self._outer


def run(place: Place, function: Callable[..., Any], *given: Any) -> Any:
    """Runs ``function`` at ``place``, for the sketch that is being run; as it is where none that is a function is."""
    if _owner is None:
        return function(*given)
    with At(place, _owner):
        return function(*given)


def give(*functions: Any) -> None:
    """Notes functions that the body which is running gives to be called later."""
    if _place is BODY and _owner is not None:
        _owner.give(*functions)


class Work:
    """What is kept for the whole of one sketch, by all its owners together.

    ``turn`` counts the frames, whether or not a picture came of one, and
    ``began`` is what it was as the body last began to run.
    ``calls`` are the functions called in every frame, in the order they
    were given, as :mod:`sigil.frame` keeps them. ``told`` are the lists and
    conditions that may have changed since their rows were last made, and
    ``leaving`` the rows on their way out, both as
    :mod:`sigil.signals.rows` keeps them, and ``failing`` the lists that
    are without a row, or as they were, since something raised. ``awaiting``
    are those of them without one since what its body was to hold is held by
    others, with the owners of these. ``warned`` has each line that was
    warned of, by the kind of warning and its file, so that the many rows of one component say it
    once. ``shows`` are what holds the things rows answered and is no tree,
    as a scene does, each with a ``catch_up`` that lets go of what has left.
    ``begin`` is called with each row as it is made, once its body has
    run, and answers the row of a version before in whose place it goes on,
    if there is one, or is ``None``. ``check`` is called before that with
    what the body answered, and raises where nothing can show it, or is
    ``None``. ``stand`` has each element that a signal written since brought
    or took be mounted or let go, for one to be asked where it
    is, or is ``None`` where nothing is mounted for the sketch, and
    ``trees`` are those the bodies made themselves. ``observed``
    are the live values of where things are, as :mod:`sigil.elements.observed`
    keeps them, those of a component that has ended until they are told so.
    ``cut_off`` is the last frame, as ``turn`` counts them, in which those
    had not come to rest, and ``rows`` brings the rows of lists and conditions up to
    what was written among them, or is ``None``. ``heard`` are the words a
    handler was ever given by to a thing of the sketch. ``acting`` are the
    effects whose source may be another since they last acted, as
    :mod:`sigil.signals.effects` keeps them, and ``has_effects`` says
    whether there ever was one, as ``has_boundaries`` does of an error
    boundary. ``caught`` is what the boundaries caught in this frame, as
    :mod:`sigil.signals.boundary` keeps it. ``has_returned`` says that a row which was left out is shown,
    whose functions of a frame are still to be called, and ``is_painting``
    that the picture of the sketch is being painted. ``settle`` has rows come
    and go and effects act by what was written meanwhile, or is ``None``.
    ``feeds`` are what brings messages from outside, in the order the bodies
    opened them, each with a ``hear`` that has those heard which came since the
    last frame, and answers what was raised. ``handing`` is asked by its
    ``feed_before``, while the bodies are run in the place of those of a
    version before, for the feed whose line one of these is to take over, and
    is ``None`` otherwise. ``thread`` is the one that runs the sketch.

    Where the body runs again the sketch goes on, and all that is of one run
    of it begins with nothing: :meth:`set_aside` answers what there was, and
    :meth:`take_back` has it be there again where the new run is not to go on.
    """

    __slots__ = ("turn", "began", "calls", "told", "leaving", "failing", "awaiting", "warned", "shows", "begin", "check",
                 "stand", "trees", "observed", "cut_off", "rows", "heard", "acting", "has_effects",
                 "has_boundaries", "caught", "has_returned", "is_painting", "settle", "feeds", "handing",
                 "thread")

    began: int
    calls: dict[Any, None]
    told: dict[Any, None]
    leaving: dict[Any, None]
    failing: dict[Any, None]
    awaiting: dict[Any, list[ref[Owner]]]
    warned: set[tuple[type[Warning], str, int]]
    shows: dict[Any, None]
    trees: WeakSet[Any]
    observed: dict[Any, None]
    heard: set[str]
    acting: dict[Any, None]
    has_effects: bool
    has_boundaries: bool
    has_returned: bool
    caught: list[Any]
    feeds: dict[Any, None]

    def __init__(self) -> None:
        self.turn = self.cut_off = 0
        self.begin: Callable[[Any], Any] | None = None
        self.check: Callable[[Any], object] | None = None
        self.stand: Callable[[], object] | None = None
        self.rows: Callable[[], object] | None = None
        self.is_painting = False
        self.settle: Callable[[], object] | None = None
        self.handing: Any = None
        self.thread = get_ident()
        self._begin_run()

    def _begin_run(self) -> None:
        self.began = self.turn
        for name, made in _OF_A_RUN.items():
            setattr(self, name, made())

    def set_aside(self) -> dict[str, Any]:
        """Has nothing be there yet of the run of the body that is to begin, and answers what there is of the one until now."""
        aside = {name: getattr(self, name) for name in ("began", *_OF_A_RUN)}
        self._begin_run()
        return aside

    def take_back(self, aside: dict[str, Any]) -> None:
        """Has what was set aside be there again, once the run that began then has ended.

        What was told of a change meanwhile, by what both runs read, is still
        to be brought up to it.
        """
        meanwhile = {name: getattr(self, name) for name in ("told", "acting")}
        for name, value in aside.items():
            setattr(self, name, value)
        self.told.update(meanwhile["told"])
        self.acting.update(meanwhile["acting"])


# What is of one run of a body, each by what makes it as there is nothing yet.
_OF_A_RUN: dict[str, Callable[[], Any]] = {
    **dict.fromkeys(("calls", "told", "leaving", "failing", "awaiting", "shows", "observed", "acting", "feeds"), dict),
    **dict.fromkeys(("warned", "heard"), set), "trees": WeakSet, "caught": list,
    **dict.fromkeys(("has_effects", "has_boundaries", "has_returned"), bool)}


class BrokenOff(BaseException):
    """What is being painted is no longer to be shown, since an error boundary took what a part of it raised.

    It is no error, and nothing that looks after errors on the way is to
    take it for one.
    """


class Owner:
    """What a component holds, all of which ends with it.

    ``name`` is the component's, for an error to say, and ``time`` the time
    of the sketch it is part of, as a live value. ``cleanups`` are the
    functions it gave to :func:`on_cleanup`, as they were given,
    ``frames`` those it gave to be called in every frame, and ``lists`` the
    lists and conditions its body made, each with the owners of its rows.
    ``has_ended`` says that it holds nothing any more.
    ``given`` is every function the body gave to be called later, those
    among them, in the order it did, but for the components of its lists,
    each with the calls that led to it.

    The owner of a sketch has no other round it, and stays for as long as
    the sketch goes on. Within it is that of its ``body``, which is of no row: one ends and
    another comes as the body runs again. That of a ``row`` is within
    ``outer``, that of the component whose body made the list, and is
    ``depth`` owners deep; its ``body`` is the run of the sketch's it is part
    of. ``called`` are the calls that led to that list.
    ``boundary`` is what takes what is raised in the component, or ``None``.
    ``is_aside`` says of the owner of a body that another run of it is tried
    in its place, and all it owns rests until that one ends or this does.
    """

    __slots__ = ("name", "time", "outer", "row", "body", "called", "depth", "work", "cleanups", "frames", "lists", "given",
                 "has_ended", "is_aside", "boundary", "_reads", "__weakref__")

    def __init__(self, name: str, time: Any, outer: Owner | None = None, row: Any = None) -> None:
        self.name, self.time, self.outer, self.row = name, time, outer, row
        self.body: Owner = self if row is None or outer is None else outer.body
        # The calls that led to the list or the condition it is a row of, as many as are noted.
        self.called: Site = () if row is None or outer is None else (*outer.called, *row.rows.site)[-MOST:]
        self.depth: int = 0 if outer is None else outer.depth + 1
        self.work: Work = Work() if outer is None else outer.work
        self.cleanups: list[Callable[[], object]] = []
        self.frames: list[Any] = []
        self.lists: list[Any] = []
        self.given: list[Given] = []
        self.has_ended = self.is_aside = False
        self.boundary: Any = None
        # What the body read itself, by the code that did and the signal, each with its lines and the calls that led to
        # the first reading there. Those that were read in order to write are let go of as the signal is written.
        self._reads: dict[tuple[CodeType, object], dict[int, Site]] = {}

    def run(self, component: Callable[[], Any]) -> Any:
        """Runs the body of the component, and answers what it does."""
        try:
            with At(BODY, self):
                answered = component()
            self._warn()
            return answered
        finally:
            self._reads = {}

    def give(self, *functions: Any) -> None:
        """Notes functions that the body, which is running, gives to be called later."""
        site = here()
        self.given += [Given(function, site) for function in functions]

    def handed(self, error: Exception) -> bool:
        """Hands what was raised in the component to the nearest error boundary round it, and says whether one took it."""
        each: Owner | None = self
        while each is not None:
            if each.boundary is not None and each.boundary.take(error):
                return True
            each = each.outer
        return False

    def break_off(self, error: Exception) -> None:
        """Breaks off the picture that is being painted, where an error boundary takes what was raised as that was."""
        # Where the author's own code has a thing drawn nothing would paint it again, and what is raised is theirs.
        if self.work.is_painting and self.handed(error):
            raise BrokenOff

    def rests(self) -> bool:
        """Whether the row it is of, or one round it, is on its way out, or is left out, or the run it is part of set aside."""
        # The outermost is asked first, since what an inner list reads may be gone with the row that is round it.
        if self.outer is None or self.row is None:
            return self.is_aside
        return self.outer.rests() or self.row.out or self.row.is_leaving()

    def ended_on_its_way_out(self) -> bool:
        """Whether it has ended by itself, as a part that failed does, while a row that it is in is on its way out."""
        return self.has_ended and self.outer is not None and self.outer.rests()

    def has_left(self) -> bool:
        """Whether the row it is of, or one round it, is shown nowhere any more and ends with this frame."""
        return self.outer is not None and self.row is not None and (self.outer.has_left() or self.row.has_left())

    def end(self) -> None:
        """Ends the component: the rows of its lists, then its cleanups, the last one given first.

        Each is called whatever the ones before it raised, which is raised at the end.
        """
        raise_all(self.ended(), f"several cleanups of {self.name} raised as it ended")

    def ended(self) -> list[Exception]:
        """Ends the component as :meth:`end` does, and answers what its cleanups raised."""
        errors: list[Exception] = []
        for each in self.frames:
            self.work.calls.pop(each, None)
        self.frames.clear()
        self.given.clear()
        self.has_ended = True
        if self.row is None:
            for each in [each for each in self.work.observed if each.owner.body is self]:
                del self.work.observed[each]
        while self.lists:
            errors += self.lists.pop().ended()
        with At(CLEANUP, self):
            while self.cleanups:
                try:
                    self.cleanups.pop()()
                except Exception as error:
                    errors.append(error)
        return errors

    def _warn(self) -> None:
        """Warns of each line that read a signal while the body ran, which reads it once and never again.

        A function that writes the signal after it read it, as one that adds
        to a list does, read it in order to, and that reading is passed over.
        """
        lines: dict[tuple[str, int], tuple[object, Site]] = {}
        for (code, source), read in self._reads.items():
            for line, site in read.items():
                lines.setdefault((code.co_filename, line), (source, site))
        for source, site in lines.values():
            # It is raised once the body has run, and so on none of its lines, where whoever has it be an error.
            warn_once(self.work, lambda: read_once(source, site, self.name), site, "read here", ReadOnceWarning)


def held_by_one_more(holders: Holders) -> Holders | None:
    """The bodies that gave a thing to something, now that the one running does, or ``None`` where another has it still.

    One that has ended has it no more, and neither has one on its way out,
    whose things may come into what is shown in its stead. A row that is
    refused it is made once the other has it no more.
    """
    assert _owner is not None and _place is BODY, "a thing is given in the body of a component"
    standing = [each for each in holders if (owner := each()) is not None and not owner.has_ended]
    having = [each for each in standing if (owner := each()) is not None and not owner.rests()]
    if having:
        if _owner.row is not None:
            _owner.work.awaiting.setdefault(_owner.row.rows, []).extend(having)
        return None
    return (*standing, ref(_owner))


def raise_all(errors: list[Exception], several: str) -> None:
    """Raises the one error there is, or more than one as a group that says ``several``."""
    if len(errors) == 1:
        raise errors[0]
    if errors:
        raise ExceptionGroup(several, errors)


def here() -> Site:
    """Where in a body its code is now: the author's calls that are under way, from the one the body itself makes inwards."""
    calls: list[tuple[CodeType, int]] = []
    frame: FrameType | None = sys._getframe(1)
    while frame is not None and frame.f_code is not Owner.run.__code__:
        if not frame.f_code.co_filename.startswith(PACKAGE):
            calls.append((frame.f_code, frame.f_lasti))
        frame = frame.f_back
    return tuple(reversed(calls))


def nearest(passed: int = 1) -> Site:
    """The author's calls that lead to what is being made or written now, the nearest :data:`MOST` in a body, else the one.

    In a body they go on to those that led to the row it is of. ``passed`` is
    how many of the package's own calls there are at the least up to the
    author's, which need not be looked at.
    """
    frame: FrameType | None = sys._getframe(passed)
    in_body = _place is BODY
    if not in_body and not _OURS[frame.f_code.co_filename]:
        # An element that is a value is described in every frame, so its line is noted by the shortest way.
        return ((frame.f_code, frame.f_lasti),)
    most, calls = MOST if in_body else 1, []
    while frame is not None:
        code = frame.f_code
        if not _OURS[code.co_filename]:
            calls.append((code, frame.f_lasti))
            if len(calls) == most:
                break
        elif code is _BODY_RUNS:
            break
        frame = frame.f_back
    if in_body and _owner is not None and _owner.called and len(calls) < most:
        return (*_owner.called, *calls[::-1])[-most:]
    return tuple(calls[::-1])


class _Ours(dict[str, bool]):
    """Whether a file is one of the package's own, by its name, told once for each."""

    def __missing__(self, file: str) -> bool:
        self[file] = ours = file.startswith(PACKAGE)
        return ours


_OURS = _Ours()
# What every body is run by, round which no call of the author's is part of it.
_BODY_RUNS = Owner.run.__code__


def read_in_body(source: object) -> None:
    """Notes that a body reads a signal by calling it, which nothing follows."""
    author = _author(sys._getframe(2))
    if _owner is not None and author is not None:
        read = _owner._reads.setdefault((author.f_code, source), {})
        if author.f_lineno not in read:
            read[author.f_lineno] = here()


def written_in_body(source: object) -> None:
    """Notes that a body writes a signal, which is what the same function read it for until now."""
    author = _author(sys._getframe(2))
    if _owner is not None and author is not None:
        _owner._reads.pop((author.f_code, source), None)


def warn_here(said: Callable[[], str]) -> None:
    """Warns of the line of the author's that is running, once for each line of a sketch."""
    site = nearest()
    if _owner is not None and site:
        warn_once(_owner.work, said, site)


def warn_once(work: Work, said: Callable[[], str | Warning], site: Site, what: str | None = None,
              kind: type[Warning] = UserWarning) -> None:
    """Warns of the line a site leads to as :func:`~sigil._reports.warn` does, but for one warned of so already.

    ``said`` is asked for what to say only then. A line that is warned of
    one ``kind`` is warned of another too. Where whoever runs the sketch has
    the warning be an error, that is raised each time, so that the rows of
    one component fail alike.
    """
    code, offset = site[-1]
    line = kind, code.co_filename, line_of(code, offset)
    if line not in work.warned:
        warn(said(), site, what)
        work.warned.add(line)


def _author(frame: FrameType | None) -> FrameType | None:
    """The nearest frame that is not the package's own."""
    while frame is not None and frame.f_code.co_filename.startswith(PACKAGE):
        frame = frame.f_back
    return frame


def at_work() -> Owner | None:
    """The owner whose function is running on this thread. A thread that runs beside the sketch's is at work for none."""
    return _owner if _owner is not None and _owner.work.thread == get_ident() else None


def running(called: str, instead: str) -> Owner:
    """The owner of the component whose body is running, or a refusal of ``called``, which is for a body alone.

    ``instead`` is what a sketch that is a class writes.
    """
    owner = at_work()
    if owner is not None and _place is not None and _place.makes:
        return owner
    if owner is None and _owner is not None:
        where = f"on the thread '{current_thread().name}', and a component is of the thread that runs the sketch alone"
    else:
        where = "outside the body of a component" if _place is None else _place.where
    raise RuntimeError(f"{called} is called {where}: call it in the body, which is the function under @sketch or one "
                       f"that it calls. {instead}")


def on_cleanup(function: Function) -> Function:
    """Has ``function`` called once, when the component whose body is running ends.

    It is for closing what the component opened and the package knows
    nothing of, such as a file or a task. The body of the sketch ends when
    that is closed or started again, when a save had it run again and that
    run has drawn, and also when it raises after this was called. The
    component of a row, given to ``each`` or ``when``, ends when all it
    showed has gone, and before what it is in. Of several functions the
    last one given is called first::

        @sketch
        def log():
            file = open("log.txt", "a", encoding="utf-8")
            on_cleanup(file.close)

    It is called in the body and nowhere else. The function is answered, so
    this serves as a decorator.
    """
    if not callable(function):
        raise TypeError(f"on_cleanup() takes a function of no arguments, not {function!r}: give it without calling it, "
                        "as in on_cleanup(file.close)")
    if _place is EFFECT:
        raise RuntimeError("on_cleanup() is called inside a function given to effect or on_mount, whose cleanup is what it "
                           "answers: write return file.close, or return a function that ends all it began")
    owner = running("on_cleanup()", "A sketch that is a class closes what it opened in finish(self)")
    owner.cleanups.append(function)
    owner.give(function)
    return function
